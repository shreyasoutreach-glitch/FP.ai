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



def test_generic_ip_definition_is_not_misclassified_as_non_compete():
    pattern, _, _ = FPMLEngine()._pattern_match(
        '"Intellectual Property Rights" means rights existing anywhere in the world '
        'associated with patents, trademarks, copyrights and technology.'
    )
    assert pattern is None or pattern.category != ClauseCategory.NON_COMPETE


def test_generic_damages_wording_is_not_misclassified_as_liquidated_damages():
    pattern, _, _ = FPMLEngine()._pattern_match(
        'A party is not liable for failure to perform due to circumstances beyond its control.'
    )
    assert pattern is None or pattern.category != ClauseCategory.PENALTY


def test_general_limitation_phrases_do_not_create_uncapped_liability():
    pattern, _, _ = FPMLEngine()._pattern_match(
        'Including without limitation, any and all claims, consequential and indirect damages.'
    )
    assert pattern is None or pattern.category != ClauseCategory.LIABILITY


def test_explicit_liability_cap_is_detected():
    pattern, flags, _ = FPMLEngine()._pattern_match(
        'The aggregate liability of either party shall not exceed USD 100,000.'
    )
    assert pattern is not None
    assert pattern.category == ClauseCategory.LIMITATION_OF_LIABILITY
    assert flags


def test_assignment_restriction_is_detected():
    pattern, flags, _ = FPMLEngine()._pattern_match(
        'Neither party shall assign this Agreement without prior written consent.'
    )
    assert pattern is not None
    assert pattern.category == ClauseCategory.ASSIGNMENT
    assert flags
