## INKFIG-UNLIMITED-ENTRIES-1219 · 2026-12-19
### Request
Eligible students may submit any number of works to an exhibition while submissions are open. Owner and Codex coordinate this release.
### Changes
Remove count checks at preflight, listing, draft creation and publication. Retain the event lock and all participation safeguards.
### Repositories
inkfig-main-system, inkfig-user-system (tests and notes only), inkfig-user-FE.
### Files
migrations/20261219_068_unlimited_exhibition_submissions.sql, docs/exhibitions.md, src/infrastructure/repositories/exhibition_repository.py, tests/test_exhibition_database.py, tests/test_publishing_restrictions.py
### API
Existing eligible listing, identity status, send and verify calls and upload endpoints no longer exclude students based on entry count. Pagination is unchanged.
### Database
Main migration 068 replaces inkfig_internal.submission_denial and preserves access restrictions. Existing works and proofs are unchanged. No migration required in the identity or web repository.
### Permissions and scope
An 11th or later work follows the same student, permission, college, block, deadline, email and review checks as the first. Resubmissions still require an eligible source.
### Frontend
Exhibition upload explains one work per request and no total cap in English and Arabic.
### Verification
Main 513 passed and 7 skipped. Identity 277 passed and 1 skipped. Both mypy runs passed. Web 131 Node tests and 825 Vitest tests passed. Production build passed. Rollback test checked ten active entries, a new 11th work, a 12th resubmission, idempotent retries, single verification, stale source, college and block enforcement.
### Deployment
Apply main migration 068, then release the main API and frontend directly. Verify Lambda, EC2, live API health, guest denial and localized web assets.
### Git
Independent checkout at d83d1a0. Direct release with duplicate CI rollout skipped.
### Notes
Existing per-file media validation, email code quotas and per-submission review remain unchanged. No media written during the rehearsal.
