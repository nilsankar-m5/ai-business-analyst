import { Button } from "@/components/ui";
import { EvidenceLink, MetricCards, Panel, PreviewPage, PreviewTable } from "@/components/preview/primitives";

export default function AiInsights() {
  return (
    <PreviewPage title="AI Insights">
      <Panel title="Executive summary">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <p className="max-w-3xl flex-1 basis-64 text-[13px] leading-[19px] text-muted">
            In this example, SLA attainment fell from 90% in April to 78% in May. North accounted for all 12 additional late orders. Review North’s queue before making staffing changes.
          </p>
          <div>
            <Button variant="primary" disabled>Refresh insights</Button>
            <p className="mt-2 text-xs text-muted">Insight generation is unavailable.</p>
          </div>
        </div>
      </Panel>
      <MetricCards metrics={[
        ["Performance", "−12 pp", "SLA change · E1"], ["Concentration", "12 orders", "Additional late orders at North · E2"],
        ["Data coverage", "200 orders", "Reviewed work-order view · E0"],
      ]} />
      <Panel title="Key findings" description="Each example finding links to its supporting preview.">
        <PreviewTable caption="Illustrative findings" columns={["Category", "Finding", "Evidence", "Business implication"]} rows={[
          ["Performance", "May closed with 22 late orders", <EvidenceLink key="E1" code="E1" full />, "Review service reliability"],
          ["Concentration", "North fell from 92% to 68%", <EvidenceLink key="E2" code="E2" full />, "Start investigation at North"],
          ["Data coverage", "Staffing hours are unavailable", <EvidenceLink key="E0" code="E0" full />, "Defer staffing conclusions"],
        ]} />
      </Panel>
    </PreviewPage>
  );
}
