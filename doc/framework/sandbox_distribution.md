# Sandbox Distribution

The distributable sandbox is split into two secret-free archives under `dist`.

## Core Archive

`cubesat_sandbox_v0.49.0_core.zip` contains source code, configuration, tests, operator scripts, request templates, framework documentation, and the active release package. It excludes `.env`, Git metadata, caches, generated task outputs, guided recovery state, CAD/report deliveries, and raw knowledge documents.

## Knowledge Archive

`cubesat_sandbox_v0.49.0_knowledge.zip` contains the production knowledge sources, approved legacy raw sources, extracted text, chunks, keyword and constraint indexes, vector index, document manifest, and references. Quarantined case sources are excluded.

## Installation

1. Extract the core archive.
2. Extract the knowledge archive into the same parent directory so both archives merge under `cubesat_mvp`.
3. Run `sandbox-acceptance` before creating local credentials.
4. Run `sandbox-init`, replace `.env` placeholders, and run `sandbox-validate`.
5. Edit `requests/mission_request.txt` and run `sandbox-design`.

Each archive has a `.manifest.json` file containing every source path, byte size, and SHA-256, plus a `.sha256` sidecar for the archive itself. Distribution building uses an explicit whitelist rather than a blacklist, so local credentials and runtime task state cannot enter the archives through an unrecognized path.
