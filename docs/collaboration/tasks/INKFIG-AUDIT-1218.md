## INKFIG-AUDIT-1218 · 2026-12-18

### Request
Apply the approved audit fixes and preview web changes. Leave videos and legacy uploads untouched.

### Changes
Keep withdrawn submissions and private media. Record expiry on board freeze and check the deadline on review. Group conservative Arabic and English variants, admit semantic evidence for tags and limit empty signals to one per account and group per 24 hours.

### Repositories
inkfig-user-system, inkfig-main-system and inkfig-user-FE. Integration owner is the project owner through Codex on fix/audit-1218.

### Files
src/app/services/exhibition_service.py src/app/services/suggestions.py src/entities/repositories/suggestions.py src/infrastructure/repositories/exhibition_repository.py src/infrastructure/repositories/suggestions.py src/interface/api/routes/exhibitions.py tests/test_exhibition_database.py tests/test_related_artworks.py migrations/20261218_062_submission_closure.sql migrations/20261218_063_search_groups.sql tests/test_search_groups.py

### API
Exhibition history accepts withdrawn and expired. Suggestion routes retain the previous response shape and ranking weights.

### Database
062 submission closure and 063 indexed phrase groups. No media cleanup or duration changes. 20 unlinked uploads left intact.

### Permissions and scope
Existing authorization applies. No production test email, private artwork download or destructive backfill.

### Frontend
My submissions and review history include withdrawn and expired labels. Reset offers both destinations. Verification and reset explain conditional delivery.

### Verification
501 distinct tests passed including live read-only related artwork and disposable PostgreSQL tests. mypy passed.

### Deployment
Direct release order is identity, migrations, main Lambda and EC2, then Cloudflare. Verify health and public pages independently. Keep additive database history if application code is rolled back.

### Git
Synchronize with main before publishing. Direct release replaces the automatic CI deployment for this change.

### Notes
Review the unlinked records separately before any cleanup. Response contents are neutral, delivery timing is not guaranteed constant.
