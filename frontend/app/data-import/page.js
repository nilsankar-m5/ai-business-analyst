"use client";

import { useRef, useState } from "react";
import { BookOpen, Upload } from "lucide-react";
import { Button, EmptyState, IconTile, InputField } from "@/components/ui";
import { Detail, Panel, PreviewPage, PreviewTable } from "@/components/preview/primitives";
import { Notification, PreviewSelect } from "@/components/preview/interaction";
import { orderColumns, orders } from "@/lib/service-operations-preview";

export default function DataImport() {
  const input = useRef(null);
  const [sample, setSample] = useState(true);
  const [notice, setNotice] = useState(null);

  function chooseFile(file) {
    if (!file) return;
    if (!/\.(csv|xlsx)$/i.test(file.name)) {
      setNotice({ error: true, message: "Choose a CSV or XLSX file for this preview." });
      return;
    }
    setSample(false);
    setNotice({ error: false, message: `${file.name} selected. This preview does not read, upload or save files.` });
  }

  return (
    <PreviewPage title="Data Import">
      <div className="grid gap-4 lg:grid-cols-[minmax(0,0.58fr)_minmax(0,1fr)]">
        <Panel title="Add a dataset" description="Choose a local CSV or XLSX file to preview the selection flow.">
          <div
            onDragOver={event => event.preventDefault()}
            onDrop={event => { event.preventDefault(); chooseFile(event.dataTransfer.files[0]); }}
            className="grid min-h-52 justify-items-center content-center gap-4 rounded-[10px] border border-dashed border-outline bg-shell p-5 text-center"
          >
            <IconTile icon={Upload} className="size-10" />
            <p className="text-[15px] font-semibold">Drag and drop a file here</p>
            <input ref={input} type="file" accept=".csv,.xlsx" hidden onChange={event => { chooseFile(event.target.files[0]); event.target.value = ""; }} />
            <Button variant="primary" className="min-w-[136px]" onClick={() => input.current.click()}>Browse Files</Button>
          </div>
          <div className="mt-4"><Notification message={notice?.message} error={notice?.error} onDismiss={() => setNotice(null)} /></div>
          <div className="mt-4">
            <p className="mb-2 text-[13px] text-muted">Or try a sample dataset</p>
            <Button onClick={() => { setSample(true); setNotice({ message: "Showing the illustrative Service Operations dataset." }); }}>
              <BookOpen size={16} aria-hidden="true" className="text-link" /> Explore Sample Dataset
            </Button>
          </div>
          <div className="mt-8 pb-4"><Detail title="Business context">The example tracks service work orders closed by North and South depots, including elapsed hours and the recorded SLA outcome.</Detail></div>
        </Panel>
        <Panel title="Imported file and preview" description={sample ? "Example · service-operations.xlsx · 204 rows × 6 columns" : "File import and worksheet parsing are unavailable."} className="min-h-[540px]">
          {sample ? (
            <>
              <div className="grid gap-4 sm:grid-cols-2">
                <PreviewSelect label="Excel worksheet" value="Closed work orders" />
                <InputField label="Dataset name" value="Service Operations" readOnly />
              </div>
              <p className="mt-6 mb-3 text-[13px] text-muted">Preview · first 5 example rows</p>
              <PreviewTable caption="Illustrative work order preview" columns={orderColumns} rows={orders} />
            </>
          ) : (
            <EmptyState icon={Upload} title="No imported dataset" description="Use the sample dataset to review the table and worksheet layout." />
          )}
          <div className="mt-8 flex justify-end">
            <Button href={sample ? "/data-explorer" : undefined} disabled={!sample} variant="primary">Continue to Data Explorer</Button>
          </div>
        </Panel>
      </div>
    </PreviewPage>
  );
}
