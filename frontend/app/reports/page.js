"use client";

import { useState } from "react";
import { Download, FileText } from "lucide-react";
import { Button, EmptyState, StatusIndicator } from "@/components/ui";
import { PreviewSelect } from "@/components/preview/interaction";
import { Detail, EvidenceLink, Panel, PreviewPage, PreviewTable } from "@/components/preview/primitives";
import { depotSla, monthlySla } from "@/lib/service-operations-preview";

const periods = {
  "Apr–May 2026": [0, 1],
  "April 2026": [0],
  "May 2026": [1],
};

const reportSections = ["Executive summary", "Performance metrics", "Evidence and limitations", "Recommended actions"];

export default function Reports() {
  const [dataset, setDataset] = useState("Service Operations");
  const [period, setPeriod] = useState("Apr–May 2026");
  const [sections, setSections] = useState(reportSections);
  const months = periods[period];

  function toggleSection(section) {
    setSections(current => current.includes(section) ? current.filter(value => value !== section) : [...current, section]);
  }

  return (
    <PreviewPage title="Reports">
      <div className="grid gap-4 lg:grid-cols-[minmax(0,0.48fr)_minmax(0,1fr)]">
        <Panel title="Generate executive report" className="min-h-[540px]">
          <div className="space-y-4">
            <PreviewSelect label="Dataset" value={dataset} options={["Service Operations", "No dataset"]} onChange={setDataset} />
            <PreviewSelect label="Reporting period" value={period} options={Object.keys(periods)} onChange={setPeriod} />
          </div>
          <fieldset className="my-6">
            <legend className="mb-3 text-sm font-semibold">Report sections</legend>
            <div className="grid gap-3">
              {reportSections.map(section => (
                <label key={section} className="flex items-center gap-2.5 text-[13px]">
                  <input type="checkbox" className="size-4 rounded accent-accent focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-link" checked={sections.includes(section)} onChange={() => toggleSection(section)} />
                  {section}
                </label>
              ))}
            </div>
          </fieldset>
          <Button className="w-full" variant="primary" disabled>Generate report</Button>
          <p className="mt-3 text-xs leading-[18px] text-muted">Report generation and file delivery are pending. Export format is still open.</p>
        </Panel>

        <div className="grid gap-4">
          <Panel title="Report preview" className="min-h-80">
            <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-[13px] font-semibold">Service performance</p>
                <p className="mt-1 text-xs text-muted">Illustrative report template · {period}</p>
              </div>
              <Button disabled>Export…</Button>
            </div>
            {dataset === "No dataset" || !sections.length ? (
              <EmptyState icon={FileText} title="No preview available" description={dataset === "No dataset" ? "Choose the sample dataset to see the template." : "Select a report section to preview it."} />
            ) : (
              <div className="space-y-5">
                {sections.includes("Executive summary") && (
                  <Detail title="Executive summary">Review recorded SLA attainment for {period}. The template uses figures from the Service Operations design reference.</Detail>
                )}
                {sections.includes("Performance metrics") && (
                  <PreviewTable caption="Illustrative SLA metrics" columns={["Metric", ...months.map(index => index ? "May" : "April"), "Evidence"]} rows={[
                    ["Overall SLA attainment", ...months.map(index => `${monthlySla[index].value}%`), <EvidenceLink key="E1" code="E1" />],
                    ["North SLA attainment", ...months.map(index => `${depotSla[index].value}%`), <EvidenceLink key="E2" code="E2" />],
                  ]} />
                )}
                {sections.includes("Evidence and limitations") && (
                  <Detail title="Evidence and limitations">The example workbook lacks staffing and dispatch records. <EvidenceLink code="E0" full /></Detail>
                )}
                {sections.includes("Recommended actions") && (
                  <Detail title="Recommended action">Review the North queue and request staffing records before testing any capacity explanation.</Detail>
                )}
              </div>
            )}
          </Panel>
          <Panel title="Existing reports">
            <StatusIndicator>No saved reports available</StatusIndicator>
            <div className="mt-3 flex items-center justify-between gap-3 border-t border-outline pt-3">
              <p className="text-xs text-muted">Generated files will appear here when reporting is available.</p>
              <Button disabled><Download size={15} aria-hidden="true" /> Download</Button>
            </div>
          </Panel>
        </div>
      </div>
    </PreviewPage>
  );
}
