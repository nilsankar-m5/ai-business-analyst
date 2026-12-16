"""Calendar-series aggregation and explicitly bounded period comparisons."""

import pandas as pd

from analytics.calendar import boundary_record, bucket, bucket_bounds, bucket_dates, dates_utc, in_period, period_bounds
from analytics.metrics import Measurement, MetricPlan, aligned_units, output, reject, warning
from analytics.selection import require_columns
from analytics.statistics import column_warnings, counts, finite, stable_sum
from services.dataset_profiling import missing_mask


MAX_PERIODS = 366
DAY = pd.Timedelta(days=1)


def date_selection(frame, name):
    require_columns(frame, [name])
    dates = dates_utc(frame[name])
    observed = counts(len(frame), int(dates.notna().sum()), int(missing_mask(frame[name]).sum()))
    return dates, observed, column_warnings(observed, name)


def _coverage(dates, bounds):
    start, end = bounds
    first, last = dates
    return bool(not pd.isna(first) and first.normalize() <= start and last.normalize() >= end - DAY)


def _change(current, baseline):
    if current is None or baseline is None:
        return None, None
    difference = finite(current - baseline)
    percentage = finite((difference / baseline) * 100) if difference is not None and baseline > 0 else None
    return difference, percentage


def trend(frame, selected, corrected, request):
    plan = MetricPlan(request.metric, frame, corrected)
    dates, observed, issues = date_selection(selected, request.date_column)
    valid = dates.dropna()
    limits = period_bounds(request.period.start, request.period.end) if request.period else None
    if limits is None and not valid.empty:
        limits = (valid.min().normalize(), valid.max().normalize() + DAY)
    points, measures = [], []
    if limits:
        start, end = limits
        first, last = bucket(start, request.grain), bucket(end - DAY, request.grain)
        if last.ordinal - first.ordinal + 1 > MAX_PERIODS:
            reject("ANALYTICAL_PERIOD_LIMIT", "Select at most 366 calendar buckets.")
        periods = bucket_dates(dates.loc[in_period(dates, limits)], request.grain)
        extent = valid.min(), valid.max()
        period_rows = periods.groupby(periods, sort=False).groups
        for period in pd.period_range(first, last):
            calendar_bounds = bucket_bounds(period)
            bounds = max(start, calendar_bounds[0]), min(end, calendar_bounds[1])
            indexes = period_rows.get(period, [])
            if len(indexes):
                measure = plan.measure(selected.loc[indexes])
            else:
                measure = Measurement(warnings=[warning("MISSING_PERIOD", "No observations fall in this period.")])
            measures.append(measure)
            points.append({
                **boundary_record(bounds), "calendar": boundary_record(calendar_bounds), "row_count": len(indexes),
                "coverage_incomplete": bounds != calendar_bounds or not _coverage(extent, bounds),
                **measure.record(),
            })
    compatible = aligned_units(measures)
    if not compatible or any(
        issue.code == "INCOMPATIBLE_UNITS" for measure in measures for issue in measure.warnings
    ):
        compatible = False
        issues.append(warning("INCOMPATIBLE_UNITS", "Cross-period calculations require matching units."))
    if any(point["coverage_incomplete"] for point in points):
        issues.append(warning("INCOMPLETE_PERIOD", "Some periods are clipped or extend beyond observed date coverage."))
    if any(not point["row_count"] for point in points):
        issues.append(warning("MISSING_PERIOD", "Periods without observations appear as null."))
    if compatible and any(point["value"] is None and point["row_count"] for point in points):
        issues.append(warning("UNAVAILABLE_PERIOD", "Some periods have insufficient or invalid inputs."))
    if any(point["value"] is not None and point["warnings"] for point in points):
        issues.append(warning("PARTIAL_PERIOD", "Some observed periods exclude invalid or missing inputs."))

    observed_points = [point for point in points if point["value"] is not None]
    derived = _derive(points, observed_points, plan.additive, compatible, request.moving_window, issues)
    return output(plan.formula, plan.method, [request.date_column, *plan.columns], {
        "date_column": request.date_column, "grain": request.grain, "metric": plan.parameters(),
        "period": boundary_record(limits) if limits else None, "moving_window": request.moving_window, "timezone": "UTC",
    }, {"periods": points, **derived}, units=(
        observed_points[0]["units"] if observed_points and compatible else {}
    ), observations={"dates": observed}, issues=issues, available=bool(observed_points))


def _derive(points, observed, additive, compatible, window, issues):
    all_values = [point["value"] for point in points]
    increases = decreases = unchanged = 0
    nonpositive_baseline = False
    for index, point in enumerate(points):
        value = all_values[index]
        previous = all_values[index - 1] if index else None
        change, percentage = _change(value, previous) if compatible else (None, None)
        increases += change is not None and change > 0
        decreases += change is not None and change < 0
        unchanged += change == 0
        recent = all_values[max(0, index + 1 - window):index + 1]
        if compatible and value is not None and previous is not None and previous <= 0:
            nonpositive_baseline = True
        average = stable_sum(item / window for item in recent) if (
            compatible and len(recent) == window and None not in recent
        ) else None
        point.update(absolute_change=change, percentage_change=percentage, moving_average=average,
                     cumulative=stable_sum(all_values[:index + 1]) if (
                         compatible and additive and None not in all_values[:index + 1]
                     ) else None)
    if len(observed) < 2 or not compatible:
        issues.append(warning("TREND_UNAVAILABLE", "Direction requires two comparable observed periods."))
    first, last = (observed[0]["value"], observed[-1]["value"]) if len(observed) >= 2 and compatible else (None, None)
    total, growth = _change(last, first)
    if nonpositive_baseline or (first is not None and first <= 0):
        issues.append(warning("NONPOSITIVE_BASELINE", "Growth percentages require a positive baseline."))
    direction = None if first is None else ("rising" if last > first else "falling" if last < first else "flat")
    return {
        "absolute_change": total, "percentage_change": growth, "direction": direction,
        "increases": increases if compatible else None, "decreases": decreases if compatible else None,
        "unchanged": unchanged if compatible else None,
        "highest_period": max(observed, key=lambda point: point["value"])["start"] if observed and compatible else None,
        "lowest_period": min(observed, key=lambda point: point["value"])["start"] if observed and compatible else None,
    }


def _comparison_bounds(request):
    current = period_bounds(request.comparison.start, request.comparison.end)
    start, end = current
    if request.mode == "custom":
        if request.baseline is None:
            reject("INVALID_ANALYTICAL_PERIOD", "Custom comparison requires a baseline range.")
        return period_bounds(request.baseline.start, request.baseline.end), current
    if request.baseline is not None:
        reject("INVALID_ANALYTICAL_PERIOD", "Supply a baseline only for custom comparisons.")
    if request.mode == "previous_period":
        return (start - (end - start), start), current
    if request.mode == "year_over_year":
        year = pd.DateOffset(years=1)
        baseline = start - year, end - year
        if baseline[0] >= baseline[1]:
            reject("INVALID_ANALYTICAL_PERIOD", "The prior year has no equivalent range for these boundaries.")
        return baseline, current
    grain = "month" if request.mode == "month_over_month" else "quarter"
    calendar = bucket(start, grain)
    if current != bucket_bounds(calendar):
        reject("INVALID_ANALYTICAL_PERIOD", "Monthly and quarterly comparisons require one complete calendar period.")
    return bucket_bounds(calendar - 1), current


def period_comparison(frame, selected, corrected, request):
    baseline, current = _comparison_bounds(request)
    period_bounds(*boundary_record(baseline).values())
    plan = MetricPlan(request.metric, frame, corrected)
    dates, observed, issues = date_selection(selected, request.date_column)
    baseline_frame, current_frame = (selected.loc[in_period(dates, bounds)] for bounds in (baseline, current))
    measures = [plan.measure(part) for part in (baseline_frame, current_frame)]
    if not aligned_units(measures):
        issues.append(warning("INCOMPATIBLE_UNITS", "Comparison requires matching units."))
    if max(baseline[0], current[0]) < min(baseline[1], current[1]):
        issues.append(warning("OVERLAPPING_PERIODS", "The ranges overlap and share observations."))
    if baseline[1] - baseline[0] != current[1] - current[0]:
        issues.append(warning("UNEQUAL_PERIODS", "The ranges cover different numbers of calendar days."))
    if not all(_coverage((dates.min(), dates.max()), bounds) for bounds in (baseline, current)):
        issues.append(warning("INCOMPLETE_PERIOD", "At least one range extends beyond observed date coverage."))
    if any(not len(part) for part in (baseline_frame, current_frame)):
        issues.append(warning("MISSING_PERIOD", "At least one period has no observations."))
    before, after = (measure.value for measure in measures)
    comparable = (
        before is not None and after is not None and aligned_units(measures)
        and not any(issue.code == "OVERLAPPING_PERIODS" for issue in issues)
    )
    if comparable and before <= 0:
        issues.append(warning("NONPOSITIVE_BASELINE", "Percentage difference requires positive baseline."))
    diff, percent = _change(after, before) if comparable else (None, None)
    if comparable and diff is None:
        issues.append(warning("NUMERIC_OVERFLOW", "The absolute difference exceeded the finite numerical range."))
    if not comparable:
        issues.append(warning("COMPARISON_UNAVAILABLE", "Two disjoint periods with valid, compatible metrics are required."))
    if comparable and any(measure.warnings for measure in measures):
        issues.append(warning("PARTIAL_PERIOD", "Some records were excluded in an observed period."))
    return output(plan.formula, plan.method, [request.date_column, *plan.columns], {
        "date_column": request.date_column, "mode": request.mode, "metric": plan.parameters(), "timezone": "UTC",
        "baseline": boundary_record(baseline), "comparison": boundary_record(current),
    }, {
        "baseline": {**boundary_record(baseline), "row_count": len(baseline_frame), **measures[0].record()},
        "comparison": {**boundary_record(current), "row_count": len(current_frame), **measures[1].record()},
        "absolute_difference": diff, "percentage_difference": percent,
    }, units=measures[0].units if comparable else {}, observations={"dates": observed}, issues=issues,
        available=comparable and diff is not None)
