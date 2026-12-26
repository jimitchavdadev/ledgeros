"use client";

import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Account, AccountType } from "@/lib/types";

export default function AccountsPage() {
  const { user } = useAuth();
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [filterType, setFilterType] = useState<string>("ALL");
  const [showForm, setShowForm] = useState(false);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [accountType, setAccountType] = useState<AccountType>("EXPENSE");
  const [isCash, setIsCash] = useState(false);
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    const res = await apiFetch<{ results: Account[] }>("/ledger/accounts/");
    setAccounts(res.results);
  };

  useEffect(() => {
    if (user) load().catch((e) => setError(e.message));
  }, [user]);

  const canCreate = user?.role !== "AUDITOR";

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const normalBalance =
      accountType === "ASSET" || accountType === "EXPENSE" ? "DEBIT" : "CREDIT";
    try {
      await apiFetch("/ledger/accounts/", {
        method: "POST",
        body: JSON.stringify({
          code,
          name,
          account_type: accountType,
          normal_balance: normalBalance,
          is_cash_account: isCash,
          description,
        }),
      });
      setCode("");
      setName("");
      setDescription("");
      setIsCash(false);
      setShowForm(false);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create account.");
    }
  };

  const visible =
    filterType === "ALL" ? accounts : accounts.filter((a) => a.account_type === filterType);

  return (
    <AppShell
      title="Chart of Accounts"
      subtitle="Structured general ledger accounts with enforced normal balance rules."
      actions={
        canCreate && (
          <button
            type="button"
            onClick={() => setShowForm((s) => !s)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-teal-700 hover:bg-teal-800 text-white text-sm font-medium rounded-md"
          >
            <Plus className="w-4 h-4" /> New Account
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

        {showForm && (
          <form onSubmit={handleCreate} className="bg-white border border-slate-200 rounded-xl p-5 grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div>
              <label htmlFor="acc-code" className="block text-xs font-medium text-slate-700 mb-1">Code</label>
              <input id="acc-code" required value={code} onChange={(e) => setCode(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" placeholder="6450" />
            </div>
            <div>
              <label htmlFor="acc-name" className="block text-xs font-medium text-slate-700 mb-1">Name</label>
              <input id="acc-name" required value={name} onChange={(e) => setName(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" placeholder="Travel & Lodging" />
            </div>
            <div>
              <label htmlFor="acc-type" className="block text-xs font-medium text-slate-700 mb-1">Type</label>
              <select id="acc-type" value={accountType} onChange={(e) => setAccountType(e.target.value as AccountType)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md">
                <option value="ASSET">Asset</option>
                <option value="LIABILITY">Liability</option>
                <option value="EQUITY">Equity</option>
                <option value="REVENUE">Revenue</option>
                <option value="EXPENSE">Expense</option>
              </select>
            </div>
            <div className="flex items-end gap-3">
              <label className="flex items-center gap-2 text-xs text-slate-700 mb-2">
                <input type="checkbox" checked={isCash} onChange={(e) => setIsCash(e.target.checked)} />
                Cash/Bank Account
              </label>
              <button type="submit" className="ml-auto px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-md">
                Save
              </button>
            </div>
          </form>
        )}

        <div className="flex flex-wrap gap-2">
          {["ALL", "ASSET", "LIABILITY", "EQUITY", "REVENUE", "EXPENSE"].map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => setFilterType(t)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md border ${
                filterType === t
                  ? "bg-slate-900 text-white border-slate-900"
                  : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        <div className="bg-white border border-slate-200 rounded-xl overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Account Name</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Normal Balance</th>
                <th className="px-4 py-3">Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {visible.map((acc) => (
                <tr key={acc.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-mono text-xs font-semibold text-slate-800">{acc.code}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {acc.name}
                    {acc.is_cash_account && (
                      <span className="ml-2 text-[11px] px-1.5 py-0.5 rounded bg-teal-50 text-teal-700 border border-teal-200">
                        Cash
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-600">{acc.account_type}</td>
                  <td className="px-4 py-3 text-xs text-slate-600">{acc.normal_balance}</td>
                  <td className="px-4 py-3 text-xs text-slate-500">{acc.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
