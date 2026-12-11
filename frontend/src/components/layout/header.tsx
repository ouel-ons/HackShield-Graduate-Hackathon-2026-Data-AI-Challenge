
"use client";

import { EngineStatus } from "@/components/shared/engine-status";
import { usePathname } from "next/navigation";
import {
  ChevronRight,
  Menu,
  Search,
  Radio,
} from "lucide-react";

import { navigation } from "@/lib/navigation";

interface HeaderProps {
  onSearch: () => void;
  onMenu: () => void;
}

export function Header({
  onSearch,
  onMenu,
}: HeaderProps) {
  const pathname = usePathname();

  const current = navigation
    .flatMap((group) => group.items)
    .find((item) => item.href === pathname);

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center
                       justify-between border-b border-white/[0.06]
                       bg-[#09090f]/85 px-4 backdrop-blur-xl
                       md:px-7">

      <div className="flex items-center gap-3 text-sm">
        <button
          onClick={onMenu}
          aria-label="Open navigation"
          className="text-zinc-400 md:hidden"
        >
          <Menu size={20} />
        </button>

        <span className="hidden text-zinc-500 sm:inline">
          Workspace
        </span>

        <ChevronRight
          size={14}
          className="hidden text-zinc-700 sm:inline"
        />

        <span className="font-medium text-zinc-200">
          {current?.label ?? "Investigation"}
        </span>
      </div>

      <div className="flex items-center gap-4">
        <div className="hidden items-center gap-2 rounded-full
                        border border-white/10 bg-white/[0.03]
                        px-3 py-1.5 sm:flex">
          <Radio size={12} className="text-zinc-500" />
          <span className="text-[11px] text-zinc-400">
            Local workspace
          </span>
        </div>

        <button
          onClick={onSearch}
          aria-label="Search workspace"
          className="rounded-lg p-2 text-zinc-400
                     transition hover:bg-white/5 hover:text-white"
        >
          <Search size={18} />
        </button>

        <div className="h-7 w-px bg-white/[0.07]" />

        <div className="flex h-8 w-8 items-center justify-center
                        rounded-full border border-indigo-400/20
                        bg-indigo-500/10 text-[10px]
                        font-bold text-indigo-300">
          DC
        </div>
      </div>
    </header>
  );
}
