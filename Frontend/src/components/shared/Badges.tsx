import React from "react";
import { AlertTriangle, Clock, Inbox, Loader2 } from "lucide-react";
import { cn, formatMinutesRemaining } from "../../lib/utils";

export function SeverityBadge({ severity }: { severity: string }) {
  const s = severity.toUpperCase();
  const styles =
    s === "CRITICAL"
      ? "bg-red-50 text-red-700 border-red-200"
      : s === "HIGH"
      ? "bg-amber-50 text-amber-700 border-amber-200"
      : s === "MEDIUM"
      ? "bg-blue-50 text-blue-700 border-blue-200"
      : "bg-slate-100 text-slate-700 border-slate-200";

  return (
    <span className={cn("inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold border", styles)}>
      {s}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const st = status.toUpperCase();
  const styles =
    st === "CLOSED" || st === "VERIFIED"
      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
      : st === "RESOLVED"
      ? "bg-teal-50 text-teal-700 border-teal-200"
      : st === "ESCALATED" || st === "REJECTED" || st === "FAILED"
      ? "bg-red-50 text-red-700 border-red-200"
      : st === "IN_PROGRESS" || st === "WORK_IN_PROGRESS" || st === "ACCEPTED" || st === "ON_THE_WAY"
      ? "bg-blue-50 text-blue-700 border-blue-200"
      : "bg-slate-100 text-slate-700 border-slate-200";

  return (
    <span className={cn("inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium border", styles)}>
      {st.replace(/_/g, " ")}
    </span>
  );
}

export function SLACountdown({ dueAt, breached }: { dueAt?: string | null; breached?: boolean }) {
  const label = formatMinutesRemaining(dueAt);
  const isOverdue = breached || label.includes("overdue");
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 text-xs font-medium px-2 py-0.5 rounded",
        isOverdue ? "bg-red-50 text-red-700" : "bg-teal-50 text-teal-700"
      )}
    >
      <Clock className="w-3 h-3" />
      {label}
    </span>
  );
}

export function KPICard({
  title,
  value,
  subtitle,
  icon,
  accent = "navy",
}: {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: React.ReactNode;
  accent?: "navy" | "teal" | "amber" | "red";
}) {
  const borderAccent =
    accent === "teal"
      ? "border-l-teal-600"
      : accent === "amber"
      ? "border-l-amber-500"
      : accent === "red"
      ? "border-l-red-600"
      : "border-l-blue-800";

  return (
    <div className={cn("bg-white rounded-lg border border-slate-200 border-l-4 p-4 shadow-xs", borderAccent)}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</span>
        {icon && <span className="text-slate-400">{icon}</span>}
      </div>
      <div className="mt-2 text-2xl font-bold text-slate-900">{value}</div>
      {subtitle && <div className="mt-1 text-xs text-slate-500">{subtitle}</div>}
    </div>
  );
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 tracking-tight">{title}</h1>
        {description && <p className="text-sm text-slate-500 mt-0.5">{description}</p>}
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </div>
  );
}

export function LoadingState({ text = "Loading data..." }: { text?: string }) {
  return (
    <div className="flex items-center justify-center py-12 text-slate-500 gap-2 bg-white rounded-lg border border-slate-200">
      <Loader2 className="w-5 h-5 animate-spin text-blue-700" />
      <span className="text-sm">{text}</span>
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="flex items-center gap-2 p-4 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm">
      <AlertTriangle className="w-4 h-4 shrink-0" />
      <span>{message}</span>
    </div>
  );
}

export function EmptyState({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-4 bg-white rounded-lg border border-slate-200 text-center">
      <Inbox className="w-10 h-10 text-slate-300 mb-2" />
      <p className="text-sm font-semibold text-slate-700">{title}</p>
      {subtitle && <p className="text-xs text-slate-500 mt-1">{subtitle}</p>}
    </div>
  );
}
