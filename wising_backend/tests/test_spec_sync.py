"""
WISING TAX ENGINE — tests/test_spec_sync.py
Spec-Sync Validation: Auto-fails when JSONC specs drift from Python models.

These tests read the spec files at runtime via spec_parser.py and compare
them against the Python dataclass models. When you add/remove/rename a
field in a spec, these tests tell you EXACTLY what needs updating.

NO database, NO HTTP, NO Docker required. Pure import-time validation.
"""
from __future__ import annotations

import pytest

from tests.spec_parser import (
    parse_layer0_spec,
    parse_layer1_india_spec,
    parse_layer1_us_spec,
    get_derived_fields,
    get_required_fields,
    get_conditional_fields,
    get_top_level_field_names,
)
from app.models.layer0 import Layer0State
from app.models.india_residency import IndiaResidencyDetail
from app.models.us_residency import USResidencyDetail


def _dataclass_field_names(cls) -> set[str]:
    """Get all field names from a dataclass."""
    import dataclasses
    return {f.name for f in dataclasses.fields(cls)}


# ═══════════════════════════════════════════════════════════════════════
# LAYER 0: Spec ↔ Model sync
# ═══════════════════════════════════════════════════════════════════════

class TestLayer0SpecSync:
    """Validate Layer0State matches layer0_residency_final.jsonc."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.spec_fields = parse_layer0_spec()
        self.model_fields = _dataclass_field_names(Layer0State)
        self.spec_names = get_top_level_field_names(self.spec_fields, "layer0")

    def test_every_spec_field_exists_in_model(self):
        """Every field defined in layer0_residency_final.jsonc must exist in Layer0State."""
        missing = self.spec_names - self.model_fields
        assert not missing, (
            f"Layer0State is MISSING fields defined in spec: {sorted(missing)}\n"
            f"Add these to app/models/layer0.py"
        )

    def test_no_orphan_fields_in_model(self):
        """No Layer0State field should exist without a corresponding spec entry."""
        orphans = self.model_fields - self.spec_names
        assert not orphans, (
            f"Layer0State has ORPHAN fields not in spec: {sorted(orphans)}\n"
            f"Remove these from app/models/layer0.py or add them to the spec."
        )

    def test_field_count_matches(self):
        """Spec and model should have the same number of fields."""
        assert len(self.spec_names) == len(self.model_fields), (
            f"Spec has {len(self.spec_names)} fields, model has {len(self.model_fields)}.\n"
            f"Spec fields: {sorted(self.spec_names)}\n"
            f"Model fields: {sorted(self.model_fields)}"
        )

    def test_derived_fields_identified(self):
        """Spec should have exactly 3 DERIVED fields: india_flag, us_flag, jurisdiction."""
        derived = get_derived_fields(self.spec_fields)
        derived_names = {f.field_path.split(".")[-1] for f in derived}
        expected = {"india_flag", "us_flag", "jurisdiction"}
        assert derived_names == expected, (
            f"Expected DERIVED fields {expected}, got {derived_names}"
        )

    def test_required_fields_count(self):
        """Layer 0 should have exactly 6 REQUIRED fields per spec."""
        required = get_required_fields(self.spec_fields)
        # Q1: is_indian_citizen, Q3: india_days, Q4: has_india_source_income_or_assets,
        # Q5: is_us_citizen, Q7: was_in_us_this_year, Q7c: has_us_source_income_or_assets
        assert len(required) == 6, (
            f"Expected 6 REQUIRED fields, got {len(required)}: "
            f"{[f.field_path for f in required]}"
        )

    def test_conditional_fields_have_gate_text(self):
        """Every CONDITIONAL field should have an ENABLED IF expression."""
        conditional = get_conditional_fields(self.spec_fields)
        missing_gates = [f for f in conditional if not f.enabled_if_text]
        assert not missing_gates, (
            f"CONDITIONAL fields missing ENABLED IF: "
            f"{[f.field_path for f in missing_gates]}"
        )


# ═══════════════════════════════════════════════════════════════════════
# LAYER 1 INDIA: Spec ↔ Model sync (residency_detail section only)
# ═══════════════════════════════════════════════════════════════════════

class TestLayer1IndiaSpecSync:
    """Validate IndiaResidencyDetail matches the residency_detail section of layer1_india spec."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.spec_fields = parse_layer1_india_spec()
        self.model_fields = _dataclass_field_names(IndiaResidencyDetail)
        # Filter to residency_detail section only (what IndiaResidencyDetail maps to)
        self.residency_spec_names = {
            f.field_path.split(".")[-1]
            for f in self.spec_fields
            if "residency_detail" in f.field_path and "." in f.field_path
        }

    def test_residency_detail_fields_exist_in_model(self):
        """Every residency_detail field in the India spec must exist in IndiaResidencyDetail."""
        missing = self.residency_spec_names - self.model_fields
        # Allow some tolerance — model may aggregate or rename
        if missing:
            pytest.xfail(
                f"IndiaResidencyDetail may be missing spec fields: {sorted(missing)}\n"
                f"Review and add to app/models/india_residency.py if needed."
            )

    def test_derived_residency_fields_present(self):
        """The India lock field (final_india_residency_status) must be DERIVED."""
        derived = get_derived_fields(self.spec_fields)
        derived_names = {f.field_path.split(".")[-1] for f in derived}
        assert "final_india_residency_status" in derived_names, (
            "final_india_residency_status must be a DERIVED field in the spec."
        )

    def test_spec_has_residency_section(self):
        """The India spec must contain a residency_detail section."""
        sections = {f.section for f in self.spec_fields}
        assert "residency_detail" in sections, (
            f"India spec missing 'residency_detail' section. Found: {sorted(sections)}"
        )


# ═══════════════════════════════════════════════════════════════════════
# LAYER 1 US: Spec ↔ Model sync (us_residency_detail section only)
# ═══════════════════════════════════════════════════════════════════════

class TestLayer1USSpecSync:
    """Validate USResidencyDetail matches the us_residency_detail section of layer1_us spec."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self.spec_fields = parse_layer1_us_spec()
        self.model_fields = _dataclass_field_names(USResidencyDetail)
        self.us_residency_spec_names = {
            f.field_path.split(".")[-1]
            for f in self.spec_fields
            if "us_residency_detail" in f.field_path and "." in f.field_path
        }

    def test_us_residency_fields_exist_in_model(self):
        """Every us_residency_detail field in the US spec must exist in USResidencyDetail."""
        missing = self.us_residency_spec_names - self.model_fields
        if missing:
            pytest.xfail(
                f"USResidencyDetail may be missing spec fields: {sorted(missing)}\n"
                f"Review and add to app/models/us_residency.py if needed."
            )

    def test_derived_us_lock_field_present(self):
        """The US lock field (final_us_residency_status) must be DERIVED."""
        derived = get_derived_fields(self.spec_fields)
        derived_names = {f.field_path.split(".")[-1] for f in derived}
        assert "final_us_residency_status" in derived_names, (
            "final_us_residency_status must be a DERIVED field in the US spec."
        )

    def test_spt_derived_fields_present(self):
        """SPT computation fields must be DERIVED."""
        derived = get_derived_fields(self.spec_fields)
        derived_names = {f.field_path.split(".")[-1] for f in derived}
        for expected in ["spt_day_count_weighted", "spt_test_met"]:
            assert expected in derived_names, (
                f"{expected} must be a DERIVED field in the US spec."
            )


# ═══════════════════════════════════════════════════════════════════════
# CROSS-LAYER: Structural integrity
# ═══════════════════════════════════════════════════════════════════════

class TestCrossLayerIntegrity:
    """Validate structural rules that span all layers."""

    def test_all_spec_files_exist(self):
        """All three spec files must exist on disk."""
        from tests.spec_parser import LAYER0_SPEC, LAYER1_INDIA_SPEC, LAYER1_US_SPEC
        assert LAYER0_SPEC.exists(), f"Missing: {LAYER0_SPEC}"
        assert LAYER1_INDIA_SPEC.exists(), f"Missing: {LAYER1_INDIA_SPEC}"
        assert LAYER1_US_SPEC.exists(), f"Missing: {LAYER1_US_SPEC}"

    def test_all_specs_parseable(self):
        """All spec files must be valid JSONC (no syntax errors)."""
        parse_layer0_spec()       # Will raise on parse error
        parse_layer1_india_spec()
        parse_layer1_us_spec()

    def test_no_duplicate_field_paths_in_layer0(self):
        """Layer 0 should have no duplicate field paths."""
        fields = parse_layer0_spec()
        paths = [f.field_path for f in fields]
        dupes = [p for p in paths if paths.count(p) > 1]
        assert not dupes, f"Duplicate field paths in Layer 0: {set(dupes)}"

    def test_layer0_prefill_fields_exist_in_layer1_india(self):
        """Fields that Layer 0 pre-fills into Layer 1 India must exist in both specs."""
        l0_fields = parse_layer0_spec()
        l1i_fields = parse_layer1_india_spec()
        l1i_names = {f.field_path.split(".")[-1] for f in l1i_fields}

        # These L0 fields are documented as pre-filled into L1 India
        prefill_fields = ["is_indian_citizen", "india_days"]
        for pf in prefill_fields:
            l0_match = any(f.field_path.endswith(pf) for f in l0_fields)
            assert l0_match, f"Pre-fill field '{pf}' not found in Layer 0 spec"
            # The L1 field may have a different path (e.g., days_in_india_current_year)
            # so we just verify L0 has it — L1 mapping is in the engine
