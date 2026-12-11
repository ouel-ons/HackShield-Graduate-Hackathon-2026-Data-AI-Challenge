
import {
  LayoutDashboard,
  FolderSearch,
  ShieldAlert,
  Network,
  Inbox,
  FlaskConical,
  Activity,
} from "lucide-react";

export const navigation = [
  {
    title: "WORKSPACE",
    items: [
      {
        label: "Command Center",
        href: "/",
        icon: LayoutDashboard,
      },
      {
        label: "Claims Workspace",
        href: "/claims",
        icon: FolderSearch,
      },
      {
        label: "Review Inbox",
        href: "/reviews",
        icon: Inbox,
      },
    ],
  },
  {
    title: "INTELLIGENCE",
    items: [
      {
        label: "Risk Intelligence",
        href: "/fraud",
        icon: ShieldAlert,
      },
      {
        label: "Evidence Graph",
        href: "/evidence",
        icon: Network,
      },
    ],
  },
  {
    title: "ENGINEERING",
    items: [
      {
        label: "Evaluation Lab",
        href: "/evaluation",
        icon: FlaskConical,
      },
      {
        label: "System Monitor",
        href: "/system",
        icon: Activity,
      },
    ],
  },
];
