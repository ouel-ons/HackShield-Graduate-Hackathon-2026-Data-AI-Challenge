
import { ShieldCheck } from "lucide-react";

export function Logo() {
  return (
    <div className="flex items-center gap-3">
      <div className="relative flex h-11 w-11 shrink-0 items-center
                      justify-center rounded-xl border
                      border-indigo-400/20 bg-indigo-500/10
                      shadow-[0_0_24px_#818cf820]">
        <ShieldCheck
          size={25}
          strokeWidth={1.6}
          className="text-indigo-300"
        />
      </div>

      <div>
        <div className="text-xl font-bold tracking-tight">
          veri<span className="text-indigo-400">claim.</span>
        </div>

        <div className="text-[8px] font-medium tracking-[0.23em]
                        text-zinc-500">
          INTELLIGENCE STUDIO
        </div>
      </div>
    </div>
  );
}
