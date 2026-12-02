import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiFetch } from "../lib/api";
import { ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/shared/Badges";

export function ServiceAuthorityPerformancePage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["authority-perf"],
    queryFn: () => apiFetch<any[]>("/api/analytics/service-authorities"),
  });

  if (isLoading) return <LoadingState text="Loading authority performance metrics..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const rows = data || [];

  return (
    <div>
      <PageHeader
        title="Service Authority Performance"
        description="Track response times, resolution speeds, completion counts, and rejection rates across external contractors."
      />

      <div className="bg-white rounded-lg border border-slate-200 p-5 mb-6">
        <h2 className="text-sm font-semibold text-slate-800 mb-4">Average Response Time (Minutes)</h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={rows}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="full_name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="avg_response_minutes" fill="#1e40af" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
                <th className="py-2.5 px-4">Authority</th>
                <th className="py-2.5 px-4">Specialization</th>
                <th className="py-2.5 px-4">Status</th>
                <th className="py-2.5 px-4">Avg Response</th>
                <th className="py-2.5 px-4">Avg Resolution</th>
                <th className="py-2.5 px-4">Completed</th>
                <th className="py-2.5 px-4">Rejected</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r) => (
                <tr key={r.authority_id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-semibold text-slate-900">{r.full_name} <span className="text-slate-400 font-normal">({r.authority_code})</span></td>
                  <td className="py-3 px-4">{r.specialization}</td>
                  <td className="py-3 px-4"><StatusBadge status={r.availability_status} /></td>
                  <td className="py-3 px-4 font-semibold text-blue-800">{r.avg_response_minutes}m</td>
                  <td className="py-3 px-4">{r.avg_resolution_minutes}m</td>
                  <td className="py-3 px-4 text-emerald-700 font-semibold">{r.total_completed}</td>
                  <td className="py-3 px-4 text-red-600 font-semibold">{r.total_rejected}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
