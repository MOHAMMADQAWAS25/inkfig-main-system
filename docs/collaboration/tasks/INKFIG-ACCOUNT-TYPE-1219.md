## INKFIG-ACCOUNT-TYPE-1219 · 2026-12-19

### Request
Classify university accounts at signup and restrict exhibition participation to students.

### Changes
Filter eligible exhibitions and recheck the primary email under the existing account lock on draft, publication and resubmission paths.

### Repositories
inkfig-user-system, inkfig-main-system and inkfig-user-FE.

### Files
src/infrastructure/repositories/exhibition_repository.py, tests/test_exhibition_database.py, tests/test_exhibition_resubmissions.py, tests/test_publishing_restrictions.py.

### API
Signup, session, settings and managed user responses expose read-only account_type. Non-students get no eligible exhibitions and admission fails with 403.

### Database
No migration required. No backfill.

### Permissions and scope
Preserve role grants, existing submissions, withdrawal access, ratings, public publishing and review rights. Block only new exhibition entries and retries for non-students.

### Frontend
Signup and Settings show account type. Exhibition entry and retry controls are limited to students. Keep historical submission access.

### Verification
500 pytest passed, 7 opt-in skips. mypy passed. Six PostgreSQL scenarios passed with temporary tables and rollback.

### Deployment
Direct release to main Lambda and EC2 under owner release policy. Verify live health and signup.

### Git
Independent feature/account-kind-1219 checkout based on 9b6257c. Owner integration via Codex.

### Notes
Derive account type from the existing primary address to avoid drift and classify current accounts without rewriting records. Teacher is a domain label, not a verified job title.
