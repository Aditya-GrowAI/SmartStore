import React, { useState } from "react";
import { Bot, Send, Loader2 } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { apiFetch } from "../lib/api";
import { formatDateTime } from "../lib/utils";
import { PageHeader } from "../components/shared/Badges";

const SUGGESTED_QUESTIONS = [
  "Which store has the most unresolved incidents?",
  "Which incidents are close to breaching SLA?",
  "Which service authority has the highest response time?",
  "Which store has the highest maintenance risk?",
  "What is the most common reason for equipment failure?",
  "Which service authorities rejected assignments?",
  "How many incidents were resolved this week?",
];

export function AICopilotPage() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState<any>(null);
  const [error, setError] = useState("");

  async function askCopilot(qText: string) {
    if (!qText.trim()) return;
    setQuestion(qText);
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch<any>("/api/ai/copilot", {
        method: "POST",
        body: JSON.stringify({ question: qText }),
      });
      setResponse(res);
    } catch (err: any) {
      setError(err.message || "Copilot request failed");
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    askCopilot(question);
  }

  return (
    <div className="max-w-4xl mx-auto">
      <PageHeader
        title="Management AI Copilot"
        description="Ask operational questions backed by authorized, real-time SmartStore AI database tools."
      />

      <div className="flex flex-wrap gap-2 mb-5">
        {SUGGESTED_QUESTIONS.map((q) => (
          <button
            key={q}
            onClick={() => askCopilot(q)}
            className="text-xs px-3 py-1.5 rounded-full bg-white border border-slate-200 hover:border-blue-500 hover:text-blue-800 text-slate-700 cursor-pointer"
          >
            {q}
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2 mb-6">
        <input
          type="text"
          placeholder="Ask SmartStore Copilot about stores, SLAs, service authorities, or equipment risk..."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          className="flex-1 px-4 py-2.5 text-sm bg-white border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-600"
        />
        <button
          type="submit"
          disabled={loading}
          className="px-5 py-2.5 bg-blue-800 hover:bg-blue-900 text-white text-sm font-semibold rounded-lg flex items-center gap-2 cursor-pointer disabled:opacity-60"
        >
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
          Ask
        </button>
      </form>

      {error && <div className="mb-4 p-3 rounded bg-red-50 border border-red-200 text-xs text-red-700">{error}</div>}

      {response && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-5">
          <div className="flex items-start gap-3">
            <div className="w-8 h-8 rounded-lg bg-teal-600 flex items-center justify-center shrink-0">
              <Bot className="w-4 h-4 text-white" />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-900">{response.answer}</p>
              <div className="text-[11px] text-slate-400 mt-1">
                Tools: {response.tools_used.join(", ")} • Data as of {formatDateTime(response.data_timestamp)}
              </div>
            </div>
          </div>

          {response.chart_data && response.chart_data.length > 0 && (
            <div className="h-56 pt-2">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={response.chart_data}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="value" fill="#0d9488" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}

          {response.supporting_records?.length > 0 && (
            <div className="overflow-x-auto border border-slate-200 rounded-lg">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-semibold text-slate-500 uppercase">
                    {Object.keys(response.supporting_records[0]).map((k) => (
                      <th key={k} className="py-2 px-3">{k.replace(/_/g, " ")}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {response.supporting_records.map((row: any, idx: number) => (
                    <tr key={idx}>
                      {Object.values(row).map((v: any, i: number) => (
                        <td key={i} className="py-2 px-3 text-slate-700">{String(v)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {response.recommendations?.length > 0 && (
            <div className="bg-slate-50 rounded-lg p-3 border border-slate-200 text-xs">
              <strong className="text-slate-800">Recommended Actions:</strong>
              <ul className="list-disc pl-5 mt-1 space-y-0.5 text-slate-600">
                {response.recommendations.map((rec: string, i: number) => (
                  <li key={i}>{rec}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
