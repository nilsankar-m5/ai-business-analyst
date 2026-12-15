import {
  ChartColumn, Database, FileText, GitBranch, House, MessageSquareText,
  Settings, ShieldCheck, Sparkles, TrendingUp, TriangleAlert, Upload,
} from "lucide-react";

export const navigation = [
  {
    title: "Workspace",
    links: [
      { href: "/", label: "Home", icon: House },
      { href: "/data-import", label: "Data Import", icon: Upload },
      { href: "/data-explorer", label: "Data Explorer", icon: Database },
      { href: "/data-quality", label: "Data Quality", icon: ShieldCheck },
      { href: "/analytics", label: "Analytics Studio", icon: ChartColumn },
    ],
  },
  {
    title: "Intelligence",
    links: [
      { href: "/ai-insights", label: "AI Insights", icon: Sparkles },
      { href: "/root-cause", label: "Root Cause", icon: GitBranch },
      { href: "/risks", label: "Risk Assessment", icon: TriangleAlert },
      { href: "/opportunities", label: "Opportunities", icon: TrendingUp },
      { href: "/consultant", label: "AI Consultant", icon: MessageSquareText },
    ],
  },
  {
    title: "Management",
    links: [
      { href: "/reports", label: "Reports", icon: FileText },
      { href: "/settings", label: "Settings", icon: Settings },
    ],
  },
];

export function getNavigationItem(pathname) {
  for (const { title, links } of navigation) {
    const item = links.find(({ href }) => href === pathname);
    if (item) return { ...item, group: title };
  }
  return null;
}
