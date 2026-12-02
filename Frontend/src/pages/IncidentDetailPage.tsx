import React, { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, MessageSquare, Send, ShieldAlert, Wrench } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatDateTime } from "../lib/utils";
import type { IncidentDetail, ServiceAuthority } from "../types";
import { ErrorState, LoadingState, PageHeader, SeverityBadge, SLACountdown, StatusBadge } from "../components/shared/Badges";

export function IncidentDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const qc = useQueryClient();
  const [comment, setComment] = useState("");
  const [verifyNotes, setVerifyNotes] = useState("");
  const [manualAuthId, setManualAuthId] = useState<string>("");
  const [actionMsg, setActionMsg] = useState("");

  const { data: inc, isLoading, error } = useQuery({
    queryKey: ["incident", id],
    queryFn: () => apiFetch<IncidentDetail>(`/api/incidents/${id}`),
  });

  const isManager = user && ["STORE_MANAGER", "REGIONAL_MANAGER", "SYSTEM_ADMIN"].includes(user.role);

  const { data: authorities } = useQuery({
    queryKey: ["authorities-list"],
    queryFn: () => apiFetch<ServiceAuthority[]>("/api/service-authorities"),
    enabled: Boolean(isManager),
  });

  const { data: correlation } = useQuery({
    queryKey: ["correlation", id],
    queryFn: () => apiFetch<any>(`/api/ai/find-related-incidents?incident_id=${id}`),
    enabled: Boolean(user && user.role !== "STORE_EMPLOYEE"),
  });

  if (isLoading) return <LoadingState text="Loading incident details..." />;
  if (error || !inc) return <ErrorState message={(error as Error)?.message || "Incident not found"} />;

  async function addComment(e: React.FormEvent) {
    e.preventDefault();
    if (!comment.trim()) return;
    await apiFetch(`/api/incidents/${inc!.id}/comments`, {
      method: "POST",
      body: JSON.stringify({ body: comment }),
    });
    setComment("");
    qc.invalidateQueries({ queryKey: ["incident", id] });
  }

  async function handleVerify(approved: boolean) {
    await apiFetch(`/api/incidents/${inc!.id}/verify`, {
      method: "POST",
      body: JSON.stringify({ approved, verification_notes: verifyNotes || undefined }),
    });
    setActionMsg(approved ? "Incident verified and closed." : "Incident reopened.");
    qc.invalidateQueries({ queryKey: ["incident", id] });
  }

  async function handleManualReassign() {
    if (!manualAuthId) return;
    await apiFetch(`/api/incidents/${inc!.id}/assign`, {
      method: "POST",
      body: JSON.stringify({ authority_id: Number(manualAuthId) }),
    });
    setActionMsg("Manually dispatched to selected service authority.");
    qc.invalidateQueries({ queryKey: ["incident", id] });
  }

  return (
    <div>
      <PageHeader
        title={`${inc.incident_code} — ${inc.title}`}
        description={`${inc.store_name || "Store"} • ${inc.store_area} • Reported ${formatDateTime(inc.reported_at)}`}
        actions={
          <div className="flex items-center gap-2">
            <SeverityBadge severity={inc.severity} />
            <StatusBadge status={inc.status} />
            <SLACountdown dueAt={inc.resolution_due_at} breached={inc.sla_breached} />
          </div>
        }
      />

      {actionMsg && (
        <div className="mb-4 p-3 rounded-md bg-emerald-50 border border-emerald-200 text-xs text-emerald-800">{actionMsg}</div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-lg border border-slate-200 p-5">
            <h3 className="text-sm font-semibold text-slate-900 mb-2">Description & AI Classification</h3>
            <p className="text-sm text-slate-700 whitespace-pre-wrap">{inc.description}</p>
            <div className="mt-4 pt-4 border-t border-slate-100 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div><span className="text-slate-500">Category</span><div className="font-semibold">{inc.category}</div></div>
              <div><span className="text-slate-500">Subcategory</span><div className="font-semibold">{inc.subcategory}</div></div>
              <div><span className="text-slate-500">Priority</span><div className="font-semibold">{inc.priority} ({inc.severity_score}/100)</div></div>
              <div><span className="text-slate-500">Specialization</span><div className="font-semibold">{inc.required_specialization || "—"}</div></div>
            </div>
            {inc.severity_explanation && (
              <div className="mt-3 text-xs text-slate-600 bg-slate-50 p-2.5 rounded border border-slate-200">
                <strong>Scoring Rationale:</strong> {inc.severity_explanation}
              </div>
            )}
          </div>

          {inc.media.length > 0 && (
            <div className="bg-white rounded-lg border border-slate-200 p-5">
              <h3 className="text-sm font-semibold text-slate-900 mb-3">Evidence Attachments</h3>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                {inc.media.map((m) => (
                  <a key={m.id} href={m.file_url} target="_blank" rel="noreferrer" className="block border border-slate-200 rounded p-2 text-xs text-blue-700 hover:bg-slate-50 truncate">
                    {m.media_type}: {m.file_url.split("/").pop()}
                  </a>
                ))}
              </div>
            </div>
          )}

          <div className="bg-white rounded-lg border border-slate-200 p-5">
            <h3 className="text-sm font-semibold text-slate-900 mb-3">Lifecycle Timeline</h3>
            <div className="space-y-3">
              {inc.history.map((h) => (
                <div key={h.id} className="flex items-start gap-3 text-xs">
                  <div className="w-2 h-2 rounded-full bg-blue-700 mt-1.5 shrink-0" />
                  <div className="flex-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900">{h.to_status}</span>
                      <span className="text-slate-400">{formatDateTime(h.created_at)}</span>
                    </div>
                    <div className="text-slate-600">{h.actor_name} ({h.actor_type})</div>
                    {h.note && <div className="text-slate-700 mt-0.5">{h.note}</div>}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-lg border border-slate-200 p-5">
            <h3 className="text-sm font-semibold text-slate-900 mb-3 flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-slate-500" /> Comments & Updates
            </h3>
            <div className="space-y-3 mb-4">
              {inc.comments.length === 0 ? (
                <p className="text-xs text-slate-400">No comments yet.</p>
              ) : (
                inc.comments.map((c) => (
                  <div key={c.id} className="p-3 rounded bg-slate-50 border border-slate-100 text-xs">
                    <div className="flex justify-between font-semibold text-slate-800">
                      <span>{c.author_name}</span>
                      <span className="text-slate-400 font-normal">{formatDateTime(c.created_at)}</span>
                    </div>
                    <p className="text-slate-700 mt-1">{c.body}</p>
                  </div>
                ))
              )}
            </div>
            <form onSubmit={addComment} className="flex gap-2">
              <input
                type="text"
                placeholder="Add a comment or evidence note..."
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                className="flex-1 px-3 py-2 text-xs border border-slate-300 rounded-md"
              />
              <button type="submit" className="px-3 py-2 bg-blue-800 text-white rounded-md text-xs font-semibold flex items-center gap-1 cursor-pointer">
                <Send className="w-3.5 h-3.5" /> Post
              </button>
            </form>
          </div>
        </div>

        <div className="space-y-6">
          <div className="bg-white rounded-lg border border-slate-200 p-5">
            <h3 className="text-sm font-semibold text-slate-900 mb-3 flex items-center gap-2">
              <Wrench className="w-4 h-4 text-teal-600" /> Service Authority Dispatch
            </h3>
            {inc.service_assignments.length === 0 ? (
              <p className="text-xs text-amber-700 bg-amber-50 p-3 rounded border border-amber-200">
                No external service authority assigned yet.
              </p>
            ) : (
              <div className="space-y-3">
                {inc.service_assignments.map((sa) => (
                  <div key={sa.id} className="p-3 rounded-md border border-slate-200 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-900">{sa.authority_name}</span>
                      <StatusBadge status={sa.status} />
                    </div>
                    <div className="text-slate-600">{sa.authority_designation} ({sa.assignment_role})</div>
                    <div className="text-slate-500">Phone: {sa.authority_phone}</div>
                    {sa.estimated_arrival_minutes && (
                      <div className="text-teal-700 font-medium">ETA: {sa.estimated_arrival_minutes} mins</div>
                    )}
                  </div>
                ))}
              </div>
            )}

            {isManager && authorities && (
              <div className="mt-4 pt-4 border-t border-slate-100 space-y-2">
                <label className="block text-xs font-semibold text-slate-700">Manual Reassign Authority</label>
                <div className="flex gap-2">
                  <select
                    value={manualAuthId}
                    onChange={(e) => setManualAuthId(e.target.value)}
                    className="flex-1 px-2 py-1.5 text-xs border border-slate-300 rounded"
                  >
                    <option value="">Select authority...</option>
                    {authorities.map((a) => (
                      <option key={a.id} value={a.id}>{a.full_name} ({a.specialization})</option>
                    ))}
                  </select>
                  <button
                    onClick={handleManualReassign}
                    className="px-3 py-1.5 bg-slate-800 text-white text-xs font-semibold rounded cursor-pointer"
                  >
                    Assign
                  </button>
                </div>
              </div>
            )}
          </div>

          {isManager && inc.status === "RESOLVED" && (
            <div className="bg-teal-50 rounded-lg border border-teal-200 p-5 space-y-3">
              <h3 className="text-sm font-bold text-teal-900 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4" /> Manager Verification Required
              </h3>
              <input
                type="text"
                placeholder="Verification notes..."
                value={verifyNotes}
                onChange={(e) => setVerifyNotes(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-teal-300 rounded bg-white"
              />
              <div className="flex gap-2">
                <button
                  onClick={() => handleVerify(true)}
                  className="flex-1 py-2 bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold rounded cursor-pointer"
                >
                  Approve & Close
                </button>
                <button
                  onClick={() => handleVerify(false)}
                  className="px-3 py-2 bg-white border border-red-300 text-red-700 text-xs font-semibold rounded cursor-pointer"
                >
                  Reopen
                </button>
              </div>
            </div>
          )}

          {correlation && (
            <div className="bg-white rounded-lg border border-slate-200 p-5 text-xs space-y-2">
              <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-blue-700" /> AI Incident Correlation
              </h3>
              <p className="text-slate-600">{correlation.suspected_root_cause}</p>
              <div className="text-[11px] text-amber-700 font-medium">Human confirmation required before treating as established root cause.</div>
              {correlation.related_incidents?.slice(0, 3).map((r: any) => (
                <div key={r.incident_id} className="p-2 bg-slate-50 rounded border border-slate-100">
                  <div className="font-semibold text-blue-800">{r.incident_code} ({Math.round(r.similarity_score * 100)}% match)</div>
                  <div className="text-slate-600 truncate">{r.title}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
