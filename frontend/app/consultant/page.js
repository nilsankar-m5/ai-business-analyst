"use client";

import { useState } from "react";
import { Badge, Button, EmptyState, InputField } from "@/components/ui";
import { Detail, EvidenceLink, Panel, PreviewPage, PreviewTable } from "@/components/preview/primitives";
import { MessageSquareText } from "lucide-react";

const questions = ["Which depot changed most?", "What evidence is missing?", "How many orders were late?"];

export default function Consultant() {
  const [example, setExample] = useState(true);
  const [draft, setDraft] = useState("");

  return (
    <PreviewPage title="AI Consultant">
      <div className="grid gap-4 lg:grid-cols-[minmax(0,0.33fr)_minmax(0,1fr)]">
        <Panel title="Conversations">
          <Button variant="primary" className="w-full" onClick={() => { setExample(false); setDraft(""); }}>New draft</Button>
          <button type="button" onClick={() => setExample(true)} aria-pressed={example} className="mt-4 w-full rounded-lg border border-outline px-3 py-2 text-left text-[13px] font-semibold transition-colors motion-reduce:transition-none hover:bg-shell aria-pressed:bg-selected">
            May service performance
            <span className="mt-1 block text-xs font-normal text-muted">Example conversation</span>
          </button>
          <h3 className="mt-8 mb-3 text-sm font-semibold">Suggested questions</h3>
          <div className="grid gap-2">
            {questions.map(question => (
              <Button key={question} className="justify-start bg-shell text-left font-normal text-link" onClick={() => setDraft(question)}>{question}</Button>
            ))}
          </div>
        </Panel>
        <Panel title={example ? "May service performance" : "New draft"} description={example ? "Example dataset · Service Operations / Apr–May 2026" : "Drafts are local to this screen."}>
          <div className="mb-4 flex justify-end"><Badge>AI unavailable</Badge></div>
          {example ? (
            <div className="space-y-4">
              <div className="ml-auto w-fit max-w-full rounded-lg border border-outline bg-selected px-4 py-3 text-[13px]">
                <p className="mb-1 text-xs font-semibold text-link">Example question</p>
                <p>Where did SLA fall, and did staffing cause it?</p>
              </div>
              <article className="space-y-4 rounded-[10px] border border-outline bg-shell p-5">
                <p className="text-[13px] font-semibold text-link">Illustrative response from the design reference</p>
                <Detail title="Example calculation">Overall SLA fell from 90% to 78%. North accounts for all 12 additional late orders.</Detail>
                <PreviewTable caption="Illustrative depot comparison" columns={["Depot", "Apr SLA", "May SLA", "Change"]} rows={[
                  ["North", "46/50 · 92%", "34/50 · 68%", "−24 pp"],
                  ["South", "44/50 · 88%", "44/50 · 88%", "0 pp"],
                ]} />
                <Detail title="Insufficient data for a causal claim">The example has no staffing or dispatch timestamps. Compare shift coverage and queue times before drawing a staffing conclusion.</Detail>
                <p className="flex flex-wrap gap-3 text-xs"><EvidenceLink code="E0" full /><EvidenceLink code="E1" full /><EvidenceLink code="E2" full /></p>
              </article>
            </div>
          ) : (
            <EmptyState icon={MessageSquareText} title="No messages" description="Draft a question or open the example conversation." />
          )}
          <div className="mt-5 flex items-end gap-3">
            <div className="min-w-0 flex-1">
              <InputField label="Draft a question" value={draft} onChange={event => setDraft(event.target.value)} placeholder="Ask about your business data…" />
            </div>
            <Button variant="primary" disabled>Send</Button>
          </div>
          <p className="mt-2 text-xs text-muted">Sending requires the AI provider and analytical services.</p>
        </Panel>
      </div>
    </PreviewPage>
  );
}
