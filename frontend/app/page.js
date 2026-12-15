import { BookOpen, Database, FileText, Folder, Plug, Plus } from "lucide-react";
import SystemStatus from "@/components/system-status";
import { Button, Card, EmptyState, IconTile, PageHeading } from "@/components/ui";

const overview = [
  { label: "Datasets", icon: Database },
  { label: "Analysis Projects", icon: Folder },
  { label: "Generated Reports", icon: FileText },
  { label: "AI Connection Status", icon: Plug, value: "Setup pending" },
];

export default function Home() {
  return (
    <>
      <PageHeading
        title="Welcome to your workspace"
        description="Explore business data, uncover insights, and turn findings into decisions."
      >
        <Button href="/data-import" variant="primary" className="h-[42px] sm:w-[158px]">
          <Plus size={16} aria-hidden="true" />
          New Analysis
        </Button>
        <Button className="h-[42px] sm:w-[216px]" disabled title="Sample dataset access will be available in a later milestone">
          <BookOpen size={16} aria-hidden="true" className="text-link" />
          Explore Sample Dataset
        </Button>
      </PageHeading>

      <section aria-labelledby="overview-heading" className="mt-10">
        <h2 id="overview-heading" className="mb-4 text-lg leading-6 font-semibold">Workspace overview</h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {overview.map(({ label, icon, value }) => (
            <Card key={label} className="min-h-[114px] p-4">
              <p className="flex items-center gap-3 text-[13px] font-medium text-muted">
                <IconTile icon={icon} />
                {label}
              </p>
              <p className="mt-3 text-lg leading-6 font-semibold">{value ?? "Unavailable"}</p>
            </Card>
          ))}
        </div>
      </section>

      <div className="mt-6 grid gap-4 lg:grid-cols-[minmax(0,1.87fr)_minmax(0,1fr)]">
        <Card title="Recent Projects" className="min-h-64">
          <EmptyState icon={Folder} title="Project history is unavailable" description="Project history will appear here when project management is available." />
        </Card>
        <SystemStatus />
      </div>
    </>
  );
}
