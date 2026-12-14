# Approved exhibition duplicate references

2026-12-14 · Owner and integration lead Mohammad Qawasmi · Codex · No open GitHub issues found.

The owner requested that earlier works qualify as duplicate references only while approved. Main backend release 88de612 changes the manager query in `src/infrastructure/repositories/exhibition_repository.py` and the PostgreSQL regression in `tests/test_exhibition_database.py`. The source submission can still be pending. A later decision affects the next review list request. An approved reference with a pending withdrawal still qualifies.

Keep the 80% cutoff, original embeddings, same or finished exhibition scope, strongest single match, API shape and review permissions. No changes to stored decisions, other services or UI.

Reproduced a 100% pending match before the fix. Isolated pgvector tests confirmed exclusion, fallback to an approved 80% match after rejection, and restoration on reapproval. Suite, mypy, SAM lint and build passed.

Complete. Direct AWS main API revision 9b7b00c5-04f6-4c98-98be-47e6ed1edcc4 verified by checksum, health, anonymous management denial and five public rows without warning data. No pending deployment steps.
