import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Clock, ShieldCheck, Wrench } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { AnalyticsOverview, IncidentSummary } from "../types";
import { ErrorState, KPICard, LoadingState, PageHeader, SeverityBadge, SLACountdown, StatusBadge } from "../components/shared/Badges";

export function StoreManagerDashboardPage() {
  const { user } = useAuth();
  const qc = useQueryClient();

  const { data: overview, isLoading: loadOv } = useQuery({
    queryKey: ["mgr-overview"],
    queryFn: () => apiFetch<AnalyticsOverview>("/api/analytics/overview"),
  });

  const { data: incidents, isLoading: loadInc, error } = useQuery({
    queryKey: ["mgr-incidents"],
    queryFn: () => apiFetch<IncidentSummary[]>("/api/incidents?limit=60"),
  });

  async function runSlaCheck() {
    await apiFetch("/api/admin/sla-check", { method: "POST" });
    qc.invalidateQueries({ queryKey: ["mgr-incidents"] });
    qc.invalidateQueries({ queryKey: ["mgr-overview"] });
  }

  async function verifyClose(id: number) {
    await apiFetch(`/api/incidents/${id}/verify`, {
      method: "POST",
      body: JSON.stringify({ approved: true, verification_notes: "Verified by Store Manager" }),
    });
    qc.invalidateQueries({ queryKey: ["mgr-incidents"] });
    qc.invalidateQueries({ queryKey: ["mgr-overview"] });
  }

  if (loadOv || loadInc) return <LoadingState text="Loading Store Manager dashboard..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const list = incidents || [];
  const pendingVerify = list.filter((i) => i.status === "RESOLVED");

  return (
    <div>
      <PageHeader
        title="Store Manager Command Center"
        description={user?.store_name ? `${user.store_name} — SLA Compliance, Authority Dispatch & Closure` : "Store Operations Overview"}
        actions={
          <div className="flex gap-2">
            <button
              onClick={runSlaCheck}
              className="px-3 py-2 bg-white border border-slate-300 hover:bg-slate-50 text-xs font-semibold rounded-md text-slate-700 cursor-pointer"
            >
              Run SLA Escalation Check
            </button>
            <Link
              to="/authorities"
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-blue-800 hover:bg-blue-900 text-white text-xs font-semibold rounded-md"
            >
              <Wrench className="w-3.5 h-3.5" /> Service Authorities
            </Link>
          </div>
        }
      />

      {overview && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <KPICard title="Open Incidents" value={overview.open_incidents} subtitle={`of ${overview.total_incidents} total`} icon={<Clock className="w-4 h-4" />} />
          <KPICard title="Critical (P1)" value={overview.critical_incidents} accent="red" icon={<AlertTriangle className="w-4 h-4" />} />
          <KPICard title="SLA Compliance" value={`${overview.sla_compliance_rate}%`} accent="teal" icon={<ShieldCheck className="w-4 h-4" />} />
          <KPICard title="Avg Ack Time" value={`${overview.avg_acknowledgement_minutes}m`} accent="amber" icon={<CheckCircle2 className="w-4 h-4" />} />
        </div>
      )}

      {pendingVerify.length > 0 && (
        <div className="mb-6 bg-teal-50 border border-teal-200 rounded-lg p-4">
          <h2 className="text-sm font-bold text-teal-900 mb-2">Awaiting Manager Verification ({pendingVerify.length})</h2>
          <div className="space-y-2">
            {pendingVerify.map((inc) => (
              <div key={inc.id} className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 bg-white p-3 rounded border border-teal-100 text-xs">
                <div>
                  <Link to={`/incidents/${inc.id}`} className="font-bold text-blue-800 hover:underline">{inc.incident_code}</Link>
                  <span className="mx-2 text-slate-400">•</span>
                  <span className="font-medium text-slate-900">{inc.title}</span>
                  <span className="ml-2 text-slate-500">({inc.assigned_authority_name || "Internal"})</span>
                </div>
                <button
                  onClick={() => verifyClose(inc.id)}
                  className="px-3 py-1.5 bg-teal-700 hover:bg-teal-800 text-white font-semibold rounded cursor-pointer"
                >
                  Verify & Close
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-800">Store Incidents</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
                <th className="py-2.5 px-4">ID</th>
                <th className="py-2.5 px-4">Issue</th>
                <th className="py-2.5 px-4">Category</th>
                <th className="py-2.5 px-4">Severity</th>
                <th className="py-2.5 px-4">Authority</th>
                <th className="py-2.5 px-4">SLA</th>
                <th className="py-2.5 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {list.slice(0, 25).map((inc) => (
                <tr key={inc.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-semibold text-blue-800">
                    <Link to={`/incidents/${inc.id}`} className="hover:underline">{inc.incident_code}</Link>
                  </td>
                  <td className="py-3 px-4 font-medium text-slate-900 max-w-xs truncate">{inc.title}</td>
                  <td className="py-3 px-4 text-slate-600">{inc.category}</td>
                  <td className="py-3 px-4"><SeverityBadge severity={inc.severity} /></td>
                  <td className="py-3 px-4 text-slate-700">{inc.assigned_authority_name || "Unassigned"}</td>
                  <td className="py-3 px-4"><SLACountdown dueAt={inc.resolution_due_at} breached={inc.sla_breached} /></td>
                  <td className="py-3 px-4"><StatusBadge status={inc.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
