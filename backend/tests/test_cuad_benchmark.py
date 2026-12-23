from __future__ import annotations

import json
import zipfile

from evaluation.evaluate_cuad import (
    answer_spans,
    category_from_qa,
    canonical_category,
    load_cuad_archive,
    metrics,
)


def test_category_is_read_from_cuad_question_id():
    assert category_from_qa({"id": "SAMPLE_AGREEMENT__Non-Compete_0"}) == "Non-Compete"


def test_answer_spans_supports_squad_and_columnar_formats():
    context = "The supplier has uncapped liability for all claims."
    squad = {"answers": [{"text": "uncapped liability", "answer_start": 17}]}
    columnar = {
        "answers": {
            "text": ["uncapped liability"],
            "answer_start": [17],
        }
    }
    assert answer_spans(squad, context) == [(17, 35, "uncapped liability")]
    assert answer_spans(columnar, context) == [(17, 35, "uncapped liability")]


def test_empty_answers_are_a_negative_example():
    assert answer_spans({"answers": {"text": [], "answer_start": []}}, "No clause.") == []


def test_metrics_report_false_positives_and_false_negatives():
    result = metrics([(True, True), (False, True), (True, False), (False, False)])
    assert result == {
        "precision": 0.5,
        "recall": 0.5,
        "f1": 0.5,
        "tp": 1,
        "fp": 1,
        "fn": 1,
        "tn": 1,
        "documents": 4,
    }


def test_loader_finds_squad_json_inside_cuad_zip(tmp_path):
    payload = {
        "data": [{
            "title": "Example",
            "paragraphs": [{
                "context": "Example contract.",
                "qas": [{
                    "id": "Example__Non-Compete_0",
                    "question": "Non-compete",
                    "answers": [],
                }],
            }],
        }]
    }
    archive_path = tmp_path / "cuad.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("CUAD_v1.json", json.dumps(payload))
    assert load_cuad_archive(archive_path)[0]["title"] == "Example"



def test_cuad_category_mapping_is_case_insensitive():
    assert canonical_category("Change Of Control") == "Change of Control"
    assert canonical_category("Ip Ownership Assignment") == "IP Ownership Assignment"
    assert canonical_category("Cap On Liability") == "Cap on Liability"
    assert canonical_category("Unmapped Category") is None
