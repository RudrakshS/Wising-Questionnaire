# Changelog - Wising Tax Engine

All notable changes to this project will be documented in this file.

## [1.0.0] - 2026-05-09
### Added
- **Governance Foundation**: Initialized `DEV` branch with Document Governance Matrix and Dependency tracking.
- **Architectural Restructure**: Implemented scoped versioning for Layer 0 (v4.0), Layer 1 IN (v5.1), Layer 1 US (v2.0), and Schema (v5.3).
- **Core Engine**: Deterministic US-India residency engine with full field census.
- **Test Suite**: Playwright E2E and Python unit tests for residency logic.

## [L1-IN-v5.1.0] - 2026-04-20
### Added
- Expanded `business_income` block (52 fields) per DOM_Tax_03 v2.0.
- msme_payables tracking (s.43B(h)).

## [L0-v4.0.0] - 2026-03-15
### Added
- Parallel Flag Architecture for Jurisdiction Routing.
- Citizen vs. PIO/OCI detection.
