import Assessment from "@/components/preview/assessment";

const items = [
  {
    title: "Service reliability", category: "Operations", high: true, code: "E2",
    evidence: "North had 16 late orders in May and four in April",
    effect: "More customer follow-ups and missed service commitments.",
    action: "Review open North work orders and triage overdue jobs.",
    considerations: "Confirm escalation rules and review weekly.",
  },
  {
    title: "Incomplete classifications", category: "Data quality", code: "E0",
    evidence: "Eight raw rows lack service type",
    effect: "Service-type comparisons may omit some jobs.",
    action: "Use an Unknown group until classifications are confirmed.",
    considerations: "Preserve source values and document changes.",
  },
  {
    title: "Hours reporting errors", category: "Measurement", code: "E0",
    evidence: "Three raw Hours cells fail numeric parsing",
    effect: "Cycle-time metrics may exclude affected orders.",
    action: "Check source entries and disclose exclusions.",
    considerations: "Validate flagged outliers separately.",
  },
];

export default function RiskAssessment() {
  return <Assessment title="Risk Assessment" heading="Risk overview" description="Example severity reflects potential impact and the evidence available." items={items} />;
}
