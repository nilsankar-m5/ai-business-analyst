"use client";

import { useState } from "react";
import { Button, InputField } from "@/components/ui";
import { Detail, Panel, PreviewPage, PreviewTable } from "@/components/preview/primitives";
import { PreviewSelect } from "@/components/preview/interaction";
import { orders } from "@/lib/service-operations-preview";

export default function DataExplorer() {
  const [search, setSearch] = useState("");
  const [depot, setDepot] = useState("All depots");
  const term = search.trim().toLowerCase();
  const rows = orders.filter(row => (depot === "All depots" || row[2] === depot) && row.some(cell => cell.toLowerCase().includes(term)));

  return (
    <PreviewPage title="Data Explorer">
      <Panel title="Dataset">
        <div className="flex flex-wrap items-end gap-4">
          <div className="w-full max-w-63"><PreviewSelect label="Active dataset" value="Service Operations" /></div>
          <p className="pb-2 text-[13px] text-muted">Example workbook · 204 rows · 6 columns</p>
          <Button variant="primary" href="/data-quality" className="lg:ml-auto">Continue to Data Quality</Button>
        </div>
      </Panel>
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.9fr)_minmax(0,1fr)]">
        <Panel title="Records" className="min-h-[435px]">
          <div className="mb-5 grid gap-4 sm:grid-cols-2">
            <InputField label="Search records" type="search" value={search} onChange={event => setSearch(event.target.value)} placeholder="Search work orders…" />
            <PreviewSelect label="Filter by depot" value={depot} options={["All depots", "North", "South"]} onChange={setDepot} />
          </div>
          <PreviewTable caption="Filterable illustrative records" columns={["Order · Text", "Closed · Date", "Depot · Text", "Type · Text", "Hours · Num", "SLA · Text"]} rows={rows} />
          <div className="mt-5 flex flex-wrap items-center justify-between gap-3 text-xs text-muted">
            <p role="status">{rows.length} of {orders.length} example rows</p>
            <div className="flex flex-wrap items-center gap-2">
              <Button disabled>Previous</Button><span>Page {rows.length ? "1 of 1" : "0 of 0"}</span><Button disabled>Next</Button>
            </div>
          </div>
        </Panel>
        <Panel title="Column profile">
          <PreviewSelect label="Selected column" value="Hours" />
          <div className="my-5"><Detail title="Inferred type · Number">Illustrative workbook profile. Three values need review.</Detail></div>
          <PreviewTable caption="Illustrative Hours profile" columns={["Statistic", "Value"]} rows={[["Numeric cells", "201"], ["Invalid cells", "3"], ["Max numeric value", "96 h"]]} />
          <div className="mt-4 flex flex-wrap items-end gap-3">
            <div className="min-w-36 flex-1"><PreviewSelect label="Correct column type" value="Number (decimal)" /></div>
            <Button disabled variant="primary">Save type</Button>
          </div>
          <p className="mt-2 text-xs text-muted">Schema changes require the data management engine.</p>
        </Panel>
      </div>
    </PreviewPage>
  );
}
