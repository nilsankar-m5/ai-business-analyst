"use client";

import { useState } from "react";
import { useShellControls } from "@/components/shell-controls";
import { providers } from "@/components/ai-connection";
import { Button, PageHeading, StatusIndicator } from "@/components/ui";
import { PreviewSelect } from "@/components/preview/interaction";
import { Detail, Panel } from "@/components/preview/primitives";

const categories = ["General", "AI Configuration", "Local Storage", "Cloud Connections", "Privacy and Security", "About"];
const details = [
  ["Local Storage", "Workspace storage", "Dataset storage and retention controls are pending. The architecture preserves originals and stores derived copies locally."],
  ["Cloud Connections", "Google Drive · Optional future integration", "Core analytics are designed to work with local files. Cloud authorization is unavailable."],
  ["Privacy and Security", "Provider data", "Hosted AI will require explicit authorization before sending business data. This preview sends no provider requests."],
  ["About", "AI Business Analyst", "Local-first business analytics by Nilsankar’s Lab. Explore. Experiment. Discover."],
];

function CategoryDetails({ entry }) {
  const [category, heading, description] = entry;
  return <Panel title={category}><Detail title={heading}>{description}</Detail></Panel>;
}

export default function Settings() {
  const shell = useShellControls();
  const [category, setCategory] = useState("AI Configuration");
  const [provider, setProvider] = useState("Ollama");

  return (
    <>
      <PageHeading title="Settings" description="Workspace preferences and configuration" />
      <div className="mt-6 grid gap-4 lg:grid-cols-[minmax(0,0.32fr)_minmax(0,1fr)]">
        <Panel title="Settings categories">
          <div role="group" aria-label="Settings categories" className="grid gap-3">
            {categories.map(item => (
              <Button key={item} aria-pressed={category === item} onClick={() => setCategory(item)} className="justify-start bg-shell text-left font-medium aria-pressed:bg-selected aria-pressed:text-link">{item}</Button>
            ))}
          </div>
        </Panel>
        <div className="space-y-4">
          {category === "General" && (
            <Panel title="General" description="This layout preference applies while you use the current app session.">
              <div className="max-w-64">
                <PreviewSelect label="Sidebar layout" value={shell.collapsed ? "Collapsed" : "Expanded"} options={["Expanded", "Collapsed"]} onChange={value => shell.setCollapsed(value === "Collapsed")} />
              </div>
            </Panel>
          )}
          {category === "AI Configuration" && (
            <>
              <Panel id="ai-connection" title="AI Configuration">
                <div className="flex flex-wrap items-end gap-4">
                  <div className="w-full max-w-60"><PreviewSelect label="Provider for preview" options={providers} value={provider} onChange={setProvider} /></div>
                  <div className="pb-2"><StatusIndicator tone="warning">Provider setup unavailable</StatusIndicator></div>
                </div>
                <div className="mt-4"><Detail title="Configurable providers">Ollama is the local provider. OpenAI is the hosted provider. Selecting either here only changes which configuration field opens in the preview.</Detail></div>
                <div className="mt-4 flex justify-end"><Button variant="primary" onClick={() => shell.openConnection(provider)}>Configure AI connection</Button></div>
              </Panel>
              <div className="grid gap-4 sm:grid-cols-2">{details.map(entry => <CategoryDetails key={entry[0]} entry={entry} />)}</div>
            </>
          )}
          {details.filter(entry => entry[0] === category).map(entry => <CategoryDetails key={entry[0]} entry={entry} />)}
        </div>
      </div>
    </>
  );
}
