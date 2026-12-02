import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Copy, Trash2 } from "lucide-react";
import { apiFetch } from "../lib/api";
import { formatDateTime } from "../lib/utils";
import { EmptyState, ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/shared/Badges";

export function DuplicateIncidentsPage() {
  const qc = useQueryClient();
  const [confirmTarget, setConfirmTarget] = useState<any>(null);
  const [message, setMessage] = useState("");
  const [err, setErr] = useState("");

  const { data: candidates, isLoading, error } = useQuery({
    queryKey: ["duplicate-incidents"],
    queryFn: () => apiFetch<any[]>("/api/incidents/duplicates/detect"),
  });

  async function confirmDelete(pair: any) {
    setErr("");
    setMessage("");
    try {
      const res = await apiFetch<any>(
        `/api/incidents/${pair.duplicate_id}/duplicate?original_incident_id=${pair.original_id}`,
        { method: "DELETE" }
      );
      setMessage(
        `Permanently deleted duplicate ${res.deleted_incident_code}. Original ${res.preserved_original_code} preserved.`
      );
      setConfirmTarget(null);
      qc.invalidateQueries({ queryKey: ["duplicate-incidents"] });
    } catch (e: any) {
      setErr(e.message || "Failed to delete duplicate");
    }
  }

  if (isLoading) return <LoadingState text="Scanning for suspected duplicate incidents..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const list = candidates || [];

  return (
    <div>
      <PageHeader
        title="Duplicate Incident Review"
        description="AI-assisted similarity detection matching store, category, location, description, and timestamp. Human confirmation is required before deletion."
      />

      {message && (
        <div className="mb-4 p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{message}</span>
        </div>
      )}
      {err && <ErrorState message={err} />}

      {list.length === 0 ? (
        <EmptyState
          title="No suspected duplicate incidents found"
          subtitle="All active incidents appear distinct across store, category, location, and reporting window."
        />
      ) : (
        <div className="space-y-4">
          {list.map((pair) => (
            <div key={`${pair.original_id}-${pair.duplicate_id}`} className="bg-white rounded-xl border border-slate-200 p-5">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
                <div className="flex items-center gap-2 text-xs font-bold text-amber-800">
                  <Copy className="w-4 h-4" />
                  <span>{Math.round(pair.similarity_score * 100)}% Similarity Match</span>
                  <span className="text-slate-400">•</span>
                  <span className="text-slate-700">{pair.store_name}</span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {pair.reasons.map((r: string, idx: number) => (
                    <span key={idx} className="px-2 py-0.5 rounded bg-slate-100 text-slate-600 text-[11px]">
                      {r}
                    </span>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="p-3.5 rounded-lg bg-emerald-50/50 border border-emerald-200">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold text-emerald-800">ORIGINAL (PRESERVED)</span>
                    <StatusBadge status={pair.original_status} />
                  </div>
                  <Link to={`/incidents/${pair.original_id}`} className="font-bold text-blue-800 hover:underline">
                    {pair.original_code}
                  </Link>
                  <div className="font-medium text-slate-900 mt-0.5">{pair.original_title}</div>
                  <div className="text-slate-500 mt-1">Reported: {formatDateTime(pair.original_reported_at)}</div>
                </div>

                <div className="p-3.5 rounded-lg bg-red-50/40 border border-red-200">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-bold text-red-700">SUSPECTED DUPLICATE</span>
                    <StatusBadge status={pair.duplicate_status} />
                  </div>
                  <Link to={`/incidents/${pair.duplicate_id}`} className="font-bold text-blue-800 hover:underline">
                    {pair.duplicate_code}
                  </Link>
                  <div className="font-medium text-slate-900 mt-0.5">{pair.duplicate_title}</div>
                  <div className="text-slate-500 mt-1">Reported: {formatDateTime(pair.duplicate_reported_at)}</div>
                </div>
              </div>

              <div className="mt-4 flex justify-end">
                {confirmTarget?.duplicate_id === pair.duplicate_id ? (
                  <div className="flex items-center gap-2 bg-red-50 border border-red-200 px-3 py-2 rounded-lg text-xs">
                    <AlertTriangle className="w-4 h-4 text-red-600" />
                    <span className="text-red-800 font-semibold">
                      Permanently delete {pair.duplicate_code} and keep {pair.original_code}?
                    </span>
                    <button
                      onClick={() => confirmDelete(pair)}
                      className="px-3 py-1 bg-red-700 hover:bg-red-800 text-white font-semibold rounded cursor-pointer"
                    >
                      Confirm Delete
                    </button>
                    <button
                      onClick={() => setConfirmTarget(null)}
                      className="px-2.5 py-1 bg-white border border-slate-300 text-slate-700 rounded cursor-pointer"
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={() => setConfirmTarget(pair)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-red-50 hover:bg-red-100 text-red-700 border border-red-200 rounded-md text-xs font-semibold cursor-pointer"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Delete Duplicate
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
