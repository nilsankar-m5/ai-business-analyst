import { StatusIndicator } from "@/components/ui";
import { Detail, EvidenceLink, Panel, PreviewPage } from "./primitives";

export default function Assessment({ title, heading, description, items, opportunity = false }) {
  return (
    <PreviewPage title={title}>
      <Panel title={heading} description={description}>
        <p className="text-xs text-link">Service Operations · Apr–May 2026</p>
      </Panel>
      <div className="grid gap-4 lg:grid-cols-3">
        {items.map(({ title, category, high, evidence, code, effect, action, considerations }) => (
          <Panel key={title} title={title} description={category} className="min-h-[390px]">
            <StatusIndicator tone={high ? "warning" : "neutral"}>{opportunity ? (high ? "High priority" : "Medium priority") : (high ? "High severity" : "Moderate severity")}</StatusIndicator>
            <div className="mt-5 space-y-5">
              <Detail title="Supporting evidence">{evidence} (<EvidenceLink code={code} />).</Detail>
              <Detail title={opportunity ? "Potential benefit" : "Potential impact"}>{effect}</Detail>
              <Detail title={opportunity ? "Recommended action" : "Mitigation"}>{action}</Detail>
              <Detail title="Implementation considerations">{considerations}</Detail>
            </div>
          </Panel>
        ))}
      </div>
    </PreviewPage>
  );
}
