# INKFIG-ARTWORK-TAG-CUTOFF-001

Owner and integration decision-maker: InkFig project owner. Agent: Codex.
Scope: remove the relative 0.12 gap from backend artwork tag assignment.
Acceptance: select up to five live visual tags at or above 0.30, strongest first.
Preserve the active catalog, empty tag sets and stable tie-break ordering.
Files: work tag repository, tagging regression test, catalog and project memory.
Dependencies: existing Voyage and PostgreSQL vector integration.
Issue URL unavailable in this checkout. Related catalog evaluation is complete.
Initial branch scope: a release and any reprocessing of previously scored works required
separate approval. Publish the verified changes to a feature branch for review.

Owner approved the catalog expansion, cutoff release, fresh uploads, and rescore on
2026-11-29. Migration 020 adds 104 bilingual visual tags. Prepare all 135 visual
prototypes, deploy the backend, verify fresh uploads, then rescore existing
published works with stored current-model image vectors.
