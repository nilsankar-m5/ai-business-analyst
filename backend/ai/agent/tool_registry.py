"""Read-only analytical tool inventory and provider declarations."""

from copy import copy
from dataclasses import dataclass, field
from typing import Annotated, Literal

from pydantic import Field, create_model

from ai.agent.contracts import AgentContract, ToolDefinition, ToolExecutionResult
from analytics.contracts import (
    ChartRequest, CorrelationRequest, GroupComparisonRequest, KPIRequest, OutlierRequest,
    PeriodComparisonRequest, Scope, StatisticsRequest, TrendRequest,
)


class ProfileRequest(Scope):
    operation: Literal["profile"] = "profile"
    top_values: int = Field(default=5, ge=0, le=10)


class QualityRequest(Scope):
    operation: Literal["quality"] = "quality"


_SCOPE_FIELDS = {"project_id", "dataset_id", "version_id"}


def _arguments(request, *, chart_source=False):
    excluded = _SCOPE_FIELDS | ({"filters"} if chart_source else {"operation"})
    fields = {
        name: (info.annotation, copy(info))
        for name, info in request.model_fields.items() if name not in excluded
    }
    if chart_source:
        fields["operation"] = (request.model_fields["operation"].annotation, ...)
    elif request is ChartRequest:
        fields["source"] = (
            Annotated[_ChartTrend | _ChartGroups | _ChartCorrelation, Field(discriminator="operation")] | None,
            Field(default=None),
        )
    name = request.__name__.removesuffix("Request") + ("ChartSource" if chart_source else "Arguments")
    return create_model(name, __base__=AgentContract, **fields)


_ChartTrend = _arguments(TrendRequest, chart_source=True)
_ChartGroups = _arguments(GroupComparisonRequest, chart_source=True)
_ChartCorrelation = _arguments(CorrelationRequest, chart_source=True)


@dataclass(frozen=True)
class RegisteredTool:
    name: str
    description: str
    request: type[Scope]
    arguments: type[AgentContract] = field(init=False)
    result: type[ToolExecutionResult] = field(default=ToolExecutionResult, init=False)

    def __post_init__(self):
        object.__setattr__(self, "arguments", _arguments(self.request))
        self.provider_definition()

    @property
    def operation(self):
        return self.request.model_fields["operation"].default

    @property
    def required_inputs(self):
        return tuple(name for name, info in self.arguments.model_fields.items() if info.is_required())

    def provider_definition(self):
        return ToolDefinition(name=self.name, description=self.description,
                              parameters=self.arguments.model_json_schema())


class ToolRegistry:
    def __init__(self, tools):
        self._tools = {}
        for tool in tools:
            if tool.name in self._tools:
                raise ValueError("Analytical tool identifiers must be unique.")
            self._tools[tool.name] = tool

    def get(self, name):
        return self._tools.get(name)

    def tools(self):
        return tuple(self._tools.values())

    def provider_definitions(self):
        return tuple(tool.provider_definition() for tool in self._tools.values())


ANALYTICAL_TOOLS = ToolRegistry((
    RegisteredTool("profile_dataset", "Summarize data types, missing values, frequencies and inferred and corrected roles.", ProfileRequest),
    RegisteredTool("assess_data_quality", "Assess confirmed and potential quality issues in the selected records.", QualityRequest),
    RegisteredTool("descriptive_statistics", "Calculate descriptive statistics for selected columns and filters.", StatisticsRequest),
    RegisteredTool("business_kpi", "Calculate a registered business KPI with validated role mappings and units.", KPIRequest),
    RegisteredTool("historical_trend", "Aggregate a metric into UTC time buckets and measure observed changes.", TrendRequest),
    RegisteredTool("period_comparison", "Compare a metric across two historical date ranges.", PeriodComparisonRequest),
    RegisteredTool("correlation", "Calculate pairwise Pearson or Spearman correlation for numeric columns.", CorrelationRequest),
    RegisteredTool("group_comparison", "Compare an aggregate or KPI across categorical or calendar groups.", GroupComparisonRequest),
    RegisteredTool("outlier_detection", "Flag potential outliers using IQR or Z-scores.", OutlierRequest),
    RegisteredTool("chart_data", "Build a bounded chart specification from a compatible analytical operation or numeric columns.", ChartRequest),
))
