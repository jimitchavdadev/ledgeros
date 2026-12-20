"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { ApiError } from "@/lib/api";

const DEMO_ACCOUNTS = [
  { label: "Admin (Demo)", email: "admin@ledgeros.demo" },
  { label: "Accountant (Demo)", email: "accountant@ledgeros.demo" },
  { label: "Bookkeeper (Demo)", email: "bookkeeper@ledgeros.demo" },
  { label: "Auditor (Demo)", email: "auditor@ledgeros.demo" },
];

export default function LoginPage() {
  const { login, register } = useAuth();
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [orgName, setOrgName] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "login") await login(email, password);
      else await register({ email, password, organization_name: orgName, first_name: firstName, last_name: lastName });
      router.push("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoLogin = async (demoEmail: string) => {
    setError("");
    setSubmitting(true);
    try {
      await login(demoEmail, "DemoPass123!");
      router.push("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Demo login unavailable.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 px-4 py-10">
      <div className="w-full max-w-md bg-white border border-slate-200 rounded-xl shadow-sm p-7 space-y-5">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-teal-700 text-white flex items-center justify-center">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-slate-900">LedgerOS</h1>
            <p className="text-xs text-slate-500">Auditable Double-Entry Financial Operations</p>
          </div>
        </div>

        <div className="flex rounded-lg bg-slate-100 p-1 text-sm font-medium">
          <button type="button" onClick={() => setMode("login")} className={`flex-1 py-1.5 rounded-md ${mode === "login" ? "bg-white shadow-sm text-slate-900" : "text-slate-600"}`}>
            Sign In
          </button>
          <button type="button" onClick={() => setMode("register")} className={`flex-1 py-1.5 rounded-md ${mode === "register" ? "bg-white shadow-sm text-slate-900" : "text-slate-600"}`}>
            New Organization
          </button>
        </div>

        {error && <div role="alert" className="p-3 text-sm bg-rose-50 border border-rose-200 text-rose-800 rounded-lg">{error}</div>}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {mode === "register" && (
            <>
              <div>
                <label htmlFor="orgName" className="block text-xs font-medium text-slate-700 mb-1">Organization Name</label>
                <input id="orgName" required value={orgName} onChange={(e) => setOrgName(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" placeholder="Harbor Civic Partners" />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="firstName" className="block text-xs font-medium text-slate-700 mb-1">First Name</label>
                  <input id="firstName" value={firstName} onChange={(e) => setFirstName(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
                </div>
                <div>
                  <label htmlFor="lastName" className="block text-xs font-medium text-slate-700 mb-1">Last Name</label>
                  <input id="lastName" value={lastName} onChange={(e) => setLastName(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
                </div>
              </div>
            </>
          )}
          <div>
            <label htmlFor="email" className="block text-xs font-medium text-slate-700 mb-1">Work Email</label>
            <input id="email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" placeholder="accountant@ledgeros.demo" />
          </div>
          <div>
            <label htmlFor="password" className="block text-xs font-medium text-slate-700 mb-1">Password</label>
            <input id="password" type="password" required minLength={8} autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={(e) => setPassword(e.target.value)} className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md" />
          </div>
          <button type="submit" disabled={submitting} className="w-full py-2.5 px-4 bg-teal-700 hover:bg-teal-800 disabled:opacity-60 text-white text-sm font-medium rounded-md">
            {submitting ? "Authenticating..." : mode === "login" ? "Sign In" : "Create Ledger Workspace"}
          </button>
        </form>

        <div className="pt-3 border-t border-slate-200 space-y-2">
          <p className="text-xs font-medium text-slate-500">Quick Demo Access (Seeded RBAC Roles)</p>
          <div className="grid grid-cols-2 gap-2">
            {DEMO_ACCOUNTS.map((demo) => (
              <button key={demo.email} type="button" disabled={submitting} onClick={() => handleDemoLogin(demo.email)} className="px-2.5 py-1.5 text-xs font-medium border border-slate-300 rounded-md hover:bg-slate-50 text-slate-700">
                {demo.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
