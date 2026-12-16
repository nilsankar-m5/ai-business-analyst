"""A bounded single-agent loop. Answers are candidates for later claim validation."""

import json
import re
from datetime import UTC, datetime
from hashlib import sha256
from time import monotonic
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import AwareDatetime, Field, JsonValue

from ai.agent.claim_validation import ClaimEnvelope, EvidenceValidator, ValidationFinding, ValidationReport, metrics
from ai.agent.context import ContextBuilder, ContextInput, compact, data_message, observation, ranked_tools
from ai.agent.continuation import Checkpoint, CheckpointScope, ContinuationPolicy, complete_paragraphs, new_segment
from ai.agent.contracts import AgentContract, AgentError, AgentRequest, AgentResponse, EvidenceReference, ExecutionContext, ToolCallRequest
from ai.agent.state import ExecutionCounters, ExecutionEvent, ExecutionLimits, ExecutionState
from ai.agent.memory import ConversationMemory, safe_text
from ai.agent.token_budget import ContextOverflow, TokenBudget, TokenPolicy, fit_context
from ai.agent.tool_executor import ToolExecutor
from ai.agent.tool_registry import ANALYTICAL_TOOLS
from ai.connection import ConnectionError
from ai.contracts import AssistantToolTurn, FunctionName, Message, StructuredOutput, ToolCall, ToolObservation
from ai.exceptions import ProviderError
from services.import_validation import ImportValidationError


CLAIM_INSTRUCTIONS = (
    'For a final answer return only JSON {"claims":[...]}. A factual item uses category "fact", '
    'key, metric (copy the array), value, unit and denominator from the offered metric. '
    'Use explicit null for an unspecified unit or denominator. Optional decimals requests rounding. '
    'A recommendation uses category "recommendation", the key of a factual item and action '
    '"review_inputs" or "monitor_metric". Do not infer causes, forecasts or missing values. '
    'Use {"claims":[]} if there is insufficient evidence. When using the tool-or-answer envelope, '
    'put this JSON in its answer field.'
)


class ProposedCall(AgentContract):
    name: FunctionName
    arguments: dict[str, JsonValue]


class StructuredReply(AgentContract):
    kind: Literal["tools", "answer"]
    calls: list[ProposedCall] = Field(default_factory=list, max_length=16)
    answer: Annotated[str, Field(max_length=64_000)] = ""


class Activity(AgentContract):
    kind: Literal["accepted", "context_preparing", "context_prepared", "model_started", "tool_requested", "tool_started",
                  "tool_completed", "tool_failed", "evidence_collected", "budget_warning", "candidate",
                  "output_limit_detected", "checkpoint_created", "continuation_requested", "continuation_started",
                  "segment_completed", "continuation_completed", "continuation_deferred", "continuation_limit_reached",
                  "validation_started", "correction_started", "validation_completed",
                  "completed", "failed", "limit_reached", "cancelled"]
    request_id: UUID
    sequence: int
    occurred_at: AwareDatetime
    counters: ExecutionCounters
    tool: FunctionName | None = None
    error: AgentError | None = None


class UsageTotals(AgentContract):
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    reported_responses: int


class AgentRun(AgentContract):
    state: ExecutionState
    response: AgentResponse
    transitions: tuple[ExecutionEvent, ...]
    activities: tuple[Activity, ...]
    budgets: tuple[TokenBudget, ...]
    usage: UsageTotals
    collected_evidence: tuple[EvidenceReference, ...]
    continuations: int = 0
    continuation_required: bool = False
    claims_validated: bool = False
    validation: ValidationReport | None = None


class _Stop(Exception):
    def __init__(self, status, code):
        self.status = status
        self.error = AgentError(code=code)


def _json(text):
    def unique(pairs):
        obj = dict(pairs)
        if len(pairs) != len(obj):
            raise ValueError("Duplicate JSON key.")
        return obj

    def reject_constant(_):
        raise ValueError("Nonfinite JSON is invalid.")

    return json.loads(text, object_pairs_hook=unique, parse_constant=reject_constant)


class AgentOrchestrator:
    def __init__(self, storage, connection, *, registry=ANALYTICAL_TOOLS, clock=monotonic):
        self.connection = connection
        self.registry = registry
        self.executor = ToolExecutor(storage, registry=registry)
        self.builder = ContextBuilder(storage, self.executor)
        self.memory = ConversationMemory(storage, self.executor)
        self.validator = EvidenceValidator(storage, self.executor)
        self.clock = clock

    def run(self, request: AgentRequest, context: ExecutionContext, *, limits=ExecutionLimits(), token_policy=TokenPolicy(),
            context_input=ContextInput(), cancelled=lambda: False, continuation_policy=ContinuationPolicy(),
            validate_claims=True, on_activity=None, concise=False, evidence_only=False):
        request = AgentRequest.model_validate(request)
        context = ExecutionContext.model_validate(context.model_dump())
        state = ExecutionState(context=context, limits=limits)
        return _Run(self, state, TokenPolicy.model_validate(token_policy), cancelled, continuation_policy,
                    validate_claims, on_activity, concise, evidence_only).execute(
            request, ContextInput.model_validate(context_input),
        )

    def resume(self, previous_id, context, *, limits=ExecutionLimits(), token_policy=TokenPolicy(),
               continuation_policy=ContinuationPolicy(), cancelled=lambda: False, validate_claims=True,
               on_activity=None, concise=False):
        state = ExecutionState(context=context, limits=limits)
        policy = TokenPolicy.model_validate(token_policy)
        runner = _Run(self, state, policy, cancelled, continuation_policy, validate_claims, on_activity, concise)
        request, saved = self.memory.prepare_resume(previous_id, context, self.connection, limits)
        return runner.execute(request, ContextInput(existing_evidence=saved.evidence[:5]), saved=saved)


class _Run:
    def __init__(self, service, state, policy, cancelled, continuation_policy, validate_claims, on_activity, concise,
                 evidence_only=False):
        self.service, self.state, self.policy, self.cancelled = service, state, policy, cancelled
        self.start = service.clock()
        self.transitions, self.activities, self.budgets, self.reported = [], [], [], []
        self.evidence, self.calls_seen = {}, set()
        self.continuation_policy = ContinuationPolicy.model_validate(continuation_policy)
        self.segments, self.continuations, self.revision = [], 0, 0
        self.reason = self.provider_finish = None
        self.conversation = state.context.conversation_id is not None
        self.version_hash = None
        self.validate_claims = validate_claims
        self.offered_metrics = {}
        self.on_activity, self.concise = on_activity, concise
        self.evidence_only = evidence_only

    def account(self, **increments):
        old = self.state.counters
        data = {field: getattr(old, field) + change for field, change in increments.items()}
        data["elapsed_seconds"] = max(old.elapsed_seconds, self.service.clock() - self.start)
        self.state = self.state.account(ExecutionCounters(**{**old.model_dump(), **data}))

    def activity(self, kind, *, tool=None, error=None):
        self.activities.append(Activity(kind=kind, request_id=self.state.context.request_id,
                                        sequence=len(self.activities) + 1, occurred_at=datetime.now(UTC),
                                        counters=self.state.counters, tool=tool, error=error))
        if self.on_activity is not None:
            self.on_activity(self.activities[-1])

    def transition(self, phase, error=None):
        self.state, event = self.state.transition(phase, error=error)
        self.transitions.append(event)

    def check(self, *, model=False, tool=False):
        self.account()
        if self.cancelled():
            raise _Stop("cancelled", "cancelled")
        remaining = self.state.remaining
        if remaining.seconds < (0.1 if model else 0.000001) or (
            model and not remaining.model_rounds or tool and not remaining.tool_calls
        ):
            raise _Stop("limit_reached", "limit_reached")

    def execute(self, request, supplied, *, saved=None):
        ctx = self.state.context
        self.objective = safe_text(request.question)
        if self.conversation:
            self.version_hash = saved.version_sha256 if saved else self.service.memory.begin(ctx, self.objective)
            if saved:
                if not self.validate_claims:
                    self.segments.extend(saved.segments)
                self.evidence.update((ref.evidence_id, ref) for ref in saved.evidence)
                self.calls_seen.update(saved.tool_fingerprints)
                self.reason, self.provider_finish = saved.reason, saved.finish_reason
        self.activity("accepted")
        candidate = report = None
        try:
            self.check()
            if self.conversation:
                request = AgentRequest(question=self.objective)
                supplied = self.service.memory.retrieve(ctx, request.question, supplied,
                                                        validated_only=self.validate_claims)
            answer = self.loop(request, supplied, resume=bool(saved))
            self.activity("candidate")
            references = tuple(self.evidence.values())
            if self.validate_claims:
                candidate = answer
                report = self.validate_answer(candidate)
                references = tuple(dict.fromkeys(section.evidence.reference for section in report.sections))
                answer = "\n".join(section.text for section in report.sections)
                if report.status != "validated":
                    limitation = ("Insufficient analytical evidence for a verified answer." if not answer else
                                  "Some claims could not be verified and were withheld.")
                    answer = f"{answer}\n{limitation}".strip()
            self.check()
            response = AgentResponse(context=self.state.context, status="completed", answer=answer,
                                     evidence=references, insufficient_evidence=not references)
            self.transition("completed")
        except ContextOverflow:
            self.activity("budget_warning")
            self.defer("context_limit")
            response = self.finish("limit_reached", AgentError(code="context_limit"))
        except _Stop as error:
            response = self.finish(error.status, error.error)
        except ProviderError as error:
            if error.problem.code in {"interrupted_stream", "read_timeout", "connection_timeout"}:
                self.defer("interrupted")
            response = self.finish("failed", AgentError(code="provider_error", provider_code=error.problem.code))
        except ConnectionError:
            response = self.finish("failed", AgentError(code="provider_error"))
        except ImportValidationError:
            response = self.finish("failed", AgentError(code="tool_scope_unavailable"))
        except (ValueError, RecursionError):
            response = self.finish("failed", AgentError(code="invalid_model_response"))
        except Exception:
            response = self.finish("failed", AgentError(code="internal_error"))
        if self.reason and response.status != "completed":
            self.activity("continuation_deferred")
        self.activity(response.status, error=response.error)

        def total(field):
            reports = [getattr(item, field) for item in self.reported if getattr(item, field) is not None]
            return sum(reports) if reports else None

        usage = UsageTotals(input_tokens=total("input_tokens"), output_tokens=total("output_tokens"),
                            total_tokens=total("total_tokens"), reported_responses=len(self.reported))
        result = AgentRun(state=self.state, response=response, transitions=tuple(self.transitions),
                          activities=tuple(self.activities), budgets=tuple(self.budgets), usage=usage,
                          collected_evidence=tuple(self.evidence.values()), continuations=self.continuations,
                          continuation_required=bool(self.reason and response.status != "completed"),
                          validation=report if response.status == "completed" else None,
                          claims_validated=bool(response.status == "completed" and report and
                                                report.status != "insufficient_evidence"))
        if self.conversation:
            self.service.memory.finish(result, self.checkpoint() if self.revision else None, candidate=candidate)
        return result

    def validate_answer(self, candidate):
        self.activity("validation_started")
        catalog = (self.service.validator.catalog(self.state.context, self.evidence.values(), self.offered_metrics)
                   if self.offered_metrics else {})
        self.check()

        def assess(content):
            try:
                if len(content) > 64_000:
                    raise ValueError("Claim envelope exceeds the validation limit.")
                envelope = ClaimEnvelope.model_validate_json(compact(_json(content)))
            except (ValueError, RecursionError):
                return (), (ValidationFinding(code="malformed_candidate"),)
            return self.service.validator.validate(envelope, catalog)

        sections, findings = assess(candidate)
        audit = findings
        corrected = False
        if (findings or not sections) and catalog and self.state.remaining.model_rounds and self.state.remaining.seconds >= 0.1:
            corrected_content = self.correct_claims(findings, catalog)
            if corrected_content is not None:
                revised, findings = assess(corrected_content)
                audit = (*audit, *findings)
                if revised:
                    corrected = not findings
                    sections = (*sections, *(item for item in revised if item not in sections))
        self.activity("validation_completed")
        status = ("insufficient_evidence" if not sections else
                  "partial" if (audit and not corrected) else "validated")
        return ValidationReport(status=status, sections=sections, findings=audit or (
            (ValidationFinding(code="withheld"),) if not sections else ()
        ), corrected=corrected)

    def correct_claims(self, findings, catalog):
        request_context = (
            Message(role="system", content=CLAIM_INSTRUCTIONS),
            data_message("claim_correction", {"question": self.objective,
                         "findings": [finding.model_dump() for finding in findings],
                         "available": [item.offer() for item in list(catalog.values())[:12]]}),
        )
        try:
            response = self.model_call(request_context, (), (), (), None, self.caps, allow_retry=False)
        except (ContextOverflow, ConnectionError, ProviderError):
            return None
        if (response.status == "completed" and response.provider == self.state.context.provider
                and response.finish_reason == "stop" and not response.tool_calls):
            return response.content
        return None

    def checkpoint(self):
        ctx = self.state.context
        return Checkpoint(context=CheckpointScope(**ctx.model_dump(exclude={"cloud_authorized"})),
                          version_sha256=self.version_hash, objective=self.objective,
                          segments=tuple(self.segments), evidence=tuple(self.evidence.values()),
                          counters=self.state.counters, remaining=self.state.remaining, budgets=tuple(self.budgets),
                          reports=tuple(self.reported), reason=self.reason, finish_reason=self.provider_finish,
                          continuations=self.continuations, tool_fingerprints=tuple(sorted(self.calls_seen)))

    def defer(self, reason):
        if not self.conversation:
            return
        self.reason = reason
        self.revision = self.service.memory.save_checkpoint(self.checkpoint(), self.revision)
        if self.revision == 1:
            self.activity("checkpoint_created")

    def add_segment(self, content):
        text = new_segment(self.segments, safe_text(content))
        if not text:
            return False
        if len(text) > 16000 or len(self.segments) >= 16 or sum(map(len, self.segments)) + len(text) > 60000:
            raise _Stop("limit_reached", "limit_reached")
        self.segments.append(text)
        self.activity("segment_completed")
        return True

    def finish(self, status, error):
        self.account()
        self.transition(status, error)
        return AgentResponse(context=self.state.context, status=status, error=error)

    def loop(self, request, supplied, *, resume=False):
        ctx = self.state.context
        self.transition("preparing_context")
        if self.on_activity is not None:
            self.activity("context_preparing")
        status = self.service.connection.status()
        model = status.selection.selected if status.selection else None
        if status.state != "connected" or not model or (status.provider, model.id) != (ctx.provider, ctx.model):
            raise _Stop("failed", "provider_error")
        caps = model.capabilities
        self.caps = caps
        native = caps.tool_calling == "supported"
        if "unsupported" in (caps.text_generation, caps.conversational) or (
            not native and caps.structured_output != "supported"
        ):
            raise _Stop("failed", "unsupported_agent_capability")
        required, optional, refs = self.service.builder.build(request, ctx, supplied, concise=self.concise,
                                                               evidence_only=self.evidence_only)
        if self.validate_claims:
            required = (Message(role="system", content=required[0].content + " " + CLAIM_INSTRUCTIONS),
                        *required[1:])
        self.evidence.update((ref.evidence_id, ref) for ref in refs)
        if self.validate_claims:
            for ref in self.evidence.values():
                snapshot = self.service.executor.get_evidence(ctx, ref)
                if snapshot is not None:
                    required = (*required, data_message("claim_metrics", self.metric_offers(snapshot, ref)))
        if resume:
            included = {ref.evidence_id for ref in refs}
            for ref in self.evidence.values():
                if ref.evidence_id not in included:
                    snapshot = self.service.executor.get_evidence(ctx, ref)
                    if snapshot is None:
                        raise _Stop("failed", "evidence_unavailable")
                    required = (*required, data_message("existing_evidence", observation(snapshot, ref)))
        self.check()
        candidates = [] if self.evidence_only else ranked_tools(self.service.registry, request.question, focused=self.concise)[:3]
        structured = None if native else StructuredOutput(name="agent_reply", schema=StructuredReply.model_json_schema())
        for count in range(len(candidates), -1 if self.evidence_only else 0, -1):
            offered = candidates[:count]
            definitions = tuple(item.provider_definition() for item in offered)
            tools = definitions if native else ()
            base = required if native else (*required, data_message("tool_protocol", {
                "instruction": "Return kind tools with calls or kind answer with an answer.",
                "tools": [{"name": tool.name, "arguments_schema": tool.parameters} for tool in definitions],
            }))
            try:
                _, initial = fit_context(base, (), tools, structured, caps, self.policy)
                if count > 1 and initial.estimated_input + initial.reserved_output + initial.safety_margin + 900 > initial.context_window:
                    continue
            except ContextOverflow:
                continue
            break
        else:
            raise ContextOverflow("No tool schema fits alongside required context.")
        self.activity("context_prepared")
        self.transition("requesting_model")
        transcript = []
        allowed = {item.name for item in offered}
        continuing, next_continuation = resume, False
        while True:
            current = tuple(transcript)
            if continuing:
                current = (*current, data_message("continuation", {
                    "completed_sections": self.segments,
                    "remaining_objective": "Finish the original request. Return only new answer text. Reuse tool observations.",
                    "remaining": self.state.remaining.model_dump(),
                }))
            response = self.model_call(base, current, optional, tools, structured, caps,
                                       continuation=next_continuation)
            next_continuation = False
            if response.provider != ctx.provider:
                raise _Stop("failed", "invalid_model_response")
            if response.status == "incomplete":
                self.provider_finish = response.finish_reason
                if response.finish_reason == "length":
                    self.activity("output_limit_detected")
                    if self.conversation and native and not response.tool_calls and not self.validate_claims:
                        for part in complete_paragraphs(response.content):
                            self.add_segment(part)
                    self.defer("length")
                    if self.conversation and self.continuations < self.continuation_policy.max_requests:
                        self.activity("continuation_requested")
                        if self.state.remaining.model_rounds and self.state.remaining.seconds >= 0.1:
                            self.check(model=True)
                            continuing = True
                            next_continuation = True
                            continue
                    if self.conversation:
                        self.activity("continuation_limit_reached")
                else:
                    self.defer("unknown" if response.finish_reason == "unknown" else "incomplete")
                raise _Stop("limit_reached", "limit_reached")
            if response.status == "cancelled":
                raise _Stop("cancelled", "cancelled")
            if self.conversation and response.finish_reason == "unknown":
                self.provider_finish = "unknown"
                self.defer("unknown")
                raise _Stop("limit_reached", "limit_reached")
            if response.status != "completed":
                raise _Stop("failed", "invalid_model_response")
            calls, answer = self.decode(response, native)
            if calls and self.evidence_only:
                raise _Stop("failed", "invalid_model_response")
            if not calls:
                if continuing and not self.validate_claims:
                    if not self.add_segment(answer):
                        self.defer(self.reason or "incomplete")
                        raise _Stop("limit_reached", "limit_reached")
                    self.activity("continuation_completed")
                    answer = "\n\n".join(self.segments)
                elif continuing:
                    self.activity("continuation_completed")
                self.transition("validating_response")
                return answer
            self.transition("executing_tool")
            observations = self.dispatch(calls, allowed)
            self.transition("processing_evidence")
            if native:
                transcript.extend((AssistantToolTurn(calls=tuple(calls), content=response.content), *observations))
            else:
                transcript.extend((
                    Message(role="assistant", content=response.content),
                    data_message("tool_observations", [item.model_dump(mode="json") for item in observations]),
                ))
            self.transition("requesting_model")

    def model_call(self, base, transcript, optional, tools, structured, caps, *, continuation=False, allow_retry=True):
        ctx = self.state.context
        while True:
            self.check(model=True)
            messages, budget = fit_context(base, optional, tools, structured, caps, self.policy,
                                           transcript=transcript)
            self.check(model=True)
            self.budgets.append(budget)
            if budget.optional_omitted:
                self.activity("budget_warning")
            if continuation:
                self.continuations += 1
                self.activity("continuation_started")
                continuation = False
            self.account(model_rounds=1)
            if not allow_retry:
                self.activity("correction_started")
            self.activity("model_started")
            try:
                response = self.service.connection.generate(
                    messages, allow_cloud=ctx.cloud_authorized, expected_connection=(ctx.provider, ctx.model),
                    max_output_tokens=budget.reserved_output, timeout=min(120.0, max(0.1, self.state.remaining.seconds)),
                    tools=tools, structured_output=structured,
                    **({"concise": True} if self.concise and ctx.provider == "ollama" else {}),
                )
            except ProviderError as error:
                # A rate-limit rejection is safe to retry. Ambiguous network failures and partial output are not.
                if not allow_retry or error.problem.code != "rate_limited" or not error.problem.retryable:
                    raise
                self.check()
                if not self.state.remaining.transient_retries:
                    raise _Stop("limit_reached", "limit_reached") from None
                self.check(model=True)
                self.account(transient_retries=1)
                continue
            if any(value is not None for value in response.usage.model_dump().values()):
                self.reported.append(response.usage)
            self.check()
            return response

    def decode(self, response, native):
        if native:
            calls = response.tool_calls
            answer = response.content.strip()
        else:
            if response.tool_calls:
                raise ValueError("Unexpected native calls.")
            reply = StructuredReply.model_validate(_json(response.content))
            calls = tuple(ToolCall(name=item.name, arguments=compact(item.arguments)) for item in reply.calls)
            answer = reply.answer.strip()
            if (reply.kind == "tools" and (not calls or answer)) or (reply.kind == "answer" and calls):
                raise ValueError("Inconsistent structured response.")
        if len(calls) > 16 or (not calls and not answer):
            raise ValueError("Invalid model turn.")
        if native and self.state.context.provider == "openai":
            ids = [call.id for call in calls]
            if any(not id_ for id_ in ids) or len(set(ids)) != len(ids):
                raise ValueError("OpenAI tool call IDs must be present and unique per turn.")
        return calls, answer

    def dispatch(self, calls, allowed):
        ctx = self.state.context
        observations = []
        for call in calls:
            self.check(tool=True)
            self.account(tool_calls=1)
            name = call.name if call.name in allowed else None
            self.activity("tool_requested", tool=name)
            error = None
            data = None
            try:
                if name is None:
                    error = AgentError(code="unknown_tool")
                else:
                    spec = self.service.registry.get(name)
                    args = spec.arguments.model_validate(_json(call.arguments)).model_dump(mode="json")
                    signature = (ctx.project_id, ctx.dataset_id, ctx.version_id, name, args)
                    fingerprint = sha256(json.dumps(signature, sort_keys=True, ensure_ascii=False,
                                                      allow_nan=False).encode()).hexdigest()
                    if fingerprint in self.calls_seen:
                        error = AgentError(code="repeated_tool")
                    else:
                        self.calls_seen.add(fingerprint)
                        proposal = ToolCallRequest(call_id=uuid4(), name=name, arguments=args)
                        self.check()
                        self.activity("tool_started", tool=name)
                        result = self.service.executor.execute(ctx, proposal)
                        self.check()
                        error, data = result.error, result.data
                        for ref in result.evidence:
                            snapshot = self.service.executor.get_evidence(ctx, ref)
                            if snapshot is not None:
                                data = observation(snapshot, ref)
                                if ref.evidence_id not in self.evidence:
                                    self.evidence[ref.evidence_id] = ref
                                    self.activity("evidence_collected", tool=name)
                                if self.validate_claims:
                                    data["claim_metrics"] = self.metric_offers(snapshot, ref)
                            else:
                                error = AgentError(code="evidence_unavailable")
            except (ValueError, RecursionError):
                error = AgentError(code="invalid_tool_arguments")
            self.activity("tool_failed" if error else "tool_completed", tool=name, error=error)
            observations.append(ToolObservation(
                name=call.name, call_id=call.id,
                content=compact({"untrusted_tool_data": error.model_dump(mode="json") if error else data}),
            ))
        return observations

    def metric_offers(self, snapshot, ref):
        entries = metrics(snapshot, ref)
        selected = []
        question = self.objective.casefold()
        question_terms = set(re.findall(r"\w+", question))
        for item in entries:
            labels = " ".join(item.metric).casefold()
            terms = set(re.findall(r"\w+", labels))
            score = len(terms.intersection(question_terms))
            if item.metric[-1] == "percentage_difference" and any(word in question for word in ("growth", "percent")):
                score += 1
            selected.append((score, item))
        offers = []
        for _, item in sorted(selected, key=lambda entry: -entry[0])[:8]:
            self.offered_metrics[item.key] = True
            offers.append(item.offer())
        return offers
