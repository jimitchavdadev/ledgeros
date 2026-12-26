"use client";

import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, ApiError } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { useAuth } from "@/lib/auth";

type Tab = "trial" | "pnl" | "balance";

interface StatementLine {
  code: string;
  name: string;
  account_type?: string;
  debit_total?: number;
  credit_total?: number;
  net_balance: number;
}

export default function StatementsPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState<Tab>("trial");
  const [error, setError] = useState("");
  const [trial, setTrial] = useState<{ rows: StatementLine[]; total_debits: number; total_credits: number; is_balanced: boolean } | null>(null);
  const [pnl, setPnl] = useState<{ revenues: StatementLine[]; expenses: StatementLine[]; total_revenue: number; total_expenses: number; net_income: number } | null>(null);
  const [balance, setBalance] = useState<{ assets: StatementLine[]; liabilities: StatementLine[]; equity: StatementLine[]; total_assets: number; total_liabilities: number; total_equity: number; is_balanced: boolean } | null>(null);

  useEffect(() => {
    if (!user) return;
    setError("");
    Promise.all([
      apiFetch<typeof trial>("/ledger/statements/trial-balance/"),
      apiFetch<typeof pnl>("/ledger/statements/income-statement/"),
      apiFetch<typeof balance>("/ledger/statements/balance-sheet/"),
    ])
      .then(([tb, inc, bs]) => {
        setTrial(tb);
        setPnl(inc);
        setBalance(bs);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load statements."));
  }, [user]);

  const currency = user?.organization.base_currency || "USD";

  const downloadTrialCsv = async () => {
    setError("");
    try {
      const csv = await apiFetch<string>("/ledger/statements/trial-balance/?export=csv");
      const blob = new Blob([csv], { type: "text/csv" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "trial_balance.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "CSV export failed.");
    }
  };

  return (
    <AppShell
      title="Financial Statements"
      subtitle="Live Trial Balance, Income Statement, and Balance Sheet generated from posted entries."
      actions={
        <button
          type="button"
          onClick={downloadTrialCsv}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 border border-slate-300 bg-white hover:bg-slate-50 text-xs font-medium rounded-md"
        >
          <Download className="w-4 h-4" /> Export Trial Balance CSV
        </button>
      }
    >
      <div className="space-y-4">
        {error && <div role="alert" className="p-3 bg-rose-50 border border-rose-200 text-sm text-rose-800 rounded-lg">{error}</div>}
        <div className="flex gap-2">
          {[
            { id: "trial", label: "Trial Balance" },
            { id: "pnl", label: "Income Statement (P&L)" },
            { id: "balance", label: "Balance Sheet" },
          ].map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id as Tab)}
              className={`px-3.5 py-2 text-xs font-medium rounded-md border ${
                tab === item.id ? "bg-slate-900 text-white border-slate-900" : "bg-white text-slate-700 border-slate-200"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        {tab === "trial" && trial && (
          <div className="bg-white border border-slate-200 rounded-xl overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">Account</th>
                  <th className="px-4 py-3 text-right">Debit</th>
                  <th className="px-4 py-3 text-right">Credit</th>
                  <th className="px-4 py-3 text-right">Net Balance</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {trial.rows.map((r) => (
                  <tr key={r.code}>
                    <td className="px-4 py-2.5 font-mono text-xs">{r.code}</td>
                    <td className="px-4 py-2.5">{r.name}</td>
                    <td className="px-4 py-2.5 text-right num-tabular">{formatCurrency(r.debit_total || 0, currency)}</td>
                    <td className="px-4 py-2.5 text-right num-tabular">{formatCurrency(r.credit_total || 0, currency)}</td>
                    <td className="px-4 py-2.5 text-right font-medium num-tabular">{formatCurrency(r.net_balance, currency)}</td>
                  </tr>
                ))}
              </tbody>
              <tfoot className="bg-slate-50 border-t border-slate-200 font-semibold text-sm">
                <tr>
                  <td colSpan={2} className="px-4 py-3">
                    Totals ({trial.is_balanced ? "Balanced" : "Out of Balance"})
                  </td>
                  <td className="px-4 py-3 text-right num-tabular">{formatCurrency(trial.total_debits, currency)}</td>
                  <td className="px-4 py-3 text-right num-tabular">{formatCurrency(trial.total_credits, currency)}</td>
                  <td />
                </tr>
              </tfoot>
            </table>
          </div>
        )}

        {tab === "pnl" && pnl && (
          <div className="bg-white border border-slate-200 rounded-xl p-6 space-y-6">
            <SectionTable title="Revenue" rows={pnl.revenues} total={pnl.total_revenue} currency={currency} />
            <SectionTable title="Expenses" rows={pnl.expenses} total={pnl.total_expenses} currency={currency} />
            <div className="pt-4 border-t border-slate-200 flex justify-between text-base font-semibold">
              <span>Net Income</span>
              <span className="num-tabular">{formatCurrency(pnl.net_income, currency)}</span>
            </div>
          </div>
        )}

        {tab === "balance" && balance && (
          <div className="bg-white border border-slate-200 rounded-xl p-6 space-y-6">
            <SectionTable title="Assets" rows={balance.assets} total={balance.total_assets} currency={currency} />
            <SectionTable title="Liabilities" rows={balance.liabilities} total={balance.total_liabilities} currency={currency} />
            <SectionTable title="Equity" rows={balance.equity} total={balance.total_equity} currency={currency} />
            <div className="pt-4 border-t border-slate-200 flex justify-between text-sm font-semibold">
              <span>Equation Status: {balance.is_balanced ? "Assets == Liabilities + Equity" : "Imbalance"}</span>
              <span className="num-tabular">
                {formatCurrency(balance.total_assets, currency)} = {formatCurrency(balance.total_liabilities + balance.total_equity, currency)}
              </span>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

function SectionTable({ title, rows, total, currency }: { title: string; rows: StatementLine[]; total: number; currency: string }) {
  return (
    <div>
      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">{title}</h3>
      <div className="divide-y divide-slate-100 text-sm">
        {rows.map((r) => (
          <div key={r.code} className="py-2 flex justify-between">
            <span><span className="font-mono text-xs text-slate-400 mr-2">{r.code}</span>{r.name}</span>
            <span className="num-tabular">{formatCurrency(r.net_balance, currency)}</span>
          </div>
        ))}
        <div className="py-2 flex justify-between font-semibold">
          <span>Total {title}</span>
          <span className="num-tabular">{formatCurrency(total, currency)}</span>
        </div>
      </div>
    </div>
  );
}
