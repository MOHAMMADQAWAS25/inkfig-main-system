# INKFIG-DISCOVERY-1220 - Shared autocomplete

### Request
Learn successful general searches immediately, including unfamiliar words and misspellings.
### Changes
Remove the mandatory art vocabulary and tag-word lookup. Store the entered spelling after normalizing spaces. Existing grouping still chooses one representative. Match known profile names using the indexed normalized full name and require a public artist for such candidates. Keep contact and offensive text checks.
### Repositories
Codex integrates inkfig-main-system. Frontend and identity services unchanged.
### Files
src/app/services/search_safety.py src/app/services/suggestions.py src/entities/repositories/suggestions.py src/infrastructure/repositories/suggestions.py tests/test_suggestions.py tests/test_search_groups.py migrations/20261220_069_immediate_search_discovery.sql
### API
GET /works/search continues to record only first-page, unfiltered authenticated searches in the background. GET /works/suggestions still returns up to eight ranked results. No extra embedding requests.
### Database
Apply 20261220_069_immediate_search_discovery.sql. The current and default account age minimum become zero. The policy stays configurable. No old search history import.
### Permissions and scope
Active verified accounts only. One eligible result is sufficient. Preserve daily quota, replay protection, hidden groups, visibility rechecks, retirement and moderation.
### Frontend
Existing dropdown and private history remain separate. No spelling rewrite.
### Verification
526 tests passed, 7 opt-in tests skipped. Verified one of the skipped tests separately on an isolated PostgreSQL instance with 057, 061, 063 and 069. Checked new accounts, unknown words in English and Arabic, typo retention, zero results, verification, quotas, grouping and retirement. mypy clean for 176 files.
### Deployment
Apply 069 then roll out the API package and refresh EC2. Check both origins and guest suggestions.
### Git
Isolated checkout from 4e20327. Direct release, then main with duplicate deployment skipped.
### Notes
Free text can include names outside the profile directory or bypass pattern filters. Hide or block inappropriate suggestions using existing controls. Disable discovery through search_policy.enabled in an emergency. To roll back, restore the previous app package and previous age policy and default. Review newly learned entries separately.
