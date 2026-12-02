import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/shared/Badges";

export function UserManagementPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [form, setForm] = useState({
    employee_code: "",
    full_name: "",
    email: "",
    password: "SmartStore@2026",
    role_name: "STORE_EMPLOYEE",
    store_id: "1",
  });
  const [err, setErr] = useState("");

  const { data: users, isLoading, error } = useQuery({
    queryKey: ["admin-users"],
    queryFn: () => apiFetch<any[]>("/api/admin/users"),
  });

  async function createUser(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    try {
      await apiFetch("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          store_id: form.store_id ? Number(form.store_id) : null,
        }),
      });
      setForm({ ...form, employee_code: "", full_name: "", email: "" });
      qc.invalidateQueries({ queryKey: ["admin-users"] });
    } catch (e2: any) {
      setErr(e2.message || "Failed to register user");
    }
  }

  if (isLoading) return <LoadingState text="Loading users..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  return (
    <div>
      <PageHeader title="User Management" description="Manage store employees, managers, operations teams, and system administrators." />
      {err && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-xs text-red-700">{err}</div>}

      {user?.role === "SYSTEM_ADMIN" && (
        <form onSubmit={createUser} className="bg-white rounded-lg border border-slate-200 p-4 mb-6 grid grid-cols-1 sm:grid-cols-6 gap-3 items-end text-xs">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Emp Code</label>
            <input required placeholder="EMP-099" value={form.employee_code} onChange={(e) => setForm({ ...form, employee_code: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Full Name</label>
            <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Email</label>
            <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Role</label>
            <select value={form.role_name} onChange={(e) => setForm({ ...form, role_name: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded bg-white">
              <option value="STORE_EMPLOYEE">STORE_EMPLOYEE</option>
              <option value="STORE_MANAGER">STORE_MANAGER</option>
              <option value="OPERATIONS_TEAM">OPERATIONS_TEAM</option>
              <option value="REGIONAL_MANAGER">REGIONAL_MANAGER</option>
              <option value="SYSTEM_ADMIN">SYSTEM_ADMIN</option>
            </select>
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Store ID</label>
            <input type="number" min={1} value={form.store_id} onChange={(e) => setForm({ ...form, store_id: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
          </div>
          <button type="submit" className="px-4 py-2 bg-blue-800 hover:bg-blue-900 text-white font-semibold rounded cursor-pointer">
            Add User
          </button>
        </form>
      )}

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
              <th className="py-2.5 px-4">Code</th>
              <th className="py-2.5 px-4">Name</th>
              <th className="py-2.5 px-4">Email</th>
              <th className="py-2.5 px-4">Role</th>
              <th className="py-2.5 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(users || []).map((u) => (
              <tr key={u.id} className="hover:bg-slate-50">
                <td className="py-3 px-4 font-mono text-blue-800">{u.employee_code}</td>
                <td className="py-3 px-4 font-semibold text-slate-900">{u.full_name}</td>
                <td className="py-3 px-4 text-slate-600">{u.email}</td>
                <td className="py-3 px-4">{u.role}</td>
                <td className="py-3 px-4"><StatusBadge status={u.is_active ? "ACTIVE" : "INACTIVE"} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
