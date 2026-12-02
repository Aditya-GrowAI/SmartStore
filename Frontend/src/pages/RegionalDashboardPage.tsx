import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiFetch } from "../lib/api";
import { ErrorState, LoadingState, PageHeader } from "../components/shared/Badges";

export function RegionalDashboardPage() {
  const { data: stores, isLoading, error } = useQuery({
    queryKey: ["regional-stores"],
    queryFn: () => apiFetch<any[]>("/api/analytics/stores"),
  });

  const { data: correlation } = useQuery({
    queryKey: ["regional-corr"],
    queryFn: () => apiFetch<any>("/api/ai/find-related-incidents?query_text=AC+refrigeration+electrical"),
  });

  if (isLoading) return <LoadingState text="Loading regional store comparison..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  const storeList = stores || [];

  return (
    <div>
      <PageHeader
        title="Regional Management Dashboard"
        description="Compare multi-store operational health, SLA compliance, and cross-store recurring incident clusters."
      />

      <div className="bg-white rounded-lg border border-slate-200 p-5 mb-6">
        <h2 className="text-sm font-semibold text-slate-800 mb-4">Store-Wise Incident Volume vs Open Incidents</h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={storeList}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="city" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="total_incidents" name="Total" fill="#1e3a8a" radius={[4, 4, 0, 0]} />
              <Bar dataKey="open_incidents" name="Open" fill="#0d9488" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {correlation && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 mb-6 text-xs">
          <div className="font-bold text-amber-900">AI Cross-Store Correlation Alert (Requires Human Confirmation)</div>
          <p className="text-amber-800 mt-1">{correlation.suspected_root_cause}</p>
        </div>
      )}

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
              <th className="py-2.5 px-4">Store</th>
              <th className="py-2.5 px-4">Region</th>
              <th className="py-2.5 px-4">Total Incidents</th>
              <th className="py-2.5 px-4">Open</th>
              <th className="py-2.5 px-4">Critical</th>
              <th className="py-2.5 px-4">SLA Compliance</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {storeList.map((s) => (
              <tr key={s.store_id} className="hover:bg-slate-50">
                <td className="py-3 px-4 font-semibold text-slate-900">{s.store_name}</td>
                <td className="py-3 px-4 text-slate-600">{s.region} ({s.city})</td>
                <td className="py-3 px-4">{s.total_incidents}</td>
                <td className="py-3 px-4 font-semibold text-blue-800">{s.open_incidents}</td>
                <td className="py-3 px-4 font-semibold text-red-600">{s.critical_incidents}</td>
                <td className="py-3 px-4 font-semibold text-teal-700">{s.sla_compliance_rate}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
