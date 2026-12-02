import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ShieldCheck, Loader2 } from "lucide-react";
import { useAuth } from "../lib/auth";
import type { RoleName } from "../types";

const DEMO_ACCOUNTS: { label: string; email: string; role: string }[] = [
  { label: "Store Employee", email: "employee1@smartstore.ai", role: "Hyderabad Central" },
  { label: "Store Manager", email: "manager1@smartstore.ai", role: "Hyderabad Central" },
  { label: "Operations Team", email: "ops1@smartstore.ai", role: "Facilities Ops" },
  { label: "Regional Manager", email: "regional@smartstore.ai", role: "South Region" },
  { label: "System Admin", email: "admin@smartstore.ai", role: "Global Admin" },
];

function homeRouteForRole(role: RoleName): string {
  switch (role) {
    case "STORE_EMPLOYEE":
      return "/employee";
    case "STORE_MANAGER":
      return "/manager";
    case "OPERATIONS_TEAM":
      return "/operations";
    case "REGIONAL_MANAGER":
      return "/regional";
    case "SYSTEM_ADMIN":
      return "/admin/settings";
    default:
      return "/employee";
  }
}

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("manager1@smartstore.ai");
  const [password, setPassword] = useState("SmartStore@2026");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(email, password);
      navigate(homeRouteForRole(user.role));
    } catch (err: any) {
      setError(err.message || "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  }

  async function quickLogin(demoEmail: string) {
    setEmail(demoEmail);
    setPassword("SmartStore@2026");
    setError("");
    setSubmitting(true);
    try {
      const user = await login(demoEmail, "SmartStore@2026");
      navigate(homeRouteForRole(user.role));
    } catch (err: any) {
      setError(err.message || "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-xl border border-slate-200 shadow-sm p-6 sm:p-8">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-lg bg-blue-900 flex items-center justify-center">
            <ShieldCheck className="w-6 h-6 text-teal-400" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-slate-900">SmartStore AI</h1>
            <p className="text-xs text-slate-500">Enterprise Retail Incident & Operations Platform</p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-md bg-red-50 border border-red-200 text-xs text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Work Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-600"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-600"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 px-4 bg-blue-800 hover:bg-blue-900 text-white text-sm font-semibold rounded-md flex items-center justify-center gap-2 transition-colors cursor-pointer disabled:opacity-60"
          >
            {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
            Sign In to SmartStore AI
          </button>
        </form>

        <div className="mt-6 pt-5 border-t border-slate-200">
          <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2.5">
            Demo Role Quick-Sign-In
          </div>
          <div className="grid grid-cols-1 gap-1.5">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                onClick={() => quickLogin(acc.email)}
                className="flex items-center justify-between px-3 py-2 text-left rounded-md border border-slate-200 hover:border-blue-400 hover:bg-blue-50/40 transition-colors cursor-pointer"
              >
                <span className="text-xs font-semibold text-slate-800">{acc.label}</span>
                <span className="text-[11px] text-slate-500">{acc.role}</span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
