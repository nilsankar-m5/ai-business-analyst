"use client";

import { BookOpen, Plus } from "lucide-react";
import SystemStatus from "@/components/system-status";
import { Button, PageHeading } from "@/components/ui";
import { RecentProjects, useHomeData, WorkspaceOverview } from "@/components/datasets/home-data";

export default function Home() {
  const resource = useHomeData();
  return (
    <>
      <PageHeading title="Welcome to your workspace"
        description="Explore business data, uncover insights, and turn findings into decisions.">
        <Button href="/data-import" variant="primary" className="h-[42px] sm:w-[158px]">
          <Plus size={16} aria-hidden="true" /> New Analysis
        </Button>
        <Button className="h-[42px] sm:w-[216px]" disabled title="Sample dataset access will be available in a later milestone">
          <BookOpen size={16} aria-hidden="true" className="text-link" /> Explore Sample Dataset
        </Button>
      </PageHeading>
      <WorkspaceOverview summary={resource.data} />
      <div className="mt-6 grid gap-4 lg:grid-cols-[minmax(0,1.87fr)_minmax(0,1fr)]">
        <RecentProjects resource={resource} />
        <SystemStatus />
      </div>
    </>
  );
}
