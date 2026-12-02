import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ErrorState, LoadingState, PageHeader, SeverityBadge } from "../components/shared/Badges";

export function SLAConfigurationPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [editing, setEditing] = useState<any>(null);

  const { data: policies, isLoading, error } = useQuery({
    queryKey: ["sla-policies"],
    queryFn: () => apiFetch<any[]>("/api/admin/sla-policies"),
  });

  async function savePolicy() {
    if (!editing) return;
    await apiFetch(`/api/admin/sla-policies/${editing.id}`, {
      method: "PATCH",
      body: JSON.stringify({
        ack_target_minutes: Number(editing.ack_target_minutes),
        arrival_target_minutes: Number(editing.arrival_target_minutes),
        resolution_target_minutes: Number(editing.resolution_target_minutes),
        escalation_after_minutes: Number(editing.escalation_after_minutes),
      }),
    });
    setEditing(null);
    qc.invalidateQueries({ queryKey: ["sla-policies"] });
  }

  if (isLoading) return <LoadingState text="Loading SLA policies..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const isAdmin = user?.role === "SYSTEM_ADMIN";

  return (
    <div>
      <PageHeader title="SLA Policy Configuration" description="Configure acknowledgement, arrival, resolution, and automatic escalation windows by priority." />

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
              <th className="py-2.5 px-4">Priority</th>
              <th className="py-2.5 px-4">Severity</th>
              <th className="py-2.5 px-4">Ack Target (m)</th>
              <th className="py-2.5 px-4">Arrival Target (m)</th>
              <th className="py-2.5 px-4">Resolution Target (m)</th>
              <th className="py-2.5 px-4">Escalation Window (m)</th>
              {isAdmin && <th className="py-2.5 px-4">Action</th>}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(policies || []).map((p) => (
              <tr key={p.id} className="hover:bg-slate-50">
                <td className="py-3 px-4 font-bold text-blue-800">{p.priority}</td>
                <td className="py-3 px-4"><SeverityBadge severity={p.severity} /></td>
                <td className="py-3 px-4">{p.ack_target_minutes} min</td>
                <td className="py-3 px-4">{p.arrival_target_minutes} min</td>
                <td className="py-3 px-4">{p.resolution_target_minutes} min</td>
                <td className="py-3 px-4">{p.escalation_after_minutes} min</td>
                {isAdmin && (
                  <td className="py-3 px-4">
                    <button onClick={() => setEditing({ ...p })} className="px-2.5 py-1 border border-slate-300 rounded font-semibold cursor-pointer">
                      Edit
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {editing && (
        <div className="mt-6 bg-white rounded-lg border border-blue-200 p-5 max-w-xl space-y-3 text-xs">
          <h3 className="text-sm font-bold text-slate-900">Edit {editing.priority} ({editing.severity})</h3>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold mb-1">Ack Target (min)</label>
              <input type="number" value={editing.ack_target_minutes} onChange={(e) => setEditing({ ...editing, ack_target_minutes: e.target.value })} className="w-full px-2.5 py-1.5 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-semibold mb-1">Arrival Target (min)</label>
              <input type="number" value={editing.arrival_target_minutes} onChange={(e) => setEditing({ ...editing, arrival_target_minutes: e.target.value })} className="w-full px-2.5 py-1.5 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-semibold mb-1">Resolution Target (min)</label>
              <input type="number" value={editing.resolution_target_minutes} onChange={(e) => setEditing({ ...editing, resolution_target_minutes: e.target.value })} className="w-full px-2.5 py-1.5 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-semibold mb-1">Escalation Window (min)</label>
              <input type="number" value={editing.escalation_after_minutes} onChange={(e) => setEditing({ ...editing, escalation_after_minutes: e.target.value })} className="w-full px-2.5 py-1.5 border border-slate-300 rounded" />
            </div>
          </div>
          <div className="flex gap-2 justify-end">
            <button onClick={() => setEditing(null)} className="px-3 py-1.5 border border-slate-300 rounded cursor-pointer">Cancel</button>
            <button onClick={savePolicy} className="px-4 py-1.5 bg-blue-800 text-white rounded font-semibold cursor-pointer">Save</button>
          </div>
        </div>
      )}
    </div>
  );
}
