# INKFIG-R2-CUTOVER-043

Owner-led storage rollout on storage/r2-cutover-1214 across inkfig-main-system (6230c38), inkfig-user-system (69c1c5c) and inkfig-user-FE (059c2f6). Work from the published feature branches. Preserve the two-category and duration changes.

Route artwork originals, variants, video posters, banners, logos and moderation through the selected storage adapter. Archive hidden regular media privately and purge the public keys. Require approval and server-side release time for watermarked exhibition delivery.

Existing backend checks apply. Account owners need profile.read_own for avatars and works.upload for uploads. Owners use exhibitions.participate for their submissions, reviewers need exhibitions.manage and content moderators need reports.manage. Guests receive only released watermarks for exhibitions.

- [passed] Python pytest, 341 passed and 2 opt-in DB checks skipped. Python mypy including operator scripts, SAM validate and local build passed.

Manual schema 043 and release approval required. Preserve legacy mode through deployment. Configure both backends, freeze writes, take and verify the backup, copy once, verify, prepare references and switch MediaStorageMode separately. No merge, deployment, transfer or Supabase deletion.

Follow [the main backend runbook](https://github.com/MOHAMMADQAWAS25/inkfig-main-system/blob/storage/r2-cutover-1214/docs/PRIVATE_MEDIA.md) and verify the two backends together. Release, write freeze, transfer, retirement and revocation still need owner coordination.

The supplied screenshots show only incomplete multipart cleanup on published and additional uploads/ expiry on staging. Intervals were truncated. Keep durable objects outside uploads/. Legacy public Supabase URLs remain reachable until separately revoked and cache copies can persist afterwards. Simple rollback ends before public R2 retirement or new writes.
