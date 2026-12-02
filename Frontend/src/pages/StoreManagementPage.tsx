import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import type { Store } from "../types";
import { ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/shared/Badges";

export function StoreManagementPage() {
  const qc = useQueryClient();
  const [form, setForm] = useState({ store_code: "", name: "", region: "South", city: "", address: "", phone: "" });

  const { data: stores, isLoading, error } = useQuery({
    queryKey: ["admin-stores"],
    queryFn: () => apiFetch<Store[]>("/api/admin/stores"),
  });

  async function createStore(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/api/admin/stores", { method: "POST", body: JSON.stringify(form) });
    setForm({ store_code: "", name: "", region: "South", city: "", address: "", phone: "" });
    qc.invalidateQueries({ queryKey: ["admin-stores"] });
  }

  if (isLoading) return <LoadingState text="Loading stores..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  return (
    <div>
      <PageHeader title="Store Management" description="Configure retail store locations, regions, and contact details." />

      <form onSubmit={createStore} className="bg-white rounded-lg border border-slate-200 p-4 mb-6 grid grid-cols-1 sm:grid-cols-6 gap-3 items-end text-xs">
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Code</label>
          <input required placeholder="STR-PUN-06" value={form.store_code} onChange={(e) => setForm({ ...form, store_code: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
        </div>
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Store Name</label>
          <input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
        </div>
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Region</label>
          <input required value={form.region} onChange={(e) => setForm({ ...form, region: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
        </div>
        <div>
          <label className="block font-semibold text-slate-700 mb-1">City</label>
          <input required value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
        </div>
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Address</label>
          <input required value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
        </div>
        <button type="submit" className="px-4 py-2 bg-blue-800 hover:bg-blue-900 text-white font-semibold rounded cursor-pointer">
          Add Store
        </button>
      </form>

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
              <th className="py-2.5 px-4">Code</th>
              <th className="py-2.5 px-4">Store Name</th>
              <th className="py-2.5 px-4">Region / City</th>
              <th className="py-2.5 px-4">Address</th>
              <th className="py-2.5 px-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(stores || []).map((s) => (
              <tr key={s.id} className="hover:bg-slate-50">
                <td className="py-3 px-4 font-mono text-blue-800">{s.store_code}</td>
                <td className="py-3 px-4 font-semibold text-slate-900">{s.name}</td>
                <td className="py-3 px-4 text-slate-600">{s.region} — {s.city}</td>
                <td className="py-3 px-4 text-slate-600">{s.address}</td>
                <td className="py-3 px-4"><StatusBadge status={s.is_active ? "ACTIVE" : "INACTIVE"} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
