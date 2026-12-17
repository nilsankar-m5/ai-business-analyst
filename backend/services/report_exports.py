"""Standalone exports rendered from an immutable executive report snapshot."""

from dataclasses import dataclass
from html import escape
import json
import re

from services.import_validation import ImportValidationError
from services.report_contracts import SECTION_TITLES


_BRAND = "Nilsankar's Lab"
_TAGLINE = "Explore. Experiment. Discover."
_MARKDOWN = re.compile(r"([\\`*_{}\[\]()#+!|~:=\-])")
_STYLE = """
:root { color-scheme: light; font: 16px/1.55 system-ui,sans-serif; color: #192b42; background: #eef3f8 }
body { margin: 0 auto; max-width: 58rem; background: white; padding: clamp(1rem, 4vw, 3rem); overflow-wrap: anywhere }
header { border-bottom: .3rem solid #27558a; padding-bottom: 1rem }
header p:first-child { color: #24528b; font-weight: 700 } h1,h2,h3 { line-height: 1.2 }
section { border-bottom: 1px solid #ccdae7; padding: .5rem 0 } p { white-space: pre-wrap }
h2,h3 { break-after: avoid } footer { margin-top: 2rem; color: #42546b }
@page { margin: 18mm } @media print { :root, body { background: white; color: black } body { max-width: none; padding: 0 } }
"""


@dataclass(frozen=True)
class ReportExport:
    filename: str
    content_type: str
    content: bytes


def _json(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)


def _blocks(report, group_numbers, include_objective):
    """Render each format from the same ordered document content."""
    yield 0, f"{_BRAND} · {_TAGLINE}"
    yield 1, report.title
    if include_objective:
        yield 0, report.objective
    yield 0, f"Report {report.id} · Schema {report.schema_version} · Generated {report.created_at.isoformat()}"
    yield 0, (f"Project {report.scope.project_id} · Dataset {report.scope.dataset_id} · "
              f"Version {report.scope.version_id} · SHA-256 {report.version_sha256}")
    if report.period:
        yield 0, f"Reporting period {report.period.start} to {report.period.end} (end exclusive)."
    for section in report.sections:
        yield 2, SECTION_TITLES[section.id]
        for line in section.narrative:
            yield 0, line
        for item in section.findings:
            yield 3, item.title
            yield 0, f"{item.kind.replace('_', ' ').capitalize()} · {item.origin.replace('_', ' ')}"
            yield 0, item.text
            if item.value is not None:
                value = format(item.value, ",") if group_numbers else str(item.value)
                yield 0, f"Value {value}{' ' + item.unit if item.unit else ''}"
            if item.denominator is not None:
                value = format(item.denominator, ",") if group_numbers else str(item.denominator)
                yield 0, f"Denominator {value}"
            if item.dimensions:
                yield 0, "Calculation scope " + _json(item.dimensions)
            yield 0, "Evidence " + ", ".join(str(ref) for ref in item.evidence_ids)
        if section.evidence_ids and not section.findings:
            yield 0, "Evidence " + ", ".join(str(ref) for ref in section.evidence_ids)
    yield 2, "Report provenance and notes"
    for source in report.sources:
        yield 0, (f"{source.kind} {source.result_id} · {source.status.replace('_', ' ')}"
                  + (f" · {source.generated_at.isoformat()}" if source.generated_at else ""))
    for label, lines in (("Methodology", report.methodology), ("Assumptions", report.assumptions),
                         ("Limitations", report.limitations)):
        if lines:
            yield 3, label
            for line in lines:
                yield 0, line
    yield 2, "Evidence register"
    if not report.evidence:
        yield 0, "No in-scope evidence was captured."
    for item in report.evidence:
        yield 3, str(item.reference.evidence_id)
        yield 0, (f"{item.operation} · {item.formula} · {item.method} · revision {item.method_revision} · "
                  f"{item.generated_at.isoformat()} · {item.status}")
        yield 0, f"Analytical result {item.reference.result_id} · Version {item.reference.version_id}"
        yield 0, "Filters " + _json(item.filters)
        yield 0, "Parameters " + _json(item.parameters)
        yield 0, "Units " + _json(item.units)
        if item.denominator is not None:
            yield 0, f"Denominator {item.denominator}"
        for warning in item.warnings:
            yield 0, warning


def _html(report, group_numbers, include_objective):
    tags = {0: "p", 1: "h1", 2: "h2", 3: "h3"}
    parts = ["<header>"]
    opened = False
    for level, text in _blocks(report, group_numbers, include_objective):
        if level == 2:
            parts.append("</section><section>" if opened else "</header><section>")
            opened = True
        parts.append(f"<{tags[level]}>{escape(text)}</{tags[level]}>")
    parts.append("</section>")
    content = "\n".join(parts)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
        f"<title>{escape(report.title)}</title><style>{_STYLE}</style></head>"
        f"<body><main>{content}</main><footer>{escape(_BRAND)} · {_TAGLINE}</footer></body></html>\n"
    )


def _markdown(report, group_numbers, include_objective):
    def literal(text):
        text = escape(text, quote=False).replace("\r", " ").replace("\n", " ")
        escaped = _MARKDOWN.sub(r"\\\1", text)
        return re.sub(r"^(\d+)\.(?=\s)", r"\1\\.", escaped)

    return "\n\n".join(
        ("#" * level + " " if level else "") + literal(text)
        for level, text in _blocks(report, group_numbers, include_objective)
    ) + "\n"


def render_report(report, format, *, group_numbers=False, include_objective=True):
    if format == "html":
        suffix, content_type, content = "html", "text/html", _html(report, group_numbers, include_objective)
    elif format == "markdown":
        suffix, content_type, content = "md", "text/markdown", _markdown(report, group_numbers, include_objective)
    elif format == "json":
        suffix, content_type = "json", "application/json"
        payload = report.model_dump(mode="json")
        if not include_objective:
            payload["objective"] = "Omitted by export preference."
        content = _json({"brand": _BRAND, "tagline": _TAGLINE, "report": payload})
        content = content.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026") + "\n"
    else:
        raise ImportValidationError("REPORT_EXPORT_FORMAT", "Choose HTML, Markdown or JSON.", 422)
    return ReportExport(f"executive-report-{report.id}.{suffix}", f"{content_type}; charset=utf-8", content.encode("utf-8"))
