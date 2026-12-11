
"use client";

import { useWorkspace } from "@/stores/workspace";

export function EngineStatus() {
  const connected = useWorkspace((s) => s.connected);
  const loading = useWorkspace((s) => s.loading);
  const initialize = useWorkspace((s) => s.initialize);

  return (
    <button
      onClick={() => void initialize()}
      disabled={loading}
      title="Refresh backend connection"
      className="flex items-center gap-2 rounded-full
                 border border-white/10 bg-white/[0.03]
                 px-3 py-1.5 text-xs"
    >
      <span
        className={`h-2 w-2 rounded-full ${
          loading
            ? "animate-pulse bg-amber-400"
            : connected
              ? "bg-emerald-400 shadow-[0_0_10px_#34d399]"
              : "bg-rose-400"
        }`}
      />

      <span className="text-zinc-400">
        {loading
          ? "Connecting"
          : connected
            ? "Engine online"
            : "Engine offline"}
      </span>
    </button>
  );
}
