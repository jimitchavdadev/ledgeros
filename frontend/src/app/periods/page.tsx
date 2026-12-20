"use client";

import React, { useEffect, useState } from "react";
import { Lock } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, ApiError } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { useAuth } from "@/lib/auth";
import type { FiscalPeriod } from "@/lib/types";

export default function PeriodsPage() {
  const { user } = useAuth();
  const [periods, setPeriods] = useState<FiscalPeriod[]>([]);
  const [name, setName] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    const res = await apiFetch<{ results: FiscalPeriod[] }>("/ledger/periods/");
    setPeriods(res.results);
  };

  useEffect(() => {
    if (user) load().catch((e) => setError(e.message));
  }, [user]);

  const canClose = user?.role === "ADMIN" || user?.role === "ACCOUNTANT";

  const createPeriod = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/ledger/periods/", {
        method: "POST",
        body: JSON.stringify({ name, start_date: startDate, end_date: endDate }),
      });
      setName("");
      setStartDate("");
      setEndDate("");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create period.");
    }
  };

  const closePeriod = async (id: string) => {
    setError("");
    try {
      await apiFetch(`/ledger/periods/${id}/close/`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to close period.");
    }
  };

  return (
    <AppShell
      title="Fiscal Periods"
      subtitle="Lock completed accounting periods once all draft entries are cleared and trial balances match."
    >
      <div className="space-y-6">
        {error && <div role="alert" className="p-3 bg-rose-50 border border-rose-200 text-sm text-rose-800 rounded-lg">{error}</div>}

        {user?.role !== "AUDITOR" && (
          <form onSubmit={createPeriod} className="bg-white border border-slate-200 rounded-xl p-5 grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
            <div>
              <label htmlFor="p-name" className="block text-xs font-medium text-slate-700 mb-1">Period Label</label>
              <input id="p-name" required value={name} onChange={(e) => setName(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" placeholder="2027-01" />
            </div>
            <div>
              <label htmlFor="p-start" className="block text-xs font-medium text-slate-700 mb-1">Start Date</label>
              <input id="p-start" type="date" required value={startDate} onChange={(e) => setStartDate(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
            </div>
            <div>
              <label htmlFor="p-end" className="block text-xs font-medium text-slate-700 mb-1">End Date</label>
              <input id="p-end" type="date" required value={endDate} onChange={(e) => setEndDate(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
            </div>
            <button type="submit" className="px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white text-sm font-medium rounded-md">
              Open Period
            </button>
          </form>
        )}

        <div className="bg-white border border-slate-200 rounded-xl overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Period</th>
                <th className="px-4 py-3">Date Range</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Closed Audit</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {periods.map((p) => (
                <tr key={p.id}>
                  <td className="px-4 py-3 font-mono font-medium">{p.name}</td>
                  <td className="px-4 py-3 text-xs text-slate-600">{p.start_date} → {p.end_date}</td>
                  <td className="px-4 py-3"><StatusBadge value={p.status} /></td>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {p.closed_by_email ? `${p.closed_by_email} (${formatDateTime(p.closed_at)})` : "—"}
                  </td>
                  <td className="px-4 py-3 text-right">
                    {p.status === "OPEN" && canClose && (
                      <button
                        type="button"
                        onClick={() => closePeriod(p.id)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 text-xs font-medium bg-slate-900 text-white rounded-md hover:bg-slate-800"
                      >
                        <Lock className="w-3.5 h-3.5" /> Close Period
                      </button>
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
