import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatMinutesRemaining(dueIso?: string | null): string {
  if (!dueIso) return "—";
  const diffMs = new Date(dueIso).getTime() - Date.now();
  const mins = Math.round(diffMs / 60000);
  if (mins < 0) return `${Math.abs(mins)}m overdue`;
  if (mins < 60) return `${mins}m left`;
  const hrs = Math.floor(mins / 60);
  return `${hrs}h ${mins % 60}m left`;
}
