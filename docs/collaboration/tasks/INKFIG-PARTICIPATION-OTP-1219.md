## INKFIG-PARTICIPATION-OTP-1219 · 2026-12-19
### Request
Eligible students confirm access to their primary university email once per exhibition before uploading or resubmitting. Owner and Codex coordinate this release.
### Changes
Check eligibility before access to verification, sending or confirming. Use the identity SES gateway with a separate per-student quota across exhibitions. Code delivery does not alter account verification.
### Repositories
inkfig-main-system, inkfig-user-system, inkfig-user-FE.
### Files
migrations/20261219_067_exhibition_participation_verification.sql, src/infrastructure/repositories/exhibition_repository.py, tests/test_publishing_restrictions.py
### API
Identity POST /settings/exhibitions/{exhibition_id}/participation accepts status, send or verify and optional source_id. Only verify accepts a six-digit code. The destination always comes from the account.
### Database
Main migration 067 adds private challenge and proof tables scoped by student and exhibition, bound to the current primary email and its confirmation time. The main API checks proof on writes. No migration required in the identity or web repository.
### Permissions and scope
Recheck blocks, college, submission window, permissions, capacity and resubmission source. An existing proof cannot override eligibility. Public upload, viewing, ratings and withdrawals retain prior rules.
### Frontend
On exhibition upload URLs, wait for the private status response before rendering the form. Show eligible students a masked email and code prompt, or show the reason for denial without the prompt. English and Arabic. Restore photo draft fields before paint on retry.
### Verification
Main 513 passed and 7 skipped. Identity 279 passed and 1 skipped. Both mypy runs passed. Web 131 Node tests and 826 Vitest tests passed. Production build passed. Seven Chrome sample views. PostgreSQL rollback test included wrong college, block before and after send, denial on missing proof, event and primary binding, successful verification and timer restoration. Email delivery simulated.
### Deployment
Apply main migration 067 first. Release identity, web and main API directly. Check API health, anonymous rejection, static assets and the EC2 digest. Use compatible releases together.
### Git
Dedicated worktrees. Base f60931a. Direct release with duplicate CI rollout skipped.
### Notes
Use the existing registration TTL, attempt cap, resend cooldown and hourly budget configuration. No signup or recovery codes accepted. Never mail arbitrary destinations. No production test messages.
