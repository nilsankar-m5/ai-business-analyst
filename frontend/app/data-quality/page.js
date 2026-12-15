import { Button, StatusIndicator } from "@/components/ui";
import { Detail, MetricCards, Panel, PreviewPage, PreviewTable } from "@/components/preview/primitives";
import { PreviewDialog } from "@/components/preview/interaction";
import { qualityIssues } from "@/lib/service-operations-preview";

const metrics = [
  ["Missing values", 8, "Service type"], ["Duplicate records", 4, "Exact repeat rows"],
  ["Invalid values", 3, "Hours"], ["Type inconsistencies", 3, "Same Hours cells"],
  ["Potential outliers", 2, "Hours · retain for review"],
];
const transformation = [["Work-order rows", 204, 200], ["Exact repeat rows", 4, 0]];

function TransformationTable() {
  return <PreviewTable caption="Illustrative transformation" columns={["Transformation preview", "Before", "After"]} rows={transformation} />;
}

export default function DataQuality() {
  return (
    <PreviewPage title="Data Quality">
      <MetricCards metrics={metrics} className="grid-cols-2 xl:grid-cols-5" />
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        <Panel id="dataset-evidence" title="Column issues" description="E0 · Example workbook, 204 raw rows. The same cells may appear in more than one issue category.">
          <PreviewTable caption="Illustrative column issues" columns={["Column", "Indicator", "Count"]} rows={qualityIssues} />
          <div className="mt-6"><Detail title="Selected issue · Exact duplicate rows">Compare repeated rows by work order ID and all field values before removing copies.</Detail></div>
        </Panel>
        <Panel title="Review proposed transformation" description="Example action · remove four exact repeat rows in a derived copy.">
          <StatusIndicator tone="warning">Confirmation unavailable in preview</StatusIndicator>
          <div className="my-4"><TransformationTable /></div>
          <div className="space-y-4">
            <Detail title="Other suggested actions">Label missing service types as Unknown. Review invalid hours and retain flagged outliers until validated.</Detail>
            <Detail title="Original data preserved">An approved operation would create a derived version and preserve the original.</Detail>
          </div>
          <div className="mt-5 flex flex-wrap gap-3">
            <PreviewDialog title="Preview duplicate removal" trigger="Preview changes">
              <TransformationTable />
              <p className="text-[13px] text-muted">Illustrative preview. No files or records were changed.</p>
            </PreviewDialog>
            <Button variant="primary" disabled>Confirm and create copy</Button>
          </div>
        </Panel>
      </div>
    </PreviewPage>
  );
}
