import { Plug } from "lucide-react";
import { getNavigationItem } from "@/lib/navigation";
import { Badge, Card, EmptyState, PageHeading } from "./ui";

export default function ModulePlaceholder({ path, aiConnection = false }) {
  const { label, icon } = getNavigationItem(path);

  return (
    <>
      <PageHeading title={label} />
      <Card className="mt-6">
        <EmptyState icon={icon} title={`${label} is not available yet`} description="This page is available for navigation review." />
      </Card>
      {aiConnection && (
        <section id="ai-connection" tabIndex={-1} className="mt-4 scroll-mt-4 rounded-[10px] border border-outline bg-panel p-5">
          <div className="flex flex-wrap items-center gap-3">
            <Plug size={18} aria-hidden="true" className="text-link" />
            <h2 className="text-lg font-semibold">AI Connection</h2>
            <Badge>Setup pending</Badge>
          </div>
          <p className="mt-2 text-[13px] text-muted">Provider configuration will be available in a later milestone.</p>
        </section>
      )}
    </>
  );
}
