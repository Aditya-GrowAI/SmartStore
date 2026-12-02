import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { apiFetch } from "../lib/api";
import { formatDateTime } from "../lib/utils";
import type { NotificationItem } from "../types";
import { ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/shared/Badges";

export function NotificationTrackingPage() {
  const qc = useQueryClient();
  const [channel, setChannel] = useState("");

  const { data: notifications, isLoading, error } = useQuery({
    queryKey: ["notifications", channel],
    queryFn: () => apiFetch<NotificationItem[]>(`/api/notifications${channel ? `?channel=${channel}` : ""}`),
  });

  async function retry(id: number) {
    await apiFetch(`/api/notifications/${id}/retry`, { method: "POST" });
    qc.invalidateQueries({ queryKey: ["notifications"] });
  }

  if (isLoading) return <LoadingState text="Loading notification logs..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  return (
    <div>
      <PageHeader
        title="Notification Tracking & Delivery Logs"
        description="Real-time SMS, WhatsApp, Email, and In-App dispatch tracking. Demo environment runs in safe sandbox mode by default."
        actions={
          <select
            value={channel}
            onChange={(e) => setChannel(e.target.value)}
            className="px-2.5 py-1.5 text-xs border border-slate-300 rounded bg-white"
          >
            <option value="">All Channels</option>
            <option value="WHATSAPP">WHATSAPP</option>
            <option value="SMS">SMS</option>
            <option value="EMAIL">EMAIL</option>
            <option value="IN_APP">IN_APP</option>
          </select>
        }
      />

      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
                <th className="py-2.5 px-4">Recipient</th>
                <th className="py-2.5 px-4">Channel</th>
                <th className="py-2.5 px-4">Subject / Message</th>
                <th className="py-2.5 px-4">Provider ID</th>
                <th className="py-2.5 px-4">Status</th>
                <th className="py-2.5 px-4">Sent At</th>
                <th className="py-2.5 px-4">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(notifications || []).map((n) => (
                <tr key={n.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4">
                    <div className="font-semibold text-slate-900">{n.recipient_name}</div>
                    <div className="text-[11px] text-slate-500">{n.recipient_contact}</div>
                  </td>
                  <td className="py-3 px-4 font-semibold text-blue-800">{n.channel}</td>
                  <td className="py-3 px-4 max-w-sm">
                    <div className="font-medium text-slate-800 truncate">{n.subject || "Service Alert"}</div>
                    <div className="text-[11px] text-slate-500 truncate">{n.message_body}</div>
                  </td>
                  <td className="py-3 px-4 font-mono text-[11px] text-slate-500">{n.provider_message_id || "—"}</td>
                  <td className="py-3 px-4"><StatusBadge status={n.status} /></td>
                  <td className="py-3 px-4 text-slate-500">{formatDateTime(n.sent_at || n.created_at)}</td>
                  <td className="py-3 px-4">
                    {n.status === "FAILED" && (
                      <button
                        onClick={() => retry(n.id)}
                        className="inline-flex items-center gap-1 px-2 py-1 bg-amber-50 text-amber-800 border border-amber-200 rounded font-semibold cursor-pointer"
                      >
                        <RefreshCw className="w-3 h-3" /> Retry
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
