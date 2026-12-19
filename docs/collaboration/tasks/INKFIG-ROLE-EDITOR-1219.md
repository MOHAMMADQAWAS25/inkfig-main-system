## INKFIG-ROLE-EDITOR-1219 · 2026-12-19
### Request
Let the System Administrator grant and revoke role permissions and create assignable custom roles with zero grants.
### Changes
Separate exhibition organization and deletion from review permissions. Separate exhibition review from creation/editing and admin-only deletion. Keep existing assignments and invalidate sessions on reassignment.
### Repositories
inkfig-user-system, inkfig-main-system, inkfig-user-FE. Owner and Codex coordinate.
### Files
src/app/services/exhibition_service.py tests/test_exhibition_delete.py tests/test_exhibitions.py
### API
User API /api/v1/admin/roles GET, POST, PUT /{code}/permissions, GET /options, /history and /access. Assignment uses PATCH /admin/users/{id}/role. WebSocket access.changed refreshes current rights.
### Database
No migration required in this repository. Depends on user migration 036.
### Permissions and scope
System Administrator and Viewer are protected. Default User is limited to personal actions. Admin can only assign regular built-in roles below its level. Custom roles have unique codes and ranks 41 through 79. Account eligibility and other business rules remain independent of grants.
### Frontend
System administration, Roles & Permissions, User Management assignment. Show dependent permission changes and affected account counts before saving.
### Verification
513 passed, seven skipped, mypy clean. Tests cover review-only and organizer access.
### Deployment
Release migration 036, user API, main API and web in that order. Direct release. Verify health and protected routes.
### Git
Independent checkout from 41f36d7, main with duplicate CI deployment skipped.
### Notes
Audit history starts with this feature. Never remove the new permissions while their APIs are active.
