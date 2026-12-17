"use client";

import { useEffect, useState } from "react";
import { Button, ErrorState, InputField } from "@/components/ui";
import { Panel, PreviewPage } from "@/components/preview/primitives";
import { DatasetSelectors, ResourceState, useWorkspaceData } from "@/components/datasets/workspace-controls";
import { useResource, useWorkspaceAction } from "@/hooks/use-workspace-request";
import { apiPath, workspaceRequest } from "@/lib/api/workspace";

const modules = ["insights", "root_cause", "risk_assessment", "opportunity_discovery"];
const formats = { html: "HTML", markdown: "Markdown", json: "JSON" };
const findingLabels = {
  observation: "Verified observation", association: "Observed association",
  potential_contributor: "Potential contributor", risk_signal: "Risk signal",
  opportunity: "Opportunity", hypothesis: "Hypothesis",
  interpretation: "Validated interpretation", recommendation: "Recommendation",
  hypothetical_scenario: "Hypothetical scenario",
};

function label(value) { return value.replaceAll("_", " "); }

function SourceOptions({ path, scope, kind, title, selected, onToggle, disabled }) {
  const [page, setPage] = useState(0);
  const pagination = kind === "bi" ? { offset: page, limit: 10 } : { page: page + 1, page_size: 10 };
  const resource = useResource(apiPath(path, { ...scope, ...pagination }));
  const data = resource.data;
  const next = kind === "bi" ? data?.next_offset : (data?.total > (page + 1) * 10 ? page + 1 : null);
  return (
    <div className="space-y-2">
      <h3 className="text-sm font-medium capitalize">{title}</h3>
      <ResourceState resource={resource} />
      {data && !data.items.length && <p className="text-xs text-muted">No saved results.</p>}
      {data?.items.map(row => (
        <label key={row.id} className="flex items-start gap-2 break-words text-xs">
          <input type="checkbox" checked={selected.some(item => item.result_id === row.id)}
            onChange={() => onToggle(kind, row.id)} disabled={disabled || (selected.length === 12 && !selected.some(item => item.result_id === row.id))} />
          <span>{label(row.operation ?? row.module)} · {new Date(row.created_at).toLocaleString()} · {row.id.slice(0, 8)}</span>
        </label>
      ))}
      {(page > 0 || next != null) && <div className="flex gap-2">
        <Button type="button" disabled={!page || disabled} onClick={() => setPage(page - (kind === "bi" ? 10 : 1))}>Previous results</Button>
        <Button type="button" disabled={next == null || disabled} onClick={() => setPage(next)}>More results</Button>
      </div>}
    </div>
  );
}

function ReportPreview({ report, titles, evidenceId, onEvidence, grouped }) {
  const number = new Intl.NumberFormat(undefined, { useGrouping: grouped, maximumSignificantDigits: 21 });
  return <div className="space-y-4 break-words">
    <div>
      <h3 className="text-base font-semibold">{report.title}</h3>
      <p className="text-sm">{report.objective}</p>
      <p className="text-xs text-muted">{report.period ? `${report.period.start} to ${report.period.end}` : "No reporting period specified"}</p>
    </div>
    {report.sections.map(section => <section key={section.id} className="space-y-2 border-t border-outline pt-3">
      <h4 className="font-medium">{titles[section.id] ?? label(section.id)}</h4>
      {section.status === "insufficient_evidence" && <p className="text-xs text-muted">Insufficient evidence.</p>}
      {section.narrative.map(line => <p key={line} className="text-sm">{line}</p>)}
      {section.findings.map((finding, index) => <div key={index} className="space-y-1 rounded-lg bg-shell p-3 text-sm">
        <p className="text-xs text-muted">{findingLabels[finding.kind]}{finding.origin === "ai_assisted" ? " · AI-assisted" : ""}</p>
        <p className="font-medium">{finding.title}</p>
        <p>{finding.text}</p>
        {finding.value != null && <p>{number.format(finding.value)} {finding.unit}{finding.denominator != null && ` · Denominator ${number.format(finding.denominator)}`}</p>}
        {Object.entries(finding.dimensions).map(([name, value]) => <p key={name} className="text-xs">{label(name)} · {typeof value === "object" ? JSON.stringify(value) : String(value)}</p>)}
        {finding.assumptions.map(line => <p key={line} className="text-xs">Assumption · {line}</p>)}
        {finding.limitations.map(line => <p key={line} className="text-xs">Limitation · {line}</p>)}
        <div className="flex flex-wrap gap-2">{finding.evidence_ids.map(id => <Button key={id} aria-pressed={evidenceId === id} onClick={() => onEvidence(id)}>Evidence {id.slice(0, 8)}</Button>)}</div>
      </div>)}
    </section>)}
    <section className="space-y-2 border-t border-outline pt-3 text-sm">
      <h4 className="font-medium">Provenance and limitations</h4>
      {report.sources.map(source => <p key={source.kind + source.result_id}>{source.module ? label(source.module) : source.kind} · {label(source.status)} · {source.result_id}</p>)}
      {report.methodology.map(line => <p key={line}>{line}</p>)}
      {report.assumptions.map(line => <p key={line}>Assumption · {line}</p>)}
      {report.limitations.map(line => <p key={line}>Limitation · {line}</p>)}
      <div className="flex flex-wrap gap-2">{report.evidence.map(({ reference }) => <Button key={reference.evidence_id}
        aria-pressed={evidenceId === reference.evidence_id} onClick={() => onEvidence(reference.evidence_id)}>Inspect {reference.evidence_id.slice(0, 8)}</Button>)}</div>
    </section>
  </div>;
}

function ScopedReports({ scope }) {
  const capabilities = useResource("/reports/capabilities");
  const preferences = useResource("/settings/preferences");
  const [offset, setOffset] = useState(0);
  const listing = useResource(apiPath("/reports", { ...scope, offset }));
  const [id, setId] = useState(null);
  const [evidenceId, setEvidenceId] = useState(null);
  const report = useResource(id ? apiPath(`/reports/${id}`, scope) : null);
  const evidence = useResource(id && evidenceId ? apiPath(`/reports/${id}/evidence/${evidenceId}`, scope) : null);
  const [selected, setSelected] = useState([]);
  const [sectionSelection, setSectionSelection] = useState(null);
  const [confirm, setConfirm] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [formatChoice, setFormatChoice] = useState("");
  const [printUrl, setPrintUrl] = useState(null);
  const [printReady, setPrintReady] = useState(false);
  const action = useWorkspaceAction();
  const sections = capabilities.data?.sections ?? [];
  const chosen = sectionSelection ?? sections.map(item => item.id);
  const titles = Object.fromEntries(sections.map(item => [item.id, item.title]));
  const format = formatChoice || preferences.data?.preferences.report_export_format || "";

  useEffect(() => () => { if (printUrl) URL.revokeObjectURL(printUrl); }, [printUrl]);

  function open(reportId) {
    setId(reportId);
    setEvidenceId(null);
    setConfirm(false);
    setPrintReady(false);
    setPrintUrl(null);
  }

  function generate(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const start = form.get("start");
    const end = form.get("end");
    if (Boolean(start) !== Boolean(end)) {
      setFeedback("Provide both reporting dates or leave both blank.");
      return;
    }
    setFeedback("");
    action.run(async signal => {
      const result = await workspaceRequest(apiPath("/reports", scope), { method: "POST", signal, body: {
        title: form.get("title"), objective: form.get("objective"), period: start ? { start, end } : null,
        sources: selected, sections: chosen, include_validated_interpretation: form.has("interpretation"),
      } });
      if (signal.aborted) return;
      open(result.id);
      setOffset(0);
      listing.reload();
      setFeedback("Report saved.");
    });
  }

  function exportReport(print) {
    setFeedback("");
    action.run(async signal => {
      const file = await workspaceRequest(apiPath(`/reports/${id}/export`, { ...scope, format: print ? "html" : formatChoice || null }),
        { file: true, signal });
      if (signal.aborted) return;
      const url = URL.createObjectURL(file.blob);
      if (print) {
        setPrintReady(false);
        setPrintUrl(url);
        return;
      }
      const link = document.createElement("a");
      link.href = url;
      link.download = file.filename;
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 5000);
      setFeedback("Download requested.");
    });
  }

  function remove() {
    action.run(async signal => {
      await workspaceRequest(apiPath(`/reports/${id}`, scope), { method: "DELETE", body: { confirmed: true }, signal });
      if (signal.aborted) return;
      open(null);
      setOffset(0);
      listing.reload();
      setFeedback("Report deleted.");
    });
  }

  function toggleSource(kind, result_id) {
    setSelected(current => current.some(item => item.result_id === result_id)
      ? current.filter(item => item.result_id !== result_id) : [...current, { kind, result_id }]);
  }

  return <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,0.48fr)_minmax(0,1fr)]">
    <Panel title="Generate executive report">
      <form onSubmit={generate} className="space-y-4">
        <fieldset disabled={action.busy} className="space-y-4">
          <InputField label="Report title" name="title" required maxLength={200} />
          <InputField label="Business objective" name="objective" required maxLength={512} />
          <div className="grid gap-2 sm:grid-cols-2">
            <InputField label="Period start" name="start" type="date" />
            <InputField label="Period end" name="end" type="date" />
          </div>
          <details open className="space-y-3">
            <summary className="cursor-pointer text-sm font-semibold">Saved results ({selected.length} of 12 selected)</summary>
            <SourceOptions kind="analytical" path="/analytics/results" scope={scope} title="Analytical results" selected={selected} onToggle={toggleSource} disabled={action.busy} />
            {modules.map(module => <SourceOptions key={module} kind="bi" path="/bi/results" scope={{ ...scope, module }}
              title={label(module)} selected={selected} onToggle={toggleSource} disabled={action.busy} />)}
          </details>
          <ResourceState resource={capabilities} />
          <fieldset className="grid gap-2">
            <legend className="mb-2 text-sm font-semibold">Report sections</legend>
            {sections.map(item => <label key={item.id} className="flex gap-2 text-sm">
              <input type="checkbox" checked={chosen.includes(item.id)} onChange={() => setSectionSelection(chosen.includes(item.id)
                ? chosen.filter(value => value !== item.id) : sections.map(section => section.id).filter(value => chosen.includes(value) || value === item.id))} />
              {item.title}
            </label>)}
          </fieldset>
          <label className="flex gap-2 text-sm"><input type="checkbox" name="interpretation" />Include previously validated BI interpretation</label>
        </fieldset>
        <Button type="submit" className="w-full" variant="primary" disabled={action.busy || !chosen.length || !selected.length}>Generate report</Button>
      </form>
    </Panel>
    <div className="grid min-w-0 gap-4">
      <Panel title="Report preview" className="min-h-80">
        {action.error && <ErrorState>{action.error.message}</ErrorState>}
        <p role="status" className="text-sm text-muted">{feedback}</p>
        <ResourceState resource={report} />
        <ResourceState resource={preferences} />
        {!id && <p className="text-sm text-muted">Generate a report or open a saved report.</p>}
        {report.data && <>
          <div className="my-3 flex flex-wrap items-end gap-2">
            <label className="grid gap-1 text-xs">Export format
              <select className="rounded-lg border border-outline bg-shell p-2" value={format} onChange={event => setFormatChoice(event.target.value)}>
                {!format && <option value="">Choose format</option>}
                {Object.entries(formats).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
              </select>
            </label>
            <Button disabled={action.busy || !format} onClick={() => exportReport(false)}>Download</Button>
            <Button disabled={action.busy} onClick={() => exportReport(true)}>Prepare print / PDF</Button>
            {printUrl && <Button disabled={!printReady || action.busy} onClick={() => document.getElementById("report-print-frame")?.contentWindow?.print()}>Print / Save as PDF</Button>}
            <Button disabled={action.busy} onClick={() => setConfirm(true)}>Delete report</Button>
          </div>
          {printUrl && <iframe id="report-print-frame" title="Printable executive report" className="sr-only" src={printUrl}
            sandbox="allow-same-origin allow-modals" onLoad={() => setPrintReady(true)} />}
          {confirm && <div className="mb-4 space-y-2 rounded-lg border border-outline p-3">
            <p className="text-sm">Permanently delete this saved report?</p>
            <div className="flex gap-2"><Button disabled={action.busy} onClick={remove}>Confirm report deletion</Button>
              <Button disabled={action.busy} onClick={() => setConfirm(false)}>Cancel</Button></div>
          </div>}
          <ReportPreview report={report.data} titles={titles} grouped={preferences.data?.preferences.group_report_numbers}
            evidenceId={evidenceId} onEvidence={setEvidenceId} />
          {evidenceId && <section className="mt-4 rounded-lg border border-outline p-3">
            <h4 className="font-medium">Evidence details</h4>
            <ResourceState resource={evidence} />
            {evidence.data && <pre className="whitespace-pre-wrap break-all text-xs">{JSON.stringify(evidence.data, null, 2)}</pre>}
          </section>}
        </>}
      </Panel>
      <Panel title="Existing reports">
        <ResourceState resource={listing} />
        {listing.data && !listing.data.items.length && <p className="text-sm text-muted">No saved reports on this dataset version.</p>}
        {listing.data?.items.map(item => <div key={item.id} className="flex flex-wrap items-center justify-between gap-2 border-b border-outline py-2">
          <p className="break-all text-sm">{item.title} · {new Date(item.created_at).toLocaleString()}</p>
          <Button aria-pressed={item.id === id} disabled={action.busy} onClick={() => open(item.id)}>Open report</Button>
        </div>)}
        <div className="mt-2 flex flex-wrap gap-2">
          {offset > 0 && <Button onClick={() => setOffset(Math.max(0, offset - 20))}>Previous reports</Button>}
          {listing.data?.next_offset != null && <Button onClick={() => setOffset(listing.data.next_offset)}>More reports</Button>}
        </div>
      </Panel>
    </div>
  </div>;
}

export default function Reports() {
  const workspace = useWorkspaceData();
  return <PreviewPage title="Reports" description="Create and reopen executive reports from saved results.">
    <Panel title="Report workspace"><DatasetSelectors model={workspace} /></Panel>
    {workspace.version
      ? <ScopedReports key={workspace.version.id} scope={{ ...workspace.versionScope, dataset_id: workspace.dataset.id }} />
      : <Panel title="Report setup"><p className="text-sm text-muted">Select a dataset version to view its saved results and reports.</p></Panel>}
  </PreviewPage>;
}
