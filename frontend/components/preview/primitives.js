import Link from "next/link";
import { Card, PageHeading } from "@/components/ui";

export const previewContext = "Service Operations · Apr–May 2026 · Illustrative preview";

export function PreviewPage({ title, description = previewContext, children }) {
  return (
    <>
      <PageHeading title={title} description={description} />
      <div className="mt-6 space-y-4">{children}</div>
    </>
  );
}

export function Panel({ title, description, id, className = "", children }) {
  return (
    <div id={id} className="min-w-0 scroll-mt-4">
      <Card className={`h-full p-5 ${className}`}>
        <h2 className="text-lg leading-6 font-semibold">{title}</h2>
        {description && <p className="mt-2 text-[13px] leading-[19px] text-muted">{description}</p>}
        {children && <div className="mt-4">{children}</div>}
      </Card>
    </div>
  );
}

export function PreviewTable({ caption, columns, rows, empty = "No records match the selected filters." }) {
  return (
    <div className="overflow-x-auto rounded-sm focus-visible:outline-link" tabIndex={0} role="region" aria-label={caption}>
      <table className="w-full text-left text-xs leading-[18px]">
        <caption className="sr-only">{caption}</caption>
        <thead className="bg-shell text-muted">
          <tr>{columns.map(column => <th key={column} scope="col" className="px-2.5 py-2.5 font-semibold">{column}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-outline border-y border-outline">
          {rows.map((row, index) => (
            <tr key={index}>
              {row.map((value, cell) => <td key={columns[cell]} className="px-2.5 py-2.5 align-top">{value}</td>)}
            </tr>
          ))}
          {!rows.length && <tr><td colSpan={columns.length} className="px-3 py-5 text-muted">{empty}</td></tr>}
        </tbody>
      </table>
    </div>
  );
}

export function MetricCards({ metrics, className = "sm:grid-cols-3" }) {
  return (
    <div className={`grid gap-4 ${className}`}>
      {metrics.map(([title, value, description]) => (
        <Card key={title} className="min-h-24 p-4">
          <dl>
            <dt className="text-xs leading-4 font-medium text-muted">{title}</dt>
            <dd className="my-0.5 text-[23px] leading-8 font-semibold">{value}</dd>
            <dd className="text-xs leading-[18px] text-muted">{description}</dd>
          </dl>
        </Card>
      ))}
    </div>
  );
}

export function Detail({ title, children }) {
  return (
    <div>
      <h3 className="text-[13px] leading-[19px] font-semibold">{title}</h3>
      <div className="mt-1.5 text-[13px] leading-[19px] text-muted">{children}</div>
    </div>
  );
}

const evidence = {
  E0: ["/data-quality#dataset-evidence", "Dataset profile and quality"],
  E1: ["/analytics#monthly-sla", "Monthly SLA"],
  E2: ["/analytics#depot-sla", "Depot comparison"],
  E3: ["/analytics#hours-distribution", "Hours distribution"],
};

export function EvidenceLink({ code, full = false }) {
  const [href, title] = evidence[code];
  return <Link href={href} title={title} className="text-link hover:underline">{full ? `${code} · ${title}` : code}</Link>;
}
