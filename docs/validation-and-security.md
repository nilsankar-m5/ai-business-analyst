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
| Browser to Flask | The dataset API binds to loopback, validates Host, restricts CORS to the frontend origins and caps request bodies. Mutations require the non-simple `X-Local-Action: 1` header and reject any supplied unapproved Origin. |
| Project and storage | Authorize scoped IDs on every lookup and download. Constrain resolved paths beneath managed roots and account for traversal, symlinks and Windows reparse points. Never modify user sources or protected imported copies. Verify source checksums and write approved transformations as new Parquet versions. |
| Dataset to agent | Treat cells, headers and imported notes as untrusted. Delimit them, minimize their presence in context and enforce tool and project authorization outside the LLM. |
| Provider endpoints | Ollama uses numeric loopback destinations and refuses redirects and cloud-backed models. OpenAI uses the fixed official HTTPS endpoint with certificate verification, disabled redirects and independent credential handling. Future callers must obtain explicit consent before sending business data and minimize the authorized payload. |
| Secrets and diagnostics | Keep credentials out of ordinary SQLite settings, source, logs, SSE and reports. Return masked status only. Redact diagnostics and return stable error codes rather than stack traces or private paths. Credential persistence and removal follow the local lifecycle below. |
| Export and release | Scope report downloads, set safe filenames and media types, sanitize content for the selected format, and exclude private outputs and runtime artifacts from release packages and Git. |

See the [data lifecycle](data-architecture.md), [provider architecture](ai-architecture.md) and [security test plan](testing-strategy.md).

## Dataset API in M7.6–M7.7

The trusted-local model permits local CLI clients to omit Origin when they send the mutation header. The header is a browser cross-origin control and carries no identity. The backend assumes local processes and the configured frontend origins are trusted. User accounts and remote deployment are outside this boundary.

Upload limits apply to actual file bytes and separately to total multipart bytes. Request-local file objects close on teardown and import staging is removed on exit. A retry resends the browser file. Dataset error responses omit private paths, stack traces and submitted cell content. The API returns project-scoped data, and protected versions and sources remain under managed storage.

Cleaning previews use a process-local HMAC secret and random nonce. Their signatures bind project, dataset, source version and checksum, the active version at review, an operation digest and expiry. The database transaction checks active version and successful confirmation replay state. Preview samples stay bounded and the service retains no DataFrame or preview object between requests.

## Analytical execution and saved evidence

Analytics uses the existing loopback Host and CORS rules. The execute route requires the same local action header as dataset mutations. Pydantic validates tagged operations before execution. The scoped storage reader verifies artifact integrity and SQLite foreign keys protect ownership and version association. Persisted chart labels and other dataset strings render as text. Requests are capped at 128,000 bytes and serialized results at 2,000,000 bytes. One analytical execution per Flask process can run at a time. The browser can discard a late response when context changes. An execution already accepted by Flask can still finish and save its result.

## AI provider execution boundary

Ollama normalizes localhost to 127.0.0.1, permits explicit validated loopback IPs and disables ambient proxy settings. The named Ollama service is trusted to report its model deployment honestly. OpenAI requires the caller to supply the key explicitly. The SDK client uses only the configured credential in Authorization, disables ambient proxy settings and does not accept ambient authorization, project or custom headers. The request asks OpenAI not to store the response using `store: false`. This field is separate from provider-level retention policies.

Provider APIs accept explicit messages and function declarations. Dataset attachments, network tools, tool execution, conversation persistence and cloud fallback are absent. The adapter returns sanitized error codes and static diagnostic text. Full prompt and generation logging is outside its behavior.

## AI credential lifecycle

The Python credential service uses Windows `CryptProtectData` and `CryptUnprotectData` in the current-user context with UI prohibited. It validates recovery before publishing a replacement, frees native output buffers, and applies a protected owner/System DACL to the encrypted temporary file before atomic replacement. The non-Windows path declines durable storage. File mode and DACL restrictions complement DPAPI. They do not protect against malicious processes that already have sufficient access under the same Windows account. Python-managed copies do not have guaranteed memory erasure. [ProtectData](https://learn.microsoft.com/en-us/windows/desktop/api/dpapi/nf-dpapi-cryptprotectdata) · [UnprotectData](https://learn.microsoft.com/en-us/windows/desktop/api/dpapi/nf-dpapi-cryptunprotectdata) · [Windows security flags](https://learn.microsoft.com/en-us/windows/win32/secauthz/security-information)

Precedence is explicit session credential, valid protected credential, then an environment key explicitly supplied by the application caller. The service does not search for keys or copy environment credentials into durable storage. Disabling remember removes the previous protected file before accepting the replacement in memory. An encryption, verification or atomic-publication failure leaves any previous valid file in place, uses the replacement in memory, and warns that the old value could be used after restart. Corrupted or unreadable files produce a re-entry warning. An explicitly supplied environment key can still be used. Explicit removal deletes the protected file and clears in-memory access, including any supplied environment key in that store instance. It does not mutate the host environment.

Status contains only the credential mode, presence and safe warning. When the managed OpenAI credential changes, active and prior pending connection states are invalidated. Connection checks use metadata calls without generation. Every later OpenAI generation requires explicit authorization for that call.

## AI REST boundary

AI mutations and synthetic diagnostic POSTs require the local action header and check any supplied Origin against the loopback frontend allowlist. Credential values use masked, transient input and never appear in response models, browser storage or diagnostic URLs. Status responses are uncached. The browser renders model deltas as text. Cloud diagnostics require authorization per request and never attach workspace data. Stream interruption closes client reception without claiming remote termination.

## Agent execution boundaries in M10.3 and M10.4

The service validates the selected version before generation and pins the provider and model on each generation call. An OpenAI request carrying analytical context or evidence still goes through the explicit cloud authorization gate. Tool schemas forbid caller-provided scope fields. Evidence references must resolve under the trusted project and immutable dataset version and match the saved version hash. Caller history, business context, dataset labels and tool results cannot define system messages or authorize tools. Activity records carry typed diagnostics and exclude credentials, raw exceptions and internal model reasoning. Candidate claims await validation in M10.7.

## Conversation and continuation boundaries

Memory and checkpoint operations use trusted project and conversation scope. Messages remain tied to the selected dataset version. Resume reloads the protected dataset to verify its checksum and revalidates stored evidence before claiming the checkpoint. The saved scope contains no reusable cloud authorization. Each subsequent generation still requires the managed connection's explicit cloud approval and current provider/model match.

SQLite stores question text and candidate text after screening for recognizable secret formats. Free-text redaction is pattern-based and cannot identify arbitrary secret strings. Connection settings, credentials, provider exception bodies and reasoning fields stay outside the memory and checkpoint payloads. Tools retain their existing read-only design and argument validation. Any incomplete response content remains outside verified business intelligence.

## Deterministic claim validation in M10.7

A metric key binds the saved result and evidence IDs, trusted project and version, protected artifact checksum, operation, formula, revision, specific metric path, filters, dimensions, unit, denominator and warnings. The validator verifies the version artifact through the existing loader, re-resolves the references and checks snapshot metadata against the stored analytical index. It enumerates supported metric fields and checks the exact proposed path, unit and denominator. An unavailable value cannot validate a numerical claim. The validator applies no unit or currency conversions.

Published prose is generated from checked metrics and closed templates. Interpretations, hypotheses and recommendations require a verified factual basis and retain their labels. Arbitrary causal, predictive and assumption claims are withheld. The factual validator does not establish arbitrary natural-language truth. Correction is limited to one model request and never executes tools. Malformed or unchecked provider text cannot become a published fact.

## Agent API publication and cancellation

The API enforces local origin checks and the existing mutation header. Clients supply a scope selection and request UUID. The server resolves ownership, verifies the immutable dataset version, selects the current managed provider and requires consent for each cloud request. Validation findings and evidence are retrieved through the persisted execution. Evidence requests must match a metric key in that execution's published report and recheck the protected dataset artifact. The stream publishes progress only. Browser disconnection ends reception; cooperative Stop requests halt local execution at a safe boundary. Active conversations cannot be deleted until their execution has stopped.

## M12.3 settings and cleanup boundaries

Application preference updates accept only declared fields and carry no credentials or cloud authorization state. Cleanup uses a one-use, expiring preview tied to file identity. Directory traversal rejects symbolic links, junctions and reparse points. Cleanup accepts no paths and leaves protected originals, databases, reports, analytical results and conversation records intact. [Settings and privacy specification](settings-and-privacy.md).

Report downloads and evidence reads use the same project, dataset and immutable version scope as the saved report. Confirmed report deletion targets that snapshot only. The standalone HTML print document escapes report content and uses a restrictive content security policy. Objective omission applies to the dedicated export field, so report authors should keep secrets out of all report prose.

### Saved analytical results

Saved result, evidence and chart reads require the project and enforce any supplied dataset and version identifiers. Analytics Studio sends both identifiers from the saved row's scope, so a version change cannot silently substitute the active version when opening a historical result. Existing project-only lookups remain supported. The version-mismatch and cross-dataset regressions are recorded in [M13.1–M13.2](../codex-evidence/04-test/M13.1-M13.2-task-log.md).
