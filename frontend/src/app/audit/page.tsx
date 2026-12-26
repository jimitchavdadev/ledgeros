"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, ApiError } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { useAuth } from "@/lib/auth";
import type { AuditEvent } from "@/lib/types";

export default function AuditPage() {
  const { user } = useAuth();
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [actionFilter, setActionFilter] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!user) return;
    setError("");
    const qs = actionFilter ? `?action=${encodeURIComponent(actionFilter)}` : "";
    apiFetch<{ results: AuditEvent[] }>(`/audit/events/${qs}`)
      .then((r) => setEvents(r.results))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load audit events."));
  }, [user, actionFilter]);

  return (
    <AppShell
      title="Audit Trail"
      subtitle="Append-only record of postings, reversals, bank imports, reconciliations, period closes, and role changes."
      actions={
        <select
          aria-label="Filter by audit action"
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value)}
          className="px-3 py-1.5 text-xs border border-slate-300 rounded-md bg-white"
        >
          <option value="">All Actions</option>
          <option value="JOURNAL_POSTED">JOURNAL_POSTED</option>
          <option value="JOURNAL_REVERSED">JOURNAL_REVERSED</option>
          <option value="BANK_IMPORTED">BANK_IMPORTED</option>
          <option value="RECONCILIATION_MATCHED">RECONCILIATION_MATCHED</option>
          <option value="PERIOD_CLOSED">PERIOD_CLOSED</option>
          <option value="ROLE_CHANGED">ROLE_CHANGED</option>
        </select>
      }
    >
      <div className="space-y-4">
        {error && <div role="alert" className="p-3 bg-rose-50 border border-rose-200 text-sm text-rose-800 rounded-lg">{error}</div>}
        <div className="bg-white border border-slate-200 rounded-xl overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Summary</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {events.length === 0 ? (
                <tr><td colSpan={5} className="px-4 py-6 text-center text-xs text-slate-500">No audit events found.</td></tr>
              ) : (
                events.map((ev) => (
                  <tr key={ev.id}>
                    <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">{formatDateTime(ev.created_at)}</td>
                    <td className="px-4 py-3 text-xs font-medium text-slate-800">{ev.actor_email}</td>
                    <td className="px-4 py-3"><StatusBadge value={ev.actor_role} /></td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-700">{ev.action}</td>
                    <td className="px-4 py-3 text-xs text-slate-700">{ev.summary}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
