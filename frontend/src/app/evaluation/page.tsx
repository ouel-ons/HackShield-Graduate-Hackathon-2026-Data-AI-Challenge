
"use client";

import { useEffect, useState } from "react";

const reports = [
  ["Official benchmark", "evaluation.json"],
  ["Additional synthetic benchmark", "holdout-evaluation.json"],
  ["Robustness tests", "perturbations.json"],
  ["Experimental vision model", "vision-evaluation.json"],
];

export default function EvaluationPage() {
  const [selected, setSelected] = useState("evaluation.json");
  const [data, setData] = useState<unknown>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();

    fetch(`/benchmarks/${selected}`, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("Report unavailable");
        return response.json();
      })
      .then(setData)
      .catch((err) => {
        if (err.name !== "AbortError") setError(String(err));
      });

    return () => controller.abort();
  }, [selected]);

  const report = data && typeof data === "object"
    ? data as Record<string, unknown> : {};

  const metrics = report.metrics && typeof report.metrics === "object"
    ? report.metrics as Record<string, unknown> : report;

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Evaluation Laboratory</h1>
      <p className="text-sm text-zinc-400">
        Reproducible benchmarks and experimental model performance.
      </p>

      <div className="flex flex-wrap gap-2">
        {reports.map(([name, file]) => (
          <button key={file}
            onClick={() => {
              setData(null);
              setError("");
              setSelected(file);
            }}
            className={`rounded-lg border px-4 py-3 text-sm ${
              selected === file ? "bg-indigo-500/15 text-indigo-300" : "text-zinc-400"
            }`}>
            {name}
          </button>
        ))}
      </div>

      <div className="rounded-lg border border-amber-400/20 bg-amber-400/5 p-4 text-sm text-amber-200">
        Synthetic results do not establish real-world accuracy.
        The vision model remains experimental.
      </div>

      {error && <p className="text-rose-400">{error}</p>}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {Object.entries(metrics)
          .filter(([, value]) => typeof value === "number")
          .map(([key, value]) => (
            <div key={key} className="glass-panel rounded-xl p-5">
              <p className="text-xs capitalize text-zinc-400">
                {key.replaceAll("_", " ")}
              </p>
              <p className="mt-3 text-2xl font-bold text-indigo-300">
                {Number(value).toFixed(3).replace(/\.?0+$/, "") || "0"}
              </p>
            </div>
          ))}
      </div>

      <section className="glass-panel rounded-xl p-6">
        <div className="mb-5 flex justify-between">
          <h2 className="font-semibold">Benchmark report</h2>
          <a href={`/benchmarks/${selected}`} download
            className="text-sm text-indigo-300">
            Download JSON
          </a>
        </div>
        <pre className="max-h-[650px] overflow-auto text-xs leading-6">
          {data ? JSON.stringify(data, null, 2) : "Loading report..."}
        </pre>
      </section>
    </div>
  );
}
