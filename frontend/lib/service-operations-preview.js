// Fixed design-reference values for the M6 visual preview.
export const orderColumns = ["Work order", "Closed date", "Depot", "Service type", "Hours", "SLA"];
export const orders = [
  ["WO-0101", "2026-05-01", "North", "Preventive", "18.0", "Met"],
  ["WO-0102", "2026-05-01", "South", "Corrective", "27.0", "Late"],
  ["WO-0103", "2026-05-02", "North", "Corrective", "31.0", "Late"],
  ["WO-0104", "2026-05-02", "South", "Preventive", "12.0", "Met"],
  ["WO-0105", "2026-05-03", "North", "Preventive", "22.0", "Met"],
];

export const qualityIssues = [
  ["Service type", "Missing", 8],
  ["Work order", "Exact duplicate rows", 4],
  ["Hours", "Invalid numeric value", 3],
  ["Hours", "Inferred type mismatch", 3],
  ["Hours", "Potential outlier", 2],
  ["SLA", "Complete", 0],
];

export const monthlySla = [{ name: "Apr", value: 90 }, { name: "May", value: 78 }];
export const depotSla = [
  { name: "North · Apr", value: 92 }, { name: "North · May", value: 68 },
  { name: "South · Apr", value: 88 }, { name: "South · May", value: 88 },
];
export const hoursDistribution = [
  { name: "0–<12 h", value: 20 }, { name: "12–<24 h", value: 50 },
  { name: "24–<48 h", value: 24 }, { name: "48+ h", value: 6 },
];
