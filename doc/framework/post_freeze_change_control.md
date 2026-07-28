# Post-Freeze Controlled Increment Development

## Policy

The schema-freeze baseline is immutable during ordinary release generation. `scripts/generate_convergence_release.py` creates it only when absent; replacement requires the explicit `--rebaseline` option after review and validation.

Every frozen path is compared by SHA-256. Any difference blocks release. An approval record may document the exact old and proposed hashes, engineering rationale, affected missions, and required validation evidence, but approval alone does not rewrite the baseline or make drift pass automatically.

## Required Sequence

1. Run `scripts/audit_post_freeze_changes.py` before editing frozen interfaces.
2. Create one YAML change request per affected frozen path under `doc/framework/change_requests`.
3. Implement the bounded change without weakening physics, uncertainty, evidence, or verification gates.
4. Pass the cross-family matrix, quick regression, encoding gate, and release checksum verification.
5. Review the exact hash transition and advance the release identity when semantics changed.
6. Run `scripts/generate_convergence_release.py --rebaseline` only after approval.
7. Rerun the drift audit and require zero residual drift.

## Current State

Policy version `1.0` monitors 20 frozen interface files. The current audit passes with zero drift and zero pending approvals.
