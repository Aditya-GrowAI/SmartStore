import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch } from "../lib/api";
import type { AnalyticsOverview } from "../types";
import { ErrorState, KPICard, LoadingState, PageHeader } from "../components/shared/Badges";

const COLORS = ["#1e3a8a", "#0d9488", "#2563eb", "#d97706", "#dc2626", "#64748b"];

export function IncidentAnalyticsPage() {
  const [severity, setSeverity] = useState("");

  const { data: overview, isLoading, error } = useQuery({
    queryKey: ["analytics-overview", severity],
    queryFn: () => apiFetch<AnalyticsOverview>(`/api/analytics/overview${severity ? `?severity=${severity}` : ""}`),
  });

  const { data: trends } = useQuery({
    queryKey: ["analytics-trends"],
    queryFn: () => apiFetch<any[]>("/api/analytics/trends"),
  });

  if (isLoading) return <LoadingState text="Computing database analytics..." />;
  if (error || !overview) return <ErrorState message={(error as Error)?.message || "Failed to load analytics"} />;

  return (
    <div>
      <PageHeader
        title="Enterprise Incident Analytics"
        description="Database-backed KPIs, SLA compliance, recurrence rates, and incident distribution."
        actions={
          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
            className="px-3 py-1.5 text-xs border border-slate-300 rounded bg-white"
          >
            <option value="">All Severities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        }
      />

      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 mb-6">
        <KPICard title="Total Incidents" value={overview.total_incidents} />
        <KPICard title="Open Incidents" value={overview.open_incidents} accent="amber" />
        <KPICard title="Overdue" value={overview.overdue_incidents} accent="red" />
        <KPICard title="SLA Compliance" value={`${overview.sla_compliance_rate}%`} accent="teal" />
        <KPICard title="First-Time Fix" value={`${overview.first_time_resolution_rate}%`} accent="teal" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="bg-white rounded-lg border border-slate-200 p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Incidents by Category</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview.by_category}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" fill="#1e3a8a" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-5">
          <h3 className="text-sm font-semibold text-slate-800 mb-4">Incidents by Severity</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={overview.by_severity} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={85} label>
                  {overview.by_severity.map((_entry, idx) => (
                    <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-lg border border-slate-200 p-5">
        <h3 className="text-sm font-semibold text-slate-800 mb-4">Daily Incident Trend</h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={trends || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Line type="monotone" dataKey="total" name="Total" stroke="#1e3a8a" strokeWidth={2} />
              <Line type="monotone" dataKey="resolved" name="Resolved" stroke="#0d9488" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
