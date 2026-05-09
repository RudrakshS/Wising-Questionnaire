"""
WISING TAX ENGINE — tests/spec_parser.py
JSONC Spec Parser: Auto-sync bridge between spec files and tests.

Reads the JSONC spec files (layer0, layer1_india, layer1_us) at test
runtime and extracts:
  - All field paths with dotted notation
  - Classification (REQUIRED / CONDITIONAL / DERIVED / OPTIONAL)
  - ENABLED IF gate expressions (as raw text)
  - Input types (bool, integer, enum values)

When a spec file changes (new field, changed gate, removed field),
tests that import this module will see the change IMMEDIATELY —
no manual test updates needed.

Dependencies: commentjson (pip install commentjson)
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

# commentjson strips // and /* */ comments from JSON
try:
    import commentjson
except ImportError:
    raise ImportError(
        "Install commentjson: pip install commentjson\n"
        "Required for JSONC spec parsing in tests."
    )


# ── Locate spec files relative to this file ──────────────────────────
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SPECS_DIR = _REPO_ROOT / "specs"

LAYER0_SPEC = SPECS_DIR / "layer0_residency_final.jsonc"
LAYER1_INDIA_SPEC = SPECS_DIR / "layer1_india_v5_1_final.jsonc"
LAYER1_US_SPEC = SPECS_DIR / "layer1_us_v2_final.jsonc"


@dataclass
class FieldSpec:
    """One field extracted from a JSONC spec file."""
    field_path: str                              # e.g. "layer0.is_indian_citizen"
    classification: str = "UNKNOWN"              # REQUIRED / CONDITIONAL / DERIVED / OPTIONAL
    enabled_if_text: str = ""                    # Raw ENABLED IF text from comment
    input_type: str = "unknown"                  # bool / integer / string / enum
    section: str = ""                            # Parent section name
    is_array_item: bool = False                  # True if inside an array template
    comment_block: str = ""                      # Full comment text for this field


def _read_spec(spec_path: Path) -> dict:
    """Read a JSONC file and return parsed dict."""
    if not spec_path.exists():
        raise FileNotFoundError(f"Spec file not found: {spec_path}")
    with open(spec_path, "r", encoding="utf-8") as f:
        return commentjson.load(f)


def _read_spec_raw(spec_path: Path) -> str:
    """Read raw text of a JSONC file (for comment parsing)."""
    with open(spec_path, "r", encoding="utf-8") as f:
        return f.read()


def _extract_classification_from_comments(raw_text: str, field_name: str) -> str:
    """
    Extract CLASSIFICATION from the comment block above/below a field.
    Looks for patterns like:
      // CLASSIFICATION: REQUIRED
      // CLASSIFICATION: CONDITIONAL
      // CLASSIFICATION: DERIVED
      // CLASSIFICATION: OPTIONAL
    """
    # Find the field in the raw text
    pattern = rf'"{re.escape(field_name)}"\s*:'
    match = re.search(pattern, raw_text)
    if not match:
        return "UNKNOWN"

    # Look at the surrounding text (500 chars before and after)
    start = max(0, match.start() - 500)
    end = min(len(raw_text), match.end() + 500)
    context = raw_text[start:end]

    # Find CLASSIFICATION in context — closest one to the field
    classifications = list(re.finditer(
        r'//\s*CLASSIFICATION:\s*(REQUIRED|CONDITIONAL|DERIVED|OPTIONAL)',
        context
    ))

    if not classifications:
        return "UNKNOWN"

    # Find the classification closest to (and after) the field declaration
    field_pos_in_context = match.start() - start
    best = None
    best_dist = float("inf")
    for cls_match in classifications:
        dist = abs(cls_match.start() - field_pos_in_context)
        if dist < best_dist:
            best_dist = dist
            best = cls_match
    return best.group(1) if best else "UNKNOWN"


def _extract_enabled_if(raw_text: str, field_name: str) -> str:
    """Extract ENABLED IF condition from comments near a field."""
    pattern = rf'"{re.escape(field_name)}"\s*:'
    match = re.search(pattern, raw_text)
    if not match:
        return ""

    start = max(0, match.start() - 300)
    end = min(len(raw_text), match.end() + 500)
    context = raw_text[start:end]

    enabled_match = re.search(r'//\s*ENABLED IF:\s*(.+?)(?:\n|$)', context)
    return enabled_match.group(1).strip() if enabled_match else ""


def _extract_input_type(raw_text: str, field_name: str) -> str:
    """Infer the input type from comments near a field."""
    pattern = rf'"{re.escape(field_name)}"\s*:'
    match = re.search(pattern, raw_text)
    if not match:
        return "unknown"

    start = max(0, match.start() - 100)
    end = min(len(raw_text), match.end() + 300)
    context = raw_text[start:end]

    if re.search(r'//.*\bbool\b', context):
        return "bool"
    if re.search(r'//.*\binteger\b', context):
        return "integer"
    if re.search(r'//.*"YYYY-MM-DD"', context):
        return "date"
    if re.search(r'//.*\|', context):  # enum-like: "value1" | "value2"
        return "enum"
    return "unknown"


def _walk_fields(
    data: Any,
    prefix: str,
    raw_text: str,
    section: str = "",
    results: list[FieldSpec] | None = None,
    in_array: bool = False,
) -> list[FieldSpec]:
    """Recursively walk a parsed JSONC dict and extract FieldSpec entries."""
    if results is None:
        results = []

    if isinstance(data, dict):
        for key, value in data.items():
            path = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                # This is a section/nested object
                _walk_fields(value, path, raw_text, section=key, results=results, in_array=in_array)
            elif isinstance(value, list) and len(value) > 0 and isinstance(value[0], dict):
                # Array of objects (e.g., bank_accounts[], goods_vehicles[])
                _walk_fields(value[0], path + "[]", raw_text, section=key, results=results, in_array=True)
            else:
                # Leaf field
                classification = _extract_classification_from_comments(raw_text, key)
                enabled_if = _extract_enabled_if(raw_text, key)
                input_type = _extract_input_type(raw_text, key)

                results.append(FieldSpec(
                    field_path=path,
                    classification=classification,
                    enabled_if_text=enabled_if,
                    input_type=input_type,
                    section=section or prefix.split(".")[0] if prefix else "",
                    is_array_item=in_array,
                ))

    return results


# ══════════════════════════════════════════════════════════════════════
# PUBLIC API — Called by tests
# ══════════════════════════════════════════════════════════════════════

def parse_layer0_spec() -> list[FieldSpec]:
    """Parse layer0_residency_final.jsonc → list of FieldSpec."""
    data = _read_spec(LAYER0_SPEC)
    raw = _read_spec_raw(LAYER0_SPEC)
    return _walk_fields(data, "layer0", raw, section="jurisdiction_router")


def parse_layer1_india_spec() -> list[FieldSpec]:
    """Parse layer1_india_v5_1_final.jsonc → list of FieldSpec."""
    data = _read_spec(LAYER1_INDIA_SPEC)
    raw = _read_spec_raw(LAYER1_INDIA_SPEC)
    return _walk_fields(data, "layer1_india", raw)


def parse_layer1_us_spec() -> list[FieldSpec]:
    """Parse layer1_us_v2_final.jsonc → list of FieldSpec."""
    data = _read_spec(LAYER1_US_SPEC)
    raw = _read_spec_raw(LAYER1_US_SPEC)
    return _walk_fields(data, "layer1_us", raw)


def get_fields_by_classification(
    fields: list[FieldSpec],
    classification: str,
) -> list[FieldSpec]:
    """Filter fields by classification (REQUIRED, CONDITIONAL, DERIVED, OPTIONAL)."""
    return [f for f in fields if f.classification == classification]


def get_required_fields(fields: list[FieldSpec]) -> list[FieldSpec]:
    """Get all REQUIRED fields."""
    return get_fields_by_classification(fields, "REQUIRED")


def get_conditional_fields(fields: list[FieldSpec]) -> list[FieldSpec]:
    """Get all CONDITIONAL fields with their gate expressions."""
    return get_fields_by_classification(fields, "CONDITIONAL")


def get_derived_fields(fields: list[FieldSpec]) -> list[FieldSpec]:
    """Get all DERIVED fields (should never appear as user inputs)."""
    return get_fields_by_classification(fields, "DERIVED")


def get_field_paths(fields: list[FieldSpec]) -> set[str]:
    """Extract just the field paths from a list of FieldSpec."""
    return {f.field_path for f in fields}


def get_top_level_field_names(fields: list[FieldSpec], layer_prefix: str) -> set[str]:
    """
    Extract the immediate field names under a layer prefix.
    e.g., for layer_prefix="layer0", returns {"is_indian_citizen", "india_days", ...}
    """
    names = set()
    for f in fields:
        path = f.field_path
        if path.startswith(layer_prefix + "."):
            remainder = path[len(layer_prefix) + 1:]
            # Top-level = no more dots
            if "." not in remainder:
                names.add(remainder)
    return names
