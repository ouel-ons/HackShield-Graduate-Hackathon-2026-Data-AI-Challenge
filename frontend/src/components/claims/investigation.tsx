
"use client";

import { useState } from "react";
import { ShieldAlert, FileSearch, Clock3 } from "lucide-react";
import { useWorkspace } from "@/stores/workspace";

export function Investigation({
  mode = "claims",
}: {
  mode?: "claims" | "fraud" | "reviews";
}) {
  const { claims, results, analyzing, connected, analyzeClaim, analyzeAll } =
    useWorkspace();

  const [selected, setSelected] = useState("");

  const available = claims.filter((claim) => {
    const result = results[claim.claim_id];

    if (mode === "reviews")
      return result && (!result.decision || result.decision.needs_human_review);

    if (mode === "fraud")
      return result?.decision?.route === "fraud_review";

    return true;
  });

  const id = available.some((c) => c.claim_id === selected)
    ? selected
    : available[0]?.claim_id ?? "";

  const result = results[id];
  const decision = result?.decision;
  const evidence = result?.evidence_store?.evidences ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs tracking-widest text-indigo-400">
            INTELLIGENCE WORKSPACE
          </p>
          <h1 className="mt-2 text-3xl font-bold">
            {mode === "fraud" ? "Risk Intelligence"
              : mode === "reviews" ? "Review Inbox"
              : "Claim Investigation"}
          </h1>
        </div>
        <button
          disabled={!connected || analyzing}
          onClick={() => void analyzeAll()}
          className="rounded-lg bg-indigo-400 px-4 py-3 text-sm font-bold text-black disabled:opacity-40"
        >
          {analyzing ? "Analyzing..." : "Analyze portfolio"}
        </button>
      </div>

      <div className="grid gap-5 lg:grid-cols-[260px_1fr]">
        <aside className="glass-panel space-y-2 rounded-xl p-4">
          <h2 className="mb-4 text-xs uppercase tracking-widest text-zinc-500">
            Cases · {available.length}
          </h2>

          {available.map((claim) => (
            <button
              key={claim.claim_id}
              onClick={() => setSelected(claim.claim_id)}
              className={`w-full rounded-lg border p-3 text-left text-sm ${
                id === claim.claim_id
                  ? "border-indigo-400/30 bg-indigo-500/10"
                  : "border-transparent hover:bg-white/5"
              }`}
            >
              <p className="font-mono">{claim.claim_id}</p>
              <p className="mt-1 text-xs capitalize text-zinc-500">
                {results[claim.claim_id]?.decision?.route.replaceAll("_", " ")
                  ?? "Awaiting analysis"}
              </p>
            </button>
          ))}

          {!available.length && (
            <p className="text-sm text-zinc-500">
              No matching cases. Run portfolio analysis.
            </p>
          )}
        </aside>

        <div className="min-w-0 space-y-5">
          {id && (
            <section className="glass-panel rounded-xl p-6">
              <div className="flex flex-wrap justify-between gap-3">
                <h2 className="font-mono text-xl text-indigo-300">{id}</h2>
                <button
                  disabled={!connected || analyzing}
                  onClick={() => void analyzeClaim(id)}
                  className="rounded-lg border border-indigo-400/30 px-4 py-2 text-sm text-indigo-300 disabled:opacity-40"
                >
                  Run investigation
                </button>
              </div>

              {decision && (
                <>
                  <div className="mt-6 grid gap-3 sm:grid-cols-3">
                    {[
                      ["Coverage", decision.coverage_decision],
                      ["Route", decision.route],
                      ["Eligible amount", decision.eligible_amount_eur === null
                        ? "—" : `€${decision.eligible_amount_eur.toLocaleString()}`],
                    ].map(([label, value]) => (
                      <div key={label} className="rounded-lg bg-white/5 p-4">
                        <p className="text-xs text-zinc-500">{label}</p>
                        <p className="mt-2 font-semibold capitalize">
                          {value.replaceAll("_", " ")}
                        </p>
                      </div>
                    ))}
                  </div>
                  <p className="mt-5 text-sm leading-7 text-zinc-400">
                    {decision.explanation}
                  </p>
                </>
              )}
            </section>
          )}

          {result && (
            <>
              <section className="glass-panel rounded-xl p-6">
                <h2 className="flex items-center gap-2 font-semibold">
                  <ShieldAlert className="text-amber-400" size={19} />
                  Risk assessment
                </h2>

                <div className="my-5 flex items-end justify-between">
                  <span className="text-4xl font-bold">
                    {decision?.fraud_score.toFixed(2) ?? "—"}
                  </span>
                  <span className="capitalize text-zinc-400">
                    {decision?.fraud_risk ?? "Unknown"}
                  </span>
                </div>

                <div className="h-2 overflow-hidden rounded-full bg-white/10">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-indigo-400 to-rose-400 transition-all"
                    style={{ width: `${(decision?.fraud_score ?? 0) * 100}%` }}
                  />
                </div>

                <p className="mt-3 text-xs text-zinc-500">
                  Heuristic risk score, not a probability or proof of fraud.
                </p>

                {result.fraud_trace?.map((signal) => (
                  <details key={signal.code}
                    className="mt-4 rounded-lg border border-rose-400/15 p-4">
                    <summary className="cursor-pointer text-sm text-rose-300">
                      {signal.code.replaceAll("_", " ")} · +{signal.weight}
                    </summary>
                    <p className="mt-3 text-sm">{signal.description}</p>
                    {signal.evidence_ids.map((ref) => (
                      <p key={ref} className="mt-2 text-xs text-zinc-400">
                        {ref}: {evidence.find((e) => e.evidence_id === ref)?.claim}
                      </p>
                    ))}
                  </details>
                ))}
              </section>

              <section className="glass-panel rounded-xl p-6">
                <h2 className="mb-5 flex items-center gap-2 font-semibold">
                  <FileSearch size={19} className="text-indigo-400" />
                  Evidence & citations
                </h2>

                {evidence.map((item) => (
                  <details key={item.evidence_id}
                    className="mb-2 rounded-lg border border-white/5 p-4">
                    <summary className="cursor-pointer text-sm">
                      <span className="mr-3 uppercase text-indigo-400">
                        {item.source_type}
                      </span>
                      {item.claim}
                    </summary>
                    <p className="mt-3 break-all font-mono text-xs text-zinc-500">
                      {item.evidence_id} · {item.source_ref}
                    </p>
                    <p className="mt-2 text-xs">
                      Extraction confidence: {item.confidence}
                    </p>
                    <pre className="mt-3 overflow-auto rounded-lg bg-black/30 p-3 text-xs">
                      {JSON.stringify(item.attributes, null, 2)}
                    </pre>
                  </details>
                ))}

                {decision?.citations.map((citation, index) => (
                  <div key={index} className="mt-3 border-l-2 border-indigo-400/40 pl-3 text-sm">
                    <p className="text-indigo-300">
                      {citation.clause_id ?? citation.evidence_id}
                    </p>
                    <p className="text-zinc-400">{citation.explanation}</p>
                  </div>
                ))}
              </section>

              <section className="glass-panel rounded-xl p-6">
                <h2 className="mb-4 flex items-center gap-2 font-semibold">
                  <Clock3 size={19} className="text-sky-400" />
                  Execution diagnostics
                </h2>

                {Object.entries(result.timings_ms).map(([stage, ms]) => (
                  <div key={stage} className="flex justify-between border-b border-white/5 py-3 text-sm">
                    <span className="capitalize text-zinc-400">
                      {stage.replaceAll("_", " ")}
                    </span>
                    <span>{ms.toFixed(2)} ms</span>
                  </div>
                ))}

                {result.issues.map((issue, i) => (
                  <p key={i} className="mt-3 text-sm text-amber-400">
                    {issue.code}: {issue.message}
                  </p>
                ))}
              </section>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
