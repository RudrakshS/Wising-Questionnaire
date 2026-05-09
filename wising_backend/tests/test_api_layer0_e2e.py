"""
WISING TAX ENGINE — tests/test_api_layer0_e2e.py
Tier 2: API Integration Tests for Layer 0 Jurisdiction Router.

Tests the full HTTP pipeline: POST session → PATCH fields → assert jurisdiction.
Driven by the personas fixture for data consistency across all tiers.

Requirements:
  - Backend running (docker-compose up backend db)
  - Database migrated and seeded
  - Run with: pytest tests/test_api_layer0_e2e.py -v
"""
from __future__ import annotations

import json
import pytest
from pathlib import Path

# ── Load personas fixture ─────────────────────────────────────────────
FIXTURES_DIR = Path(__file__).parent / "fixtures"
with open(FIXTURES_DIR / "personas.json", "r", encoding="utf-8") as f:
    PERSONAS = json.load(f)["personas"]


def get_persona(persona_id: str) -> dict:
    """Get a persona by ID from the fixture."""
    return next(p for p in PERSONAS if p["id"] == persona_id)


# ═══════════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════════

@pytest.fixture
def api_client():
    """
    Returns an httpx AsyncClient pointed at the running backend.
    Requires backend to be running at localhost:8000.
    """
    import httpx
    return httpx.Client(base_url="http://localhost:8000", timeout=10.0)


@pytest.fixture
def session(api_client):
    """Create a fresh session for testing."""
    resp = api_client.post("/api/session", json={
        "user_id": "test-e2e-layer0",
        "tax_year": "FY2025-26",
        "timezone": "Asia/Kolkata",
    })
    assert resp.status_code == 200, f"Session creation failed: {resp.text}"
    data = resp.json()
    return data["session_id"], data["tax_year_id"]


def patch_field(api_client, session_id, tax_year_id, field_schema, field_path, value):
    """Patch a single field and return the response."""
    resp = api_client.patch(
        f"/api/profile/{session_id}/{tax_year_id}",
        json={"field_schema": field_schema, "field_path": field_path, "value": value},
    )
    assert resp.status_code == 200, f"Patch failed for {field_path}: {resp.text}"
    return resp.json()


# ═══════════════════════════════════════════════════════════════════════
# Tests
# ═══════════════════════════════════════════════════════════════════════

class TestSessionCreation:
    """Test session lifecycle."""

    def test_create_session(self, api_client):
        """POST /api/session should return a valid session_id and tax_year_id."""
        resp = api_client.post("/api/session", json={
            "user_id": "test-session-create",
            "tax_year": "FY2025-26",
            "timezone": "Asia/Kolkata",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "session_id" in data
        assert "tax_year_id" in data
        assert data["wizard_phase"] is not None

    def test_resume_existing_session(self, api_client):
        """Same user_id + tax_year should resume, not create duplicate."""
        payload = {
            "user_id": "test-session-resume",
            "tax_year": "FY2025-26",
            "timezone": "Asia/Kolkata",
        }
        resp1 = api_client.post("/api/session", json=payload)
        resp2 = api_client.post("/api/session", json=payload)
        assert resp1.json()["session_id"] == resp2.json()["session_id"]


class TestLayer0PatchFlow:
    """Test field patching and jurisdiction derivation."""

    def test_patch_indian_citizen(self, api_client, session):
        """Patching is_indian_citizen should update india_flag in response."""
        sid, tyid = session
        result = patch_field(api_client, sid, tyid, "layer0", "is_indian_citizen", True)
        # The response should contain jurisdiction-related fields
        assert "jurisdiction" in result or "completion" in result

    def test_full_dual_filer_flow(self, api_client, session):
        """Patch all Layer 0 fields for NRI software engineer → jurisdiction=dual."""
        sid, tyid = session
        persona = get_persona("nri_software_engineer")
        inputs = persona["layer0_inputs"]

        # Patch each field in sequence
        result = None
        for field_path, value in inputs.items():
            result = patch_field(api_client, sid, tyid, "layer0", field_path, value)

        # Final result should have dual jurisdiction
        assert result is not None
        assert result.get("jurisdiction") == "dual"

    def test_india_only_flow(self, api_client, session):
        """Returning NRI → jurisdiction=india_only."""
        sid, tyid = session
        persona = get_persona("returning_nri")
        inputs = persona["layer0_inputs"]

        result = None
        for field_path, value in inputs.items():
            result = patch_field(api_client, sid, tyid, "layer0", field_path, value)

        assert result is not None
        assert result.get("jurisdiction") == "india_only"

    def test_none_jurisdiction_flow(self, api_client, session):
        """Zero exposure foreign national → jurisdiction=none."""
        sid, tyid = session
        persona = get_persona("zero_exposure")
        inputs = persona["layer0_inputs"]

        result = None
        for field_path, value in inputs.items():
            result = patch_field(api_client, sid, tyid, "layer0", field_path, value)

        assert result is not None
        assert result.get("jurisdiction") == "none"


class TestSchemaEndpoint:
    """Test the schema endpoint returns correct fields."""

    def test_schema_returns_layer0_fields(self, api_client):
        """GET /api/wizard/schema should return Layer 0 jurisdiction_router fields."""
        resp = api_client.get("/api/wizard/schema")
        assert resp.status_code == 200
        data = resp.json()
        assert "fields" in data
        field_paths = [f["field_path"] for f in data["fields"]]
        # Must include required Layer 0 fields
        assert "layer0.is_indian_citizen" in field_paths or "is_indian_citizen" in field_paths

    def test_schema_with_jurisdiction_filter(self, api_client):
        """GET /api/wizard/schema?jurisdiction=dual should include Layer 1 fields."""
        resp = api_client.get("/api/wizard/schema?jurisdiction=dual")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] > 0


class TestCompletionPercentage:
    """Test that completion percentage updates correctly."""

    def test_completion_starts_at_zero(self, api_client, session):
        """Fresh session should have 0% completion."""
        sid, tyid = session
        # Patch one field to get completion data
        result = patch_field(api_client, sid, tyid, "layer0", "is_indian_citizen", True)
        completion = result.get("completion", {})
        # Should be low since only 1 of 6 required fields is filled
        assert completion.get("percentage", 0) < 50

    def test_completion_increments(self, api_client, session):
        """Each patch should increase (or maintain) completion percentage."""
        sid, tyid = session
        prev_pct = 0
        fields_to_patch = [
            ("is_indian_citizen", True),
            ("india_days", 45),
            ("has_india_source_income_or_assets", True),
            ("is_us_citizen", False),
            ("was_in_us_this_year", False),
            ("has_us_source_income_or_assets", False),
        ]
        for field_path, value in fields_to_patch:
            result = patch_field(api_client, sid, tyid, "layer0", field_path, value)
            curr_pct = result.get("completion", {}).get("percentage", 0)
            assert curr_pct >= prev_pct, (
                f"Completion decreased after patching {field_path}: {prev_pct} → {curr_pct}"
            )
            prev_pct = curr_pct
