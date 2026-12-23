# FP.Ai algorithm evaluation and selection plan

## Principle

There is no useful objective called 'use every algorithm'. Algorithm selection is a model-risk decision: each candidate must solve a defined failure mode, outperform a baseline on a held-out dataset, expose evidence and fit latency, cost, privacy and maintainability constraints.

## Current algorithm inventory

| Component | Current use | Appropriate interpretation | Main risk |
|---|---|---|---|
| Curated phrase/rule matching | Known clause patterns | Deterministic trigger with traceable phrase evidence | Coverage gaps and brittle wording |
| Word/character TF-IDF | Clause representation | Lexical similarity and unusual wording | Refit-per-document vectors are not corpus-comparable |
| K-Means | Clause grouping | Exploratory topic grouping | Forces every clause into a cluster; unstable on tiny samples |
| Isolation Forest | Document-relative outlier signal | Unusualness within one agreement | Outlier does not imply legal risk |
| Readability indices | Clause complexity | Reading difficulty indicator | Complexity does not imply unfairness |
| Optional LLM narrative | Explanation and synthesis | Draft narrative grounded in source excerpts | Hallucinated authorities or unsupported interpretation |
| Regex-based packet extraction | Explicit terms and hierarchy wording | Exact-value extraction with source spans | Scope ambiguity and missed paraphrases |

## Candidate methods to benchmark

### Clause segmentation and extraction
- PyMuPDF / pdfplumber / pypdf for PDF extraction comparison.
- OCRmyPDF + Tesseract for scanned PDFs, with explicit OCR quality warnings.
- Layout-aware extraction (Docling or Unstructured) only after testing table, header, footer and page-order fidelity.
- Section-aware regex baselines versus layout/heading-aware segmentation.
- Preserve page, paragraph and character offsets as first-class metadata.

### Clause matching and retrieval
- BM25 (rank-bm25 or OpenSearch) as an interpretable lexical retrieval baseline.
- TF-IDF cosine similarity as a lightweight baseline.
- Sentence Transformers with a legal-domain model as an optional semantic candidate; compare against the lexical baseline on adjudicated pairs.
- Cross-encoder reranking only if it materially improves precision on hard negative examples.
- RapidFuzz for typo/near-duplicate matching, not legal equivalence.
- MinHash/LSH for large-scale near-duplicate clause discovery, not as a risk classifier.

### Classification and anomaly detection
- Rule-only baseline.
- Logistic Regression / Linear SVM on TF-IDF as transparent supervised baselines.
- Calibrated tree models (Random Forest, ExtraTrees, HistGradientBoosting) only with enough labelled data and grouped validation.
- Isolation Forest / Local Outlier Factor / robust covariance as outlier candidates, reported separately from legal risk.
- HDBSCAN or K-Means only for exploratory topic discovery; do not present cluster IDs as legal categories.
- NLI models for candidate clause-to-playbook entailment/contradiction only after jurisdiction- and contract-specific evaluation.

### Packet reconciliation
- Deterministic typed extraction and unit normalization first.
- Numeric/date/currency parsers with locale-aware normalization.
- Semantic retrieval to propose candidate clause pairs.
- NLI or reviewer-confirmed comparison for materially different wording.
- Keep hierarchy/precedence interpretation human-reviewed.

## Evaluation design

1. Label clauses and clause pairs with qualified reviewers. Record jurisdiction, agreement type, clause category, risk rationale, exact evidence span and adjudication status.
2. Split train/dev/test by source agreement and, where possible, by organization/template family. Avoid leakage from boilerplate copies.
3. Report per-category precision, recall, F1, macro-F1, PR-AUC for imbalanced binary tasks, confusion matrices and false-negative examples.
4. Report bootstrap confidence intervals grouped by contract, not by clause alone.
5. Evaluate extraction separately: character error rate where OCR ground truth exists, section-boundary F1, source-span validity and table-order preservation.
6. Evaluate product utility: accepted findings per review hour, false-positive review burden, packet differences confirmed by counsel, and time saved.
7. Keep a frozen benchmark and version every dataset, ruleset, model, prompt and evaluation run.

## Deployment gates

- No candidate replaces the baseline without a pre-registered metric improvement on a held-out set.
- No legal-risk probability is displayed until calibration and subgroup performance are demonstrated.
- Anomaly signals and readability scores remain separate dimensions.
- LLM outputs must cite source spans and be checked for unsupported citations, missing caveats and fabricated facts.
- Model fallbacks must be visible in telemetry and in analysis provenance.
- Customer documents are not silently used for training or evaluation.

## Immediate engineering priorities

1. Fix packet review so multiple distinct values within one document are not discarded.
2. Add intra-document contradiction regression tests.
3. Stop allowing anomaly/readability alone to imply legal risk; show them as separate review signals.
4. Replace document-local vector fitting with a stable, versioned feature pipeline if cross-document similarity becomes a product feature.
5. Add extraction-quality and source-span validation before expanding the model stack.