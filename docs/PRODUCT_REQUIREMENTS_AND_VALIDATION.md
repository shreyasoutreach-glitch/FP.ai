# FP.Ai product requirements and commercial validation

**Status:** Working product specification, not evidence of market validation.
**Product:** FP.Ai, evidence-led contract review and contract-packet comparison.

## Product thesis

FP.Ai helps a legal, commercial, procurement or deal team find provisions that deserve human attention, verify each finding against the source wording, and reconcile explicit terms across related agreements.

The product is decision support. It does not issue legal opinions, determine enforceability, or replace counsel.

## Initial commercial wedge

**Hypothesis to validate:** Small in-house legal teams, boutique commercial law firms and transaction teams handling repeated agreement reviews may pay for faster first-pass screening and evidence-backed packet comparison.

Do not market to every consumer, freelancer, founder and enterprise simultaneously. Interview buyers and select one segment based on review frequency, cost of missed provisions, manual reconciliation effort, existing tools, security requirements and willingness to run a paid pilot.

A paid pilot is the proof of demand. Downloads, demo usage and positive feedback are not substitutes.

## Core workflow

1. Upload an agreement or a related document packet.
2. Validate file type, size, extraction quality and document identity.
3. Segment the text while preserving exact source offsets.
4. Surface potentially important clauses and structural drafting signals.
5. Show the exact excerpt, location, detection reason, applicable rule and limitations.
6. Compare explicit commercial terms across the packet, including multiple values inside one document.
7. Let a reviewer confirm, dismiss, annotate or escalate each finding.
8. Export a review record with source evidence, model/rule version and reviewer actions.
9. Delete documents and all derived data according to a clear retention policy.

## Functional requirements (FR)

| ID | Requirement | Acceptance evidence |
|---|---|---|
| FR-01 | Accept PDF, DOCX and TXT with strict content validation | Positive and malformed-file tests |
| FR-02 | Preserve source offsets for every clause and finding | Offset round-trip tests against extracted text |
| FR-03 | Report extraction coverage and warn on likely scanned/empty/poor extraction | OCR/extraction fixtures and coverage tests |
| FR-04 | Show every finding with exact source excerpt and why it triggered | API/UI contract tests |
| FR-05 | Separate deterministic rules, statistical outliers and LLM-generated narrative | Finding provenance and method metadata |
| FR-06 | Compare 2–8 related documents for explicit term variations | Packet fixtures with exact evidence |
| FR-07 | Detect multiple conflicting values within a single document | Regression test for intra-document variations |
| FR-08 | Never auto-resolve document hierarchy or legal effect | Negative tests and explicit UI wording |
| FR-09 | Support reviewer disposition, notes and audit history | Persisted reviewer-action tests |
| FR-10 | Export PDF/JSON with source evidence and method/version metadata | Export snapshot tests |
| FR-11 | Provide user-controlled deletion and retention settings | Deletion and retention integration tests |
| FR-12 | Offer a demo that is clearly marked as illustrative | Demo-mode UI and API tests |

## Non-functional requirements (NFR)

| ID | Requirement | Proposed verification |
|---|---|---|
| NFR-01 Security | Tenant isolation for every document, analysis, report and query | Cross-tenant authorization tests |
| NFR-02 Security | No secrets in source control; rotate and scope credentials | Secret scanning and deployment checklist |
| NFR-03 Security | Rate limits work across multiple instances | Shared rate-limit integration test |
| NFR-04 Privacy | Encryption in transit and at rest; configurable retention and deletion | Deployment evidence and deletion tests |
| NFR-05 Privacy | No customer content used for model training by default | Data-flow review and explicit consent controls |
| NFR-06 Reliability | Idempotent analysis jobs and recoverable failures | Retry, duplicate-request and failure-injection tests |
| NFR-07 Performance | Establish p50/p95 upload, extraction, analysis and export budgets using representative documents | Load test; publish measured values, not guesses |
| NFR-08 Explainability | Every deterministic/model signal includes provenance and limitations | Schema validation and UI review |
| NFR-09 Accessibility | Keyboard support, visible focus, contrast and reduced-motion support | Automated axe checks plus manual keyboard review |
| NFR-10 Compatibility | Responsive desktop/tablet/mobile layouts and supported browsers | Playwright viewport matrix |
| NFR-11 Maintainability | Typed API contracts, migrations, reproducible builds and CI gates | CI and migration tests |
| NFR-12 Observability | Structured logs, request IDs, safe error reporting and latency metrics | Integration smoke test; no contract text in logs |

## Risk and score semantics

- A phrase match is a rule trigger, not a legal conclusion.
- An anomaly is unusual relative to a comparison set, not necessarily harmful.
- Readability is a comprehension aid, not evidence of unfairness.
- Risk levels are triage labels. Numeric scores must not be described as calibrated probabilities unless calibrated against an appropriately designed, independently labelled dataset.
- LLM output is advisory, schema-validated and visibly separated from deterministic evidence.
- No clause should be called unenforceable without jurisdiction-specific legal review.

## Validation gates before commercial launch

1. Problem validation: 15–20 structured interviews in one buyer segment. Record workflow, review frequency, current tools, time spent and costly failure modes.
2. Data validation: Obtain a consented, redacted evaluation set with clause-level labels and adjudication by qualified reviewers. Split by source agreement, never by randomly splitting clauses from the same contract.
3. Model validation: Report per-category precision, recall, F1, false-negative examples, false-positive burden and confidence intervals. Use PR-AUC where meaningful. Calibration is required before probability outputs.
4. Workflow validation: Run at least three paid pilots. Measure review time saved, useful findings accepted, false-positive burden, packet inconsistencies caught and repeat usage.
5. Security validation: Complete tenant-isolation, access-control, retention, deletion, dependency, secret and threat-model reviews before real sensitive agreements are accepted.
6. Commercial decision: Continue only if a specific buyer segment repeatedly uses the product and pays for the workflow improvement.

## Explicit non-goals for the first commercial release

- Autonomous legal advice or enforceability decisions.
- Automatic signing, negotiation or redlining without reviewer approval.
- Universal coverage of every jurisdiction and contract type.
- Claims of legal accuracy based solely on demo documents.
- Adding algorithms because they are fashionable rather than because a benchmark shows measurable value.

## UI direction

- Base canvas: very light vanilla/cream, #F8F5EC.
- Primary surfaces and interactive widgets: midnight blue, #142342.
- Text: near-black on cream; white on midnight blue.
- Use editorial typography, restrained borders, deliberate spacing and clear hierarchy.
- Use depth and perspective sparingly for the document/evidence experience. Keep the actual work surface calm, legible and fast.
- Respect reduced-motion settings and provide a non-WebGL/non-motion fallback.