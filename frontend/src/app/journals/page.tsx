"use client";

import React, { useEffect, useState } from "react";
import { Check, Plus, RotateCcw, Trash2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { JournalFormModal } from "@/components/JournalFormModal";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, ApiError } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { useAuth } from "@/lib/auth";
import type { Account, JournalEntry } from "@/lib/types";

export default function JournalsPage() {
  const { user } = useAuth();
  const [entries, setEntries] = useState<JournalEntry[]>([]);
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [composerOpen, setComposerOpen] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    const [jRes, aRes] = await Promise.all([
      apiFetch<{ results: JournalEntry[] }>("/ledger/journals/"),
      apiFetch<{ results: Account[] }>("/ledger/accounts/"),
    ]);
    setEntries(jRes.results);
    setAccounts(aRes.results);
  };

  useEffect(() => {
    if (user) load().catch((e) => setError(e.message));
  }, [user]);

  const canDraft = user?.role !== "AUDITOR";
  const canPost = user?.role === "ADMIN" || user?.role === "ACCOUNTANT";
  const currency = user?.organization.base_currency || "USD";

  const runAction = async (fn: () => Promise<unknown>) => {
    setError("");
    try {
      await fn();
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Operation failed.");
    }
  };

  const visible =
    statusFilter === "ALL" ? entries : entries.filter((e) => e.status === statusFilter);

  return (
    <AppShell
      title="Journal Ledger"
      subtitle="Immutable double-entry postings with draft review and reversal controls."
      actions={
        canDraft && (
          <button
            type="button"
            onClick={() => setComposerOpen(true)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-teal-700 hover:bg-teal-800 text-white text-sm font-medium rounded-md"
          >
            <Plus className="w-4 h-4" /> New Journal Entry
          </button>
        )
      }
    >
      <div className="space-y-4">
        {error && (
          <div role="alert" className="p-3 bg-rose-50 border border-rose-200 text-sm text-rose-800 rounded-lg">
            {error}
          </div>
        )}

        {composerOpen && accounts.length > 0 && (
          <JournalFormModal
            accounts={accounts}
            onCancel={() => setComposerOpen(false)}
            onCreated={async () => {
              setComposerOpen(false);
              await load();
            }}
          />
        )}

        <div className="flex gap-2">
          {["ALL", "DRAFT", "POSTED", "REVERSED"].map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setStatusFilter(st)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md border ${
                statusFilter === st
                  ? "bg-slate-900 text-white border-slate-900"
                  : "bg-white text-slate-700 border-slate-200"
              }`}
            >
              {st}
            </button>
          ))}
        </div>

        <div className="space-y-3">
          {visible.map((entry) => (
            <div key={entry.id} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs font-semibold text-slate-700">{entry.entry_number}</span>
                  <StatusBadge value={entry.status} />
                  <span className="text-sm font-medium text-slate-900">{entry.description}</span>
                </div>
                <div className="flex items-center gap-3 text-xs text-slate-500">
                  <span>{entry.entry_date}</span>
                  {entry.reference && <span className="font-mono">Ref: {entry.reference}</span>}
                  {entry.status === "DRAFT" && canPost && (
                    <button
                      type="button"
                      onClick={() => runAction(() => apiFetch(`/ledger/journals/${entry.id}/post_entry/`, { method: "POST" }))}
                      className="inline-flex items-center gap-1 px-2.5 py-1 bg-emerald-700 text-white rounded hover:bg-emerald-800"
                    >
                      <Check className="w-3.5 h-3.5" /> Post
                    </button>
                  )}
                  {entry.status === "DRAFT" && canDraft && (
                    <button
                      type="button"
                      onClick={() => runAction(() => apiFetch(`/ledger/journals/${entry.id}/`, { method: "DELETE" }))}
                      className="inline-flex items-center gap-1 px-2.5 py-1 border border-rose-300 text-rose-700 rounded hover:bg-rose-50"
                    >
                      <Trash2 className="w-3.5 h-3.5" /> Delete
                    </button>
                  )}
                  {entry.status === "POSTED" && canPost && (
                    <button
                      type="button"
                      onClick={() => runAction(() => apiFetch(`/ledger/journals/${entry.id}/reverse/`, { method: "POST" }))}
                      className="inline-flex items-center gap-1 px-2.5 py-1 border border-slate-300 text-slate-700 rounded hover:bg-slate-50"
                    >
                      <RotateCcw className="w-3.5 h-3.5" /> Reverse
                    </button>
                  )}
                </div>
              </div>

              <table className="w-full text-xs">
                <thead className="text-slate-400 border-b border-slate-100">
                  <tr>
                    <th className="py-1.5 text-left">Account</th>
                    <th className="py-1.5 text-left">Memo</th>
                    <th className="py-1.5 text-right">Debit</th>
                    <th className="py-1.5 text-right">Credit</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-50">
                  {entry.lines.map((line) => (
                    <tr key={line.id}>
                      <td className="py-1.5 font-medium text-slate-800">
                        <span className="font-mono text-slate-500 mr-2">{line.account_code}</span>
                        {line.account_name}
                      </td>
                      <td className="py-1.5 text-slate-500">{line.memo}</td>
                      <td className="py-1.5 text-right num-tabular">
                        {Number(line.debit) > 0 ? formatCurrency(line.debit, currency) : "—"}
                      </td>
                      <td className="py-1.5 text-right num-tabular">
                        {Number(line.credit) > 0 ? formatCurrency(line.credit, currency) : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
