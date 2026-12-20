"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, CheckCircle2, ArrowRight } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { useAuth } from "@/lib/auth";

interface SummaryData {
  organization: string;
  cash_balance: number;
  total_revenue: number;
  total_expenses: number;
  net_income: number;
  total_assets: number;
  total_liabilities: number;
  balance_sheet_balanced: boolean;
  draft_entries: number;
  posted_entries: number;
  unmatched_bank_transactions: number;
}

export default function OverviewPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<SummaryData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!user) return;
    apiFetch<SummaryData>("/ledger/summary/")
      .then(setSummary)
      .catch((err) => setError(err.message));
  }, [user]);

  const currency = user?.organization.base_currency || "USD";

  return (
    <AppShell
      title="Financial Overview"
      subtitle="Real-time ledger position, accrual performance, and reconciliation health."
      actions={
        <Link
          href="/journals"
          className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-teal-700 hover:bg-teal-800 text-white text-sm font-medium rounded-md"
        >
          Open Ledger <ArrowRight className="w-4 h-4" />
        </Link>
      }
    >
      {error && (
        <div role="alert" className="mb-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-sm text-rose-800">
          {error}
        </div>
      )}

      {!summary ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 rounded-xl bg-white border border-slate-200 animate-pulse p-5" />
          ))}
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard label="Operating Cash" value={formatCurrency(summary.cash_balance, currency)} />
            <MetricCard label="Total Revenue" value={formatCurrency(summary.total_revenue, currency)} />
            <MetricCard label="Total Expenses" value={formatCurrency(summary.total_expenses, currency)} />
            <MetricCard
              label="Net Income"
              value={formatCurrency(summary.net_income, currency)}
              accent={summary.net_income >= 0 ? "text-emerald-700" : "text-rose-700"}
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-2">
              <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Accounting Equation
              </div>
              <div className="flex items-center gap-2 text-sm font-semibold">
                {summary.balance_sheet_balanced ? (
                  <>
                    <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                    <span className="text-emerald-800">Assets = Liabilities + Equity Verified</span>
                  </>
                ) : (
                  <>
                    <AlertTriangle className="w-5 h-5 text-rose-600" />
                    <span className="text-rose-800">Imbalance Detected</span>
                  </>
                )}
              </div>
              <div className="text-xs text-slate-500 num-tabular">
                Total Assets: {formatCurrency(summary.total_assets, currency)} · Liabilities:{" "}
                {formatCurrency(summary.total_liabilities, currency)}
              </div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-2">
              <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Journal Queue
              </div>
              <div className="text-2xl font-semibold num-tabular text-slate-900">
                {summary.draft_entries} <span className="text-sm font-normal text-slate-500">drafts pending post</span>
              </div>
              <div className="text-xs text-slate-500">{summary.posted_entries} posted entries on ledger</div>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-2">
              <div className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Bank Reconciliation
              </div>
              <div className="text-2xl font-semibold num-tabular text-slate-900">
                {summary.unmatched_bank_transactions}{" "}
                <span className="text-sm font-normal text-slate-500">unreconciled bank lines</span>
              </div>
              <Link href="/reconciliation" className="text-xs font-medium text-teal-700 hover:underline inline-block">
                Review reconciliation queue →
              </Link>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}

function MetricCard({ label, value, accent = "text-slate-900" }: { label: string; value: string; accent?: string }) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5">
      <div className="text-xs font-medium uppercase tracking-wider text-slate-500">{label}</div>
      <div className={`mt-2 text-2xl font-semibold num-tabular ${accent}`}>{value}</div>
    </div>
  );
}
