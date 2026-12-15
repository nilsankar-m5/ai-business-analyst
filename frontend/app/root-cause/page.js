import { Expandable, PreviewSelect } from "@/components/preview/interaction";
import { Detail, EvidenceLink, Panel, PreviewPage } from "@/components/preview/primitives";

export default function RootCause() {
  return (
    <PreviewPage title="Root Cause">
      <Panel title="Selected business problem">
        <div className="flex flex-wrap items-end gap-4">
          <div className="w-full max-w-80"><PreviewSelect label="Problem" value="SLA attainment declined in May" /></div>
          <p className="pb-2 text-[13px]">90% → 78% overall · North 92% → 68% · South held at 88%</p>
        </div>
      </Panel>
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <Panel title="Potential contributing factors" description="These hypotheses need further investigation. The comparison locates the change by depot.">
          <Expandable title="North queue delays · investigate" initiallyOpen>
            North logged 16 late orders in May vs. 4 in April (<EvidenceLink code="E2" />). Review queue timestamps to find where delays arose.
          </Expandable>
          <Expandable title="Changes in service mix · alternative explanation" initiallyOpen>
            Compare within service type after reviewing missing classifications (<EvidenceLink code="E0" />).
          </Expandable>
          <Expandable title="Changes in SLA definitions · alternative explanation" initiallyOpen>
            Check whether reporting thresholds and timestamp rules were consistent in both months.
          </Expandable>
        </Panel>
        <Panel title="Recommended investigation">
          <ol className="space-y-6">
            <li><Detail title="1. Verify reporting rules">Confirm SLA definitions and check for data-entry changes.</Detail></li>
            <li><Detail title="2. Match operational records">Collect assignment, dispatch and completion timestamps by work order.</Detail></li>
            <li><Detail title="3. Compare like-for-like work">Compare by depot and service type. Request staffing records if comparing capacity.</Detail></li>
          </ol>
        </Panel>
      </div>
    </PreviewPage>
  );
}
