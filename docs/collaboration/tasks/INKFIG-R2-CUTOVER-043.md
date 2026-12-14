# INKFIG-R2-CUTOVER-043

Owner-led storage rollout on storage/r2-cutover-1214 across inkfig-main-system (6230c38), inkfig-user-system (69c1c5c) and inkfig-user-FE (059c2f6). Work from the published feature branches. Preserve the two-category and duration changes.

Route artwork originals, variants, video posters, banners, logos and moderation through the selected storage adapter. Archive hidden regular media privately and purge the public keys. Require approval and server-side release time for watermarked exhibition delivery.

Existing backend checks apply. Account owners need profile.read_own for avatars and works.upload for uploads. Owners use exhibitions.participate for their submissions, reviewers need exhibitions.manage and content moderators need reports.manage. Guests receive only released watermarks for exhibitions.

- [passed] Python pytest, 341 passed and 2 opt-in DB checks skipped. Python mypy including operator scripts, SAM validate and local build passed.

Manual schema 043 and release approval required. Preserve legacy mode through deployment. Configure both backends, freeze writes, take and verify the backup, copy once, verify, prepare references and switch MediaStorageMode separately. No merge, deployment, transfer or Supabase deletion.

Follow [the main backend runbook](https://github.com/MOHAMMADQAWAS25/inkfig-main-system/blob/storage/r2-cutover-1214/docs/PRIVATE_MEDIA.md) and verify the two backends together. Release, write freeze, transfer, retirement and revocation still need owner coordination.

The supplied screenshots show only incomplete multipart cleanup on published and additional uploads/ expiry on staging. Intervals were truncated. Keep durable objects outside uploads/. Legacy public Supabase URLs remain reachable until separately revoked and cache copies can persist afterwards. Simple rollback ends before public R2 retirement or new writes.

## 2026-12-14 - Activation complete, legacy access pending

InkFig is live on R2. Release commits on main are inkfig-user-system fb23294, inkfig-main-system f1d71cd and inkfig-user-FE b3a2107. Both AWS stacks use MediaStorageMode=r2. Cloudflare web version 5af6caf8-c47d-4a28-b1f5-be5e54e1d204 includes the newer blocked-participant rows. Both schedules and all five Lambda concurrency settings were restored.

Verified 396 objects (114,959,917 bytes) against the frozen backup with SHA-256. Copied 288 and retained 108 in place. Public media host returned 206 for 174 public keys and 404 for 222 private target paths. Signed watermark image, preview and video range probes succeeded. Removing the signature returned HTTP 400 without media. Both health endpoints, feed, five exhibition galleries and five leaderboards responded successfully.

All 282 Supabase files retained. Legacy access remains open pending separate approval. All six old public R2 video or poster keys and three sampled Supabase links returned HTTP 206. Of the old public Supabase works objects, 111 now have private R2 targets. Close legacy access after fresh inventory and hash checks. CDN caches may outlive revocation. Writes resumed, so roll back only to an R2-compatible release and reconcile any new data. Verify GitHub deployment secrets before using automation.
