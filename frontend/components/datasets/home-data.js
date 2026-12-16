"use client";

import { Database, FileText, Folder, Plug } from "lucide-react";
import { connectionLabel, useAiConnection } from "@/components/ai-state";
import { Card, EmptyState, IconTile } from "@/components/ui";
import { ResourceState } from "./workspace-controls";
import { useResource } from "@/hooks/use-workspace-request";

export function useHomeData() {
  return useResource("/home/summary");
}

export function WorkspaceOverview({ summary }) {
  const { status, error } = useAiConnection();
  const cards = [
    ["Datasets", Database, summary?.dataset_count],
    ["Analysis Projects", Folder, summary?.project_count],
    ["Generated Reports", FileText, "Unavailable"],
    ["AI Connection Status", Plug, connectionLabel(status, error)],
  ];
  return <section aria-labelledby="overview-heading" className="mt-10">
    <h2 id="overview-heading" className="mb-4 text-lg leading-6 font-semibold">Workspace overview</h2>
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {cards.map(([label, icon, value]) => <Card key={label} className="min-h-[114px] p-4">
        <p className="flex items-center gap-3 text-[13px] font-medium text-muted"><IconTile icon={icon} />{label}</p>
        <p className="mt-3 text-lg leading-6 font-semibold" aria-label={label + " count"}>{value ?? "—"}</p>
      </Card>)}
    </div>
  </section>;
}

export function RecentProjects({ resource }) {
  return <Card title="Recent Projects" className="min-h-64">
    <div className="px-5 py-3">
      <ResourceState resource={resource} />
      {resource.data?.recent_projects.length === 0 && <EmptyState icon={Folder} title="No projects yet"
        description="Create a project in Data Import to begin." />}
      <ul className="divide-y divide-outline">
        {resource.data?.recent_projects.map(project => <li key={project.id} className="py-3 text-[13px] text-foreground">
          {project.name}
        </li>)}
      </ul>
    </div>
  </Card>;
}
