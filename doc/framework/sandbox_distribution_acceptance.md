# Sandbox Distribution Acceptance

- Status: `pass`
- Workflow version: `0.49.0`
- Secrets included: `false`
- Runtime task state included: `false`
- Active release checksum verified: `true`

## Core Profile

The core archive contains 340 source, configuration, test, request-template, framework-documentation, and active-release files. ZIP integrity passes. A clean extraction passes `sandbox-acceptance`, creates only the missing `.env` during `sandbox-init`, preserves the packaged request and decision templates, and correctly reports `configuration_required` when no host provider variables are inherited.

## Knowledge Profile

The knowledge archive contains 72 files, `839642790` uncompressed bytes, and `597361355` archive bytes. ZIP integrity and source-manifest hashes pass. Production and approved legacy sources, extracted text, chunks, indexes, manifest, and references are included. Quarantined cases are excluded.

Archive hashes are intentionally stored only in the external `.sha256` and `.manifest.json` sidecars under `dist`, preventing a self-referential archive hash from entering the archive content.
