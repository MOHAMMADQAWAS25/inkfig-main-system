## INKFIG-ROLE-SYNC-1220 · 2026-12-20
### Request
Verify grants, revocations, and custom roles across protected actions and active sessions.
### Changes
Check live grants for shared suggestions and cross-exhibition moderation. Use explicit grants for actions. Show all dependent changes before save. Preserve existing assignments. Restriction responses include can_report and can_participate. Shared suggestion management uses suggestions.manage.
### Repositories
inkfig-user-system, inkfig-main-system, inkfig-user-FE. Owner and Codex coordinate.
### Files
src/app/services/exhibition_service.py src/entities/repositories/exhibitions.py src/infrastructure/repositories/exhibition_repository.py src/interface/api/routes/works.py tests/test_exhibitions.py tests/test_publishing_restrictions.py tests/test_suggestions.py
### API
User API /api/v1/admin/roles GET, POST, PUT /{code}/permissions, GET /options, /history and /access. Assignment uses PATCH /admin/users/{id}/role. WebSocket access.changed refreshes current rights.
### Database
User migration 20261220_037_suggestion_permission.sql seeds Admin and System Administrator only on first installation. Apply before backend updates.
### Permissions and scope
All 29 grants are editable, including on Viewer and the default signup role. The active System Administrator retains editor access by role. No other role gains the editor through system.manage. Target hierarchy, account verification, exhibition eligibility and block checks still apply.
### Frontend
System administration, Roles & Permissions, User Management assignment. Refresh grants on access.changed and check visible tabs every minute. Reset cached and mounted views on real access changes.
### Verification
516 tests passed, 7 skipped. mypy passed. Isolated PostgreSQL with the same authenticated cookie and a custom role, all 29 grant dependencies denied, allowed and denied again.
### Deployment
Apply 037 then release APIs before the frontend. Verify role controls, health, anonymous denial and deployed assets.
### Git
Independent checkout from 5c14092, main with duplicate CI deployment skipped.
### Notes
New signups inherit User permissions. Treat changes to this role as affecting future signups too.
