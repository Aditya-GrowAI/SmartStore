import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, UserPlus, Users } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { Store } from "../types";
import { ErrorState, LoadingState, PageHeader, StatusBadge } from "../components/shared/Badges";

export function StoreOperationsTeamPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const isAdmin = user?.role === "SYSTEM_ADMIN";

  const [selectedStoreId, setSelectedStoreId] = useState<number>(user?.store_id || 1);
  const [teamForm, setTeamForm] = useState({ name: "", specialization: "FACILITIES" });
  const [memberForm, setMemberForm] = useState({
    full_name: "",
    email: "",
    password: "",
    phone: "",
    designation: "",
    specialization: "FACILITIES",
    team_id: "",
  });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const { data: stores } = useQuery({
    queryKey: ["stores"],
    queryFn: () => apiFetch<Store[]>("/api/admin/stores"),
    enabled: isAdmin,
  });

  const { data: teams, isLoading: loadTeams } = useQuery({
    queryKey: ["store-ops-teams", selectedStoreId],
    queryFn: () => apiFetch<any[]>(`/api/operations/teams${isAdmin ? `?store_id=${selectedStoreId}` : ""}`),
  });

  const { data: members, isLoading: loadMembers, error } = useQuery({
    queryKey: ["store-ops-members", selectedStoreId],
    queryFn: () => apiFetch<any[]>(`/api/operations/members${isAdmin ? `?store_id=${selectedStoreId}` : ""}`),
  });

  async function handleCreateTeam(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      await apiFetch("/api/operations/teams", {
        method: "POST",
        body: JSON.stringify({
          name: teamForm.name,
          specialization: teamForm.specialization,
          store_id: isAdmin ? selectedStoreId : undefined,
        }),
      });
      setTeamForm({ name: "", specialization: "FACILITIES" });
      setMsg("Store operational team created.");
      qc.invalidateQueries({ queryKey: ["store-ops-teams"] });
    } catch (e2: any) {
      setErr(e2.message || "Failed to create team");
    }
  }

  async function handleCreateMember(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      await apiFetch("/api/operations/members", {
        method: "POST",
        body: JSON.stringify({
          ...memberForm,
          team_id: Number(memberForm.team_id),
          store_id: isAdmin ? selectedStoreId : undefined,
        }),
      });
      setMemberForm({
        full_name: "",
        email: "",
        password: "",
        phone: "",
        designation: "",
        specialization: "FACILITIES",
        team_id: "",
      });
      setMsg("Operational member account created securely. They can now sign in with their email & password.");
      qc.invalidateQueries({ queryKey: ["store-ops-members"] });
      qc.invalidateQueries({ queryKey: ["store-ops-teams"] });
    } catch (e2: any) {
      setErr(e2.message || "Failed to create operational member");
    }
  }

  if (loadTeams || loadMembers) return <LoadingState text="Loading store operational teams & members..." />;
  if (error) return <ErrorState message={(error as Error).message} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Store Operational Teams & Members"
        description={
          isAdmin
            ? "Manage store-specific operational teams and member accounts across stores."
            : `Create and manage operational teams and member accounts for ${user?.store_name || "your store"}.`
        }
        actions={
          isAdmin && stores ? (
            <select
              value={selectedStoreId}
              onChange={(e) => setSelectedStoreId(Number(e.target.value))}
              className="px-3 py-1.5 text-xs border border-slate-300 rounded bg-white"
            >
              {stores.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
          ) : undefined
        }
      />

      {msg && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{msg}</span>
        </div>
      )}
      {err && <ErrorState message={err} />}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Create Operational Team */}
        <form onSubmit={handleCreateTeam} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 text-xs">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <Users className="w-4 h-4 text-blue-700" /> Create Store Operational Team
          </h2>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Team Name *</label>
            <input
              required
              placeholder="e.g. Store Electrical & HVAC Squad"
              value={teamForm.name}
              onChange={(e) => setTeamForm({ ...teamForm, name: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded"
            />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Specialization *</label>
            <select
              value={teamForm.specialization}
              onChange={(e) => setTeamForm({ ...teamForm, specialization: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded bg-white"
            >
              <option value="FACILITIES">FACILITIES</option>
              <option value="ELECTRICAL">ELECTRICAL</option>
              <option value="HVAC">HVAC</option>
              <option value="REFRIGERATION">REFRIGERATION</option>
              <option value="PLUMBING">PLUMBING</option>
              <option value="FURNITURE">FURNITURE</option>
              <option value="IT_OPERATIONS">IT_OPERATIONS</option>
              <option value="POS_BILLING">POS_BILLING</option>
              <option value="NETWORK">NETWORK</option>
              <option value="SECURITY">SECURITY</option>
              <option value="LOSS_PREVENTION">LOSS_PREVENTION</option>
              <option value="STORE_OPERATIONS">STORE_OPERATIONS</option>
            </select>
          </div>
          <button type="submit" className="px-4 py-2 bg-blue-800 hover:bg-blue-900 text-white font-semibold rounded cursor-pointer">
            Create Team
          </button>
        </form>

        {/* Create Operational Member Account */}
        <form onSubmit={handleCreateMember} className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 text-xs">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <UserPlus className="w-4 h-4 text-teal-600" /> Add Operational Member Account
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Full Name *</label>
              <input required value={memberForm.full_name} onChange={(e) => setMemberForm({ ...memberForm, full_name: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Email *</label>
              <input type="email" required value={memberForm.email} onChange={(e) => setMemberForm({ ...memberForm, email: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Password *</label>
              <input type="password" required minLength={6} value={memberForm.password} onChange={(e) => setMemberForm({ ...memberForm, password: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Designation *</label>
              <input required placeholder="e.g. Store Maintenance Lead" value={memberForm.designation} onChange={(e) => setMemberForm({ ...memberForm, designation: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded" />
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Specialization *</label>
              <select value={memberForm.specialization} onChange={(e) => setMemberForm({ ...memberForm, specialization: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded bg-white">
                <option value="FACILITIES">FACILITIES</option>
                <option value="ELECTRICAL">ELECTRICAL</option>
                <option value="HVAC">HVAC</option>
                <option value="IT_OPERATIONS">IT_OPERATIONS</option>
                <option value="LOSS_PREVENTION">LOSS_PREVENTION</option>
              </select>
            </div>
            <div>
              <label className="block font-semibold text-slate-700 mb-1">Assign to Store Team *</label>
              <select required value={memberForm.team_id} onChange={(e) => setMemberForm({ ...memberForm, team_id: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded bg-white">
                <option value="">Select team...</option>
                {(teams || []).map((t) => (
                  <option key={t.id} value={t.id}>{t.name} ({t.specialization})</option>
                ))}
              </select>
            </div>
          </div>
          <button type="submit" className="px-4 py-2 bg-teal-700 hover:bg-teal-800 text-white font-semibold rounded cursor-pointer">
            Create Member Account
          </button>
        </form>
      </div>

      {/* Store Teams & Members Tables */}
      <div className="bg-white rounded-lg border border-slate-200 overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-800">Store Operational Members ({(members || []).length})</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
                <th className="py-2.5 px-4">Code</th>
                <th className="py-2.5 px-4">Name & Email</th>
                <th className="py-2.5 px-4">Designation</th>
                <th className="py-2.5 px-4">Specialization</th>
                <th className="py-2.5 px-4">Team</th>
                <th className="py-2.5 px-4">Active Tasks</th>
                <th className="py-2.5 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(members || []).map((m) => (
                <tr key={m.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-mono text-blue-800">{m.employee_code}</td>
                  <td className="py-3 px-4">
                    <div className="font-semibold text-slate-900">{m.full_name}</div>
                    <div className="text-[11px] text-slate-500">{m.email}</div>
                  </td>
                  <td className="py-3 px-4">{m.designation || "—"}</td>
                  <td className="py-3 px-4">{m.specialization || "—"}</td>
                  <td className="py-3 px-4 font-medium text-slate-700">{m.team_name || "—"}</td>
                  <td className="py-3 px-4 font-bold text-blue-800">{m.active_assignments}</td>
                  <td className="py-3 px-4"><StatusBadge status={m.is_active ? "ACTIVE" : "INACTIVE"} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
