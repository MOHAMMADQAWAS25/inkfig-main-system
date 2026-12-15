# INKFIG-PARTICIPANT-MENU-068

Codex integrates the main API and web for the owner. No Flutter or user API change.

Reviewer lists (manage, withdrawals, history) include blocked_in_exhibition for each participant in the current exhibition. The menu uses that state even for participants outside the loaded blocks page. The separate all-exhibitions dialog reads the global restriction on opening. Only admins and system administrators with users.status.manage see that option.

PUT of an existing single-exhibition block preserves the initial reason, actor and timestamp. DELETE lifts only that block. Both require exhibitions.manage and prohibit self-targeting. No migration or new settings. Release main API first, then web.

Verify block and unblock, stale duplicate requests, both restrictions together, English and Arabic, and supervisor scope.
