
"use client";

import { motion } from "motion/react";
import { ArrowDown, Layers3 } from "lucide-react";
import { EngineStatus } from "@/components/shared/engine-status";

const stages = [
  ["01", "Claim ingestion", "Validation and normalization"],
  ["02", "Orchestration", "Form, document and image extraction"],
  ["03", "Contract intelligence", "BM25 retrieval and policy matching"],
  ["04", "Risk & consistency", "Explainable signals and contradiction checks"],
  ["05", "EvidenceStore", "Structured and schema-validated evidence"],
  ["06", "Blind arbiter", "Evidence-grounded decision and citation validation"],
  ["07", "Decision routing", "Automatic, human review or fraud review"],
];

export default function SystemPage() {
  return (
    <div className="space-y-6">
      <div className="flex justify-between">
        <h1 className="text-3xl font-bold">System Monitor</h1>
        <EngineStatus />
      </div>

      <div className="grid-background glass-panel rounded-2xl p-8">
        <div className="mx-auto max-w-xl">
          {stages.map(([number, title, description], i) => (
            <motion.div key={number}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.08 }}>
              <div className="flex items-center gap-4 rounded-xl border border-indigo-400/20 bg-[#151620] p-5">
                <Layers3 size={24} className="text-indigo-400" />
                <div className="flex-1">
                  <p className="font-semibold">{title}</p>
                  <p className="mt-1 text-xs text-zinc-400">{description}</p>
                </div>
                <span className="font-mono text-indigo-400">{number}</span>
              </div>

              {i < stages.length - 1 && (
                <ArrowDown className="mx-auto my-3 text-indigo-400/50" />
              )}
            </motion.div>
          ))}
        </div>
      </div>

      <p className="text-xs text-zinc-500">
        Architecture visualization. Connection status is live;
        stage animations are illustrative.
      </p>
    </div>
  );
}
