import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { apiFetch } from "../lib/api";
import type { CategoryMapping, ServiceAuthority, ServiceCategory } from "../types";
import { ErrorState, LoadingState, PageHeader } from "../components/shared/Badges";

export function ServiceCategoryMappingPage() {
  const qc = useQueryClient();
  const [authorityId, setAuthorityId] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [isPrimary, setIsPrimary] = useState(true);
  const [rank, setRank] = useState(1);

  const { data: mappings, isLoading, error } = useQuery({
    queryKey: ["cat-mappings"],
    queryFn: () => apiFetch<CategoryMapping[]>("/api/service-category-mappings"),
  });
  const { data: authorities } = useQuery({
    queryKey: ["authorities-all"],
    queryFn: () => apiFetch<ServiceAuthority[]>("/api/service-authorities"),
  });
  const { data: categories } = useQuery({
    queryKey: ["service-cats"],
    queryFn: () => apiFetch<ServiceCategory[]>("/api/service-categories"),
  });

  async function addMapping(e: React.FormEvent) {
    e.preventDefault();
    if (!authorityId || !categoryId) return;
    await apiFetch("/api/service-category-mappings", {
      method: "POST",
      body: JSON.stringify({
        authority_id: Number(authorityId),
        service_category_id: Number(categoryId),
        is_primary: isPrimary,
        priority_rank: Number(rank),
      }),
    });
    qc.invalidateQueries({ queryKey: ["cat-mappings"] });
  }

  async function deleteMapping(id: number) {
    await apiFetch(`/api/service-category-mappings/${id}`, { method: "DELETE" });
    qc.invalidateQueries({ queryKey: ["cat-mappings"] });
  }

  if (isLoading) return <LoadingState text="Loading category mappings..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  return (
    <div>
      <PageHeader
        title="Service Category Mapping"
        description="Configure primary and backup service authorities for each incident category and subcategory."
      />

      <form onSubmit={addMapping} className="bg-white rounded-lg border border-slate-200 p-4 mb-6 grid grid-cols-1 sm:grid-cols-5 gap-3 items-end text-xs">
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Incident Subcategory</label>
          <select required value={categoryId} onChange={(e) => setCategoryId(e.target.value)} className="w-full px-2.5 py-2 border border-slate-300 rounded bg-white">
            <option value="">Select subcategory...</option>
            {(categories || []).map((c) => (
              <option key={c.id} value={c.id}>{c.subcategory_code} ({c.required_specialization})</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Service Authority</label>
          <select required value={authorityId} onChange={(e) => setAuthorityId(e.target.value)} className="w-full px-2.5 py-2 border border-slate-300 rounded bg-white">
            <option value="">Select authority...</option>
            {(authorities || []).map((a) => (
              <option key={a.id} value={a.id}>{a.authority_code} — {a.full_name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Role</label>
          <select value={isPrimary ? "primary" : "backup"} onChange={(e) => { const p = e.target.value === "primary"; setIsPrimary(p); setRank(p ? 1 : 2); }} className="w-full px-2.5 py-2 border border-slate-300 rounded bg-white">
            <option value="primary">Primary (Rank 1)</option>
            <option value="backup">Backup (Rank 2)</option>
          </select>
        </div>
        <div>
          <label className="block font-semibold text-slate-700 mb-1">Priority Rank</label>
          <input type="number" min={1} max={10} value={rank} onChange={(e) => setRank(Number(e.target.value))} className="w-full px-2.5 py-2 border border-slate-300 rounded" />
        </div>
        <button type="submit" className="px-4 py-2 bg-blue-800 hover:bg-blue-900 text-white font-semibold rounded cursor-pointer">
          Save Mapping
        </button>
      </form>

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
              <th className="py-2.5 px-4">Subcategory</th>
              <th className="py-2.5 px-4">Authority Code</th>
              <th className="py-2.5 px-4">Authority Name</th>
              <th className="py-2.5 px-4">Tier</th>
              <th className="py-2.5 px-4">Rank</th>
              <th className="py-2.5 px-4">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(mappings || []).map((m) => (
              <tr key={m.id} className="hover:bg-slate-50">
                <td className="py-3 px-4 font-semibold text-slate-900">{m.subcategory_code}</td>
                <td className="py-3 px-4 font-mono text-blue-800">{m.authority_code}</td>
                <td className="py-3 px-4 text-slate-700">{m.authority_name}</td>
                <td className="py-3 px-4">
                  <span className={`px-2 py-0.5 rounded text-[11px] font-semibold ${m.is_primary ? "bg-teal-50 text-teal-700" : "bg-slate-100 text-slate-700"}`}>
                    {m.is_primary ? "PRIMARY" : "BACKUP"}
                  </span>
                </td>
                <td className="py-3 px-4">{m.priority_rank}</td>
                <td className="py-3 px-4">
                  <button onClick={() => deleteMapping(m.id)} className="text-red-600 hover:text-red-800 cursor-pointer">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
