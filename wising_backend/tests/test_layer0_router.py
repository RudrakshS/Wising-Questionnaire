"""
tests/test_layer0_router.py — 28 tests covering all jurisdiction outcomes.
Expanded from 14 → 28 to cover boundary conditions, cross-product
independence, pass-through field isolation, and spec-driven validation.
"""
import pytest
from app.engine.layer0_router import evaluate_india_flag, evaluate_us_flag, evaluate_jurisdiction
from app.models.layer0 import Jurisdiction, Layer0State


def l0(**kw) -> Layer0State:
    return Layer0State(**kw)


# ═══════════════════════════════════════════════════════════════════════
# INDIA FLAG TESTS (10 tests)
# ═══════════════════════════════════════════════════════════════════════

def test_india_flag_citizen():
    assert evaluate_india_flag(l0(is_indian_citizen=True)) is True

def test_india_flag_pio():
    assert evaluate_india_flag(l0(is_indian_citizen=False, is_pio_or_oci=True)) is True

def test_india_flag_days_gt0():
    assert evaluate_india_flag(l0(india_days=1)) is True

def test_india_flag_days_zero():
    assert evaluate_india_flag(l0(india_days=0)) is False

def test_india_flag_source_income():
    assert evaluate_india_flag(l0(has_india_source_income_or_assets=True)) is True

def test_india_flag_none_inputs():
    assert evaluate_india_flag(l0()) is False

def test_india_flag_pio_with_zero_days():
    """PIO with 0 india_days still triggers india_flag via PIO status."""
    assert evaluate_india_flag(l0(is_indian_citizen=False, is_pio_or_oci=True, india_days=0)) is True

def test_india_flag_boundary_day_1():
    """Exactly 1 day in India triggers india_flag."""
    assert evaluate_india_flag(l0(india_days=1, is_indian_citizen=False)) is True

def test_india_flag_source_income_only():
    """Non-citizen, non-PIO, zero days, but India source income → flag True."""
    assert evaluate_india_flag(l0(
        is_indian_citizen=False, is_pio_or_oci=False,
        india_days=0, has_india_source_income_or_assets=True
    )) is True

def test_india_flag_all_false_explicit():
    """All India inputs explicitly False/0 → flag False."""
    assert evaluate_india_flag(l0(
        is_indian_citizen=False, is_pio_or_oci=False,
        india_days=0, has_india_source_income_or_assets=False
    )) is False


# ═══════════════════════════════════════════════════════════════════════
# US FLAG TESTS (10 tests)
# ═══════════════════════════════════════════════════════════════════════

def test_us_flag_citizen():
    assert evaluate_us_flag(l0(is_us_citizen=True)) is True

def test_us_flag_green_card():
    assert evaluate_us_flag(l0(has_green_card=True)) is True

def test_us_flag_days_present():
    assert evaluate_us_flag(l0(was_in_us_this_year=True, us_days=90)) is True

def test_us_flag_days_zero():
    """was_in_us=True but us_days=0 → us_flag False (no actual presence)."""
    assert evaluate_us_flag(l0(was_in_us_this_year=True, us_days=0)) is False

def test_us_flag_source_income():
    assert evaluate_us_flag(l0(has_us_source_income_or_assets=True)) is True

def test_us_flag_none_inputs():
    assert evaluate_us_flag(l0()) is False

def test_us_flag_green_card_no_us_days():
    """Green card holder with no US days still has us_flag=True."""
    assert evaluate_us_flag(l0(has_green_card=True, was_in_us_this_year=False, us_days=None)) is True

def test_us_flag_was_in_us_false_with_days():
    """was_in_us=False means us_days are irrelevant for the presence condition."""
    assert evaluate_us_flag(l0(was_in_us_this_year=False, us_days=200)) is False

def test_us_flag_source_income_only():
    """No US status, no days, but US source income → us_flag True."""
    assert evaluate_us_flag(l0(
        is_us_citizen=False, has_green_card=False,
        was_in_us_this_year=False, us_days=0,
        has_us_source_income_or_assets=True
    )) is True

def test_us_flag_all_false_explicit():
    """All US inputs explicitly False/0 → us_flag False."""
    assert evaluate_us_flag(l0(
        is_us_citizen=False, has_green_card=False,
        was_in_us_this_year=False, us_days=0,
        has_us_source_income_or_assets=False
    )) is False


# ═══════════════════════════════════════════════════════════════════════
# JURISDICTION DERIVATION TESTS (8 tests)
# ═══════════════════════════════════════════════════════════════════════

def test_jurisdiction_dual():
    s = l0(is_indian_citizen=True, india_days=45, has_india_source_income_or_assets=True,
           is_us_citizen=True, was_in_us_this_year=True, us_days=220)
    result = evaluate_jurisdiction(s)
    assert result.jurisdiction == Jurisdiction.DUAL
    assert result.india_flag is True
    assert result.us_flag is True

def test_jurisdiction_india_only():
    s = l0(is_indian_citizen=True, india_days=200)
    result = evaluate_jurisdiction(s)
    assert result.jurisdiction == Jurisdiction.INDIA_ONLY

def test_jurisdiction_us_only():
    """Non-Indian US citizen with no India exposure → US_ONLY."""
    s = l0(is_indian_citizen=False, is_pio_or_oci=False, india_days=0,
           has_india_source_income_or_assets=False,
           is_us_citizen=True, was_in_us_this_year=True, us_days=300)
    result = evaluate_jurisdiction(s)
    assert result.jurisdiction == Jurisdiction.US_ONLY
    assert result.india_flag is False
    assert result.us_flag is True

def test_jurisdiction_none():
    result = evaluate_jurisdiction(l0())
    assert result.jurisdiction == Jurisdiction.NONE

def test_jurisdiction_none_all_explicit_false():
    """Foreign national with all fields explicitly False/0 → NONE."""
    s = l0(is_indian_citizen=False, is_pio_or_oci=False, india_days=0,
           has_india_source_income_or_assets=False,
           is_us_citizen=False, has_green_card=False,
           was_in_us_this_year=False, us_days=0,
           has_us_source_income_or_assets=False)
    result = evaluate_jurisdiction(s)
    assert result.jurisdiction == Jurisdiction.NONE

def test_jurisdiction_dual_nri_with_us_income():
    """Indian citizen with 45 days + US source assets → DUAL."""
    s = l0(is_indian_citizen=True, india_days=45,
           has_us_source_income_or_assets=True)
    result = evaluate_jurisdiction(s)
    assert result.jurisdiction == Jurisdiction.DUAL

def test_jurisdiction_india_source_income_only():
    """Non-citizen with India rental property only → INDIA_ONLY."""
    s = l0(is_indian_citizen=False, is_pio_or_oci=False, india_days=0,
           has_india_source_income_or_assets=True)
    result = evaluate_jurisdiction(s)
    assert result.jurisdiction == Jurisdiction.INDIA_ONLY

def test_jurisdiction_us_source_income_only():
    """Non-Indian with US brokerage account only → US_ONLY."""
    s = l0(is_indian_citizen=False, is_pio_or_oci=False, india_days=0,
           has_india_source_income_or_assets=False,
           has_us_source_income_or_assets=True)
    result = evaluate_jurisdiction(s)
    assert result.jurisdiction == Jurisdiction.US_ONLY


# ═══════════════════════════════════════════════════════════════════════
# PASS-THROUGH FIELD ISOLATION (2 tests)
# ═══════════════════════════════════════════════════════════════════════

def test_passthrough_liable_to_tax_does_not_affect_flags():
    """liable_to_tax_in_another_country is pass-through — must NOT change any flag."""
    base = l0(is_indian_citizen=True, india_days=45)
    with_liable = l0(is_indian_citizen=True, india_days=45, liable_to_tax_in_another_country=True)
    assert evaluate_india_flag(base) == evaluate_india_flag(with_liable)
    assert evaluate_us_flag(base) == evaluate_us_flag(with_liable)

def test_passthrough_employment_departure_does_not_affect_flags():
    """left_india_for_employment is pass-through — must NOT change any flag."""
    base = l0(is_indian_citizen=True, india_days=100)
    with_emp = l0(is_indian_citizen=True, india_days=100, left_india_for_employment_this_year=True)
    assert evaluate_india_flag(base) == evaluate_india_flag(with_emp)
    assert evaluate_us_flag(base) == evaluate_us_flag(with_emp)
    r1 = evaluate_jurisdiction(base)
    r2 = evaluate_jurisdiction(with_emp)
    assert r1.jurisdiction == r2.jurisdiction


# ═══════════════════════════════════════════════════════════════════════
# CROSS-PRODUCT INDEPENDENCE (2 tests)
# ═══════════════════════════════════════════════════════════════════════

def test_flags_evaluated_independently():
    """India flag and US flag must not influence each other."""
    # Set India inputs only → US flag should be False regardless
    s = l0(is_indian_citizen=True, india_days=200, has_india_source_income_or_assets=True)
    assert evaluate_india_flag(s) is True
    assert evaluate_us_flag(s) is False

    # Set US inputs only → India flag should be False regardless
    s2 = l0(is_us_citizen=True, was_in_us_this_year=True, us_days=300)
    assert evaluate_india_flag(s2) is False
    assert evaluate_us_flag(s2) is True

def test_jurisdiction_is_pure_cartesian_product():
    """jurisdiction is strictly the cartesian product of india_flag × us_flag."""
    combos = [
        (True, True, Jurisdiction.DUAL),
        (True, False, Jurisdiction.INDIA_ONLY),
        (False, True, Jurisdiction.US_ONLY),
        (False, False, Jurisdiction.NONE),
    ]
    for india, us, expected_jur in combos:
        s = l0()
        if india:
            s.is_indian_citizen = True
        if us:
            s.is_us_citizen = True
        result = evaluate_jurisdiction(s)
        assert result.india_flag == india, f"india_flag mismatch for ({india}, {us})"
        assert result.us_flag == us, f"us_flag mismatch for ({india}, {us})"
        assert result.jurisdiction == expected_jur, (
            f"Expected {expected_jur} for ({india}, {us}), got {result.jurisdiction}"
        )
