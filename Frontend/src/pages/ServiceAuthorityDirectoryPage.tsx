import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Plus, Phone, Mail, Edit2, PowerOff } from "lucide-react";
import { apiFetch } from "../lib/api";
import type { ServiceAuthority } from "../types";
import { ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/shared/Badges";

export function ServiceAuthorityDirectoryPage() {
  const qc = useQueryClient();
  const [specFilter, setSpecFilter] = useState("");

  const { data: authorities, isLoading, error } = useQuery({
    queryKey: ["service-authorities", specFilter],
    queryFn: () => {
      const qs = specFilter ? `?specialization=${specFilter}` : "";
      return apiFetch<ServiceAuthority[]>(`/api/service-authorities${qs}`);
    },
  });

  async function toggleAvailability(auth: ServiceAuthority) {
    const next = auth.availability_status === "AVAILABLE" ? "BUSY" : "AVAILABLE";
    await apiFetch(`/api/service-authorities/${auth.id}/availability?availability_status=${next}`, {
      method: "PATCH",
    });
    qc.invalidateQueries({ queryKey: ["service-authorities"] });
  }

  async function deactivate(id: number) {
    await apiFetch(`/api/service-authorities/${id}`, { method: "DELETE" });
    qc.invalidateQueries({ queryKey: ["service-authorities"] });
  }

  if (isLoading) return <LoadingState text="Loading service authorities..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  return (
    <div>
      <PageHeader
        title="Service Authority Directory"
        description="Manage external contractors, technicians, store coverage, availability, and preferred notification channels."
        actions={
          <div className="flex gap-2">
            <select
              value={specFilter}
              onChange={(e) => setSpecFilter(e.target.value)}
              className="px-2.5 py-1.5 text-xs border border-slate-300 rounded bg-white"
            >
              <option value="">All Specializations</option>
              <option value="ELECTRICIAN">ELECTRICIAN</option>
              <option value="AC_TECHNICIAN">AC_TECHNICIAN</option>
              <option value="REFRIGERATION_TECHNICIAN">REFRIGERATION_TECHNICIAN</option>
              <option value="PLUMBER">PLUMBER</option>
              <option value="CARPENTER">CARPENTER</option>
              <option value="IT_TECHNICIAN">IT_TECHNICIAN</option>
              <option value="SECURITY_TECHNICIAN">SECURITY_TECHNICIAN</option>
            </select>
            <Link
              to="/authorities/new"
              className="inline-flex items-center gap-1.5 px-3 py-2 bg-blue-800 hover:bg-blue-900 text-white text-xs font-semibold rounded-md"
            >
              <Plus className="w-4 h-4" /> Add Service Authority
            </Link>
          </div>
        }
      />

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {(authorities || []).map((a) => (
          <div key={a.id} className="bg-white rounded-lg border border-slate-200 p-4 flex flex-col justify-between">
            <div>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-[11px] font-bold text-blue-800">{a.authority_code}</span>
                  <h3 className="text-sm font-bold text-slate-900">{a.full_name}</h3>
                  <p className="text-xs text-slate-500">{a.designation}</p>
                </div>
                <StatusBadge status={a.availability_status} />
              </div>

              <div className="mt-3 space-y-1 text-xs text-slate-600">
                <div className="flex items-center gap-1.5"><Phone className="w-3.5 h-3.5 text-slate-400" /> {a.phone}</div>
                <div className="flex items-center gap-1.5"><Mail className="w-3.5 h-3.5 text-slate-400" /> {a.email}</div>
                <div><strong>Specialization:</strong> {a.specialization}</div>
                <div><strong>Channel:</strong> {a.preferred_channel} • <strong>Hours:</strong> {a.working_hours}</div>
                <div><strong>Avg Response:</strong> {a.avg_response_minutes}m • <strong>Completed:</strong> {a.total_completed}</div>
              </div>
            </div>

            <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between gap-2 text-xs">
              <button
                onClick={() => toggleAvailability(a)}
                className="px-2.5 py-1 rounded border border-slate-300 hover:bg-slate-50 font-medium cursor-pointer"
              >
                Toggle Avail.
              </button>
              <div className="flex items-center gap-1.5">
                <Link
                  to={`/authorities/${a.id}/edit`}
                  className="p-1.5 rounded border border-slate-200 text-slate-600 hover:bg-slate-50"
                >
                  <Edit2 className="w-3.5 h-3.5" />
                </Link>
                <button
                  onClick={() => deactivate(a.id)}
                  className="p-1.5 rounded border border-red-200 text-red-600 hover:bg-red-50 cursor-pointer"
                  title="Deactivate"
                >
                  <PowerOff className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
