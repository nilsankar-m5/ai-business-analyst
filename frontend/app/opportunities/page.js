import Assessment from "@/components/preview/assessment";

const items = [
  {
    title: "Pilot queue triage", category: "Process improvement", high: true, code: "E2",
    evidence: "North accounted for all 12 additional late orders",
    effect: "Identify late orders earlier and focus supervisor attention.",
    action: "Pilot a daily queue review at North.",
    considerations: "Track weekly SLA and compare it with a pre-pilot baseline.",
  },
  {
    title: "Compare depot practices", category: "Knowledge sharing", code: "E2",
    evidence: "South held steady at 88% in both months",
    effect: "Identify practices worth testing at North.",
    action: "Compare routing and escalation practices.",
    considerations: "Account for differences in job mix and staffing.",
  },
  {
    title: "Improve data capture", category: "Measurement", code: "E0",
    evidence: "Eight raw rows lack service type",
    effect: "Improve comparisons by service type.",
    action: "Review upstream fields with the dispatch team.",
    considerations: "Allow exceptions and review completeness weekly.",
  },
];

export default function Opportunities() {
  return <Assessment title="Opportunities" heading="Identified opportunities" description="Example priorities suggest an order for investigation and pilot work." items={items} opportunity />;
}
