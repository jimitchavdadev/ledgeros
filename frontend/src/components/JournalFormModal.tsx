"use client";

import React, { useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { Account } from "@/lib/types";

interface LineDraft {
  account_id: string;
  debit: string;
  credit: string;
  memo: string;
}

export function JournalFormModal({
  accounts,
  onCreated,
  onCancel,
}: {
  accounts: Account[];
  onCreated: () => void;
  onCancel: () => void;
}) {
  const [entryDate, setEntryDate] = useState(new Date().toISOString().slice(0, 10));
  const [description, setDescription] = useState("");
  const [reference, setReference] = useState("");
  const [lines, setLines] = useState<LineDraft[]>([
    { account_id: accounts[0]?.id || "", debit: "0.00", credit: "0.00", memo: "" },
    { account_id: accounts[1]?.id || accounts[0]?.id || "", debit: "0.00", credit: "0.00", memo: "" },
  ]);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const totalDebit = lines.reduce((s, l) => s + (Number.parseFloat(l.debit) || 0), 0);
  const totalCredit = lines.reduce((s, l) => s + (Number.parseFloat(l.credit) || 0), 0);
  const balanced = Math.abs(totalDebit - totalCredit) < 0.005 && totalDebit > 0;

  const updateLine = (idx: number, patch: Partial<LineDraft>) => {
    setLines((prev) => prev.map((l, i) => (i === idx ? { ...l, ...patch } : l)));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSaving(true);
    try {
      await apiFetch("/ledger/journals/", {
        method: "POST",
        body: JSON.stringify({
          entry_date: entryDate,
          description,
          reference,
          lines: lines.map((l) => ({
            account_id: l.account_id,
            debit: l.debit || "0.00",
            credit: l.credit || "0.00",
            memo: l.memo,
          })),
        }),
      });
      onCreated();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save journal draft.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="bg-white border border-slate-200 rounded-xl p-6 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-semibold text-slate-900">New Double-Entry Journal Draft</h2>
        <button type="button" onClick={onCancel} className="text-xs text-slate-500 hover:text-slate-800">
          Cancel
        </button>
      </div>

      {error && (
        <div role="alert" className="p-3 bg-rose-50 border border-rose-200 text-sm text-rose-800 rounded-lg">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div>
          <label htmlFor="je-date" className="block text-xs font-medium text-slate-700 mb-1">Entry Date</label>
          <input id="je-date" type="date" required value={entryDate} onChange={(e) => setEntryDate(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
        </div>
        <div>
          <label htmlFor="je-desc" className="block text-xs font-medium text-slate-700 mb-1">Description</label>
          <input id="je-desc" required value={description} onChange={(e) => setDescription(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" placeholder="Software subscription payment" />
        </div>
        <div>
          <label htmlFor="je-ref" className="block text-xs font-medium text-slate-700 mb-1">Reference</label>
          <input id="je-ref" value={reference} onChange={(e) => setReference(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" placeholder="INV-2026-09" />
        </div>
      </div>

      <div className="space-y-2">
        {lines.map((line, idx) => (
          <div key={idx} className="grid grid-cols-12 gap-2 items-center">
            <select
              aria-label={`Line ${idx + 1} account`}
              value={line.account_id}
              onChange={(e) => updateLine(idx, { account_id: e.target.value })}
              className="col-span-5 px-2.5 py-2 text-xs border border-slate-300 rounded-md"
            >
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.code} — {a.name}
                </option>
              ))}
            </select>
            <input
              aria-label={`Line ${idx + 1} debit`}
              type="number"
              step="0.01"
              min="0"
              value={line.debit}
              onChange={(e) => updateLine(idx, { debit: e.target.value, credit: "0.00" })}
              className="col-span-2 px-2.5 py-2 text-xs border border-slate-300 rounded-md num-tabular"
              placeholder="Debit"
            />
            <input
              aria-label={`Line ${idx + 1} credit`}
              type="number"
              step="0.01"
              min="0"
              value={line.credit}
              onChange={(e) => updateLine(idx, { credit: e.target.value, debit: "0.00" })}
              className="col-span-2 px-2.5 py-2 text-xs border border-slate-300 rounded-md num-tabular"
              placeholder="Credit"
            />
            <input
              aria-label={`Line ${idx + 1} memo`}
              value={line.memo}
              onChange={(e) => updateLine(idx, { memo: e.target.value })}
              className="col-span-2 px-2.5 py-2 text-xs border border-slate-300 rounded-md"
              placeholder="Memo"
            />
            <button
              type="button"
              aria-label="Remove line"
              disabled={lines.length <= 2}
              onClick={() => setLines((prev) => prev.filter((_, i) => i !== idx))}
              className="col-span-1 p-2 text-slate-400 hover:text-rose-600 disabled:opacity-30"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100">
        <button
          type="button"
          onClick={() => setLines((p) => [...p, { account_id: accounts[0]?.id || "", debit: "0.00", credit: "0.00", memo: "" }])}
          className="inline-flex items-center gap-1 text-xs font-medium text-teal-700 hover:underline"
        >
          <Plus className="w-3.5 h-3.5" /> Add Line
        </button>
        <div className="flex items-center gap-4 text-xs num-tabular">
          <span>Debits: <strong>${totalDebit.toFixed(2)}</strong></span>
          <span>Credits: <strong>${totalCredit.toFixed(2)}</strong></span>
          <span className={balanced ? "text-emerald-700 font-semibold" : "text-rose-700 font-semibold"}>
            {balanced ? "Balanced" : "Out of Balance"}
          </span>
          <button
            type="submit"
            disabled={saving || !balanced}
            className="px-4 py-2 bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white text-sm font-medium rounded-md"
          >
            {saving ? "Saving..." : "Save Draft"}
          </button>
        </div>
      </div>
    </form>
  );
}
