"""Registry of validated, additive business calculations."""

from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from analytics.contracts import AnalyticalWarning
from analytics.selection import numeric_observations, require_columns
from analytics.statistics import counts, finite, stable_sum
from services.dataset_profiling import missing_mask, scalar_kind
from services.import_validation import ImportValidationError


@dataclass(frozen=True)
class Definition:
    identifier: str
    display_name: str
    domain: str
    business_definition: str
    required_roles: tuple[str, ...]
    optional_roles: tuple[str, ...]
    formula: str
    calculate: Callable
    aggregation: str
    unit: str
    applicability: str
    validation: str
    limitations: str
    compatible_units: tuple[tuple[str, str], ...]
    subset: tuple[str, str] | None
    additive: bool


# Generic M7 roles can resolve these only. Specialized roles require business confirmation.
INFERABLE = {"revenue", "quantity"}
IDS = {"order_id", "customer_id"}
EVENT_COUNTS = {"defective", "inspected", "completed", "eligible", "on_time", "deliveries",
                "conversions", "opportunities", "acquired_customers"}
NONNEGATIVE = EVENT_COUNTS | {"quantity", "cost", "cogs", "investment", "output", "resource_input",
                             "processing_time", "used_capacity", "available_capacity", "acquisition_spend"}
DIMENSIONAL = {"revenue", "cost", "cogs", "net_income", "investment", "investment_return",
               "quantity", "output", "resource_input", "processing_time", "used_capacity",
               "available_capacity", "acquisition_spend"}


def _aggregate(inputs, role):
    series = inputs[role]
    return int(series.nunique()) if role in IDS else stable_sum(series)


def _total(role):
    return lambda inputs: (_aggregate(inputs, role), None)


def _difference(left, right):
    return lambda inputs: (_aggregate(inputs, left) - _aggregate(inputs, right), None)


def _ratio(numerator, denominator, *, subtract=None, percentage=False):
    def calculate(inputs):
        bottom = _aggregate(inputs, denominator)
        if bottom is None:
            raise OverflowError("Denominator exceeds numerical range.")
        if bottom <= 0:
            return None, bottom
        top = _aggregate(inputs, numerator)
        if subtract:
            top -= _aggregate(inputs, subtract)
        return (top / bottom) * (100 if percentage else 1), bottom
    return calculate


def _duration(inputs):
    values = inputs["processing_time"]
    return stable_sum(values / len(values)), len(values)


def _repeat(inputs):
    pairs = pd.DataFrame({"customer": inputs["customer_id"], "order": inputs["order_id"]}).drop_duplicates()
    if pairs["order"].duplicated().any():
        raise ValueError("Each order identifier must belong to exactly one customer.")
    per_customer = pairs.groupby("customer", sort=False).size()
    return 100 * int(per_customer.gt(1).sum()) / len(per_customer), len(per_customer)


def _define(identifier, name, domain, meaning, roles, formula, calculate, unit,
            *, compatible=(), aggregation="Aggregate additive records", applicability="Inputs have consistent scope and grain.",
            optional=(), subset=None, additive=False, limitations="Input meanings and grain are supplied by the caller."):
    return Definition(identifier, name, domain, meaning, roles, optional, formula, calculate, aggregation,
                      unit, applicability, "Complete typed observations, validated units and applicable denominator.",
                      limitations, compatible, subset, additive)


FINANCE = "Finance and sales"
OPERATIONS = "Operations"
CUSTOMER = "Customer and marketing"
DEFINITIONS = (
    _define("total_revenue", "Total revenue", FINANCE, "Recorded revenue", ("revenue",),
            "sum(revenue)", _total("revenue"), "revenue", additive=True),
    _define("total_cost", "Total cost", FINANCE, "Recorded business costs of the declared scope", ("cost",),
            "sum(cost)", _total("cost"), "cost", additive=True),
    _define("gross_profit", "Gross profit", FINANCE, "Revenue less identified cost of goods sold", ("revenue", "cogs"),
            "sum(revenue) - sum(cogs)", _difference("revenue", "cogs"), "revenue",
            compatible=(("revenue", "cogs"),), additive=True),
    _define("gross_profit_margin", "Gross profit margin", FINANCE, "Aggregate gross profit as a share of revenue",
            ("revenue", "cogs"), "100 * (sum(revenue) - sum(cogs)) / sum(revenue)",
            _ratio("revenue", "revenue", subtract="cogs", percentage=True), "%", compatible=(("revenue", "cogs"),)),
    _define("net_profit", "Net profit", FINANCE, "Recorded net income after all applicable expenses and taxes",
            ("net_income",), "sum(net_income)", _total("net_income"), "net_income", additive=True),
    _define("net_profit_margin", "Net profit margin", FINANCE, "Aggregate net income as a share of revenue",
            ("net_income", "revenue"), "100 * sum(net_income) / sum(revenue)",
            _ratio("net_income", "revenue", percentage=True), "%", compatible=(("net_income", "revenue"),)),
    _define("total_quantity_sold", "Total quantity sold", FINANCE, "Recorded sold units", ("quantity",),
            "sum(quantity)", _total("quantity"), "quantity", additive=True),
    _define("average_selling_price", "Average selling price", FINANCE, "Realized revenue per unit sold",
            ("revenue", "quantity"), "sum(revenue) / sum(quantity)", _ratio("revenue", "quantity"), "revenue/quantity"),
    _define("average_order_value", "Average order value", FINANCE, "Revenue per distinct order across transaction lines",
            ("revenue", "order_id"), "sum(revenue) / distinct(order_id)", _ratio("revenue", "order_id"), "revenue/order",
            aggregation="Sum revenue and count distinct orders."),
    _define("order_count", "Order count", FINANCE, "Distinct recorded orders or declared one-row-per-order records",
            (), "distinct(order_id) or row_count", lambda inputs: (_aggregate(inputs, "order_id") if "order_id" in inputs
            else len(inputs["rows"]), None), "orders", optional=("order_id",),
            applicability="An order identifier or declared one-row-per-order grain is required."),
    _define("return_on_investment", "Return on investment", FINANCE, "Net gain relative to the invested cost",
            ("investment_return", "investment"),
            "100 * (sum(investment_return) - sum(investment)) / sum(investment)",
            _ratio("investment_return", "investment", subtract="investment", percentage=True), "%",
            compatible=(("investment_return", "investment"),),
            applicability="Return is attributable gross proceeds before subtracting the matched investment."),
    _define("total_output", "Total output", OPERATIONS, "Recorded operational output", ("output",),
            "sum(output)", _total("output"), "output", additive=True),
    _define("total_resource_input", "Total resource input", OPERATIONS, "Recorded operational resource input",
            ("resource_input",), "sum(resource_input)", _total("resource_input"), "resource_input", additive=True),
    _define("productivity", "Productivity", OPERATIONS, "Output per unit of resource consumed",
            ("output", "resource_input"), "sum(output) / sum(resource_input)",
            _ratio("output", "resource_input"), "output/resource_input"),
    _define("defect_rate", "Defect rate", OPERATIONS, "Share of inspected items classified as defective",
            ("defective", "inspected"), "100 * sum(defective) / sum(inspected)",
            _ratio("defective", "inspected", percentage=True), "%", subset=("defective", "inspected")),
    _define("completion_rate", "Completion rate", OPERATIONS, "Share of eligible work completed",
            ("completed", "eligible"), "100 * sum(completed) / sum(eligible)",
            _ratio("completed", "eligible", percentage=True), "%", subset=("completed", "eligible")),
    _define("average_processing_time", "Average processing time", OPERATIONS, "Mean duration per equally weighted observation",
            ("processing_time",), "sum(processing_time) / valid_count", _duration, "processing_time",
            applicability="Each selected row represents one measured processing event."),
    _define("on_time_delivery_rate", "On-time delivery rate", OPERATIONS, "Share of eligible deliveries made on time",
            ("on_time", "deliveries"), "100 * sum(on_time) / sum(deliveries)",
            _ratio("on_time", "deliveries", percentage=True), "%", subset=("on_time", "deliveries")),
    _define("capacity_utilization", "Capacity utilization", OPERATIONS, "Used share of available capacity",
            ("used_capacity", "available_capacity"), "100 * sum(used_capacity) / sum(available_capacity)",
            _ratio("used_capacity", "available_capacity", percentage=True), "%",
            compatible=(("used_capacity", "available_capacity"),), subset=("used_capacity", "available_capacity")),
    _define("unique_customer_count", "Unique customer count", CUSTOMER, "Distinct recorded customer identifiers",
            ("customer_id",), "distinct(customer_id)", _total("customer_id"), "customers"),
    _define("revenue_per_customer", "Revenue per customer", CUSTOMER, "Recorded revenue per distinct customer",
            ("revenue", "customer_id"), "sum(revenue) / distinct(customer_id)",
            _ratio("revenue", "customer_id"), "revenue/customer"),
    _define("repeat_customer_rate", "Repeat customer rate", CUSTOMER, "Share of customers with at least two distinct orders",
            ("customer_id", "order_id"), "100 * customers_with_two_or_more_orders / distinct(customer_id)", _repeat, "%",
            aggregation="Deduplicate customer-order pairs before counting per customer.",
            applicability="Each order belongs to a single customer in the selected records."),
    _define("conversion_rate", "Conversion rate", CUSTOMER, "Share of eligible opportunities producing a conversion",
            ("conversions", "opportunities"), "100 * sum(conversions) / sum(opportunities)",
            _ratio("conversions", "opportunities", percentage=True), "%", subset=("conversions", "opportunities")),
    _define("customer_acquisition_cost", "Customer acquisition cost", CUSTOMER, "Acquisition spend per newly acquired customer",
            ("acquisition_spend", "acquired_customers"), "sum(acquisition_spend) / sum(acquired_customers)",
            _ratio("acquisition_spend", "acquired_customers"), "acquisition_spend/customer",
            applicability="Spend and unduplicated acquired-customer counts cover the same cohort and period."),
)
KPI_REGISTRY = {definition.identifier: definition for definition in DEFINITIONS}


def _warn(code, message, column=None):
    return AnalyticalWarning(code=code, message=message, column=column)


def resolve_inputs(definition, frame, roles, request):
    supported = set(definition.required_roles + definition.optional_roles)
    if set(request.mappings) - supported or (
        set(request.units) | set(request.unit_columns)
    ) - (supported & DIMENSIONAL):
        raise ImportValidationError("INVALID_KPI_PARAMETERS", "Use only roles and units declared for this KPI.")
    require_columns(frame, [*request.mappings.values(), *request.unit_columns.values()])
    mappings = dict(request.mappings)
    warnings = []
    for role in definition.required_roles:
        if role in mappings:
            continue
        candidates = [name for name, candidate in roles.items() if role in INFERABLE and candidate == role]
        if len(candidates) == 1:
            mappings[role] = candidates[0]
        elif candidates:
            warnings.append(_warn("AMBIGUOUS_ROLE", f"Select one column explicitly for {role}: {', '.join(candidates)}."))
        else:
            warnings.append(_warn("MISSING_ROLE", f"Map a column explicitly for {role}."))
    if len(set(mappings.values())) != len(mappings):
        raise ImportValidationError("INVALID_KPI_MAPPING", "Map each role to a separate column.")
    if definition.identifier == "order_count" and not mappings and request.grain != "one_row_per_order":
        warnings.append(_warn("MISSING_ROLE", "Map an order ID or declare one row per order."))
    return mappings, warnings


def validate_units(definition, frame, mappings, request):
    units = {}
    warnings = []
    for role in sorted(mappings.keys() & DIMENSIONAL):
        declared = request.units.get(role)
        column = request.unit_columns.get(role)
        if column is not None:
            raw = frame[column]
            observed = {value.strip() for value in raw if isinstance(value, str) and value.strip()}
            if len(observed) > 1 or (observed and declared is not None and observed != {declared}):
                warnings.append(_warn("INCOMPATIBLE_UNITS", f"Uniform compatible units are required for {role}.", column))
                continue
            if (not len(raw) and declared is None) or (
                len(raw) and (not observed or not raw.map(lambda value: isinstance(value, str) and bool(value.strip())).all())
            ):
                warnings.append(_warn("MISSING_UNIT", f"Every selected row needs a unit for {role}.", column))
                continue
            if observed:
                declared = next(iter(observed))
        if declared is None:
            warnings.append(_warn("MISSING_UNIT", f"Declare the uniform unit or provide a unit column for {role}."))
        else:
            units[role] = declared
    for left, right in definition.compatible_units:
        if left in units and right in units and units[left] != units[right]:
            warnings.append(_warn("INCOMPATIBLE_UNITS", f"{left} and {right} must use the same unit."))
    return units, warnings


def _input(series, role):
    if role not in IDS:
        numbers, missing = numeric_observations(series)
        if role in NONNEGATIVE:
            numbers = numbers[numbers >= 0]
        if role in EVENT_COUNTS:
            numbers = numbers[numbers.mod(1).eq(0)]
        return numbers, missing
    missing = missing_mask(series)
    present = series[~missing]
    valid = present.map(lambda value: scalar_kind(value) == "text" or (
        scalar_kind(value) == "number" and value == value and value not in (np.inf, -np.inf)
    )).astype(bool)
    identifiers = present.loc[valid]
    return identifiers.map(lambda value: (scalar_kind(value), value)), int(missing.sum())


def evaluate_kpi(definition, frame, mappings, request):
    units, warnings = validate_units(definition, frame, mappings, request)
    observations = {}
    inputs = {"rows": frame.index}
    for role, column in mappings.items():
        inputs[role], missing = _input(frame[column], role)
        observations[role] = counts(len(frame), len(inputs[role]), missing)
        if len(inputs[role]) != len(frame):
            warnings.append(_warn("INCOMPLETE_KPI_INPUT", f"{role} requires complete, valid observations.", column))
    if not mappings:
        observations["rows"] = counts(len(frame), len(frame), 0)
    if not len(frame):
        warnings.append(_warn("NO_VALID_OBSERVATIONS", "The selection has no observations."))
    if warnings:
        return None, None, units, observations, warnings

    if request.grain == "one_row_per_order" and "order_id" in inputs and inputs["order_id"].duplicated().any():
        warnings.append(_warn("INVALID_GRAIN", "The selected order identifiers repeat."))
        return None, None, units, observations, warnings
    subset = definition.subset
    if subset and inputs[subset[0]].gt(inputs[subset[1]]).any():
        warnings.append(_warn("INVALID_SUBSET", "The numerator must be a subset of the denominator on every row."))
        return None, None, units, observations, warnings
    try:
        value, denominator = definition.calculate(inputs)
    except ValueError as error:
        return None, None, units, observations, [_warn("INVALID_KPI_INPUT", str(error))]
    except (TypeError, OverflowError):
        return None, None, units, observations, [_warn("NUMERIC_OVERFLOW", "An aggregate exceeded the finite numerical range.")]
    if denominator == 0:
        warnings.append(_warn("ZERO_DENOMINATOR", "The KPI denominator is zero."))
    elif denominator is not None and denominator < 0:
        warnings.append(_warn("NEGATIVE_DENOMINATOR", "This KPI requires a positive denominator."))
    elif value is None or finite(value) is None:
        warnings.append(_warn("NUMERIC_OVERFLOW", "The result exceeded the finite numerical range."))
        value = None
    if value is not None:
        units["result"] = _result_unit(definition.unit, units)
    return value, denominator, units, observations, warnings


def _result_unit(unit, units):
    return "/".join(units.get(part, part) for part in unit.split("/"))
