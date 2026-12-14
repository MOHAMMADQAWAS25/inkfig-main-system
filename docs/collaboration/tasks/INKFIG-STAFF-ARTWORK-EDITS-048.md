# INKFIG-STAFF-ARTWORK-EDITS-048

Codex integrates inkfig-main-system and inkfig-user-FE for the owner. No Flutter changes.

Main migration 048 grants two metadata permissions. Refresh existing sessions to expose the staff edit controls.

PATCH /works/{id} retains the existing metadata schema and 204 success. A different artist's inaccessible work returns 404. Main rechecks staff grants against the active verified account.

Use existing submission and history membership to classify legacy exhibition entries independently of public badges. Keep owner checks and removal privileges separate.

works.edit_any grants Admin and System Administrator public editing. exhibition_works.edit_any also grants Supervisor exhibition editing. Existing exhibition_works.edit still governs owners.

Shared metadata editor on profiles and artwork details, exhibition gallery, leaderboard and review menus. No file replacement or moderation actions in the editor.

Open the three-dot menu and select Edit post. Staff may change title, description, types and links on published regular posts or pending and approved exhibition works within their permission scope.

Check both permissions independently, owner regressions and unauthorized edits. Roll back web then main backend, and revoke the five new grants if needed.
