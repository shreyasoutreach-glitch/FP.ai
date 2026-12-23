from app.core.knowledge_base import ClauseCategory, ClausePattern, RiskLevel
from app.ml import engine as engine_module
from app.ml.engine import FPMLEngine


def make_pattern(name, category, level, phrases):
    return ClausePattern(
        category=category,
        risk_level=level,
        name=name,
        description="test pattern",
        legal_basis="test only",
        red_flag_phrases=phrases,
    )


def test_pattern_evidence_only_contains_phrases_from_winning_pattern(monkeypatch):
    winning = make_pattern(
        "alpha",
        ClauseCategory.LIABILITY,
        RiskLevel.CRITICAL,
        ["alpha marker"],
    )
    losing = make_pattern(
        "beta",
        ClauseCategory.CONFIDENTIALITY,
        RiskLevel.LOW,
        ["beta marker", "beta clause"],
    )
    monkeypatch.setattr(
        engine_module,
        "CLAUSE_KNOWLEDGE_BASE",
        [winning, losing],
    )

    pattern, flags, _ = FPMLEngine()._pattern_match(
        "alpha marker; beta marker; beta clause"
    )

    assert pattern.name == "alpha"
    assert flags == ["alpha marker"]


def test_phrase_match_uses_word_boundaries(monkeypatch):
    pattern = make_pattern(
        "capacity",
        ClauseCategory.LIABILITY,
        RiskLevel.HIGH,
        ["cap"],
    )
    monkeypatch.setattr(engine_module, "CLAUSE_KNOWLEDGE_BASE", [pattern])

    result, flags, strength = FPMLEngine()._pattern_match(
        "The supplier has capacity to perform the services."
    )

    assert result is None
    assert flags == []
    assert strength == 0.0
