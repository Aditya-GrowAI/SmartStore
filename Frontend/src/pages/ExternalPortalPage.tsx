import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CheckCircle2, ShieldCheck, Upload, Wrench } from "lucide-react";
import { apiFetch } from "../lib/api";
import { SeverityBadge, StatusBadge } from "../components/shared/Badges";

export function ExternalPortalPage() {
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState("nitin.it@demo-vendor.local");
  const [password, setPassword] = useState("SmartStore@2026");
  const [token, setToken] = useState(searchParams.get("token") || "");
  const [verifiedInfo, setVerifiedInfo] = useState<any>(null);
  const [assignments, setAssignments] = useState<any[]>([]);
  const [eta, setEta] = useState(25);
  const [rejectReason, setRejectReason] = useState("");
  const [completionNotes, setCompletionNotes] = useState("");
  const [rootCause, setRootCause] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loginWithPassword(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const res = await apiFetch<any>("/api/external/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setToken(res.access_token);
      setVerifiedInfo(res);
      const list = await apiFetch<any[]>("/api/external/assignments", {}, res.access_token);
      setAssignments(list);
    } catch (err: any) {
      setError(err.message || "Invalid email or password");
    }
  }

  async function verifyAndLoad(tok: string) {
    setError("");
    try {
      const v = await apiFetch<any>("/api/external/verify", {
        method: "POST",
        body: JSON.stringify({ token: tok }),
      });
      setVerifiedInfo(v);
      const list = await apiFetch<any[]>("/api/external/assignments", {}, tok);
      setAssignments(list);
    } catch (err: any) {
      setError(err.message || "Invalid or expired service link");
    }
  }

  useEffect(() => {
    const urlTok = searchParams.get("token");
    if (urlTok) {
      setToken(urlTok);
      verifyAndLoad(urlTok);
    }
  }, [searchParams]);

  async function callAction(assignmentId: number, endpoint: string, method = "POST", body?: any) {
    setError("");
    setMessage("");
    try {
      await apiFetch(`/api/external/assignments/${assignmentId}/${endpoint}`, {
        method,
        body: body ? JSON.stringify(body) : undefined,
      }, token);
      const list = await apiFetch<any[]>("/api/external/assignments", {}, token);
      setAssignments(list);
      setMessage(`Action '${endpoint}' recorded successfully.`);
    } catch (err: any) {
      setError(err.message || "Action failed");
    }
  }

  async function uploadRepairEvidence(assignmentId: number, file: File) {
    const fd = new FormData();
    fd.append("file", file);
    await apiFetch(`/api/external/assignments/${assignmentId}/evidence`, { method: "POST", body: fd }, token);
    setMessage("Repair evidence uploaded.");
  }

  return (
    <div className="min-h-screen bg-slate-50 p-4 sm:p-6">
      <div className="max-w-xl mx-auto space-y-4">
        <div className="bg-slate-900 text-white rounded-xl p-5 flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-teal-600 flex items-center justify-center shrink-0">
            <Wrench className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-base font-bold">SmartStore AI — Service Authority Portal</h1>
            <p className="text-xs text-slate-300">Secure mobile workspace for external contractors & technicians</p>
          </div>
        </div>

        {error && <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>}
        {message && <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-800">{message}</div>}

        {!verifiedInfo ? (
          <form onSubmit={loginWithPassword} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
            <h2 className="text-sm font-bold text-slate-900">Service Authority Sign In</h2>
            <p className="text-xs text-slate-500">Sign in with your registered service authority email and password.</p>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
              <input
                type="email"
                required
                placeholder="e.g. nitin.it@demo-vendor.local"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-md"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
              <input
                type="password"
                required
                placeholder="Enter password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-md"
              />
            </div>
            <button
              type="submit"
              className="w-full py-2.5 bg-blue-800 hover:bg-blue-900 text-white text-xs font-semibold rounded-md cursor-pointer"
            >
              Sign In to Service Portal
            </button>
          </form>
        ) : (
          <div className="space-y-4">
            <div className="bg-white rounded-lg border border-slate-200 p-4 flex items-center justify-between text-xs">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-teal-600" />
                <span className="font-bold text-slate-900">{verifiedInfo.authority_name}</span>
              </div>
              <span className="text-slate-500">{verifiedInfo.specialization}</span>
            </div>

            {assignments.map((a) => (
              <div key={a.assignment_id} className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-xs font-bold text-blue-800">{a.incident_code}</div>
                    <h3 className="text-sm font-bold text-slate-900 mt-0.5">{a.issue_title}</h3>
                    <div className="text-xs text-slate-500 mt-0.5">{a.store_name} • {a.store_area}</div>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <SeverityBadge severity={a.severity} />
                    <StatusBadge status={a.status} />
                  </div>
                </div>

                <div className="bg-slate-50 rounded-lg p-3 text-xs text-slate-700 space-y-1 border border-slate-100">
                  <div><strong>Address:</strong> {a.store_address}</div>
                  {a.store_manager_contact && <div><strong>Store Manager:</strong> {a.store_manager_contact}</div>}
                  <div><strong>Expected Response:</strong> {a.expected_response_minutes} minutes</div>
                  <p className="pt-1 text-slate-800">{a.description}</p>
                </div>

                {a.status === "NOTIFIED" && (
                  <div className="flex gap-2">
                    <button
                      onClick={() => callAction(a.assignment_id, "acknowledge")}
                      className="flex-1 py-2 bg-blue-800 text-white text-xs font-semibold rounded-md cursor-pointer"
                    >
                      Acknowledge Request
                    </button>
                  </div>
                )}

                {["NOTIFIED", "ACKNOWLEDGED"].includes(a.status) && (
                  <div className="space-y-3 pt-2 border-t border-slate-100">
                    <div className="flex gap-2 items-center">
                      <input
                        type="number"
                        min={5}
                        max={240}
                        value={eta}
                        onChange={(e) => setEta(Number(e.target.value))}
                        className="w-24 px-2.5 py-1.5 text-xs border border-slate-300 rounded"
                      />
                      <span className="text-xs text-slate-500">min ETA</span>
                      <button
                        onClick={() => callAction(a.assignment_id, "accept", "POST", { estimated_arrival_minutes: eta })}
                        className="flex-1 py-2 bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold rounded-md cursor-pointer"
                      >
                        Accept Assignment
                      </button>
                    </div>
                    <div className="flex gap-2">
                      <input
                        type="text"
                        placeholder="Rejection reason..."
                        value={rejectReason}
                        onChange={(e) => setRejectReason(e.target.value)}
                        className="flex-1 px-2.5 py-1.5 text-xs border border-slate-300 rounded"
                      />
                      <button
                        onClick={() => callAction(a.assignment_id, "reject", "POST", { reason: rejectReason || "Unavailable" })}
                        className="px-3 py-1.5 bg-red-50 text-red-700 border border-red-200 text-xs font-semibold rounded-md cursor-pointer"
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                )}

                {["ACCEPTED", "ON_THE_WAY", "WORK_IN_PROGRESS"].includes(a.status) && (
                  <div className="space-y-3 pt-2 border-t border-slate-100">
                    <div className="flex gap-2">
                      <button
                        onClick={() => callAction(a.assignment_id, "status", "PATCH", { status: "ON_THE_WAY", notes: "Technician en route" })}
                        className="flex-1 py-2 bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold rounded cursor-pointer"
                      >
                        Mark On The Way
                      </button>
                      <button
                        onClick={() => callAction(a.assignment_id, "status", "PATCH", { status: "WORK_IN_PROGRESS", notes: "Repair started on site" })}
                        className="flex-1 py-2 bg-blue-50 hover:bg-blue-100 text-blue-800 border border-blue-200 text-xs font-semibold rounded cursor-pointer"
                      >
                        Work In Progress
                      </button>
                    </div>

                    <label className="flex items-center justify-center gap-2 px-3 py-2 border border-dashed border-slate-300 rounded text-xs text-slate-600 cursor-pointer hover:bg-slate-50">
                      <Upload className="w-4 h-4" /> Upload Repair Photo Evidence
                      <input
                        type="file"
                        accept="image/*"
                        className="hidden"
                        onChange={(e) => e.target.files?.[0] && uploadRepairEvidence(a.assignment_id, e.target.files[0])}
                      />
                    </label>

                    <input
                      type="text"
                      placeholder="Root cause identified..."
                      value={rootCause}
                      onChange={(e) => setRootCause(e.target.value)}
                      className="w-full px-3 py-2 text-xs border border-slate-300 rounded"
                    />
                    <textarea
                      rows={2}
                      placeholder="Completion & repair summary notes..."
                      value={completionNotes}
                      onChange={(e) => setCompletionNotes(e.target.value)}
                      className="w-full px-3 py-2 text-xs border border-slate-300 rounded"
                    />
                    <button
                      onClick={() => callAction(a.assignment_id, "complete", "POST", { completion_notes: completionNotes || "Repair completed and tested.", root_cause: rootCause })}
                      className="w-full py-2.5 bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold rounded-md flex items-center justify-center gap-1.5 cursor-pointer"
                    >
                      <CheckCircle2 className="w-4 h-4" /> Submit Repair Completion
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
