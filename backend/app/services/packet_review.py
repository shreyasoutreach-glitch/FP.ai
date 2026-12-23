"""Evidence-first comparison of explicit terms across a related contract packet.

Only narrow, deterministic facts are compared. Different values are reported as
variations requiring human context, never automatically labelled contradictions.
"""
import re
from collections import defaultdict
from typing import Any


_SMALL_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_NUMBER = r"(?:\d{1,3}|" + "|".join(_SMALL_NUMBERS) + r")(?:\s*\(\s*\d{1,3}\s*\))?"

PATTERNS: dict[str, tuple[str, re.Pattern[str]]] = {
    "notice_period_days": ("Notice period", re.compile(rf"\b(?:at least\s+|not less than\s+|minimum of\s+)?({_NUMBER})\s*(?:calendar\s+|business\s+)?days?\s*(?:['’]?\s*)?(?:prior\s+)?(?:written\s+)?notice\b", re.I)),
    "payment_due_days": ("Payment deadline", re.compile(rf"\b(?:within|no later than|not later than)\s+({_NUMBER})\s*days?\s+(?:of|after|from)\s+(?:receipt|submission|delivery|invoice|acceptance)\b", re.I)),
    "term_months": ("Agreement term", re.compile(rf"\b(?:initial\s+)?(?:term|period)\s+(?:of\s+)?({_NUMBER})\s*(months?|years?)\b", re.I)),
    "confidentiality_survival_years": ("Confidentiality survival", re.compile(rf"\b(?:confidentiality|confidential obligations?|obligations of confidentiality)\b.{{0,100}}?\b(?:survive|continues? for|remain in force for|for a period of)\s+({_NUMBER})\s*(years?)\b", re.I)),
    "non_compete_years": ("Restrictive covenant duration", re.compile(rf"\b(?:non[- ]compete|not compete|competing business|restraint of trade)\b.{{0,140}}?\b({_NUMBER})\s*(years?|months?)\b", re.I)),
    "arbitration_seat": ("Arbitration seat", re.compile(r"\b(?:seat|place) of arbitration\s*(?:shall be|is|:)?\s*([A-Z][A-Za-z .'-]{1,60}?)(?:[.;,\n]|$)", re.I)),
    "governing_law": ("Governing law", re.compile(r"\b(?:governed by|governing law(?: shall be)?|laws of)\s+(?:the\s+)?(?:State of\s+)?([A-Z][A-Za-z .'-]{1,60}?)(?:\s+(?:without regard|excluding conflict)|[.;,\n]|$)", re.I)),
}


def _normalize_number(raw: str) -> int:
    value = raw.strip().casefold().split("(", 1)[0].strip()
    return int(value) if value.isdigit() else _SMALL_NUMBERS[value]


def _normalize(key: str, raw: str) -> str:
    value = " ".join(raw.strip().casefold().split())
    if key == "term_months":
        match = re.match(r"(.+?)\s*(month|year)", value)
        if match:
            return str(_normalize_number(match.group(1)) * (12 if match.group(2).startswith("year") else 1))
    if key in {"confidentiality_survival_years", "non_compete_years"}:
        match = re.match(r"(.+?)\s*(year|month)", value)
        if match:
            return str(_normalize_number(match.group(1)) * (12 if match.group(2).startswith("year") else 1))
    if key in {"notice_period_days", "payment_due_days"}:
        return str(_normalize_number(value))
    return value.rstrip(" .,")

def extract_explicit_terms(document_id: str, document_name: str, text: str) -> list[dict[str, Any]]:
    facts: list[dict[str, Any]] = []
    for key, (label, pattern) in PATTERNS.items():
        seen: set[str] = set()
        for match in pattern.finditer(text or ""):
            raw = match.group(1).strip()
            normalized = _normalize(key, raw)
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            start = max(0, text.rfind("\n", 0, match.start()) + 1)
            end_candidates = [p for p in (text.find("\n", match.end()), text.find(".", match.end())) if p >= 0]
            end = min(end_candidates) + 1 if end_candidates else min(len(text), match.end() + 180)
            excerpt = text[start:end].strip()
            facts.append({
                "fact_type": key,
                "label": label,
                "value": raw,
                "normalized_value": normalized,
                "document_id": document_id,
                "document_name": document_name,
                "excerpt": excerpt[:700],
                "start_char": start,
                "end_char": end,
            })
    return facts


def compare_contract_packet(documents: list[dict[str, Any]]) -> dict[str, Any]:
    if len(documents) < 2:
        raise ValueError("Select at least two analysed documents.")
    if len(documents) > 8:
        raise ValueError("A packet can contain at most eight documents.")

    facts: list[dict[str, Any]] = []
    for doc in documents:
        facts.extend(extract_explicit_terms(
            str(doc["id"]), str(doc["name"]), str(doc.get("text") or "")
        ))

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for fact in facts:
        grouped[fact["fact_type"]].append(fact)

    variations: list[dict[str, Any]] = []
    for key, group in grouped.items():
        # Preserve every distinct value per source document. Keeping only the
        # first match hid contradictions inside a single agreement.
        by_document: dict[str, list[dict[str, Any]]] = defaultdict(list)
        seen_per_document: dict[str, set[str]] = defaultdict(set)
        for fact in group:
            document_id = fact["document_id"]
            normalized = fact["normalized_value"]
            if normalized in seen_per_document[document_id]:
                continue
            seen_per_document[document_id].add(normalized)
            by_document[document_id].append(fact)

        distinct_values = {
            fact["normalized_value"]
            for document_facts in by_document.values()
            for fact in document_facts
        }
        documents_with_multiple_values = [
            document_id for document_id, document_facts in by_document.items()
            if len(document_facts) > 1
        ]
        if len(distinct_values) < 2:
            continue
        if len(by_document) < 2 and not documents_with_multiple_values:
            continue

        label = group[0]["label"]
        intra_document_variation = bool(documents_with_multiple_values)
        explanation = (
            f"More than one explicit {label.lower()} value appears within the same uploaded document(s). "
            "This may reflect different parties, scopes or exceptions, or an internal drafting inconsistency."
            if intra_document_variation else
            f"The uploaded packet contains different explicit {label.lower()} values. "
            "This may be intentional because the documents have different scopes, or it may need reconciliation."
        )
        variations.append({
            "id": key,
            "fact_type": key,
            "label": label,
            "status": "intra_document_variation" if intra_document_variation else "different_terms_found",
            "same_document_variation": intra_document_variation,
            "documents_with_multiple_values": documents_with_multiple_values,
            "explanation": explanation,
            "documents": [
                fact for document_facts in by_document.values() for fact in document_facts
            ],
            "next_step": (
                "Check the quoted provisions together, identify the parties and scopes each one applies to, "
                "and confirm the intended hierarchy or exception. Do not assume one value overrides another."
            ),
        })

    # Surface direct textual hierarchy language with its own evidence. It is not
    # used to auto-resolve a variation because interpreting scope still needs review.
    hierarchy_terms = re.compile(
        r"\b(?:notwithstanding anything to the contrary|prevail(?:s)? to the extent of any conflict|"
        r"in the event of any inconsistency|order of precedence|supersedes and replaces|"
        r"amends and restates|entire agreement)\b",
        re.I,
    )
    hierarchy_evidence = []
    for doc in documents:
        text = doc.get("text") or ""
        for match in hierarchy_terms.finditer(text):
            start = max(0, text.rfind("\n", 0, match.start()) + 1)
            end_candidates = [p for p in (text.find("\n", match.end()), text.find(".", match.end())) if p >= 0]
            end = min(end_candidates) + 1 if end_candidates else min(len(text), match.end() + 180)
            hierarchy_evidence.append({
                "document_id": str(doc["id"]),
                "document_name": str(doc["name"]),
                "excerpt": text[start:end].strip()[:700],
                "start_char": start,
                "end_char": end,
                "matched_language": match.group(0),
            })

    return {
        "documents_compared": [
            {"id": str(doc["id"]), "name": str(doc["name"]), "contract_type": doc.get("contract_type", "Unknown")}
            for doc in documents
        ],
        "summary": {
            "documents": len(documents),
            "explicit_terms_found": len(facts),
            "term_variations": len(variations),
            "hierarchy_clauses_found": len(hierarchy_evidence),
        },
        "variations": variations,
        "hierarchy_evidence": hierarchy_evidence,
        "coverage": {
            "method": "deterministic extraction of a limited set of explicit textual terms",
            "not_checked": [
                "semantic equivalence expressed in materially different language",
                "whether documents legally form one transaction or have the same parties",
                "whether an amendment validly supersedes another document",
                "all defined-term dependencies and cross-clause interactions",
                "handwritten, scanned, image-only or layout-dependent content",
            ],
            "warning": (
                "A difference is not automatically a contradiction. Different documents may intentionally govern "
                "different parties, periods or scopes. No legal priority or enforceability conclusion is made."
            ),
        },
    }
