import { useEffect, useState } from "react";
import { BarChart3, Play } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { usePreferences } from "../hooks/usePreferences";
import { t } from "../locales/translations";
import { api } from "../services/api";

export function EvaluationPage() {
  const { lang } = usePreferences();
  const [data, setData] = useState<any>(null);
  const [running, setRunning] = useState(false);

  const load = async () => {
    const res = await api.getEvaluationResults();
    setData(res);
  };

  useEffect(() => {
    load();
  }, []);

  const handleRun = async () => {
    setRunning(true);
    try {
      await api.runEvaluation("test");
      await load();
    } finally {
      setRunning(false);
    }
  };

  const benchmarks = data?.benchmarks || [];
  const crossLingual = data?.cross_lingual || [];
  const param2Cl = crossLingual.find((c: any) => c.mode === "cross_lingual_param2");
  const kwCl = crossLingual.find((c: any) => c.mode === "cross_lingual_keyword");
  const chartData = benchmarks
    .filter((b: any) => b.status === "completed")
    .map((b: any) => ({
      mode: b.mode,
      "Product Top-1": Math.round((b.metrics.product_top1_accuracy || 0) * 100),
      "Policy Recall@3": Math.round((b.metrics.policy_recall_at_3 || 0) * 100),
      "Exception Recall": Math.round((b.metrics.exception_recall || 0) * 100),
      "No-Match Acc": Math.round((b.metrics.no_match_accuracy || 0) * 100),
    }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{t(lang, "nav_evaluation")}</h1>
          <p className="text-sm text-slate-500">
            Measured benchmark results across keyword baseline, Param 2 semantic, and Param 2 exception-aware retrieval (96-query multilingual benchmark).
          </p>
        </div>
        <button
          onClick={handleRun}
          disabled={running}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-teal-600 text-white text-sm font-semibold hover:bg-teal-700 disabled:opacity-50"
        >
          <Play className="w-4 h-4" />
          {running ? "Running Benchmark..." : "Run Test Split Evaluation"}
        </button>
      </div>

      {benchmarks.length === 0 ? (
        <div className="card-elevated p-8 text-center space-y-3">
          <BarChart3 className="w-8 h-8 text-slate-400 mx-auto" />
          <p className="text-sm text-slate-600">No evaluation runs stored yet. Click "Run Test Split Evaluation" to measure performance.</p>
        </div>
      ) : (
        <>
          <div className="card-elevated overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-600 border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3">Mode</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Product Top-1</th>
                  <th className="px-4 py-3">Policy Recall@3</th>
                  <th className="px-4 py-3">MRR</th>
                  <th className="px-4 py-3">Exception Recall</th>
                  <th className="px-4 py-3">No-Match Acc</th>
                  <th className="px-4 py-3">Deadline Acc</th>
                  <th className="px-4 py-3">Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {benchmarks.map((b: any) => {
                  const m = b.metrics;
                  const fmt = (val: any) => (val === null || val === undefined ? "Pending Live API" : `${(val * 100).toFixed(1)}%`);
                  return (
                    <tr key={b.run_id}>
                      <td className="px-4 py-3 font-semibold text-slate-900">{b.mode}</td>
                      <td className="px-4 py-3">
                        <span
                          className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                            b.status === "completed" ? "bg-emerald-50 text-emerald-800" : "bg-amber-50 text-amber-800"
                          }`}
                        >
                          {b.status}
                        </span>
                      </td>
                      <td className="px-4 py-3">{fmt(m.product_top1_accuracy)}</td>
                      <td className="px-4 py-3">{fmt(m.policy_recall_at_3)}</td>
                      <td className="px-4 py-3">{m.mrr !== null ? m.mrr.toFixed(3) : "Pending Live API"}</td>
                      <td className="px-4 py-3">{fmt(m.exception_recall)}</td>
                      <td className="px-4 py-3">{fmt(m.no_match_accuracy)}</td>
                      <td className="px-4 py-3">{fmt(m.deadline_accuracy)}</td>
                      <td className="px-4 py-3">{m.avg_latency_ms !== null ? `${m.avg_latency_ms} ms` : "—"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {chartData.length > 0 && (
            <div className="card-elevated p-5 space-y-3">
              <h2 className="font-bold text-base text-slate-900">Measured Benchmark Accuracy (%)</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="mode" tick={{ fontSize: 12 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="Product Top-1" fill="#0D9488" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Policy Recall@3" fill="#0F172A" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Exception Recall" fill="#E11D48" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="No-Match Acc" fill="#D97706" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {param2Cl && (
            <div className="card-elevated p-5 space-y-4">
              <div>
                <h2 className="font-bold text-base text-slate-900">
                  Cross-Lingual Policy Retrieval Benchmark (5 Directions • {param2Cl.total_queries} Queries)
                </h2>
                <p className="text-xs text-slate-500">
                  Measures Param 2 cross-lingual policy retrieval across Hindi→English, Telugu→English, English→Hindi, Hindi→Telugu, and Telugu→Hindi.
                </p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-600 border-b border-slate-200">
                    <tr>
                      <th className="px-4 py-2.5">Direction</th>
                      <th className="px-4 py-2.5">Mode</th>
                      <th className="px-4 py-2.5">Recall@1</th>
                      <th className="px-4 py-2.5">Recall@3</th>
                      <th className="px-4 py-2.5">Recall@5</th>
                      <th className="px-4 py-2.5">Precision@1</th>
                      <th className="px-4 py-2.5">Precision@3</th>
                      <th className="px-4 py-2.5">MRR</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {kwCl && (
                      <tr className="bg-slate-50/60">
                        <td className="px-4 py-2.5 font-semibold">Overall (All 5)</td>
                        <td className="px-4 py-2.5 text-slate-600">keyword_baseline</td>
                        <td className="px-4 py-2.5">{(kwCl.metrics.recall_at_1 * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5">{(kwCl.metrics.recall_at_3 * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5">{(kwCl.metrics.recall_at_5 * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5">{(kwCl.metrics.precision_at_1 * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5">{(kwCl.metrics.precision_at_3 * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5">{kwCl.metrics.mrr.toFixed(3)}</td>
                      </tr>
                    )}
                    <tr className="bg-teal-50/40 font-semibold">
                      <td className="px-4 py-2.5">Overall (All 5)</td>
                      <td className="px-4 py-2.5 text-teal-800">param2_cross_lingual</td>
                      <td className="px-4 py-2.5">{(param2Cl.metrics.recall_at_1 * 100).toFixed(1)}%</td>
                      <td className="px-4 py-2.5">{(param2Cl.metrics.recall_at_3 * 100).toFixed(1)}%</td>
                      <td className="px-4 py-2.5">{(param2Cl.metrics.recall_at_5 * 100).toFixed(1)}%</td>
                      <td className="px-4 py-2.5">{(param2Cl.metrics.precision_at_1 * 100).toFixed(1)}%</td>
                      <td className="px-4 py-2.5">{(param2Cl.metrics.precision_at_3 * 100).toFixed(1)}%</td>
                      <td className="px-4 py-2.5">{param2Cl.metrics.mrr.toFixed(3)}</td>
                    </tr>
                    {Object.entries(param2Cl.per_language || {}).map(([dir, stats]: [string, any]) => (
                      <tr key={dir}>
                        <td className="px-4 py-2.5 font-mono text-xs">{dir}</td>
                        <td className="px-4 py-2.5 text-xs text-slate-600">param2_cross_lingual</td>
                        <td className="px-4 py-2.5">{(stats.recall_at_1 * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5">{(stats.recall_at_3 * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5">{(stats.recall_at_5 * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5">{(stats.precision_at_1 * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5">{(stats.precision_at_3 * 100).toFixed(1)}%</td>
                        <td className="px-4 py-2.5">{stats.mrr.toFixed(3)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
