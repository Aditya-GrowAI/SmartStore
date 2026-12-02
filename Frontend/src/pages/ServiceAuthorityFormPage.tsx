import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import type { ServiceAuthority, ServiceCategory, Store } from "../types";
import { PageHeader } from "../components/shared/Badges";

export function ServiceAuthorityFormPage() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();

  const { data: stores } = useQuery({ queryKey: ["stores"], queryFn: () => apiFetch<Store[]>("/api/admin/stores") });
  const { data: categories } = useQuery({ queryKey: ["service-cats"], queryFn: () => apiFetch<ServiceCategory[]>("/api/service-categories") });

  const [form, setForm] = useState({
    authority_code: "",
    full_name: "",
    designation: "",
    phone: "",
    email: "",
    password: "",
    specialization: "ELECTRICIAN",
    service_category: "ELECTRICAL",
    coverage_area: "All Metro Stores",
    working_hours: "08:00-22:00",
    availability_status: "AVAILABLE",
    preferred_channel: "WHATSAPP",
    store_ids: [] as number[],
    category_ids: [] as number[],
  });
  const [error, setError] = useState("");

  useEffect(() => {
    if (isEdit && id) {
      apiFetch<ServiceAuthority>(`/api/service-authorities/${id}`).then((a) => {
        setForm({
          authority_code: a.authority_code,
          full_name: a.full_name,
          designation: a.designation,
          phone: a.phone,
          email: a.email,
          password: "",
          specialization: a.specialization,
          service_category: a.service_category,
          coverage_area: a.coverage_area,
          working_hours: a.working_hours,
          availability_status: a.availability_status,
          preferred_channel: a.preferred_channel,
          store_ids: a.store_ids,
          category_ids: [],
        });
      });
    }
  }, [id, isEdit]);

  function toggleId(field: "store_ids" | "category_ids", val: number) {
    setForm((prev) => ({
      ...prev,
      [field]: prev[field].includes(val) ? prev[field].filter((x) => x !== val) : [...prev[field], val],
    }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      if (isEdit) {
        await apiFetch(`/api/service-authorities/${id}`, { method: "PATCH", body: JSON.stringify(form) });
      } else {
        await apiFetch("/api/service-authorities", { method: "POST", body: JSON.stringify(form) });
      }
      navigate("/authorities");
    } catch (err: any) {
      setError(err.message || "Failed to save service authority");
    }
  }

  return (
    <div className="max-w-3xl mx-auto">
      <PageHeader title={isEdit ? "Edit Service Authority" : "Register Service Authority"} description="Configure external technician contact, specialization, store coverage, and notification channel." />
      {error && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>}

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 space-y-4 text-xs">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Authority Code *</label>
            <input required disabled={isEdit} value={form.authority_code} onChange={(e) => setForm({ ...form, authority_code: e.target.value })} placeholder="e.g. ELECTRICIAN_03" className="w-full px-3 py-2 border border-slate-300 rounded" />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Full Name *</label>
            <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded" />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Designation *</label>
            <input required value={form.designation} onChange={(e) => setForm({ ...form, designation: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded" />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Phone *</label>
            <input required value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded" />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Email *</label>
            <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded" />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Portal Password {isEdit ? "(leave blank to keep)" : "*"}</label>
            <input type="password" required={!isEdit} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Assign portal password" className="w-full px-3 py-2 border border-slate-300 rounded" />
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Specialization *</label>
            <select value={form.specialization} onChange={(e) => setForm({ ...form, specialization: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded bg-white">
              <option value="ELECTRICIAN">ELECTRICIAN</option>
              <option value="AC_TECHNICIAN">AC_TECHNICIAN</option>
              <option value="REFRIGERATION_TECHNICIAN">REFRIGERATION_TECHNICIAN</option>
              <option value="PLUMBER">PLUMBER</option>
              <option value="CARPENTER">CARPENTER</option>
              <option value="IT_TECHNICIAN">IT_TECHNICIAN</option>
              <option value="SECURITY_TECHNICIAN">SECURITY_TECHNICIAN</option>
            </select>
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Preferred Channel</label>
            <select value={form.preferred_channel} onChange={(e) => setForm({ ...form, preferred_channel: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded bg-white">
              <option value="WHATSAPP">WHATSAPP</option>
              <option value="SMS">SMS</option>
              <option value="EMAIL">EMAIL</option>
            </select>
          </div>
          <div>
            <label className="block font-semibold text-slate-700 mb-1">Working Hours</label>
            <input value={form.working_hours} onChange={(e) => setForm({ ...form, working_hours: e.target.value })} className="w-full px-3 py-2 border border-slate-300 rounded" />
          </div>
        </div>

        {stores && (
          <div>
            <label className="block font-semibold text-slate-700 mb-1.5">Assigned Stores</label>
            <div className="flex flex-wrap gap-2">
              {stores.map((s) => (
                <label key={s.id} className="inline-flex items-center gap-1.5 px-2.5 py-1.5 border border-slate-200 rounded cursor-pointer">
                  <input type="checkbox" checked={form.store_ids.includes(s.id)} onChange={() => toggleId("store_ids", s.id)} />
                  <span>{s.name}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        {!isEdit && categories && (
          <div>
            <label className="block font-semibold text-slate-700 mb-1.5">Service Categories</label>
            <div className="flex flex-wrap gap-2">
              {categories.map((c) => (
                <label key={c.id} className="inline-flex items-center gap-1.5 px-2.5 py-1.5 border border-slate-200 rounded cursor-pointer">
                  <input type="checkbox" checked={form.category_ids.includes(c.id)} onChange={() => toggleId("category_ids", c.id)} />
                  <span>{c.subcategory_code}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        <div className="pt-2 flex justify-end gap-2">
          <button type="button" onClick={() => navigate("/authorities")} className="px-4 py-2 border border-slate-300 rounded font-semibold cursor-pointer">Cancel</button>
          <button type="submit" className="px-5 py-2 bg-blue-800 hover:bg-blue-900 text-white rounded font-semibold cursor-pointer">
            {isEdit ? "Update Authority" : "Register Authority"}
          </button>
        </div>
      </form>
    </div>
  );
}
