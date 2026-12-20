"use client";

import React from "react";

const TONES: Record<string, string> = {
  POSTED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  OPEN: "bg-emerald-50 text-emerald-800 border-emerald-200",
  MATCHED: "bg-emerald-50 text-emerald-800 border-emerald-200",
  DRAFT: "bg-amber-50 text-amber-800 border-amber-200",
  SUGGESTED: "bg-sky-50 text-sky-800 border-sky-200",
  REVERSED: "bg-slate-100 text-slate-700 border-slate-300",
  CLOSED: "bg-slate-800 text-white border-slate-800",
  UNMATCHED: "bg-rose-50 text-rose-800 border-rose-200",
  ADMIN: "bg-teal-50 text-teal-800 border-teal-200",
  ACCOUNTANT: "bg-indigo-50 text-indigo-800 border-indigo-200",
  BOOKKEEPER: "bg-amber-50 text-amber-800 border-amber-200",
  AUDITOR: "bg-slate-100 text-slate-700 border-slate-300",
};

export function StatusBadge({ value }: { value: string }) {
  const cls = TONES[value] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded border ${cls}`}>
      {value}
    </span>
  );
}
