"use client";

import { Bar, BarChart, CartesianGrid, LabelList, Rectangle, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";
import { Panel } from "./primitives";

const axis = { fill: "var(--color-muted)", fontSize: 11 };
const tooltip = { background: "var(--color-shell)", border: "1px solid var(--color-outline)", borderRadius: 8 };

function PreviewBar(props) {
  return <Rectangle {...props} fill={props.index === 0 ? "var(--color-link)" : "var(--color-accent)"} radius={[3, 3, 0, 0]} />;
}

export function BarPreview({ id, title, data, max, unit = "" }) {
  const summary = data.map(({ name, value }) => `${name}: ${value}${unit}`).join(". ");
  return (
    <Panel id={id} title={title}>
      <p className="sr-only">{summary}</p>
      <div className="h-[100px] w-full min-w-0">
        <ResponsiveContainer width="100%" height="100%" minWidth={0}>
          <BarChart data={data} margin={{ top: 16, left: 4, right: 4, bottom: 0 }}>
            <XAxis dataKey="name" tick={axis} tickLine={false} axisLine={{ stroke: "var(--color-outline)" }} interval={0} />
            <YAxis hide domain={[0, max]} />
            <Tooltip contentStyle={tooltip} itemStyle={{ color: "var(--color-foreground)" }} formatter={value => [`${value}${unit}`, "Illustrative value"]} />
            <Bar dataKey="value" maxBarSize={56} isAnimationActive={false} shape={PreviewBar}>
              <LabelList dataKey="value" position="top" fill="var(--color-foreground)" fontSize={11} formatter={value => `${value}${unit}`} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Panel>
  );
}

export function ScatterPreview({ orders }) {
  const points = orders.map(([id, , , , hours, sla]) => ({ id, hours: Number(hours), sla }));
  return (
    <Panel id="sla-scatter" title="Correlation check · illustrative records" description="Elapsed hours vs. recorded SLA · 5 shown">
      <p className="sr-only">{points.map(({ id, hours, sla }) => `${id}: ${hours} hours, ${sla}.`).join(" ")}</p>
      <div className="h-[100px] w-full min-w-0">
        <ResponsiveContainer width="100%" height="100%" minWidth={0}>
          <ScatterChart margin={{ top: 10, right: 14, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--color-outline)" />
            <XAxis type="number" dataKey="hours" name="Elapsed time" unit=" h" domain={[0, 40]} ticks={[0, 10, 20, 30, 40]} tick={axis} tickLine={false} />
            <YAxis type="category" dataKey="sla" name="SLA" allowDuplicatedCategory={false} width={35} tick={axis} tickLine={false} axisLine={false} />
            <Tooltip contentStyle={tooltip} itemStyle={{ color: "var(--color-foreground)" }} />
            <Scatter data={points} fill="var(--color-link)" isAnimationActive={false} />
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    </Panel>
  );
}
