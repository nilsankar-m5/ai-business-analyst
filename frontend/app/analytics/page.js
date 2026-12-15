"use client";

import { useState } from "react";
import { BarPreview, ScatterPreview } from "@/components/preview/charts";
import { DatasetSelectors, useWorkspaceData } from "@/components/datasets/workspace-controls";
import { PreviewSelect } from "@/components/preview/interaction";
import { EvidenceLink, MetricCards, Panel, PreviewPage } from "@/components/preview/primitives";
import { depotSla, hoursDistribution, monthlySla, orders } from "@/lib/service-operations-preview";

const chartTargets = {
  Overview: "chart-overview",
  "Monthly SLA": "monthly-sla",
  "SLA by depot": "depot-sla",
  "Hours distribution": "hours-distribution",
  "Correlation check": "sla-scatter",
};

export default function AnalyticsStudio() {
  const model = useWorkspaceData();
  const [selected, setSelected] = useState("Overview");

  function chooseChart(option) {
    setSelected(option);
    document.getElementById(chartTargets[option])?.scrollIntoView({ block: "nearest" });
  }

  return (
    <PreviewPage title="Analytics Studio">
      <Panel title="Analysis configuration" description="The selected dataset is workspace context. The charts below remain illustrative until analytics is available.">
        <DatasetSelectors model={model} />
        <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
          <PreviewSelect label="Chart example" value="Service Operations" />
          <PreviewSelect label="Metric" value="Recorded SLA attained" />
          <PreviewSelect label="Group by" value="Depot" />
          <PreviewSelect label="Date filter" value="Apr–May 2026" />
          <PreviewSelect label="Chart selection" value={selected} options={Object.keys(chartTargets)} onChange={chooseChart} />
        </div>
      </Panel>
      <MetricCards metrics={[
        ["Closed work orders", "200", "100 in each month"],
        ["May SLA attainment", "78%", "78 of 100 orders"],
        ["Apr → May change", "−12 pp", "90% → 78%"],
      ]} />
      <div id="chart-overview" className="grid scroll-mt-4 gap-4 lg:grid-cols-2">
        <BarPreview id="monthly-sla" title="E1 · Monthly SLA attainment" data={monthlySla} max={100} unit="%" />
        <BarPreview id="depot-sla" title="E2 · SLA attainment by depot" data={depotSla} max={100} unit="%" />
        <BarPreview id="hours-distribution" title="E3 · May distribution of valid hours" data={hoursDistribution} max={50} />
        <ScatterPreview orders={orders} />
      </div>
      <p className="text-[13px] leading-5">Example finding · North fell from 92% to 68% while South held at 88% (<EvidenceLink code="E1" />, <EvidenceLink code="E2" />).</p>
    </PreviewPage>
  );
}
