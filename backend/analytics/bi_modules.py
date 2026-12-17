"""Diagnostic, risk and opportunity findings over saved analytical operations."""

import json
from math import isclose

from ai.agent.claim_validation import metrics as evidence_metrics
from analytics.bi_contracts import BILimitation, Insight, OpportunityScenario, RiskAssessment
from analytics.contracts import AggregateMetric
from analytics.kpis import KPI_REGISTRY
from analytics.statistics import finite, stable_sum


def limit(report, code, message):
    report.limitations.append(BILimitation(code=code, message=message))


def title_for(metric):
    if isinstance(metric, AggregateMetric):
        return f"{metric.aggregation} of {metric.column}" if metric.column else "record count"
    return metric.kpi.replace("_", " ")


def additive(metric):
    if isinstance(metric, AggregateMetric):
        return metric.aggregation in {"sum", "count"}
    return KPI_REGISTRY[metric.kpi].additive


def get_metric(stored, path):
    if stored:
        return next((item for item in evidence_metrics(*stored) if item.metric == path and item.value is not None), None)
    return None


def finding(item, title, category, **details):
    unit = f" {item.unit}" if item.unit else ""
    return Insight(title=title, category=category, fact=f"{title} yielded {item.value}{unit}.",
                   evidence=item.reference, metric=item.metric, value=item.value, unit=item.unit,
                   denominator=item.denominator, dimensions=item.dimensions, warnings=item.warnings, **details)


def periods(report, metric, dates):
    request = report.request
    if not dates:
        return None
    if request.baseline:
        return report.calculate("period_comparison", metric=metric.model_dump(), date_column=dates, mode="custom",
                                baseline=request.baseline.model_dump(), comparison=request.comparison.model_dump())
    return report.calculate("historical_trend", metric=metric.model_dump(), date_column=dates, grain=request.grain,
                            period=request.period.model_dump() if request.period else None)


def group_values(report, metric, groups, *, extra_filters=()):
    return report.calculate("group_comparison", metric=metric.model_dump(), groups=[{"column": groups}],
                            extra_filters=extra_filters)


def build(report, mapped, dates, groups):
    module = report.request.module
    if module == "root_cause":
        root_cause(report, mapped, dates, groups)
    else:
        for metric in mapped:
            if module == "risk_assessment":
                assess_risk(report, metric, dates, groups)
            else:
                discover_opportunities(report, metric, groups)
    # Quality and anomaly findings support an observed change in diagnostics. They
    # can independently qualify as signals or review opportunities elsewhere.
    start = len(report.findings)
    if module != "root_cause" or start:
        report._anomalies(list(dict.fromkeys(item.column for item in mapped
                                           if isinstance(item, AggregateMetric) and item.column)))
        report._quality()
        if module == "risk_assessment":
            for index in range(start, len(report.findings)):
                item = report.findings[index]
                report.findings[index] = item.model_copy(update={
                    "classification": "risk_signal", "risk": RiskAssessment(method="existing_analytical_rule"),
                    "implication": "Review whether these observations affect the reliability of business decisions.",
                })
        elif module == "opportunity_discovery":
            for index in range(start, len(report.findings)):
                item = report.findings[index]
                report.findings[index] = item.model_copy(update={
                    "classification": "opportunity",
                    "implication": "Reviewing flagged records may improve the reliability of downstream decisions.",
                })
    else:
        report.calculate("assess_data_quality")
    if not report.findings:
        limit(report, "insufficient_data", "The selection did not support a finding for this module.")


def root_cause(report, mapped, dates, groups):
    if not dates or not report.request.baseline:
        limit(report, "diagnostic_periods_required", "Select a date column and both comparison periods for a change diagnosis.")
        return
    for metric in mapped:
        stored = periods(report, metric, dates)
        observed = get_metric(stored, ("period_comparison", "absolute_difference"))
        if observed is None or observed.value == 0:
            continue
        label = title_for(metric)
        report.findings.append(finding(observed, f"Observed change in {label}", "period_comparison",
            recommendation="Verify period coverage and review comparable segments before investigating causes.",
            limitations=("The change is descriptive and has no causal attribution.",)))
        trend = report.calculate("historical_trend", metric=metric.model_dump(), date_column=dates,
                                 grain=report.request.grain,
                                 period=report.request.period.model_dump() if report.request.period else None)
        trend_change = get_metric(trend, ("trend", "absolute_change"))
        if trend_change:
            report.findings.append(finding(trend_change, f"Historical trend change in {label}", "trend",
                limitations=("The historical series can cover a different range from the explicit comparison.",)))
        if groups:
            segment_changes(report, metric, dates, groups, observed)
        association(report, metric)


def _group_rows(stored):
    rows = {}
    if not stored:
        return rows
    for row in stored[0].evidence.calculation.values["groups"]:
        labels = row["labels"]
        if row["value"] is None or any(label["kind"] in {"missing", "invalid"} or label.get("label_truncated")
                                       for label in labels):
            return {}
        key = json.dumps(labels, sort_keys=True, ensure_ascii=False)
        rows[key] = row
    return rows


def segment_changes(report, metric, dates, groups, observed):
    windows = (report.request.baseline, report.request.comparison)
    baseline, comparison = (
        group_values(report, metric, groups, extra_filters=(
            {"column": dates, "operator": "date_range", "value": [window.start, window.end]},
        )) for window in windows
    )
    previous, current = _group_rows(baseline), _group_rows(comparison)
    level_unit = "%" if observed.unit == "percentage_points" else observed.unit
    if not previous or previous.keys() != current.keys() or any(
        previous[key]["units"].get("result") != level_unit or current[key]["units"].get("result") != level_unit
        for key in previous
    ):
        limit(report, "segments_not_comparable", "Segment change requires matching complete groups and compatible units.")
        return
    pairs = [(key, finite(current[key]["value"] - previous[key]["value"])) for key in previous]
    if any(delta is None for _, delta in pairs):
        limit(report, "segment_change_unavailable", "A segment change exceeded the supported numerical range.")
        return
    additive_metric = additive(metric)
    total = stable_sum(delta for _, delta in pairs)
    if additive_metric and (total is None or not isclose(total, observed.value, rel_tol=1e-9, abs_tol=1e-9)):
        limit(report, "segment_reconciliation_failed", "Segment changes do not reconcile to the overall change.")
        return
    for key, delta in sorted(pairs, key=lambda item: (-abs(item[1]), item[0]))[:4]:
        if delta == 0:
            continue
        item = get_metric(comparison, ("groups", str(current[key]["group_id"]), "value"))
        if item is None:
            continue
        report.findings.append(Insight(
            title="Reconciled additive segment change" if additive_metric else "Observed non-additive segment change",
            category="contribution", classification="potential_contributor" if additive_metric else "observed",
            fact=f"The segment changed by {delta}.", evidence=item.reference, metric=item.metric, value=delta,
            unit=observed.unit, related_evidence=(baseline[1], observed.reference),
            dimensions={**item.dimensions, "baseline_value": previous[key]["value"], "comparison_value": item.value,
                        "baseline_denominator": previous[key]["denominator"], "comparison_denominator": item.denominator,
                        "baseline_group_id": previous[key]["group_id"], "periods": [w.model_dump() for w in windows],
                        "additive": additive_metric},
            warnings=item.warnings + observed.warnings,
            interpretation=("The change is a reconciled arithmetic contribution." if additive_metric else
                            "The segment change is descriptive and cannot be summed into an overall ratio or average."),
            recommendation="Review the segment's operating conditions and data coverage.",
            limitations=("The calculation does not establish why the segment changed.",),
        ))


def association(report, metric):
    if not report.request.factor_columns:
        return
    if not isinstance(metric, AggregateMetric) or not metric.column:
        limit(report, "association_mapping_required", "A mapped numeric outcome column is required for pairwise association.")
        return
    columns = list(dict.fromkeys((metric.column, *report.request.factor_columns)))
    if len(columns) < 2:
        limit(report, "association_mapping_required", "Select a separate numeric factor column.")
        return
    stored = report.calculate("correlation", columns=columns, method="pearson")
    if not stored:
        return
    calc = stored[0].evidence.calculation
    for index, pair in enumerate(calc.values["pairs"]):
        if pair["x"] != metric.column or pair["coefficient"] is None:
            continue
        report.findings.append(Insight(title=f"Association with {pair['y']}", category="association",
            classification="association", fact=f"Pearson correlation was {pair['coefficient']}.",
            evidence=stored[1], metric=("pairs", str(index), "coefficient"), value=pair["coefficient"],
            denominator=pair["observations"]["valid"], warnings=tuple(calc.warnings),
            dimensions={"outcome_column": pair["x"], "factor_column": pair["y"], "scope": "filtered dataset"},
            recommendation="Check timing, possible confounders and independent evidence.",
            limitations=("Correlation is descriptive and does not establish causation.",)))


def risk_signal(report, item, title, category, severity_value, threshold, method, recommendation):
    if threshold is not None and severity_value < threshold:
        return
    if threshold is None:
        limit(report, f"{category}_threshold_unset", "No escalation threshold was supplied. The signal is unclassified.")
    report.findings.append(finding(item, title, category, classification="risk_signal",
        risk=RiskAssessment(method=method, threshold=threshold,
                            classification="elevated" if threshold is not None else "unclassified"),
        implication="Review whether the observed condition creates a business exposure.",
        recommendation=recommendation, limitations=("The signal does not predict future events or losses.",)))


def assess_risk(report, metric, dates, groups):
    policy = report.request.risk_thresholds
    direction = report.request.direction
    if not direction:
        limit(report, "metric_direction_required", "Specify whether a higher or lower metric value is preferable.")
    elif not dates:
        limit(report, "date_mapping_required", "A mapped date is required to assess historical deterioration.")
    else:
        stored = periods(report, metric, dates)
        path = (("period_comparison", "percentage_difference") if report.request.baseline else
                ("trend", "percentage_change"))
        percent = get_metric(stored, path)
        if percent and ((percent.value < 0) == (direction == "higher_is_better")) and percent.value != 0:
            risk_signal(report, percent, f"Observed deterioration in {title_for(metric)}", "trend", abs(percent.value),
                        policy.deterioration_percent, "adverse_relative_change_magnitude",
                        "Review the drivers and coverage of the observed movement.")
        elif percent is None and stored:
            operation, _ = path
            absolute = "absolute_difference" if operation == "period_comparison" else "absolute_change"
            change = get_metric(stored, (operation, absolute))
            limit(report, "relative_change_unavailable", "A relative threshold requires a positive comparable baseline.")
            if change and change.value and ((change.value < 0) == (direction == "higher_is_better")):
                risk_signal(report, change, f"Observed absolute deterioration in {title_for(metric)}", "trend",
                            abs(change.value), None, "adverse_absolute_change",
                            "Review the decline and establish a comparable baseline.")
    if groups and additive(metric):
        stored = group_values(report, metric, groups)
        shares = [item for item in evidence_metrics(*stored) if item.metric[-1] == "contribution_percentage"
                  and item.value is not None] if stored else []
        if shares and len(shares) >= 2 and all(label["kind"] not in {"missing", "invalid"}
                                              and not label.get("label_truncated")
                                              for item in shares for label in item.dimensions["labels"]):
            largest = max(shares, key=lambda item: item.value)
            risk_signal(report, largest, f"Largest segment share of {title_for(metric)}", "concentration",
                        largest.value, policy.concentration_percent, "largest_share_of_nonnegative_additive_total",
                        "Review dependence on the leading segment and test diversification options.")
        else:
            limit(report, "concentration_unavailable", "Concentration requires multiple comparable segments and nonnegative totals.")
    elif groups:
        limit(report, "concentration_nonadditive", "Ratios, averages and distinct counts do not define additive concentration.")
    else:
        limit(report, "group_mapping_required", "A mapped segment is required to assess concentration.")
    if isinstance(metric, AggregateMetric) and metric.column and metric.aggregation not in {"count", "distinct_count"}:
        stored = report.calculate("descriptive_statistics", columns=[metric.column], kind="numeric", frequency_limit=1)
        item = get_metric(stored, ("columns", metric.column, "coefficient_of_variation"))
        if item and item.value > 0:
            risk_signal(report, item, f"Observed variability in {metric.column}", "variability", item.value,
                        policy.variability_ratio, "sample_standard_deviation_over_positive_mean",
                        "Check process consistency and review outlying observations.")
        elif item is None:
            limit(report, "variability_unavailable", "Relative variability requires sufficient observations and a positive mean.")


def discover_opportunities(report, metric, groups):
    direction = report.request.direction
    if not direction or not groups:
        limit(report, "benchmark_mapping_required", "Specify a segment and metric direction before choosing a benchmark.")
        return
    stored = group_values(report, metric, groups)
    rows = _group_rows(stored)
    ranked = [row for row in rows.values() if row["rank"] is not None]
    if len(ranked) < 2 or len(ranked) != len(rows):
        limit(report, "benchmark_unavailable", "At least two comparable groups are needed for benchmarking.")
        return
    high = max(ranked, key=lambda row: row["value"])
    low = min(ranked, key=lambda row: row["value"])
    better, worse = (high, low) if direction == "higher_is_better" else (low, high)
    gap = finite(abs(better["value"] - worse["value"]))
    if gap is None or gap == 0:
        limit(report, "benchmark_gap_unavailable", "Comparable groups have no distinct finite performance gap.")
        return
    item = get_metric(stored, ("groups", str(worse["group_id"]), "value"))
    if item is None:
        return
    fraction = report.request.scenario_fraction
    scenario = None
    if fraction is not None:
        target = stable_sum(((1 - fraction) * worse["value"], fraction * better["value"]))
        if target is not None:
            scenario = OpportunityScenario(baseline=worse["value"], benchmark=better["value"], gap_fraction=fraction,
                                           illustrative_value=target, unit=item.unit)
    report.findings.append(Insight(title=f"Pilot opportunity for {title_for(metric)}", category="performance_gap",
        classification="opportunity", fact=f"The gap between the selected groups was {gap}.",
        evidence=item.reference, metric=item.metric, value=gap,
        unit="percentage_points" if item.unit == "%" else item.unit, scenario=scenario,
        dimensions={**item.dimensions, "direction": direction, "benchmark_labels": better["labels"],
                    "selected_value": item.value, "benchmark_value": better["value"],
                    "benchmark_group_id": better["group_id"], "selected_denominator": item.denominator,
                    "benchmark_denominator": better["denominator"]},
        warnings=item.warnings,
        implication="The comparison identifies a candidate process or segment for investigation.",
        recommendation="Pilot a comparable practice after checking group size, mix and resource constraints.",
        assumptions=("The illustrative scenario closes only the supplied fraction of the observed gap.",) if scenario else (),
        limitations=("The comparison does not establish transferability, a forecast or a financial return.",)))
