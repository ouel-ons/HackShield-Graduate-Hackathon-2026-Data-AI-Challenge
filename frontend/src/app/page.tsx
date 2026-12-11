
"use client";

import Link from "next/link";
import { motion } from "motion/react";
import { LivePortfolio } from "@/components/charts/live-portfolio";
import {
  ArrowUpRight,
  ShieldCheck,
  Network,
  Fingerprint,
  FileSearch,
  Zap,
  Layers3,
} from "lucide-react";

import { Radar } from "@/components/shared/radar";

const capabilities = [
  {
    title: "Multimodal extraction",
    description: "Structured evidence from claim forms, documents and images.",
    icon: Layers3,
    color: "text-indigo-400",
    background: "bg-indigo-500/10",
  },
  {
    title: "Evidence-grounded decisions",
    description: "Traceable recommendations backed by validated evidence.",
    icon: ShieldCheck,
    color: "text-emerald-400",
    background: "bg-emerald-500/10",
  },
  {
    title: "Explainable risk",
    description: "Transparent risk indicators with supporting evidence.",
    icon: Fingerprint,
    color: "text-amber-400",
    background: "bg-amber-500/10",
  },
  {
    title: "Contract intelligence",
    description: "Relevant policy clauses retrieved using lexical search.",
    icon: FileSearch,
    color: "text-sky-400",
    background: "bg-sky-500/10",
  },
];

export default function CommandCenter() {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="space-y-7"
    >
      <section className="relative overflow-hidden rounded-2xl
                          border border-indigo-400/15
                          bg-gradient-to-br from-[#1b2040]
                          via-[#131626] to-[#10111a]">

        <div className="grid-background absolute inset-0 opacity-60" />

        <div className="relative flex items-center justify-between
                        gap-8 px-7 py-10 lg:px-10">

          <div className="max-w-2xl">
            <div className="mb-5 inline-flex items-center gap-2
                            rounded-full border border-indigo-400/20
                            bg-indigo-400/10 px-3 py-1.5">

              <Zap size={12} className="text-indigo-300" />

              <span className="text-[10px] font-semibold
                               tracking-[0.15em] text-indigo-200">
                EVIDENCE-DRIVEN INTELLIGENCE
              </span>
            </div>

            <h1 className="text-3xl font-bold leading-tight
                           tracking-tight sm:text-4xl lg:text-5xl">
              Every claim.
              <br />
              <span className="gradient-text">
                Every signal.
              </span>
            </h1>

            <p className="mt-5 max-w-lg text-sm leading-7
                          text-zinc-400">
              Transform complex insurance dossiers into transparent,
              traceable and evidence-grounded decisions.
            </p>

            <div className="mt-7 flex flex-wrap gap-3">
              <Link
                href="/claims"
                className="inline-flex items-center gap-2
                           rounded-lg bg-indigo-400 px-5 py-3
                           text-sm font-semibold text-[#10111a]
                           transition hover:bg-indigo-300"
              >
                Open workspace
                <ArrowUpRight size={16} />
              </Link>

              <Link
                href="/system"
                className="inline-flex items-center gap-2
                           rounded-lg border border-white/10
                           bg-white/5 px-5 py-3 text-sm
                           text-zinc-300 transition hover:bg-white/10"
              >
                Explore architecture
              </Link>
            </div>
          </div>

          <div className="hidden xl:block">
            <Radar />
          </div>
        </div>
      </section>

      <section>
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold">
              Intelligence modules
            </h2>

            <p className="mt-1 text-xs text-zinc-500">
              The capabilities powering VeriClaim.
            </p>
          </div>

          <Network size={20} className="text-zinc-600" />
        </div>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {capabilities.map((item, index) => (
            <motion.div
              key={item.title}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{
                duration: 0.3,
                delay: index * 0.08,
              }}
              className="glass-panel rounded-xl p-5
                         transition-colors hover:border-indigo-400/25"
            >
              <div className={`mb-5 flex h-10 w-10 items-center
                               justify-center rounded-lg
                               ${item.background}`}>
                <item.icon
                  size={20}
                  className={item.color}
                  strokeWidth={1.7}
                />
              </div>

              <h3 className="text-sm font-semibold">
                {item.title}
              </h3>

              <p className="mt-2 text-xs leading-6 text-zinc-500">
                {item.description}
              </p>
            </motion.div>
          ))}
        </div>
      </section>

      <LivePortfolio />
    </motion.div>
  );
}
