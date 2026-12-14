# INKFIG-MEDIA-PRIVACY-042

2026-12-14. Integration owner Codex. Branch `security/exhibition-media-1214` in both repositories. Main backend 03402fe from f539ef4 and frontend 981b7ef from 6e08915. Pushed for review only. No merge, deployment, schema change, object transfer or purge.

## Contract

- Original photo keys and variants stay private in works-review. R2 originals and posters stay in the private exhibition-originals/ prefix. Owner/reviewer previews use 60-second bearer links after backend authorization. Public selection requires approval, release and no block. An end date does not withdraw access. Only watermarked R2 assets get public 300-second signatures. Never fall back to originals.
- A failed signed request renews through the original viewer context. Use the submission endpoint for private views. Preserve resized variants. No tab refresh or polling.
- Public regular works keep existing caching. Archive, verify, remove and invalidate during hide/delete. Regular review rejection still deletes. Use the operator hide script instead of direct SQL.

## Evidence and blockers

- Read-only query comparison excluded the one formerly visible rejected legacy work. Two released watermarked videos supported HTTP range reads and decoded fully. A third unreleased derivative decoded privately. Verified source snapshot of 117 files across 27 works outside Git. Recreate under a write freeze before cutover.
- Backend 318 passed, 2 opt-in DB tests skipped. Mypy, SAM validate/build, web production build and 587 Vitest tests passed. Real expiry, storage writes, purging, cutover and end-to-end access after migration are untested.
- **Stop before merge.** Supabase Free lacks manual purge. Confirm supported billing and tested purge, Cloudflare zone secrets, private bucket access and durable R2 prefixes first. Follow inkfig-main-system/docs/PRIVATE_MEDIA.md for the explicit release steps and recovery. A main push would invoke deployment workflows and pending backend migrations. No automatic private transfer.
