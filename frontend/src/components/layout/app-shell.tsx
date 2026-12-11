
"use client";

import { useState, type ReactNode } from "react";

import { Sidebar } from "./sidebar";
import { Header } from "./header";
import { CommandPalette } from "./command-palette";

import {
  Sheet,
  SheetContent,
  SheetTitle,
} from "@/components/ui/sheet";

import { Toaster } from "sonner";

export function AppShell({
  children,
}: {
  children: ReactNode;
}) {
  const [searchOpen, setSearchOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen bg-background">
      <div className="fixed inset-y-0 left-0 z-40 hidden md:block">
        <Sidebar onSearch={() => setSearchOpen(true)} />
      </div>

      <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
        <SheetContent
          side="left"
          className="w-[252px] border-0 p-0"
        >
          <SheetTitle className="sr-only">
            Workspace navigation
          </SheetTitle>

          <Sidebar
            onSearch={() => {
              setMobileOpen(false);
              setSearchOpen(true);
            }}
            onNavigate={() => setMobileOpen(false)}
          />
        </SheetContent>
      </Sheet>

      <div className="min-h-screen md:ml-[252px]">
        <Header
          onSearch={() => setSearchOpen(true)}
          onMenu={() => setMobileOpen(true)}
        />

        <main className="mx-auto max-w-[1800px] p-4 md:p-7">
          {children}
        </main>
      </div>

      <CommandPalette
        open={searchOpen}
        setOpen={setSearchOpen}
      />

      <Toaster
        theme="dark"
        position="bottom-right"
        richColors
      />
    </div>
  );
}
