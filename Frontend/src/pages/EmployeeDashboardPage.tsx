import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { PlusCircle, CheckCircle2, AlertCircle, Clock } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatDateTime } from "../lib/utils";
import type { IncidentSummary } from "../types";
import { EmptyState, ErrorState, KPICard, LoadingState, PageHeader, SeverityBadge, StatusBadge } from "../components/shared/Badges";

export function EmployeeDashboardPage() {
  const { user } = useAuth();
  const { data: incidents, isLoading, error } = useQuery({
    queryKey: ["my-incidents"],
    queryFn: () => apiFetch<IncidentSummary[]>("/api/incidents?limit=50"),
  });

  if (isLoading) return <LoadingState text="Loading your reported incidents..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const list = incidents || [];
  const openCount = list.filter((i) => !["CLOSED", "VERIFIED"].includes(i.status)).length;
  const resolvedCount = list.filter((i) => ["RESOLVED", "VERIFIED", "CLOSED"].includes(i.status)).length;

  return (
    <div>
      <PageHeader
        title={`Welcome, ${user?.full_name}`}
        description={user?.store_name ? `${user.store_name} — Incident Reporting & Tracking` : "Store Incident Reporting & Tracking"}
        actions={
          <Link
            to="/report"
            className="inline-flex items-center gap-2 px-4 py-2 bg-blue-800 hover:bg-blue-900 text-white text-xs font-semibold rounded-md"
          >
            <PlusCircle className="w-4 h-4" />
            Report New Incident
          </Link>
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
        <KPICard title="My Submitted" value={list.length} icon={<AlertCircle className="w-4 h-4" />} />
        <KPICard title="In Progress" value={openCount} accent="amber" icon={<Clock className="w-4 h-4" />} />
        <KPICard title="Resolved / Closed" value={resolvedCount} accent="teal" icon={<CheckCircle2 className="w-4 h-4" />} />
      </div>

      {list.length === 0 ? (
        <EmptyState title="No incidents reported yet" subtitle="Click 'Report New Incident' to submit an issue with AI triage." />
      ) : (
        <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-800">My Reported Incidents</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
                  <th className="py-2.5 px-4">ID</th>
                  <th className="py-2.5 px-4">Issue</th>
                  <th className="py-2.5 px-4">Area</th>
                  <th className="py-2.5 px-4">Severity</th>
                  <th className="py-2.5 px-4">Assigned Authority</th>
                  <th className="py-2.5 px-4">Status</th>
                  <th className="py-2.5 px-4">Reported</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {list.map((inc) => (
                  <tr key={inc.id} className="hover:bg-slate-50">
                    <td className="py-3 px-4 font-semibold text-blue-800">
                      <Link to={`/incidents/${inc.id}`} className="hover:underline">{inc.incident_code}</Link>
                    </td>
                    <td className="py-3 px-4 font-medium text-slate-900 max-w-xs truncate">{inc.title}</td>
                    <td className="py-3 px-4 text-slate-600">{inc.store_area}</td>
                    <td className="py-3 px-4"><SeverityBadge severity={inc.severity} /></td>
                    <td className="py-3 px-4 text-slate-700">{inc.assigned_authority_name || "Pending"}</td>
                    <td className="py-3 px-4"><StatusBadge status={inc.status} /></td>
                    <td className="py-3 px-4 text-slate-500">{formatDateTime(inc.reported_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
