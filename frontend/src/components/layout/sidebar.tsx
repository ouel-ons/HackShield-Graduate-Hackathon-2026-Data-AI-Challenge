
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "motion/react";
import {
  ChevronDown,
  Search,
  Layers3,
} from "lucide-react";

import { navigation } from "@/lib/navigation";
import { Logo } from "@/components/shared/logo";
import { cn } from "@/lib/utils";

interface SidebarProps {
  onSearch: () => void;
  onNavigate?: () => void;
}

export function Sidebar({
  onSearch,
  onNavigate,
}: SidebarProps) {
  const pathname = usePathname();

  return (
    <aside className="flex h-full w-[252px] shrink-0 flex-col
                      border-r border-white/[0.06] bg-[#0e0f16]">

      <div className="px-5 pb-6 pt-7">
        <Logo />
      </div>

      <div className="px-4">
        <button
          onClick={onSearch}
          className="flex w-full items-center gap-3 rounded-lg
                     border border-white/[0.07] bg-white/[0.025]
                     px-3 py-2.5 text-sm text-zinc-500
                     transition hover:border-indigo-400/30"
        >
          <Search size={15} />
          <span>Quick search</span>

          <kbd className="ml-auto rounded border border-white/10
                          px-1.5 py-0.5 text-[10px]">
            Ctrl K
          </kbd>
        </button>
      </div>

      <nav className="mt-7 flex-1 space-y-7 overflow-y-auto px-3">
        {navigation.map((group) => (
          <div key={group.title}>
            <p className="mb-2 px-3 text-[10px] font-semibold
                          tracking-[0.18em] text-zinc-600">
              {group.title}
            </p>

            <div className="space-y-1">
              {group.items.map((item) => {
                const active =
                  item.href === "/"
                    ? pathname === "/"
                    : pathname.startsWith(item.href);

                const Icon = item.icon;

                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={onNavigate}
                    aria-current={active ? "page" : undefined}
                    className={cn(
                      "relative flex items-center gap-3 rounded-lg",
                      "px-3 py-2.5 text-[13px] font-medium",
                      "transition-colors duration-200",
                      active
                        ? "text-indigo-200"
                        : "text-zinc-400 hover:bg-white/5 hover:text-white"
                    )}
                  >
                    {active && (
                      <motion.div
                        layoutId="active-navigation"
                        className="absolute inset-0 rounded-lg
                                   border border-indigo-400/10
                                   bg-indigo-500/10"
                        transition={{
                          type: "spring",
                          stiffness: 350,
                          damping: 30,
                        }}
                      />
                    )}

                    {active && (
                      <span className="absolute left-0 h-5 w-[2px]
                                       rounded-full bg-indigo-400" />
                    )}

                    <Icon
                      size={17}
                      strokeWidth={1.7}
                      className="relative z-10"
                    />

                    <span className="relative z-10">
                      {item.label}
                    </span>
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      <div className="m-4 rounded-xl border border-indigo-400/10
                      bg-indigo-500/[0.04] p-3">
        <div className="flex items-center gap-2">
          <Layers3 size={15} className="text-indigo-400" />
          <span className="text-xs font-semibold text-indigo-200">
            Research environment
          </span>
        </div>

        <p className="mt-2 text-[11px] leading-relaxed text-zinc-500">
          Synthetic datasets. Evidence-grounded decisions.
        </p>
      </div>

      <div className="flex items-center gap-3 border-t
                      border-white/[0.06] p-4">
        <div className="flex h-9 w-9 items-center justify-center
                        rounded-lg bg-indigo-500/15 text-xs
                        font-bold text-indigo-300">
          DC
        </div>

        <div className="flex-1">
          <p className="text-xs font-semibold">DeepCore</p>
          <p className="mt-1 text-[10px] text-zinc-500">
            HackShield 2026
          </p>
        </div>

        <ChevronDown size={14} className="text-zinc-600" />
      </div>
    </aside>
  );
}
