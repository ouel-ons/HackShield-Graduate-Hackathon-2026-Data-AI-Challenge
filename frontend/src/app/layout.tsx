
import type { Metadata } from "next";

import { WorkspaceProvider } from "@/components/shared/workspace-provider";

import { AppShell } from "@/components/layout/app-shell";

import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "VeriClaim — Intelligence Studio",
    template: "%s | VeriClaim",
  },
  description:
    "Evidence-grounded insurance intelligence platform by DeepCore.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body>
        <WorkspaceProvider>
          <AppShell>{children}</AppShell>
        </WorkspaceProvider>
      </body>
    </html>
  );
}
