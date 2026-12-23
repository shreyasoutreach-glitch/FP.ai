"""Run FP.Ai's real review pipeline against CUAD's lawyer-labelled contracts.

This benchmark measures whether FP.Ai finds the clause types CUAD annotators marked
and whether the detected clause overlaps the cited evidence. It does NOT measure
legal correctness, enforceability, or whether a clause is commercially harmful.

Download the official CUAD data.zip and run:
  python evaluation/evaluate_cuad.py --zip data/cuad/data.zip --output reports/cuad.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.engine import FPMLEngine
from app.services.extractor import segment_into_clauses


# Only map labels whose meaning is close enough to an existing FP.Ai category.
# Do not force superficially similar labels into a category.
CUAD_TO_FP = {
    "Non-Compete": {"non_compete"},
    "Change of Control": {"change_of_control"},
    "Governing Law": {"governing_law"},
    "IP Ownership Assignment": {"ip_ownership"},
    "Termination for Convenience": {"termination"},
    "Uncapped Liability": {"liability"},
    "Cap on Liability": {"limitation_of_liability"},
    "Liquidated Damages": {"penalty"},
    "Anti-Assignment": {"assignment"},
    "Renewal Term": {"auto_renewal"},
    "Notice Period to Terminate Renewal": {"auto_renewal", "termination"},
}


def category_from_qa(qa: dict[str, Any]) -> str | None:
    """Read the category from CUAD's stable QA id, with a question fallback."""
    qa_id = str(qa.get("id", ""))
    match = re.search(r"__(.+?)_\d+$", qa_id)
    if match:
        return match.group(1).strip()
    question = str(qa.get("question", ""))
    match = re.search(r'related to "([^"]+)"', question, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None


def canonical_category(category: str | None) -> str | None:
    """Match CUAD category labels without case-sensitive spelling drift."""
    if not category:
        return None
    return next(
        (known for known in CUAD_TO_FP if known.casefold() == category.casefold()),
        None,
    )


def answer_spans(qa: dict[str, Any], context: str) -> list[tuple[int, int, str]]:
    """Support both SQuAD answer lists and Hugging Face columnar answer objects."""
    answers = qa.get("answers") or []
    if isinstance(answers, dict):
        texts = answers.get("text") or []
        starts = answers.get("answer_start") or []
        pairs = zip(texts, starts)
    elif isinstance(answers, list):
        pairs = (
            (item.get("text", ""), item.get("answer_start", -1))
            for item in answers if isinstance(item, dict)
        )
    else:
        return []

    spans: list[tuple[int, int, str]] = []
    for text, start in pairs:
        text = str(text or "").strip()
        if not text:
            continue
        try:
            start = int(start)
        except (TypeError, ValueError):
            start = -1
        if start < 0 or context[start:start + len(text)] != text:
            start = context.find(text)
        if start >= 0:
            spans.append((start, start + len(text), text))
    return spans


def load_cuad_archive(path: Path) -> list[dict[str, Any]]:
    """Find the SQuAD-style CUAD JSON inside the official data archive."""
    with zipfile.ZipFile(path) as archive:
        candidates = [
            item for item in archive.infolist()
            if item.filename.lower().endswith(".json")
        ]
        candidates.sort(key=lambda item: item.file_size, reverse=True)
        for item in candidates:
            try:
                with archive.open(item) as handle:
                    payload = json.load(handle)
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            if isinstance(payload, dict) and isinstance(payload.get("data"), list):
                if payload["data"] and isinstance(payload["data"][0], dict):
                    if "paragraphs" in payload["data"][0]:
                        return payload["data"]
    raise ValueError("Could not find the SQuAD-style CUAD JSON in the supplied ZIP.")


def align_clauses(context: str, clauses: list[str]) -> list[tuple[int, int]]:
    """Recover source offsets for the existing segmenter's exact text slices."""
    aligned: list[tuple[int, int]] = []
    cursor = 0
    for clause in clauses:
        start = context.find(clause, cursor)
        if start < 0:
            start = context.find(clause)
        if start < 0:
            aligned.append((-1, -1))
            continue
        end = start + len(clause)
        aligned.append((start, end))
        cursor = end
    return aligned


def metrics(rows: list[tuple[bool, bool]]) -> dict[str, Any]:
    tp = sum(actual and predicted for actual, predicted in rows)
    fp = sum((not actual) and predicted for actual, predicted in rows)
    fn = sum(actual and (not predicted) for actual, predicted in rows)
    tn = sum((not actual) and (not predicted) for actual, predicted in rows)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "documents": len(rows),
    }


def evaluate(data: list[dict[str, Any]], max_documents: int = 0) -> dict[str, Any]:
    engine = FPMLEngine()
    per_category: dict[str, list[tuple[bool, bool]]] = defaultdict(list)
    rule_per_category: dict[str, list[tuple[bool, bool]]] = defaultdict(list)
    evidence_total = 0
    evidence_found = 0
    false_positives: list[dict[str, str]] = []
    false_negatives: list[dict[str, str]] = []
    processed = 0
    skipped = 0
    unmapped: dict[str, int] = defaultdict(int)

    for article in data:
        title = str(article.get("title") or article.get("id") or f"contract-{processed}")
        paragraphs = article.get("paragraphs") or []
        if not paragraphs:
            skipped += 1
            continue

        chunks: list[str] = []
        category_spans: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
        category_seen: set[str] = set()
        offset = 0

        for paragraph in paragraphs:
            context = str(paragraph.get("context") or "")
            if not context.strip():
                continue
            chunks.append(context)
            for qa in paragraph.get("qas") or []:
                raw_category = category_from_qa(qa)
                if not raw_category:
                    continue
                category = canonical_category(raw_category)
                if category is None:
                    unmapped[raw_category] += 1
                    continue
                category_seen.add(category)
                for start, end, text in answer_spans(qa, context):
                    category_spans[category].append((start + offset, end + offset, text))
            offset += len(context) + 2

        if not chunks or not category_seen:
            skipped += 1
            continue
        context = "\n\n".join(chunks)
        clauses = segment_into_clauses(context)
        if not clauses:
            skipped += 1
            continue

        offsets = align_clauses(context, clauses)
        analysed = engine.analyze_clauses(clauses, document_id=title)
        predicted_full: dict[str, list[tuple[int, int, str]]] = defaultdict(list)
        predicted_rules: dict[str, list[tuple[int, int, str]]] = defaultdict(list)

        for clause, span, result in zip(clauses, offsets, analysed):
            start, end = span
            if start < 0:
                continue
            category = str(result.category)
            predicted_full[category].append((start, end, clause))
            pattern, _, _ = engine._pattern_match(clause)
            if pattern:
                predicted_rules[str(pattern.category.value)].append((start, end, clause))

        for category in category_seen:
            mapped = CUAD_TO_FP[category]
            gold = category_spans.get(category, [])
            actual = bool(gold)
            predicted = any(predicted_full.get(name) for name in mapped)
            rule_predicted = any(predicted_rules.get(name) for name in mapped)
            per_category[category].append((actual, predicted))
            rule_per_category[category].append((actual, rule_predicted))

            if actual:
                for gold_start, gold_end, gold_text in gold:
                    evidence_total += 1
                    if any(
                        pred_start < gold_end and pred_end > gold_start
                        for name in mapped
                        for pred_start, pred_end, _ in predicted_full.get(name, [])
                    ):
                        evidence_found += 1
                if not predicted and len(false_negatives) < 30:
                    false_negatives.append({
                        "contract": title,
                        "category": category,
                        "gold_excerpt": gold[0][2][:500],
                    })
            elif predicted and len(false_positives) < 30:
                sample = next(
                    (item[2] for name in mapped for item in predicted_full.get(name, [])),
                    "",
                )
                false_positives.append({
                    "contract": title,
                    "category": category,
                    "predicted_excerpt": sample[:500],
                })

        processed += 1
        if max_documents and processed >= max_documents:
            break

    category_metrics = {
        category: metrics(rows) for category, rows in sorted(per_category.items())
    }
    rule_metrics = {
        category: metrics(rows) for category, rows in sorted(rule_per_category.items())
    }
    evaluated = [item["f1"] for item in category_metrics.values()]
    rule_evaluated = [item["f1"] for item in rule_metrics.values()]
    return {
        "dataset": "CUAD v1",
        "dataset_url": "https://github.com/The-Atticus-Project/cuad",
        "dataset_license": "CC BY 4.0 (CUAD annotations; underlying SEC contracts have separate rights/status)",
        "scope": "Clause-category presence and source-span coverage only; not legal-risk accuracy.",
        "documents_processed": processed,
        "documents_skipped": skipped,
        "categories_evaluated": len(category_metrics),
        "unmapped_category_counts": dict(sorted(unmapped.items())),
        "macro_f1_full_pipeline": round(sum(evaluated) / len(evaluated), 4) if evaluated else 0.0,
        "macro_f1_rule_only": round(sum(rule_evaluated) / len(rule_evaluated), 4) if rule_evaluated else 0.0,
        "gold_evidence_span_recall": round(evidence_found / evidence_total, 4) if evidence_total else 0.0,
        "gold_evidence_spans": evidence_total,
        "gold_evidence_spans_covered": evidence_found,
        "per_category_full_pipeline": category_metrics,
        "per_category_rule_only": rule_metrics,
        "false_positive_examples": false_positives,
        "false_negative_examples": false_negatives,
        "limitations": [
            "CUAD covers selected SEC-filed commercial agreements, not the full population of contracts.",
            "CUAD labels identify clause types, not whether a clause is unfair, harmful, enforceable or a loophole.",
            "Only categories with a close mapping to FP.Ai's current taxonomy are scored.",
            "A detected category is not proof that the model's risk rating is correct.",
            "No CUAD data is used to train or tune the model in this evaluation run.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark FP.Ai against CUAD.")
    parser.add_argument("--zip", required=True, type=Path, help="Official CUAD data.zip")
    parser.add_argument("--output", type=Path, default=Path("cuad-report.json"))
    parser.add_argument("--max-documents", type=int, default=0, help="0 evaluates all contracts.")
    args = parser.parse_args()
    if not args.zip.exists():
        raise FileNotFoundError(args.zip)
    data = load_cuad_archive(args.zip)
    report = evaluate(data, max_documents=args.max_documents)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "documents_processed": report["documents_processed"],
        "categories_evaluated": report["categories_evaluated"],
        "macro_f1_full_pipeline": report["macro_f1_full_pipeline"],
        "macro_f1_rule_only": report["macro_f1_rule_only"],
        "gold_evidence_span_recall": report["gold_evidence_span_recall"],
        "unmapped_category_counts": report["unmapped_category_counts"],
        "per_category_full_pipeline": report["per_category_full_pipeline"],
        "per_category_rule_only": report["per_category_rule_only"],
        "false_positive_examples": report["false_positive_examples"][:8],
        "false_negative_examples": report["false_negative_examples"][:8],
        "report": str(args.output),
    }, indent=2))


if __name__ == "__main__":
    main()
