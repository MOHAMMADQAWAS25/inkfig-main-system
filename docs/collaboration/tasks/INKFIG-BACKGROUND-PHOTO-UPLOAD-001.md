## Background photo upload recovery

Human owner and integration owner: a7mad.ishaq. Agent: Codex photo upload recovery. No linked issue available.

Scope: photo-only upload key, draft reconciliation and retention of the existing publication authorization. Frontend coordinates retry and cancellation. Branch feat/background-photo-uploads. Status: in progress. Publication and migration are held.

Contract: an optional photo_upload_key makes POST /works/uploads repeatable. An optional photo_draft_id restricts recovery to that previously acknowledged draft. On recovery, photo_state reports uploaded or published when no PUT is needed. The storage URL is renewed for the same path only when the object is missing. Keyless legacy and video uploads use their existing contract.

Verification: 229 pytest checks passed, 2 opt-in database tests skipped; mypy passed for 114 files. The migration and INSERT conflict target were exercised in isolated PostgreSQL via PGlite. No production Supabase or AWS calls were used.

Local branch feat/background-photo-uploads. Release order after separate approval: apply Main System migration 20261209_033_add_photo_upload_key.sql, deploy and verify Main System, then deploy the frontend. No production action taken.

## 2026-12-10 - Photo processing and retry hardening

Keyed photos claim publication before image processing. Publication and semantic-search backfill share an expiring index claim with fenced completion. A saved vector is reused when tagging fails. Storage object metadata distinguishes a missing photo from a storage error. No storage object or draft cleanup was implemented. Isolated PostgreSQL exercised claim acquisition, contention, expiry, token fencing and restricted grants. Local tests cover controlled indexing and storage, and generated media matched the baseline byte for byte. Live Voyage and Supabase were not used.

Branch feat/background-photo-uploads. Release order after authorization: migrations 033 and 034, Main System, then frontend. No push or deployment.
