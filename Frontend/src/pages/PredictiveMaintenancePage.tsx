import { useQuery } from "@tanstack/react-query";
import { Cpu, AlertTriangle } from "lucide-react";
import { apiFetch } from "../lib/api";
import type { EquipmentRisk } from "../types";
import { ErrorState, LoadingState, PageHeader, SeverityBadge } from "../components/shared/Badges";

export function PredictiveMaintenancePage() {
  const { data: risks, isLoading, error } = useQuery({
    queryKey: ["equipment-risk"],
    queryFn: () => apiFetch<EquipmentRisk[]>("/api/predictions/equipment-risk"),
  });

  if (isLoading) return <LoadingState text="Running ML equipment failure predictions..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  return (
    <div>
      <PageHeader
        title="Predictive Maintenance Engine"
        description="Scikit-learn RandomForest failure risk scoring using equipment age, failure history, and telemetry."
      />

      <div className="mb-5 p-3 rounded-lg bg-blue-50 border border-blue-200 text-xs text-blue-900 flex items-center gap-2">
        <Cpu className="w-4 h-4 text-blue-700 shrink-0" />
        <span>
          <strong>Telemetry Notice:</strong> Sensor readings marked <em>Simulated Demo Telemetry</em> are synthetic demonstration streams clearly separated from live IoT feeds.
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {(risks || []).map((r) => (
          <div key={r.equipment_id} className="bg-white rounded-lg border border-slate-200 p-4 space-y-2.5">
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="text-[11px] font-mono text-slate-500">{r.equipment_code}</div>
                <h3 className="text-sm font-bold text-slate-900">{r.equipment_name}</h3>
                <div className="text-xs text-slate-500">{r.store_name} • {r.location_area}</div>
              </div>
              <div className="text-right">
                <SeverityBadge severity={r.risk_category} />
                <div className="text-lg font-bold text-slate-900 mt-1">{r.risk_score}%</div>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-2 bg-slate-50 p-2.5 rounded border border-slate-100 text-[11px] text-slate-600">
              <div><strong>Age:</strong> {r.age_months}m</div>
              <div><strong>Failures:</strong> {r.historical_failures}</div>
              <div><strong>Temp:</strong> {r.latest_temperature_c ?? "—"}°C</div>
            </div>

            <div className="text-xs text-slate-700">
              <strong className="text-slate-900 flex items-center gap-1">
                <AlertTriangle className="w-3.5 h-3.5 text-amber-500" /> Recommended Action:
              </strong>
              <p className="mt-0.5">{r.recommended_action}</p>
              <p className="text-slate-500 mt-0.5">{r.maintenance_recommendation}</p>
            </div>

            {r.is_simulated_data && (
              <span className="inline-block text-[10px] font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-600">
                Simulated Demo Telemetry
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
