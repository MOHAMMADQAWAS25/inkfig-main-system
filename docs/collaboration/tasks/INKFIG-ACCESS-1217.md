# INKFIG-ACCESS-1217

Codex is integration owner for inkfig-main-system, inkfig-user-system and inkfig-user-FE on feat/rejection-choice-1217. Supersedes the deployment hold in INKFIG-REJECTION-1217 per owner request.

Integrate rejection choice with migrations 058–060. Admin upload removed. Ownership and staff edit rights remain separate. Account and mention search now start at one character.

Uploads, publication and status require works.upload explicitly. PATCH uses edit grants and checks the target. Owner DELETE requires works.delete_own. Profile search accepts 1–60 nonblank characters and treats wildcards literally.

Reviewers choose Yes or No when rejecting. Artists may resubmit only eligible attempts. Admins can edit other users’ eligible work without an upload button. Mention and sidebar searches cancel stale requests.

Mobile and desktop hide upload for admins. Artwork management respects owner and staff grants. Staff removal of exhibition work remains in the exhibition flow. Rejection notifications show the retry decision.

Migration 060 assigns works.edit_own and works.delete_own to user, supervisor, admin and system_administrator. 058 removes works.upload for the last two. 059 preserves resubmission for previous rejections.

Never infer owner edit or delete from works.upload on the API. Require an explicit upload grant even for system.manage. Keep the existing distinction between regular and exhibition staff grants.

479 passed, 5 skipped. mypy passed on 167 files.

Owner approved direct release. Applied 058–060 in one transaction with all nine prior rejections eligible. No pending migrations at verification. Both AWS APIs updated and healthy, EC2 primary restored. Cloudflare version 2580dbe8-d0cd-4a52-b5a8-f0980c42181b verified against built JS and CSS. Public reads and signed-out access guards passed. Authenticated mutations tested in isolation only.

Verify public account search, admin edits without upload, supervisor scope, eligible artist retries and locked decisions. For rollback keep 059 decisions and 060 grants. Restore compatible builds together. Reverting to a build that requires upload for edits would disable admin edits under 058.
