# INKFIG-INPUT-LIMITS-001

- Human owner and integration owner: a7mad.ishaq
- Agent session: fix/requested-input-limits
- Scope: requested form, search, video and moderation validation limits only.
- Dependencies: coordinated frontend and API rollout. Main-system audit migration must precede the writer.
- Status: implementing on isolated branches. Preserve existing stored values and prior pending tickets.

- Migration: 20261209_032_adjust_moderation_reason_limit.sql changes new audit writes while preserving existing rows. Verified on an isolated PostgreSQL fixture.

- Verification: 225 pytest tests passed, 2 integration tests skipped. Mypy passed. PostgreSQL migration boundary and legacy row check passed.
- Next step: coordinate the three deployments and apply the audit migration after explicit approval.
