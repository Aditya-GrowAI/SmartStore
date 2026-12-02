import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { CheckCircle2, Play, Upload, XCircle } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatDateTime } from "../lib/utils";
import { EmptyState, ErrorState, LoadingState, PageHeader, SeverityBadge, SLACountdown, StatusBadge } from "../components/shared/Badges";

export function OperationsDashboardPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [closingTarget, setClosingTarget] = useState<any>(null);
  const [resolutionNotes, setResolutionNotes] = useState("");
  const [rootCause, setRootCause] = useState("");
  const [rejectingId, setRejectingId] = useState<number | null>(null);
  const [rejectReason, setRejectReason] = useState("");
  const [msg, setMsg] = useState("");

  const { data: assignments, isLoading, error } = useQuery({
    queryKey: ["ops-my-assignments"],
    queryFn: () => apiFetch<any[]>("/api/operations/my-assignments"),
  });

  async function runAction(assignmentId: number, action: string, body?: any) {
    setMsg("");
    await apiFetch(`/api/operations/assignments/${assignmentId}/${action}`, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    });
    setMsg(`Operation '${action}' recorded.`);
    qc.invalidateQueries({ queryKey: ["ops-my-assignments"] });
  }

  async function uploadEvidence(incidentId: number, file: File) {
    const fd = new FormData();
    fd.append("file", file);
    await apiFetch(`/api/incidents/${incidentId}/media?media_type=REPAIR_EVIDENCE`, {
      method: "POST",
      body: fd,
    });
    setMsg("Supporting evidence uploaded.");
  }

  if (isLoading) return <LoadingState text="Loading operational assignments..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const list = assignments || [];
  const isManagerView = user?.role === "STORE_MANAGER" || user?.role === "SYSTEM_ADMIN";

  return (
    <div>
      <PageHeader
        title={isManagerView ? "Store Operations Monitor" : `Operations Workspace — ${user?.full_name}`}
        description={
          isManagerView
            ? "Monitor store operational team members, operation start/completion timestamps, and pending verifications."
            : `${user?.store_name || "Store"} • ${user?.team_name || "Operations Team"} — Accept, start, and close assigned operations.`
        }
      />

      {msg && (
        <div className="mb-4 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-800">{msg}</div>
      )}

      {list.length === 0 ? (
        <EmptyState
          title="No operational assignments found"
          subtitle="Incidents assigned to you or your store's operational team will appear here."
        />
      ) : (
        <div className="space-y-4">
          {list.map((a) => (
            <div key={a.assignment_id} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <Link to={`/incidents/${a.incident_id}`} className="text-xs font-bold text-blue-800 hover:underline">
                      {a.incident_code}
                    </Link>
                    <SeverityBadge severity={a.severity} />
                    <StatusBadge status={a.assignment_status} />
                  </div>
                  <h3 className="text-sm font-bold text-slate-900 mt-1">{a.title}</h3>
                  <div className="text-xs text-slate-500 mt-0.5">
                    {a.store_name} • {a.store_area} • Team: {a.team_name || "—"} • Assignee: {a.assigned_user_name || "Team Pool"}
                  </div>
                </div>
                <SLACountdown dueAt={a.resolution_due_at} breached={a.sla_breached} />
              </div>

              <p className="text-xs text-slate-700 bg-slate-50 p-3 rounded border border-slate-100">{a.description}</p>

              <div className="flex flex-wrap gap-4 text-[11px] text-slate-500">
                {a.started_by_name && (
                  <span><strong>Started by:</strong> {a.started_by_name} at {formatDateTime(a.started_at)}</span>
                )}
                {a.completed_by_name && (
                  <span><strong>Completed by:</strong> {a.completed_by_name} at {formatDateTime(a.completed_at)}</span>
                )}
              </div>

              {!isManagerView && a.assignment_status === "ASSIGNED" && (
                <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-100">
                  <button
                    onClick={() => runAction(a.assignment_id, "accept")}
                    className="px-3 py-1.5 bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold rounded cursor-pointer"
                  >
                    Accept Assignment
                  </button>
                  {rejectingId === a.assignment_id ? (
                    <div className="flex gap-2 items-center">
                      <input
                        type="text"
                        placeholder="Rejection reason..."
                        value={rejectReason}
                        onChange={(e) => setRejectReason(e.target.value)}
                        className="px-2.5 py-1 text-xs border border-slate-300 rounded"
                      />
                      <button
                        onClick={() => {
                          runAction(a.assignment_id, "reject", { reason: rejectReason || "Reassignment needed" });
                          setRejectingId(null);
                          setRejectReason("");
                        }}
                        className="px-2.5 py-1 bg-red-600 text-white text-xs font-semibold rounded cursor-pointer"
                      >
                        Confirm Reject
                      </button>
                    </div>
                  ) : (
                    <button
                      onClick={() => setRejectingId(a.assignment_id)}
                      className="inline-flex items-center gap-1 px-3 py-1.5 bg-red-50 text-red-700 border border-red-200 text-xs font-semibold rounded cursor-pointer"
                    >
                      <XCircle className="w-3.5 h-3.5" /> Reject
                    </button>
                  )}
                </div>
              )}

              {!isManagerView && ["ASSIGNED", "ACCEPTED"].includes(a.assignment_status) && (
                <div className="flex items-center gap-2 pt-2 border-t border-slate-100">
                  <button
                    onClick={() => runAction(a.assignment_id, "start")}
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-800 hover:bg-blue-900 text-white text-xs font-semibold rounded cursor-pointer"
                  >
                    <Play className="w-3.5 h-3.5" /> Start Operation
                  </button>
                </div>
              )}

              {!isManagerView && a.assignment_status === "IN_PROGRESS" && (
                <div className="space-y-3 pt-2 border-t border-slate-100">
                  <div className="flex flex-wrap gap-2">
                    <label className="inline-flex items-center gap-1.5 px-3 py-1.5 border border-dashed border-slate-300 rounded text-xs text-slate-600 cursor-pointer hover:bg-slate-50">
                      <Upload className="w-3.5 h-3.5" /> Upload Repair Evidence
                      <input
                        type="file"
                        accept="image/*"
                        className="hidden"
                        onChange={(e) => e.target.files?.[0] && uploadEvidence(a.incident_id, e.target.files[0])}
                      />
                    </label>
                    <button
                      onClick={() => setClosingTarget(a)}
                      className="inline-flex items-center gap-1.5 px-4 py-1.5 bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold rounded cursor-pointer"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" /> Close Operation
                    </button>
                  </div>

                  {closingTarget?.assignment_id === a.assignment_id && (
                    <div className="bg-slate-50 p-3 rounded-lg border border-slate-200 space-y-2 text-xs">
                      <input
                        type="text"
                        placeholder="Root cause..."
                        value={rootCause}
                        onChange={(e) => setRootCause(e.target.value)}
                        className="w-full px-3 py-1.5 border border-slate-300 rounded bg-white"
                      />
                      <textarea
                        rows={2}
                        placeholder="Resolution notes (required)..."
                        value={resolutionNotes}
                        onChange={(e) => setResolutionNotes(e.target.value)}
                        className="w-full px-3 py-1.5 border border-slate-300 rounded bg-white"
                      />
                      <div className="flex gap-2 justify-end">
                        <button onClick={() => setClosingTarget(null)} className="px-3 py-1 border border-slate-300 rounded bg-white cursor-pointer">
                          Cancel
                        </button>
                        <button
                          onClick={() => {
                            runAction(a.assignment_id, "complete", {
                              resolution_notes: resolutionNotes || "Operation completed and verified.",
                              root_cause: rootCause || undefined,
                            });
                            setClosingTarget(null);
                            setResolutionNotes("");
                            setRootCause("");
                          }}
                          className="px-4 py-1 bg-emerald-700 text-white font-semibold rounded cursor-pointer"
                        >
                          Submit & Close Operation
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
