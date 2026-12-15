# INKFIG-RESTRICTIONS-070

Codex coordinated the user API, main API and web release for the owner. Flutter is unchanged. Branch feat/exhibition-restrictions-070.

## Contract

- GET and PUT /api/v1/admin/users/{user_id}/restrictions read or change publishing and all-exhibition restrictions. PATCH /api/v1/admin/users/{user_id}/status controls suspension. PUT /api/v1/reports/reporters/{user_id}/restriction controls reporting.
- GET /api/v1/notifications includes optional restriction data. The browser uses expires_at for local time.
- PUT and DELETE /api/v1/exhibitions/{exhibition_id}/blocks/{user_id} manage a single exhibition. Block writes take a reason of 3–255 characters and optional duration_hours (1, 24, 168, 720 or null for Always). Exhibition level accepts participation or full. Invalid inputs return 422 and unauthorized operations return 401 or 403.
- GET /api/v1/exhibitions/{exhibition_id}/submissions includes reviewer restriction details in management scopes. GET /api/v1/exhibitions/{exhibition_id}/leaderboard preserves frozen positions with unavailable entries redacted.

The backend requires users.status.manage for account, publishing and all-exhibition changes. Admins and system administrators can target lower roles. Reports use reports.manage and exclude self and admin targets. Supervisors and above with exhibitions.manage can manage single exhibitions for lower roles. Participation, voting and personal notifications retain exhibitions.participate, exhibitions.rate and profile.read_own checks.

Participation-only stops new submissions and resubmissions. Full additionally hides work across the affected exhibitions, suspends voting, review and withdrawal actions, and preserves media. Overlaps keep the stronger effect. Suspended pending submissions at close expire in history. Frozen positions remain stable when entries are subsequently hidden.

English and Arabic controls in System Administration, Reports and exhibition menus use Always by default, 1 hour, 1 day, 7 days or 30 days. Reviewer badges show scope and details. Notices include reasons, duration, local expiry and remaining restrictions. Account status changes also use SES.

## Release

- User migration 20261215_032_restriction_history.sql adds participation_full (false by default), a reason, internal restriction history, notification metadata and transactional deadline and notification triggers. A unique partial index protects one current block per user, scope and optional exhibition. Due and pending mail indexes support the worker.
- Main migration 20261215_052_edit_work_type_permission.sql came from the existing main branch. It grants work_types.edit to both administrator roles.
- Main migration 20261215_053_exhibition_restrictions.sql adds checked single-event levels, block lookup indexes, visibility views, expiry logic, expired history uniqueness and frozen board and score tables. Scores reference the frozen board and survive live artwork removal. Existing single blocks stay full and existing global blocks stay participation-only. Existing blocks remain permanent. Previously ended exhibitions use the available state at migration.
- Apply 032 then 052 and 053 before the services. Keep these additive schemas and snapshots during application rollback. Do not drop history or replay the baseline.

The user SAM stack runs the restriction expiry Lambda every minute using EventBridge Scheduler. Each pass handles up to 100 due events and 10 account email retries. Database deadlines govern restricted actions. Sign-in can restore a due admin suspension. Delivery can follow the deadline. Keep a single schedule and no timer in the main API or browser.

During the SQLAlchemy integration rehearsal, the raw connection applied DDL before the test transaction. Test data rolled back. Verified schema objects, grants and migration records for all three files and reconciled the ledger without replaying DDL. Confirmed no synthetic accounts remained and repeated both opt-in workflows with rollback.

## Verification

Test duplicate decisions, stale timers, simultaneous scopes, manual unblocking, expiration near close, hidden board positions, reinstatement and English and Arabic notices. See the dated feature log for executed checks.
