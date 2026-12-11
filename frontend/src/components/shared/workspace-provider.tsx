
"use client";

import { useEffect, type ReactNode } from "react";
import { useWorkspace } from "@/stores/workspace";

export function WorkspaceProvider({
  children,
}: {
  children: ReactNode;
}) {
  const initialize = useWorkspace((s) => s.initialize);
  const checkHealth = useWorkspace((s) => s.checkHealth);

  useEffect(() => {
    void initialize();

    const interval = setInterval(() => {
      void checkHealth();
    }, 15000);

    return () => clearInterval(interval);
  }, [initialize, checkHealth]);

  return <>{children}</>;
}
