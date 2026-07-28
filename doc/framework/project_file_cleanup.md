# Project File Cleanup Audit

## Scope

This audit records the first post-convergence file cleanup. It is intentionally conservative: generated caches and empty tool directories may be removed, while knowledge evidence, active mission outputs, historical deliveries, release artifacts, and frozen interfaces are preserved.

## Removed Items

| Path | Previous content | Decision |
|---|---|---|
| `F:\cubeset\.cache` | Temporary LibreOffice user profiles and a local document-render helper cache | Remove; no active source, configuration, or documentation references were found |
| `F:\cubeset\.agents` | Empty directory | Remove |
| `F:\cubeset\.git` | Empty and unusable Git directory | Remove; it contained no repository metadata or history |
| `**\__pycache__` | Generated Python bytecode | Remove; regenerated automatically by Python |

## Knowledge-Base Findings

- The 37 manifest-registered source documents under `doc/raw`, `doc/production_raw`, and `doc/case_quarantine` contain no byte-identical duplicate files by SHA-256 comparison.
- `doc/raw` is a retained legacy source location, not a duplicate of `doc/production_raw`. Both are referenced by `doc/document_manifest.yaml`.
- `keyword_index.json`, `constraint_cards.jsonl`, and `vector_index.json` implement lexical retrieval, constraint retrieval, and embedding retrieval respectively. They are complementary generated artifacts, not duplicate databases.
- Extracted text, chunks, and indexes do not replace source evidence. Source documents remain necessary for provenance and rebuildability.

No original knowledge source was deleted during this cleanup.

## Preserved Items

- All manifest-registered source documents.
- All generated knowledge-base artifacts required by current retrieval.
- All three accepted mission baselines and historical deliveries.
- The immutable convergence release package and its checksums.
- All frozen common interfaces and post-freeze change-control records.

## Future Cleanup Rule

Before deleting or moving task outputs or historical deliveries, produce an archive map, verify there are no active path references, and confirm convergence-package hashes remain valid. Before deleting a knowledge source, update the manifest and rebuild and validate every derived knowledge artifact.

## Task Artifact Safety Cleanup

The first task-artifact cleanup removed two verified non-release paths:

| Path | Files | Previous size | Reason |
|---|---:|---:|---|
| `tasks/generated` | 0 | 0 MB | Empty legacy output directory |
| `tasks/large_earth_observation_stage_test/outputs/qa` | 1,309 | 74.1 MB | Intermediate LibreOffice profiles, report render attempts, page images, contact sheets, and duplicate PDFs with no active code, configuration, test, or release-package references |

Versioned deliverables, current mission state, reports, CAD, simulation outputs, source evidence, and the convergence release package were not changed. Historical version directories remain in place pending a separate checksum-preserving archive operation.

## Historical Delivery Archive

The ten large Earth-observation deliveries from `v0.33.0` through `v0.42.0` were consolidated into:

```text
tasks/large_earth_observation_stage_test/deliverables/_archive/large_earth_observation_deliveries_v0.33.0-v0.42.0.zip
```

Before source-directory deletion, the archive was independently extracted and all 266 files were compared against the generated JSON manifest. Verification found zero missing files, zero extra files, and zero SHA-256 mismatches. The archive SHA-256 is `99b132e43960a83bd8dc29e4e658ede07608cdd603fd4e6574bafab34f5c5b6b`.

The source set was `65.43 MB`; the verified ZIP is `24.76 MB`, reducing storage by approximately `40.67 MB` while preserving complete historical content. `v0.43.0_2026-07-28`, current mission outputs, and the convergence release remain in place.
