# Integration Package

This package owns boundaries between reusable design logic, configuration, products, transports, and external tools.

## Responsibilities

- Resolve project settings and stable configuration IDs.
- Define payload, product, geometry, installation, and electrical interfaces.
- Provide message transports, CCSDS adaptation, retry, and delivery-failure behavior.
- Fingerprint external simulation tools and result-producing environments.
- Validate cross-domain product assembly contracts.

`config_registry.py` is the only reusable resolver for named configuration contracts. Integration adapters expose external capabilities but do not weaken engineering acceptance criteria when a tool is unavailable.

`providers.py` centralizes OpenAI-compatible JSON chat, LangChain chat, and embedding clients. New providers must implement the declared protocol instead of adding provider-specific clients to workflow or engineering modules. Environment audits report readiness metadata only and never return credentials.

`run_manifest.py` records provider identities, artifact paths, sizes, and hashes without storing credentials. It is the handoff index for each generated sandbox task.

`document_rendering.py` provides optional LibreOffice-backed PDF conversion. It confines temporary source files and the LibreOffice user profile to the task QA directory; rendering availability never changes deterministic engineering status.

`sandbox_setup.py` owns idempotent creation and local-readiness checks for user-controlled `.env`, mission request, and design-decision files. Executable scripts remain thin adapters around this reusable boundary.
