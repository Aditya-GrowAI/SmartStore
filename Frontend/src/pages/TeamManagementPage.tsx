import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/shared/Badges";

export function TeamManagementPage() {
  const qc = useQueryClient();
  const [form, setForm] = useState({ name: "", specialization: "FACILITIES", store_id: "1" });

  const { data: teams, isLoading, error } = useQuery({
    queryKey: ["admin-teams"],
    queryFn: () => apiFetch<any[]>("/api/admin/teams"),
  });

  async function createTeam(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/api/admin/teams", {
      method: "POST",
      body: JSON.stringify({ ...form, store_id: form.store_id ? Number(form.store_id) : null }),
    });
    setForm({ name: "", specialization: "FACILITIES", store_id: "1" });
    qc.invalidateQueries({ queryKey: ["admin-teams"] });
  }

  if (isLoading) return <LoadingState text="Loading operational teams..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  return (
    <div>
      <PageHeader title="Operational Team Management" description="Manage internal store operations teams linked to incident allocations." />

      <form onSubmit={createTeam} className="bg-white rounded-lg border border-slate-200 p-4 mb-6 grid grid-cols-1 sm:grid-cols-4 gap-3 items-end text-xs">
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Team Name</label>
          <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
        </div>
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Specialization</label>
          <select value={form.specialization} onChange={(e) => setForm({ ...form, specialization: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded bg-white">
            <option value="FACILITIES">FACILITIES</option>
            <option value="IT_OPERATIONS">IT_OPERATIONS</option>
            <option value="LOSS_PREVENTION">LOSS_PREVENTION</option>
            <option value="STORE_OPERATIONS">STORE_OPERATIONS</option>
          </select>
        </div>
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Store ID</label>
          <input type="number" min={1} value={form.store_id} onChange={(e) => setForm({ ...form, store_id: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
        </div>
        <button type="submit" className="px-4 py-2 bg-blue-800 hover:bg-blue-900 text-white font-semibold rounded cursor-pointer">
          Add Team
        </button>
      </form>

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
              <th className="py-2.5 px-4">ID</th>
              <th className="py-2.5 px-4">Team Name</th>
              <th className="py-2.5 px-4">Specialization</th>
              <th className="py-2.5 px-4">Store ID</th>
              <th className="py-2.5 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(teams || []).map((t) => (
              <tr key={t.id} className="hover:bg-slate-50">
                <td className="py-3 px-4 font-mono text-slate-500">#{t.id}</td>
                <td className="py-3 px-4 font-semibold text-slate-900">{t.name}</td>
                <td className="py-3 px-4">{t.specialization}</td>
                <td className="py-3 px-4">{t.store_id ?? "Global"}</td>
                <td className="py-3 px-4"><StatusBadge status={t.is_active ? "ACTIVE" : "INACTIVE"} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
