import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatDateTime } from "../lib/utils";
import { ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/shared/Badges";

export function SystemSettingsPage() {
  const { user } = useAuth();
  const { data: settings, isLoading, error } = useQuery({
    queryKey: ["sys-settings"],
    queryFn: () => apiFetch<any>("/api/admin/settings"),
  });

  const { data: auditLogs } = useQuery({
    queryKey: ["audit-logs"],
    queryFn: () => apiFetch<any[]>("/api/admin/audit-logs"),
    enabled: user?.role === "SYSTEM_ADMIN",
  });

  if (isLoading) return <LoadingState text="Loading system configuration..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  return (
    <div className="space-y-6">
      <PageHeader title="System Settings & Integrations" description="Environment integrations, notification provider readiness, ServiceNow sync status, and audit logs." />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-xs">
        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <div className="text-slate-500 font-semibold uppercase text-[11px]">Notification Mode</div>
          <div className="mt-2 flex items-center justify-between">
            <span className="text-sm font-bold text-slate-900">{settings.notification_mode?.toUpperCase()}</span>
            <StatusBadge status={settings.notification_mode === "live" ? "ACTIVE" : "SANDBOX"} />
          </div>
          <p className="text-slate-500 mt-1">Twilio Configured: {settings.twilio_configured ? "Yes" : "No"} • SMTP: {settings.smtp_configured ? "Yes" : "No"}</p>
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <div className="text-slate-500 font-semibold uppercase text-[11px]">Gemini Multimodal AI</div>
          <div className="mt-2 flex items-center justify-between">
            <span className="text-sm font-bold text-slate-900">{settings.gemini_model}</span>
            <StatusBadge status={settings.gemini_configured ? "CONNECTED" : "FALLBACK_READY"} />
          </div>
          <p className="text-slate-500 mt-1">Uses Gemini API when key is set; deterministic NLP fallback otherwise.</p>
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <div className="text-slate-500 font-semibold uppercase text-[11px]">ServiceNow Sync Adapter</div>
          <div className="mt-2 flex items-center justify-between">
            <span className="text-sm font-bold text-slate-900">{settings.servicenow_enabled ? "Enabled" : "Standalone Ready"}</span>
            <StatusBadge status={settings.servicenow_enabled ? "ACTIVE" : "STANDALONE"} />
          </div>
          <p className="text-slate-500 mt-1">Canonical Table API payloads prepared without external dependency.</p>
        </div>
      </div>

      {auditLogs && (
        <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-200">
            <h2 className="text-sm font-semibold text-slate-800">Recent Audit Logs</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
                  <th className="py-2.5 px-4">Time</th>
                  <th className="py-2.5 px-4">Actor</th>
                  <th className="py-2.5 px-4">Role</th>
                  <th className="py-2.5 px-4">Action</th>
                  <th className="py-2.5 px-4">Entity</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {auditLogs.slice(0, 25).map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50">
                    <td className="py-2.5 px-4 text-slate-500">{formatDateTime(log.created_at)}</td>
                    <td className="py-2.5 px-4 font-semibold text-slate-900">{log.actor_name}</td>
                    <td className="py-2.5 px-4 text-slate-600">{log.actor_role}</td>
                    <td className="py-2.5 px-4 font-mono text-blue-800">{log.action}</td>
                    <td className="py-2.5 px-4 text-slate-700">{log.entity_type} {log.entity_id || ""}</td>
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
