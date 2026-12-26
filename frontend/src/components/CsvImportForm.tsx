"use client";

import React, { useState } from "react";
import { Upload } from "lucide-react";
import { apiFetch, ApiError } from "@/lib/api";
import type { Account } from "@/lib/types";

export function CsvImportForm({
  accounts,
  cashAccountId,
  onCashAccountChange,
  onImported,
  onError,
}: {
  accounts: Account[];
  cashAccountId: string;
  onCashAccountChange: (id: string) => void;
  onImported: (msg: string) => void;
  onError: (err: string) => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [csvText, setCsvText] = useState(
    `date,description,amount,reference\n${new Date().toISOString().slice(0, 10)},STRIPE PAYOUT,1450.00,STR-401\n${new Date().toISOString().slice(0, 10)},MONTHLY ACCOUNT FEE,-25.00,FEE-402`
  );

  const handleImport = async (e: React.FormEvent) => {
    e.preventDefault();
    onError("");
    setSubmitting(true);
    try {
      let res: { imported_count: number; skipped_duplicates: number };
      if (file) {
        const fd = new FormData();
        fd.append("cash_account_id", cashAccountId);
        fd.append("file", file);
        res = await apiFetch("/banking/batches/", { method: "POST", body: fd });
      } else {
        res = await apiFetch("/banking/batches/", {
          method: "POST",
          body: JSON.stringify({
            cash_account_id: cashAccountId,
            filename: "manual_statement.csv",
            csv_content: csvText,
          }),
        });
      }
      setFile(null);
      onImported(
        `Imported ${res.imported_count} transactions (${res.skipped_duplicates} duplicates skipped).`
      );
    } catch (err) {
      onError(err instanceof ApiError ? err.message : "CSV import failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleImport} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-sm font-semibold text-slate-900">Import Bank Statement CSV</h2>
        <select
          aria-label="Target cash account"
          value={cashAccountId}
          onChange={(e) => onCashAccountChange(e.target.value)}
          className="px-3 py-1.5 text-xs border border-slate-300 rounded-md"
        >
          {accounts.filter((a) => a.is_cash_account).map((a) => (
            <option key={a.id} value={a.id}>{a.code} — {a.name}</option>
          ))}
        </select>
      </div>
      <div className="flex flex-wrap items-center gap-3 text-xs text-slate-600">
        <label htmlFor="csv-file-input" className="font-medium text-slate-700">Upload CSV file (optional):</label>
        <input
          id="csv-file-input"
          type="file"
          accept=".csv,text/csv"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
          className="text-xs"
        />
      </div>
      <textarea
        aria-label="CSV statement rows"
        rows={3}
        value={csvText}
        onChange={(e) => setCsvText(e.target.value)}
        className="w-full p-2.5 text-xs font-mono border border-slate-300 rounded-md"
      />
      <div className="flex justify-end">
        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center gap-1.5 px-4 py-2 bg-teal-700 hover:bg-teal-800 disabled:opacity-60 text-white text-xs font-medium rounded-md"
        >
          <Upload className="w-3.5 h-3.5" /> {submitting ? "Importing..." : "Import & Auto-Match"}
        </button>
      </div>
    </form>
  );
}
