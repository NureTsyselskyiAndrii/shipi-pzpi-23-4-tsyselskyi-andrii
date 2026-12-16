import re

import pytest

from agent.environment import (CONTROLS, NOT_FOUND, OWASP_RISKS, lookup_owasp_risk,
                               normalize_risk, suggest_control)


def test_existing_risk():
    result = lookup_owasp_risk("a05")
    assert result.startswith("a05: A05:2025 Injection")


@pytest.mark.parametrize("raw", ["A05:2025", " a5 ", "5", "Injection", "ін’єкції", "A05_2025"])
def test_argument_is_normalized(raw):
    assert normalize_risk(raw) == "a05"
    assert lookup_owasp_risk(raw).startswith("a05:")


def test_highest_rank_ids():
    assert normalize_risk("10") == "a10"
    assert normalize_risk("A10:2025 - Mishandling of Exceptional Conditions") == "a10"


@pytest.mark.parametrize("raw", ["a11", "clickjacking", "0", "A04:2021-Insecure Design"])
def test_unknown_risk(raw):
    assert lookup_owasp_risk(raw).startswith(NOT_FOUND)


def test_suggest_control_existing_and_unknown():
    assert suggest_control("A03").startswith("a03 controls (A03:2025): 1) ")
    assert suggest_control("xss-filter").startswith(NOT_FOUND)


def test_environment_requirements():
    """5-10 об'єктів, латинські ідентифікатори, опис 1-3 речення, заходи для кожного."""
    assert 5 <= len(OWASP_RISKS) <= 10
    assert set(CONTROLS) == set(OWASP_RISKS)
    for key, item in OWASP_RISKS.items():
        assert re.fullmatch(r"[a-z0-9]+", key)
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", item["description"]) if s]
        assert 1 <= len(sentences) <= 3, key
