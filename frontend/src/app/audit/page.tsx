"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { useAuth } from "@/lib/auth";
import type { AuditEvent } from "@/lib/types";

export default function AuditPage() {
  const { user } = useAuth();
  const [events, setEvents] = useState<AuditEvent[]>([]);

  useEffect(() => {
    if (!user) return;
    apiFetch<{ results: AuditEvent[] }>("/audit/events/").then((r) => setEvents(r.results));
  }, [user]);

  return (
    <AppShell
      title="Audit Trail"
      subtitle="Append-only record of postings, reversals, bank imports, reconciliations, period closes, and role changes."
    >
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
            {events.map((ev) => (
              <tr key={ev.id}>
                <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">{formatDateTime(ev.created_at)}</td>
                <td className="px-4 py-3 text-xs font-medium text-slate-800">{ev.actor_email}</td>
                <td className="px-4 py-3"><StatusBadge value={ev.actor_role} /></td>
                <td className="px-4 py-3 font-mono text-xs text-slate-700">{ev.action}</td>
                <td className="px-4 py-3 text-xs text-slate-700">{ev.summary}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </AppShell>
  );
}
