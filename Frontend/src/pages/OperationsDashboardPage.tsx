import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { apiFetch } from "../lib/api";
import { formatDateTime } from "../lib/utils";
import type { IncidentSummary } from "../types";
import { ErrorState, LoadingState, PageHeader, SeverityBadge, SLACountdown, StatusBadge } from "../components/shared/Badges";

export function OperationsDashboardPage() {
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState("");
  const [severityFilter, setSeverityFilter] = useState("");

  const { data: incidents, isLoading, error } = useQuery({
    queryKey: ["ops-incidents", statusFilter, severityFilter],
    queryFn: () => {
      const params = new URLSearchParams({ limit: "100" });
      if (statusFilter) params.set("status", statusFilter);
      if (severityFilter) params.set("severity", severityFilter);
      return apiFetch<IncidentSummary[]>(`/api/incidents?${params.toString()}`);
    },
  });

  async function quickStatus(id: number, newStatus: string) {
    await apiFetch(`/api/incidents/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status: newStatus, note: `Updated by Operations Team to ${newStatus}` }),
    });
    qc.invalidateQueries({ queryKey: ["ops-incidents"] });
  }

  if (isLoading) return <LoadingState text="Loading operations queue..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  return (
    <div>
      <PageHeader
        title="Operations Team Queue"
        description="Monitor active store incidents, update work progress, and escalate unresolved issues."
        actions={
          <div className="flex gap-2">
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="px-2.5 py-1.5 text-xs border border-slate-300 rounded bg-white"
            >
              <option value="">All Severities</option>
              <option value="CRITICAL">CRITICAL</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </select>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-2.5 py-1.5 text-xs border border-slate-300 rounded bg-white"
            >
              <option value="">All Statuses</option>
              <option value="NOTIFIED">NOTIFIED</option>
              <option value="ACCEPTED">ACCEPTED</option>
              <option value="IN_PROGRESS">IN PROGRESS</option>
              <option value="ESCALATED">ESCALATED</option>
              <option value="RESOLVED">RESOLVED</option>
            </select>
          </div>
        }
      />

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
                <th className="py-2.5 px-4">Incident</th>
                <th className="py-2.5 px-4">Store & Area</th>
                <th className="py-2.5 px-4">Severity</th>
                <th className="py-2.5 px-4">Authority</th>
                <th className="py-2.5 px-4">SLA</th>
                <th className="py-2.5 px-4">Status</th>
                <th className="py-2.5 px-4">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {(incidents || []).map((inc) => (
                <tr key={inc.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4">
                    <Link to={`/incidents/${inc.id}`} className="font-semibold text-blue-800 hover:underline">{inc.incident_code}</Link>
                    <div className="text-slate-700 font-medium truncate max-w-xs">{inc.title}</div>
                  </td>
                  <td className="py-3 px-4 text-slate-600">
                    <div>{inc.store_name}</div>
                    <div className="text-[11px] text-slate-400">{inc.store_area}</div>
                  </td>
                  <td className="py-3 px-4"><SeverityBadge severity={inc.severity} /></td>
                  <td className="py-3 px-4 text-slate-700">{inc.assigned_authority_name || "Unassigned"}</td>
                  <td className="py-3 px-4"><SLACountdown dueAt={inc.resolution_due_at} breached={inc.sla_breached} /></td>
                  <td className="py-3 px-4"><StatusBadge status={inc.status} /></td>
                  <td className="py-3 px-4 space-x-1 whitespace-nowrap">
                    {!["IN_PROGRESS", "RESOLVED", "CLOSED"].includes(inc.status) && (
                      <button
                        onClick={() => quickStatus(inc.id, "IN_PROGRESS")}
                        className="px-2 py-1 bg-blue-50 text-blue-800 border border-blue-200 rounded text-[11px] font-semibold cursor-pointer"
                      >
                        Start
                      </button>
                    )}
                    {!["RESOLVED", "CLOSED"].includes(inc.status) && (
                      <button
                        onClick={() => quickStatus(inc.id, "ESCALATED")}
                        className="px-2 py-1 bg-red-50 text-red-700 border border-red-200 rounded text-[11px] font-semibold cursor-pointer"
                      >
                        Escalate
                      </button>
                    )}
                    <span className="text-[10px] text-slate-400 block mt-1">{formatDateTime(inc.reported_at)}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
