# INKFIG-ACCOUNT-RESTRICTIONS-031

Codex integrates inkfig-user-system, inkfig-main-system and inkfig-user-FE for the owner. No Flutter changes.

Independent publishing and submission restrictions. Apply user migration 031 before releasing either backend, then release web.

User GET/PUT /admin/users/{id}/restrictions uses users.status.manage. PUT changes publishing or participation with blocked boolean. Main GET /exhibitions/participant-blocks/{id} returns paginated exhibition choices and existing single-event reasons for administrators.

The global submission block only stops new entries and retries. It does not hide existing entries or affect votes. Keep the single-event block separate and retain its visibility and voting behavior.

User migration 031 adds publishing_blocked and participation_blocked on user_accounts with independent actor and time fields. Both default false. The main API reads locked rows during admission and publication.

System Administration user row restrictions dialog covers all five controls. The reviewer menu adds all exhibitions for administrator roles. Reports retains its existing reporter restriction.

Admins manage subordinate accounts. System administrators manage other accounts. Public restriction prevents new posts and pending approval, keeps published posts and permits rejection. Exhibition restriction covers retained and replacement media retries.

Verify strict role hierarchy, independent lifts, upload retries and both languages. Restore earlier web and backend builds together if reverting. Keep the additive database columns. No automatic expiration.
