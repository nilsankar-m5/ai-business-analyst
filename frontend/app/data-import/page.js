"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Upload } from "lucide-react";
import { Button, EmptyState, ErrorState, IconTile, InputField, LoadingState, PageHeading } from "@/components/ui";
import { Detail, Panel } from "@/components/preview/primitives";
import { ResourceState, SelectField } from "@/components/datasets/workspace-controls";
import { useWorkspaceSelection } from "@/components/datasets/workspace-context";
import { useResource, useWorkspaceAction } from "@/hooks/use-workspace-request";
import { workspaceRequest } from "@/lib/api/workspace";

function sizeLabel(bytes) {
  if (bytes < 1_000_000) return `${bytes.toLocaleString()} bytes`;
  return `${(bytes / 1_000_000).toLocaleString(undefined, { maximumFractionDigits: 6 })} MB`;
}

function fileError(file, options) {
  if (!file || !options) return null;
  if (!options.formats.includes(file.name.split(".").at(-1)?.toLowerCase()) || !file.name.includes(".")) {
    return "Choose a CSV or XLSX file.";
  }
  if (!file.size) return "The selected file is empty.";
  if (file.size > options.max_file_bytes) {
    return `Your selected file is ${sizeLabel(file.size)}. The maximum supported file size is ${sizeLabel(options.max_file_bytes)}. Please select a smaller file.`;
  }
  return null;
}

export default function DataImport() {
  const router = useRouter();
  const input = useRef(null);
  const { selection, setSelection } = useWorkspaceSelection();
  const projects = useResource("/projects?page_size=100");
  const options = useResource("/datasets/import/options");
  const action = useWorkspaceAction();
  const [projectName, setProjectName] = useState("");
  const [file, setFile] = useState(null);
  const [sheets, setSheets] = useState([]);
  const [worksheet, setWorksheet] = useState("");
  const [encoding, setEncoding] = useState("");
  const [delimiter, setDelimiter] = useState("");
  const [notice, setNotice] = useState("");
  const [duplicate, setDuplicate] = useState(null);
  const [allowDuplicate, setAllowDuplicate] = useState(false);

  const project = projects.data?.items.find(item => item.id === selection.projectId)?.id ?? projects.data?.items[0]?.id;
  const validation = fileError(file, options.data);
  const excel = /\.xlsx$/i.test(file?.name ?? "");
  const canImport = Boolean(project && file && options.data && !validation && (!excel || worksheet)
    && (!duplicate || allowDuplicate) && !action.busy);

  function selectFile(next) {
    if (action.busy) return;
    setFile(next); setSheets([]); setWorksheet(""); setEncoding(""); setDelimiter("");
    setDuplicate(null); setAllowDuplicate(false); setNotice(""); action.clearError();
  }

  function createProject(event) {
    event.preventDefault();
    action.run(async signal => {
      const created = await workspaceRequest("/projects", { method: "POST", body: { name: projectName }, signal });
      if (signal.aborted) return;
      setProjectName(""); setSelection({ projectId: created.id }); projects.reload();
      setDuplicate(null); setAllowDuplicate(false); setNotice("Project created.");
    });
  }

  function discover() {
    action.run(async signal => {
      const body = new FormData();
      body.append("file", file);
      const data = await workspaceRequest("/datasets/import/worksheets", { method: "POST", body, signal });
      if (signal.aborted) return;
      setSheets(data.worksheets);
      setWorksheet(data.worksheets.length === 1 ? data.worksheets[0] : "");
    });
  }

  function resetDuplicate() {
    setDuplicate(null); setAllowDuplicate(false); action.clearError();
  }

  function importFile() {
    if (!canImport) return;
    action.run(async signal => {
      const body = new FormData();
      body.append("file", file);
      body.append("project_id", project);
      if (excel) body.append("worksheet", worksheet);
      if (encoding) body.append("encoding", encoding);
      if (delimiter) body.append("delimiter", delimiter);
      if (allowDuplicate) body.append("allow_duplicate", "true");
      let result;
      try {
        result = await workspaceRequest("/datasets/import", { method: "POST", body, signal });
      } catch (error) {
        if (signal.aborted) return;
        if (error.code === "DUPLICATE_SOURCE") {
          setDuplicate(error.details?.matches ?? []);
          setAllowDuplicate(false);
          return;
        }
        throw error;
      }
      if (signal.aborted) return;
      const dataset = result.dataset;
      setSelection({ projectId: project, datasetId: dataset.id, versionId: dataset.active_version_id });
      router.push("/data-explorer?imported=1");
    });
  }

  return <>
    <PageHeading title="Data Import" description="Import a local CSV or XLSX file. The original file stays unchanged." />
    <div className="mt-6 grid gap-4 lg:grid-cols-[minmax(0,.65fr)_minmax(0,1fr)]">
      <Panel title="Add a dataset">
        <div onDragOver={event => event.preventDefault()}
          onDrop={event => { event.preventDefault(); selectFile(event.dataTransfer.files[0]); }}
          className="grid min-h-52 content-center justify-items-center gap-4 rounded-[10px] border border-dashed border-outline bg-shell p-5 text-center">
          <IconTile icon={Upload} className="size-10" />
          <p className="text-[15px] font-semibold">Drag and drop a file here</p>
          <input ref={input} aria-label="Choose a dataset file" type="file" accept=".csv,.xlsx" hidden
            onChange={event => { selectFile(event.target.files[0]); event.target.value = ""; }} />
          <Button variant="primary" disabled={action.busy} onClick={() => input.current.click()}>Browse Files</Button>
          {options.data && <p className="text-xs text-muted">CSV or XLSX · Maximum {sizeLabel(options.data.max_file_bytes)}</p>}
        </div>
        <ResourceState resource={options} />
        <div className="mt-5"><Detail title="Source protection">The backend stores a protected copy and records its SHA-256 checksum.</Detail></div>
      </Panel>
      <Panel title="Project and selected file">
        <div className="space-y-4">
          <SelectField label="Project" options={projects.data?.items ?? []} value={project} disabled={action.busy}
            onChange={id => { resetDuplicate(); setSelection({ projectId: id }); }} />
          <form onSubmit={createProject} className="flex flex-wrap items-end gap-3">
            <div className="min-w-0 flex-1"><InputField label="New project name" value={projectName}
              maxLength={160} disabled={action.busy} onChange={event => setProjectName(event.target.value)} /></div>
            <Button type="submit" disabled={!projectName.trim() || action.busy}>Create project</Button>
          </form>
          <ResourceState resource={projects} />
          {notice && <p role="status" className="text-[13px] text-success">{notice}</p>}
          {!file ? <EmptyState icon={Upload} title="No file selected" description="Select a CSV or XLSX file to review its details." /> :
            <div className="space-y-3 rounded-lg border border-outline bg-shell p-4">
              <p className="break-all text-[13px] font-semibold">{file.name}</p>
              <p className="text-xs text-muted">{sizeLabel(file.size)} · {excel ? "XLSX" : "CSV"}</p>
              <Button disabled={action.busy} onClick={() => selectFile(null)}>Clear file</Button>
              {validation && <ErrorState>{validation}</ErrorState>}
              {!validation && excel && <>
                <Button disabled={!options.data || action.busy} onClick={discover}>Discover worksheets</Button>
                {sheets.length > 0 && <SelectField label="Worksheet" value={worksheet}
                  options={sheets.map(name => ({ id: name, name }))} disabled={action.busy}
                  onChange={value => { setWorksheet(value); resetDuplicate(); }} />}
              </>}
              {!validation && !excel && <div className="grid gap-3 sm:grid-cols-2">
                <SelectField label="CSV encoding" value={encoding} placeholder="Automatic (UTF-8 or UTF-16 BOM)" disabled={action.busy}
                  options={(options.data?.encodings ?? []).map(value => ({ id: value, name: value }))}
                  onChange={value => { setEncoding(value); resetDuplicate(); }} />
                <SelectField label="CSV delimiter" value={delimiter} placeholder="Automatic" disabled={action.busy}
                  options={[{ id: ",", name: "Comma" }, { id: ";", name: "Semicolon" }, { id: "\t", name: "Tab" }, { id: "|", name: "Pipe" }]}
                  onChange={value => { setDelimiter(value); resetDuplicate(); }} />
              </div>}
            </div>}
          {duplicate && <div className="rounded-lg border border-warning/60 p-3 text-[13px]">
            <p>Identical source bytes already exist in this project{duplicate.some(item => item.same_parse) ? " with the same parsing settings" : " with different parsing settings"}.</p>
            <label className="mt-2 flex items-center gap-2"><input type="checkbox" checked={allowDuplicate}
              disabled={action.busy} onChange={event => setAllowDuplicate(event.target.checked)} /> Import as a separate dataset</label>
          </div>}
          {action.error && <ErrorState>{action.error.message}</ErrorState>}
          {action.busy && <LoadingState>Processing request…</LoadingState>}
          <Button variant="primary" disabled={!canImport} onClick={importFile}>Import dataset</Button>
        </div>
      </Panel>
    </div>
  </>;
}
