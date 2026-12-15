# Validation and security

## Validation pipeline

~~~mermaid
flowchart TD
    Input["Validate and scope input"] --> Tool["Validate and authorize tool arguments"]
    Tool --> Output["Parse structured response"]
    Output --> Verify["Check numbers, evidence, version and business context"]
    Verify --> Gate{"Claims supported?"}
    Gate -->|Yes| Emit["Emit validated findings and uncertainty"]
    Gate -->|First failure and budget remains| Repair["Corrective evidence and one regeneration"]
    Repair --> Output
    Gate -->|Still invalid or budget exhausted| Fallback["Return verified analytical fallback"]
~~~

Classify claims as verified findings, evidence-supported interpretations, hypotheses or insufficient evidence. Require each significant dataset-derived claim to reference evidence. Check claims against original evidence values, filters, dataset version, context, units, rounding tolerance and relevant business rules. Flag unsupported causal language and disclose uncertainty. Use qualitative severity only when the evidence and criteria support it. Arbitrary AI confidence percentages are excluded.

Proposed modules are schema_validator.py, numerical_validator.py, evidence_validator.py, claim_validator.py and response_validator.py. Pydantic checks structure. Custom verification checks evidence IDs, numeric values, provenance and policy. For an invalid claim, identify the mismatch, provide corrective evidence, allow one corrective regeneration within the overall run budget and revalidate. If it still fails, return the verified analytical results and explain what could not be supported. Semantic checks have limited coverage. Ambiguity defaults to qualified language or withheld claims. Only progress and validated response sections are published via SSE.

## Local trust boundaries

| Boundary | Control |
| --- | --- |
| Browser to Flask | Loopback bind, validate Host and allowed origins, restrict Flask-CORS to configured origins, apply request limits and require an origin-bound local session or token for protected operations. Exact bootstrap and CSRF strategy are implementation decisions. |
| Project and storage | Authorize scoped IDs on every lookup and download. Constrain resolved paths beneath managed roots and account for traversal, symlinks and Windows reparse points. Keep originals immutable and use derived copies only with approval. |
| Dataset to agent | Treat cells, headers and imported notes as untrusted. Delimit them, minimize their presence in context and enforce tool and project authorization outside the LLM. |
| Provider endpoints | Constrain Ollama to approved local destinations initially. Validate configured URLs and redirects so provider settings cannot expose unrestricted outbound requests. Keep OpenAI traffic on the approved provider endpoint and require explicit consent before including business data. Disclose scope and redact or minimize payloads. |
| Secrets and diagnostics | Keep credentials out of ordinary SQLite settings, source, logs, SSE and reports. Return masked status only. Redact diagnostics and return stable error codes rather than stack traces or private paths. The credential store and retention policy are implementation decisions. |
| Export and release | Scope report downloads, set safe filenames and media types, sanitize content for the selected format, and exclude private outputs and runtime artifacts from release packages and Git. |

See the [data lifecycle](data-architecture.md), [provider architecture](ai-architecture.md) and [security test plan](testing-strategy.md).
