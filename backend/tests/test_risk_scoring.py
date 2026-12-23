from app.ml.engine import FPMLEngine
from app.core.knowledge_base import RiskLevel


def test_risk_score_breakdown_is_transparent_and_bounded():
    engine = FPMLEngine()
    result = engine._calculate_clause_risk_breakdown(
        risk_level=RiskLevel.HIGH,
        anomaly_score=-0.25,
        readability=20.0,
        fk_grade=18.0,
        flag_count=3,
    )

    assert result["base_score"] == 65.0
    assert result["anomaly_boost"] == 0.0
    assert result["red_flag_boost"] == 7.5
    assert result["readability_penalty"] == 0.0
    assert result["total"] == 72.5
    assert result["total"] == sum(result[key] for key in (
        "base_score", "anomaly_boost", "readability_penalty", "red_flag_boost"
    ))
    assert 0.0 <= result["total"] <= 100.0


def test_unmatched_clause_has_zero_pattern_match_strength():
    engine = FPMLEngine()
    pattern, flags, match_strength = engine._pattern_match(
        "Blue elephants enjoy quiet gardens beside the river."
    )
    assert pattern is None
    assert flags == []
    assert match_strength == 0.0



def test_anomaly_and_readability_alone_never_create_high_legal_risk():
    engine = FPMLEngine()
    level, category = engine._heuristic_classify(
        "A uniquely phrased, unusually long and difficult provision with no identified risk trigger.",
        is_anomaly=True,
        readability=5.0,
        fk_grade=24.0,
    )
    assert level == RiskLevel.LOW
    assert category.value == "indeterminate"


def test_generic_indemnity_wording_is_not_automatically_critical():
    engine = FPMLEngine()
    level, category = engine._heuristic_classify(
        "The supplier shall indemnify the customer against third-party claims.",
        is_anomaly=False,
        readability=60.0,
        fk_grade=12.0,
    )
    assert level == RiskLevel.MEDIUM
    assert category.value == "indemnity"
