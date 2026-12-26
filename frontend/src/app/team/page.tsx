"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Role, UserProfile } from "@/lib/types";

export default function TeamPage() {
  const { user } = useAuth();
  const [members, setMembers] = useState<UserProfile[]>([]);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("LedgerPass123!");
  const [role, setRole] = useState<Role>("BOOKKEEPER");
  const [error, setError] = useState("");

  const load = async () => {
    const res = await apiFetch<UserProfile[]>("/auth/members/");
    setMembers(res);
  };

  useEffect(() => {
    if (user?.role === "ADMIN") load().catch((e) => setError(e.message));
  }, [user]);

  const addMember = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiFetch("/auth/members/", {
        method: "POST",
        body: JSON.stringify({ email, password, role }),
      });
      setEmail("");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to add member.");
    }
  };

  const changeRole = async (id: string, nextRole: Role) => {
    setError("");
    try {
      await apiFetch(`/auth/members/${id}/`, {
        method: "PATCH",
        body: JSON.stringify({ role: nextRole }),
      });
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update role.");
    }
  };

  return (
    <AppShell
      title="Team & Access Controls"
      subtitle="Least-privilege RBAC across Admin, Accountant, Bookkeeper, and Auditor roles."
    >
      <div className="space-y-6">
        {user?.role !== "ADMIN" ? (
          <div role="alert" className="p-4 bg-amber-50 border border-amber-200 text-sm text-amber-900 rounded-lg">
            Access restricted: Organization Admin role is required to manage team members and RBAC roles.
          </div>
        ) : (
        <>
        {error && <div role="alert" className="p-3 bg-rose-50 border border-rose-200 text-sm text-rose-800 rounded-lg">{error}</div>}

        <form onSubmit={addMember} className="bg-white border border-slate-200 rounded-xl p-5 grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
          <div>
            <label htmlFor="m-email" className="block text-xs font-medium text-slate-700 mb-1">Member Email</label>
            <input id="m-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
          </div>
          <div>
            <label htmlFor="m-pass" className="block text-xs font-medium text-slate-700 mb-1">Initial Password</label>
            <input id="m-pass" type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
          </div>
          <div>
            <label htmlFor="m-role" className="block text-xs font-medium text-slate-700 mb-1">Role</label>
            <select id="m-role" value={role} onChange={(e) => setRole(e.target.value as Role)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md">
              <option value="ADMIN">Admin</option>
              <option value="ACCOUNTANT">Accountant</option>
              <option value="BOOKKEEPER">Bookkeeper</option>
              <option value="AUDITOR">Auditor</option>
            </select>
          </div>
          <button type="submit" className="px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white text-sm font-medium rounded-md">
            Add Member
          </button>
        </form>

        <div className="bg-white border border-slate-200 rounded-xl overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Update Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {members.map((m) => (
                <tr key={m.id}>
                  <td className="px-4 py-3 font-medium">{m.email}</td>
                  <td className="px-4 py-3"><StatusBadge value={m.role} /></td>
                  <td className="px-4 py-3">
                    <select
                      aria-label={`Role for ${m.email}`}
                      value={m.role}
                      onChange={(e) => changeRole(m.id, e.target.value as Role)}
                      className="px-2.5 py-1 text-xs border border-slate-300 rounded-md"
                    >
                      <option value="ADMIN">ADMIN</option>
                      <option value="ACCOUNTANT">ACCOUNTANT</option>
                      <option value="BOOKKEEPER">BOOKKEEPER</option>
                      <option value="AUDITOR">AUDITOR</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        </>
        )}
      </div>
    </AppShell>
  );
}
