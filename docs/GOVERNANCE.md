# Wising Document Governance & Versioning Protocol

This document outlines the standard for version control and interdependency management for the Wising Tax Engine.

## 1. Multi-Dimensional Versioning
We use a **Component-Based Versioning** system. Each core asset tracks its own "Source of Truth" version, which is mapped to Git tags.

| Component | Identifier | Tag Pattern | Source of Truth File |
| :--- | :--- | :--- | :--- |
| **Layer 0** | Router | `L0-vX.Y.Z` | `specs/layer0_residency_final.jsonc` |
| **Layer 1 India** | IN-Logic | `L1-IN-vX.Y.Z` | `specs/layer1_india_v5_1_final.jsonc` |
| **Layer 1 US** | US-Logic | `L1-US-vX.Y.Z` | `specs/layer1_us_v2_final.jsonc` |
| **Full Schema** | Unified | `SCHEMA-vX.Y.Z` | `specs/WISING_SCHEMA_SPEC_v5_3_UNABRIDGED.md` |

## 2. Interdependency Ripple Effect (The Truth)
Updates to a "Primary" document necessitate updates to "Downstream" assets. A pull request is only valid if all impacted assets are synchronized.

### Dependency Table
| Primary Change | Required Downstream Updates |
| :--- | :--- |
| **Layer 0** | Schema Spec, Seed Registry, Layer 0 Seeds, E2E Playwright Tests |
| **Layer 1** | Schema Spec, JSON Test Inputs, Math DAG (Backend), E2E Tests |
| **Wising Schema** | Pydantic Models (Backend), TypeScript Types (Frontend) |

## 3. Commit Standards (Conventional)
All commits must specify the component being updated:
- `feat(L0): update 182-day check`
- `fix(L1-IN): correction to s.44AD logic`
- `docs(Schema): sync with Layer 1 v5.3 changes`

## 4. Change Control Process
1. **Branching**: All changes must occur in `DEV` or a feature branch.
2. **Syncing**: If a Layer 0 change occurs, the developer MUST update the Schema and Tests in the same PR.
3. **Tagging**: Upon merging to `master`, a release tag must be applied to the merge commit.
