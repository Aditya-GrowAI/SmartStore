import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Sparkles, Mic, Upload, CheckCircle2, Loader2, ArrowRight } from "lucide-react";
import { apiFetch } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { AIAnalysis, IncidentDetail, Store } from "../types";
import { PageHeader, SeverityBadge, StatusBadge } from "../components/shared/Badges";

export function ReportIncidentPage() {
  const { user } = useAuth();
  const { data: stores } = useQuery({
    queryKey: ["stores"],
    queryFn: () => apiFetch<Store[]>("/api/admin/stores"),
  });

  const [storeId, setStoreId] = useState<number>(user?.store_id || 1);
  const [storeArea, setStoreArea] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("");
  const [subcategory, setSubcategory] = useState("");
  const [voiceTranscript, setVoiceTranscript] = useState("");
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [aiPreview, setAiPreview] = useState<AIAnalysis | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const [createdIncident, setCreatedIncident] = useState<IncidentDetail | null>(null);

  function startVoiceCapture() {
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      setError("Browser speech recognition not supported; type your voice note in the description.");
      return;
    }
    const rec = new SpeechRec();
    rec.lang = "en-US";
    setListening(true);
    rec.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setVoiceTranscript(transcript);
      setDescription((prev) => (prev ? `${prev} ${transcript}` : transcript));
      setListening(false);
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    rec.start();
  }

  async function handleAIAnalyze() {
    if (description.trim().length < 5) {
      setError("Please enter a short description before running AI analysis.");
      return;
    }
    setError("");
    setAnalyzing(true);
    try {
      const res = await apiFetch<AIAnalysis>("/api/ai/analyze-incident", {
        method: "POST",
        body: JSON.stringify({
          title,
          description,
          store_id: storeId,
          store_area: storeArea,
          voice_transcript: voiceTranscript || null,
        }),
      });
      setAiPreview(res);
      if (!title.trim()) setTitle(res.suggested_title);
      setCategory(res.category);
      setSubcategory(res.subcategory);
    } catch (err: any) {
      setError(err.message || "AI analysis failed");
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const created = await apiFetch<IncidentDetail>("/api/incidents", {
        method: "POST",
        body: JSON.stringify({
          title: title || undefined,
          description,
          store_id: Number(storeId),
          store_area: storeArea,
          category: category || undefined,
          subcategory: subcategory || undefined,
          voice_transcript: voiceTranscript || undefined,
          auto_dispatch: true,
        }),
      });

      if (imageFile) {
        const fd = new FormData();
        fd.append("file", imageFile);
        await apiFetch(`/api/incidents/${created.id}/media?media_type=IMAGE`, {
          method: "POST",
          body: fd,
        });
      }
      setCreatedIncident(created);
    } catch (err: any) {
      setError(err.message || "Failed to submit incident");
    } finally {
      setSubmitting(false);
    }
  }

  if (createdIncident) {
    const sa = createdIncident.service_assignments[0];
    return (
      <div className="max-w-2xl mx-auto">
        <div className="bg-white rounded-xl border border-emerald-200 p-6 shadow-xs">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-full bg-emerald-100 flex items-center justify-center">
              <CheckCircle2 className="w-6 h-6 text-emerald-700" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900">Incident Reported & Dispatched</h2>
              <p className="text-xs text-slate-500">SmartStore AI has classified and routed this request.</p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 bg-slate-50 rounded-lg p-4 border border-slate-200 text-xs">
            <div>
              <span className="text-slate-500">Incident ID</span>
              <div className="font-bold text-blue-800 text-sm mt-0.5">{createdIncident.incident_code}</div>
            </div>
            <div>
              <span className="text-slate-500">Detected Issue</span>
              <div className="font-semibold text-slate-900 mt-0.5">
                {createdIncident.category} / {createdIncident.subcategory}
              </div>
            </div>
            <div>
              <span className="text-slate-500">Severity & Priority</span>
              <div className="mt-1 flex items-center gap-2">
                <SeverityBadge severity={createdIncident.severity} />
                <span className="font-semibold text-slate-700">{createdIncident.priority}</span>
              </div>
            </div>
            <div>
              <span className="text-slate-500">Required Specialization</span>
              <div className="font-semibold text-slate-900 mt-0.5">{createdIncident.required_specialization || "N/A"}</div>
            </div>
            <div>
              <span className="text-slate-500">Assigned Service Authority</span>
              <div className="font-semibold text-slate-900 mt-0.5">
                {sa ? `${sa.authority_name} (${sa.authority_designation})` : "Awaiting Manager Assignment"}
              </div>
            </div>
            <div>
              <span className="text-slate-500">Notification & Response Target</span>
              <div className="mt-1 flex items-center gap-2">
                <StatusBadge status={createdIncident.notification_status || "PENDING"} />
                <span className="text-slate-600">{createdIncident.expected_response_minutes || 30} min SLA</span>
              </div>
            </div>
          </div>

          <div className="mt-6 flex items-center justify-between">
            <button
              onClick={() => {
                setCreatedIncident(null);
                setTitle("");
                setDescription("");
                setStoreArea("");
                setAiPreview(null);
                setImageFile(null);
              }}
              className="px-4 py-2 text-xs font-semibold text-slate-700 border border-slate-300 rounded-md hover:bg-slate-50 cursor-pointer"
            >
              Report Another Issue
            </button>
            <Link
              to={`/incidents/${createdIncident.id}`}
              className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-800 hover:bg-blue-900 text-white text-xs font-semibold rounded-md"
            >
              View Incident Timeline <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-3xl mx-auto">
      <PageHeader
        title="Report Store Incident"
        description="Submit text, photo, or voice details. SmartStore AI automatically classifies severity and dispatches the right service authority."
      />

      {error && (
        <div className="mb-4 p-3 rounded-md bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>
      )}

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Store *</label>
            <select
              value={storeId}
              onChange={(e) => setStoreId(Number(e.target.value))}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md bg-white"
            >
              {(stores || [{ id: 1, name: "Hyderabad Central Store" }]).map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Exact Store Area *</label>
            <input
              type="text"
              required
              placeholder="e.g., First Floor — Billing Area"
              value={storeArea}
              onChange={(e) => setStoreArea(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md"
            />
          </div>
        </div>

        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="block text-xs font-semibold text-slate-700">Incident Description *</label>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={startVoiceCapture}
                className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium rounded border border-slate-300 hover:bg-slate-50 cursor-pointer"
              >
                <Mic className="w-3.5 h-3.5 text-teal-600" />
                {listening ? "Listening..." : "Voice Input"}
              </button>
              <button
                type="button"
                onClick={handleAIAnalyze}
                disabled={analyzing}
                className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-semibold rounded bg-teal-600 hover:bg-teal-700 text-white cursor-pointer disabled:opacity-60"
              >
                {analyzing ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                AI Analyze & Prefill
              </button>
            </div>
          </div>
          <textarea
            required
            rows={4}
            placeholder="Describe the issue (e.g., The AC unit near the billing counter is not cooling properly...)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md"
          />
        </div>

        {aiPreview && (
          <div className="bg-blue-50/70 border border-blue-200 rounded-lg p-4 text-xs space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-bold text-blue-900 flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-teal-600" /> AI Triage Preview ({aiPreview.model_source})
              </span>
              <SeverityBadge severity={aiPreview.severity} />
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-slate-700">
              <div><strong>Category:</strong> {aiPreview.category}</div>
              <div><strong>Subcategory:</strong> {aiPreview.subcategory}</div>
              <div><strong>Specialization:</strong> {aiPreview.required_specialization}</div>
            </div>
            <div className="text-slate-600"><strong>Customer Impact:</strong> {aiPreview.customer_impact}</div>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Incident Title (optional — AI can generate)</label>
            <input
              type="text"
              placeholder="Auto-filled by AI if left blank"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-md"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Upload Photo / Video Evidence</label>
            <label className="flex items-center gap-2 px-3 py-2 border border-dashed border-slate-300 rounded-md text-xs text-slate-600 cursor-pointer hover:bg-slate-50">
              <Upload className="w-4 h-4 text-slate-400" />
              <span className="truncate">{imageFile ? imageFile.name : "Choose image or video file..."}</span>
              <input
                type="file"
                accept="image/*,video/*,audio/*"
                className="hidden"
                onChange={(e) => setImageFile(e.target.files?.[0] || null)}
              />
            </label>
          </div>
        </div>

        <div className="pt-2 flex justify-end">
          <button
            type="submit"
            disabled={submitting}
            className="px-6 py-2.5 bg-blue-800 hover:bg-blue-900 text-white text-sm font-semibold rounded-md flex items-center gap-2 cursor-pointer disabled:opacity-60"
          >
            {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
            Submit & Auto-Dispatch
          </button>
        </div>
      </form>
    </div>
  );
}
