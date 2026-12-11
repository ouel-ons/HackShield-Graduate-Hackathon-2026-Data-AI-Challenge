
"use client";

import {
  Activity,
  ShieldCheck,
  FolderSearch,
  Clock3,
  Play,
  LoaderCircle,
} from "lucide-react";

import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";

import { useWorkspace } from "@/stores/workspace";

export function LivePortfolio() {
  const {
    claims,
    results,
    connected,
    analyzing,
    analyzeAll,
    error,
  } = useWorkspace();

  const items = Object.values(results);

  const automatic = items.filter(
    (r) => r.decision?.route === "automatic",
  ).length;

  const human = items.filter(
    (r) => r.decision?.route === "human_review",
  ).length;

  const fraud = items.filter(
    (r) => r.decision?.route === "fraud_review",
  ).length;

  const failed = items.filter((r) => !r.decision).length;

  const latency = items.length
    ? items.reduce((sum, r) => sum + r.total_time_ms, 0)
      / items.length
    : 0;

  const metrics = [
    {
      label: "Processed claims",
      value: items.length,
      icon: FolderSearch,
      color: "text-indigo-400",
    },
    {
      label: "Automatic decisions",
      value: automatic,
      icon: ShieldCheck,
      color: "text-emerald-400",
    },
    {
      label: "Specialist reviews",
      value: human + fraud,
      icon: Activity,
      color: "text-amber-400",
    },
    {
      label: "Mean latency",
      value: items.length ? `${latency.toFixed(2)} ms` : "—",
      icon: Clock3,
      color: "text-sky-400",
    },
  ];

  const routes = [
    { name: "Automatic", value: automatic, color: "#818cf8" },
    { name: "Human review", value: human, color: "#fbbf24" },
    { name: "Fraud review", value: fraud, color: "#fb7185" },
    { name: "Failed", value: failed, color: "#64748b" },
  ];

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold">
            Live intelligence
          </h2>
          <p className="mt-1 text-xs text-zinc-500">
            {claims.length} registered claims · Synthetic dataset
          </p>
        </div>

        <button
          onClick={() => void analyzeAll()}
          disabled={!connected || analyzing}
          className="flex items-center gap-2 rounded-lg
                     bg-indigo-400 px-4 py-2.5 text-sm
                     font-semibold text-black
                     hover:bg-indigo-300 disabled:opacity-40"
        >
          {analyzing
            ? <LoaderCircle size={16} className="animate-spin" />
            : <Play size={16} />}
          {analyzing ? "Analyzing..." : "Analyze portfolio"}
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/20
                        bg-rose-500/10 p-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map((metric) => (
          <div
            key={metric.label}
            className="glass-panel rounded-xl p-5"
          >
            <div className="flex justify-between">
              <span className="text-xs text-zinc-400">
                {metric.label}
              </span>
              <metric.icon size={17} className={metric.color} />
            </div>
            <div className="mt-4 text-3xl font-bold tracking-tight">
              {metric.value}
            </div>
          </div>
        ))}
      </div>

      {items.length === 0 ? (
        <div className="glass-panel rounded-xl p-10
                        text-center text-sm text-zinc-500">
          Run portfolio analysis to populate live analytics.
        </div>
      ) : (
        <>
          <div className="grid gap-4 xl:grid-cols-2">
            <div className="glass-panel rounded-xl p-5">
              <h3 className="text-sm font-semibold">
                Decision routing
              </h3>

              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={routes.filter((r) => r.value > 0)}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={65}
                      outerRadius={95}
                      paddingAngle={4}
                      stroke="none"
                    >
                      {routes.filter((r) => r.value > 0).map((r) => (
                        <Cell key={r.name} fill={r.color} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        background: "#151620",
                        border: "1px solid #252633",
                        borderRadius: 8,
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>

              <div className="grid grid-cols-2 gap-3">
                {routes.map((r) => (
                  <div key={r.name}
                       className="flex items-center gap-2 text-xs">
                    <span
                      className="h-2 w-2 rounded-full"
                      style={{ background: r.color }}
                    />
                    <span className="text-zinc-400">{r.name}</span>
                    <span className="ml-auto">{r.value}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="glass-panel rounded-xl p-5">
              <h3 className="text-sm font-semibold">
                Processing latency
              </h3>

              <div className="mt-5 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={items}>
                    <CartesianGrid
                      stroke="#252633"
                      vertical={false}
                      strokeDasharray="3 3"
                    />
                    <XAxis
                      dataKey="claim_id"
                      tick={{ fill: "#9293a5", fontSize: 10 }}
                      tickFormatter={(id) => id.split("-").pop()}
                    />
                    <YAxis
                      unit=" ms"
                      tick={{ fill: "#9293a5", fontSize: 10 }}
                    />
                    <Tooltip
                      contentStyle={{
                        background: "#151620",
                        border: "1px solid #252633",
                        borderRadius: 8,
                      }}
                    />
                    <Bar
                      dataKey="total_time_ms"
                      name="Latency (ms)"
                      fill="#818cf8"
                      radius={[5, 5, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="glass-panel overflow-hidden rounded-xl">
            <h3 className="border-b border-white/5 p-5
                           text-sm font-semibold">
              Processed claims
            </h3>

            <div className="overflow-x-auto">
              <table className="w-full whitespace-nowrap text-left text-sm">
                <thead className="bg-white/[0.02] text-xs text-zinc-500">
                  <tr>
                    {["Claim", "Coverage", "Route", "Risk", "Latency"].map(
                      (name) => <th key={name} className="p-4">{name}</th>,
                    )}
                  </tr>
                </thead>

                <tbody>
                  {items.map((item) => (
                    <tr key={item.claim_id}
                        className="border-t border-white/5 hover:bg-white/[0.02]">
                      <td className="p-4 font-mono text-xs text-indigo-300">
                        {item.claim_id}
                      </td>
                      <td className="p-4 capitalize">
                        {item.decision?.coverage_decision.replaceAll("_", " ")
                          ?? "Failed"}
                      </td>
                      <td className="p-4 capitalize text-zinc-400">
                        {item.decision?.route.replaceAll("_", " ") ?? "Failed"}
                      </td>
                      <td className={`p-4 capitalize ${
                        item.decision?.fraud_risk === "high"
                          ? "text-rose-400"
                          : item.decision?.fraud_risk === "low"
                            ? "text-emerald-400"
                            : "text-amber-400"
                      }`}>
                        {item.decision?.fraud_risk ?? "Unknown"}
                      </td>
                      <td className="p-4 text-zinc-400">
                        {item.total_time_ms.toFixed(2)} ms
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
