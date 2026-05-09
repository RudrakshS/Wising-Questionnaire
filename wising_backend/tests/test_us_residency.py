"""
tests/test_us_residency.py — 14 tests covering the US SPT cascade.
Expanded from 5 → 14 to cover boundary conditions, exempt individuals,
closer connection override, Green Card priority, and dual-status paths.

Priority cascade per US-001 / layer1_us_v2_final.jsonc:
  P1: US citizen → US_CITIZEN
  P2: Green Card (unsurrendered) → RESIDENT_ALIEN
  P3: SPT met + no closer connection → RESIDENT_ALIEN
  P4: First-year choice / mid-year GC → DUAL_STATUS
  P5: Everything else → NON_RESIDENT_ALIEN
"""
from app.engine.us_residency import evaluate_us_residency
from app.models.us_residency import ExemptIndividualStatus, USResidency, USResidencyDetail


def usd(**kw) -> USResidencyDetail:
    return USResidencyDetail(**kw)


# ═══════════════════════════════════════════════════════════════════════
# PRIORITY 1 — US CITIZEN (1 test)
# ═══════════════════════════════════════════════════════════════════════

def test_priority_1_us_citizen():
    r = evaluate_us_residency(usd(is_us_citizen=True))
    assert r.status == USResidency.US_CITIZEN and r.priority == 1


# ═══════════════════════════════════════════════════════════════════════
# PRIORITY 2 — GREEN CARD (3 tests)
# ═══════════════════════════════════════════════════════════════════════

def test_priority_2_green_card_unsurrendered():
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=True, i407_surrendered_date=None,
    ))
    assert r.status == USResidency.RESIDENT_ALIEN and r.priority == 2

def test_green_card_takes_priority_over_spt():
    """Green Card (P2) takes priority even if SPT also met (P3)."""
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=True,
        us_days_current_year=200, us_days_minus_1_year=200, us_days_minus_2_years=200,
        exempt_individual_status=ExemptIndividualStatus.NONE,
    ))
    assert r.status == USResidency.RESIDENT_ALIEN and r.priority == 2

def test_green_card_surrendered_mid_year():
    """Green Card surrendered (I-407 filed) mid-year → dual status."""
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=True,
        i407_surrendered_date="2026-06-15",
        us_days_current_year=100,
        us_days_minus_1_year=200,
        us_days_minus_2_years=200,
        exempt_individual_status=ExemptIndividualStatus.NONE,
    ))
    assert r.status == USResidency.DUAL_STATUS and r.priority == 4


# ═══════════════════════════════════════════════════════════════════════
# PRIORITY 3 — SPT MET (5 tests)
# ═══════════════════════════════════════════════════════════════════════

def test_priority_3_spt_met():
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=False,
        us_days_current_year=190, us_days_minus_1_year=120, us_days_minus_2_years=60,
        exempt_individual_status=ExemptIndividualStatus.NONE,
        closer_connection_claim=False,
    ))
    assert r.status == USResidency.RESIDENT_ALIEN and r.priority == 3
    assert r.spt_met is True

def test_spt_exactly_183_weighted():
    """Weighted sum exactly 183 → SPT met (boundary: 120 + 120/3 + 120/6 = 180, need more).
    Using 122 + 122/3 + 122/6 = 122 + 40.67 + 20.33 = 183 exactly."""
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=False,
        us_days_current_year=122, us_days_minus_1_year=122, us_days_minus_2_years=122,
        exempt_individual_status=ExemptIndividualStatus.NONE,
        closer_connection_claim=False,
    ))
    # Weighted: 122 + 40.67 + 20.33 = 183
    assert r.spt_met is True

def test_spt_31_day_minimum_not_met():
    """Current year < 31 days → SPT NOT met even if weighted sum > 183."""
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=False,
        us_days_current_year=25, us_days_minus_1_year=365, us_days_minus_2_years=365,
        exempt_individual_status=ExemptIndividualStatus.NONE,
    ))
    # Weighted: 25 + 121.67 + 60.83 = 207.5 but <31 current year → fails
    assert r.spt_met is False

def test_closer_connection_overrides_spt():
    """SPT met but closer_connection_claim=True → NRA (form 8840)."""
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=False,
        us_days_current_year=150, us_days_minus_1_year=150, us_days_minus_2_years=150,
        exempt_individual_status=ExemptIndividualStatus.NONE,
        closer_connection_claim=True,
    ))
    assert r.status == USResidency.NON_RESIDENT_ALIEN

def test_f1_student_exempt_days():
    """F-1 student: exempt days excluded from SPT computation."""
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=False,
        us_days_current_year=200, us_days_minus_1_year=200, us_days_minus_2_years=200,
        exempt_individual_status=ExemptIndividualStatus.F_STUDENT,
    ))
    # Exempt individual → days don't count toward SPT
    assert r.status == USResidency.NON_RESIDENT_ALIEN


# ═══════════════════════════════════════════════════════════════════════
# PRIORITY 4 — DUAL STATUS (2 tests)
# ═══════════════════════════════════════════════════════════════════════

def test_priority_4_dual_status_first_year_choice():
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=False,
        us_days_current_year=60, us_days_minus_1_year=30, us_days_minus_2_years=0,
        exempt_individual_status=ExemptIndividualStatus.NONE,
        first_year_choice_election=True,
    ))
    assert r.status == USResidency.DUAL_STATUS and r.priority == 4

def test_first_year_choice_no_spt():
    """First year choice without SPT met → still DUAL_STATUS."""
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=False,
        us_days_current_year=40, us_days_minus_1_year=0, us_days_minus_2_years=0,
        exempt_individual_status=ExemptIndividualStatus.NONE,
        first_year_choice_election=True,
    ))
    assert r.status == USResidency.DUAL_STATUS


# ═══════════════════════════════════════════════════════════════════════
# PRIORITY 5 — NRA (2 tests)
# ═══════════════════════════════════════════════════════════════════════

def test_priority_5_nra():
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=False,
        us_days_current_year=40, us_days_minus_1_year=20, us_days_minus_2_years=10,
        exempt_individual_status=ExemptIndividualStatus.NONE,
    ))
    assert r.status == USResidency.NON_RESIDENT_ALIEN and r.priority == 5

def test_nra_zero_days():
    """Zero days across all years → NRA."""
    r = evaluate_us_residency(usd(
        is_us_citizen=False, has_green_card=False,
        us_days_current_year=0, us_days_minus_1_year=0, us_days_minus_2_years=0,
        exempt_individual_status=ExemptIndividualStatus.NONE,
    ))
    assert r.status == USResidency.NON_RESIDENT_ALIEN
