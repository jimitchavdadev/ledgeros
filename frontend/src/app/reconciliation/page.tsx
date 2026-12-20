"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { CsvImportForm } from "@/components/CsvImportForm";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, ApiError } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { useAuth } from "@/lib/auth";
import type { Account, BankTransaction } from "@/lib/types";

export default function ReconciliationPage() {
  const { user } = useAuth();
  const [txs, setTxs] = useState<BankTransaction[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [cashAccountId, setCashAccountId] = useState("");
  const [adjustMap, setAdjustMap] = useState<Record<string, string>>({});
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    const [txRes, accRes] = await Promise.all([
      apiFetch<{ results: BankTransaction[] }>("/banking/transactions/"),
      apiFetch<{ results: Account[] }>("/ledger/accounts/"),
    ]);
    setTxs(txRes.results);
    setAccounts(accRes.results);
    const cashAcc = accRes.results.find((a) => a.is_cash_account);
    if (cashAcc && !cashAccountId) setCashAccountId(cashAcc.id);
    const expAcc = accRes.results.find((a) => a.code === "6300") || accRes.results[0];
    if (expAcc) {
      const defaults: Record<string, string> = {};
      txRes.results.forEach((t) => { defaults[t.id] = expAcc.id; });
      setAdjustMap((prev) => ({ ...defaults, ...prev }));
    }
  };

  useEffect(() => {
    if (user) load().catch((e) => setError(e.message));
  }, [user]);

  const canDraft = user?.role !== "AUDITOR";
  const canReconcile = user?.role === "ADMIN" || user?.role === "ACCOUNTANT";
  const currency = user?.organization.base_currency || "USD";

  const confirmMatch = async (tx: BankTransaction) => {
    if (!tx.suggested_line) return;
    setError("");
    try {
      await apiFetch(`/banking/transactions/${tx.id}/reconcile/`, {
        method: "POST",
        body: JSON.stringify({ journal_line_id: tx.suggested_line }),
      });
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Match confirmation failed.");
    }
  };

  const createAdjustment = async (tx: BankTransaction) => {
    setError("");
    try {
      await apiFetch(`/banking/transactions/${tx.id}/adjust/`, {
        method: "POST",
        body: JSON.stringify({ counter_account_id: adjustMap[tx.id] }),
      });
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Adjustment failed.");
    }
  };

  return (
    <AppShell
      title="Bank Reconciliation"
      subtitle="Import CSV statements, review automated match confidence scores, and post adjustments."
    >
      <div className="space-y-6">
        {error && <div role="alert" className="p-3 bg-rose-50 border border-rose-200 text-sm text-rose-800 rounded-lg">{error}</div>}
        {message && <div role="status" className="p-3 bg-emerald-50 border border-emerald-200 text-sm text-emerald-800 rounded-lg">{message}</div>}

        {canDraft && (
          <CsvImportForm
            accounts={accounts}
            cashAccountId={cashAccountId}
            onCashAccountChange={setCashAccountId}
            onImported={async (msg) => { setMessage(msg); await load(); }}
            onError={setError}
          />
        )}

        <div className="bg-white border border-slate-200 rounded-xl overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">Bank Description</th>
                <th className="px-4 py-3 text-right">Amount</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Match Suggestion / Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {txs.map((tx) => (
                <tr key={tx.id}>
                  <td className="px-4 py-3 text-xs text-slate-600">{tx.tx_date}</td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-slate-900">{tx.description}</div>
                    {tx.reference && <div className="text-xs font-mono text-slate-400">{tx.reference}</div>}
                  </td>
                  <td className={`px-4 py-3 text-right font-medium num-tabular ${Number(tx.amount) >= 0 ? "text-emerald-700" : "text-slate-900"}`}>
                    {formatCurrency(tx.amount, currency)}
                  </td>
                  <td className="px-4 py-3"><StatusBadge value={tx.status} /></td>
                  <td className="px-4 py-3 text-xs">
                    {tx.status === "MATCHED" ? (
                      <span className="inline-flex items-center gap-1 text-emerald-700 font-medium">
                        <CheckCircle2 className="w-4 h-4" /> Reconciled
                      </span>
                    ) : (
                      <div className="flex flex-wrap items-center gap-2">
                        {tx.suggested_line && (
                          <div className="flex items-center gap-2">
                            <span className="text-slate-600">
                              Score {Math.round((tx.suggestion_score || 0) * 100)}% ({tx.suggestion_reason})
                            </span>
                            {canReconcile && (
                              <button type="button" onClick={() => confirmMatch(tx)} className="px-2.5 py-1 bg-emerald-700 text-white rounded hover:bg-emerald-800">
                                Confirm
                              </button>
                            )}
                          </div>
                        )}
                        {canReconcile && (
                          <div className="flex items-center gap-1.5">
                            <select
                              aria-label="Offset account"
                              value={adjustMap[tx.id] || ""}
                              onChange={(e) => setAdjustMap((m) => ({ ...m, [tx.id]: e.target.value }))}
                              className="px-2 py-1 border border-slate-300 rounded text-xs"
                            >
                              {accounts.filter((a) => !a.is_cash_account).map((a) => (
                                <option key={a.id} value={a.id}>{a.code} {a.name}</option>
                              ))}
                            </select>
                            <button type="button" onClick={() => createAdjustment(tx)} className="px-2.5 py-1 border border-slate-300 rounded hover:bg-slate-50 text-slate-700">
                              Post Adjustment
                            </button>
                          </div>
                        )}
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
