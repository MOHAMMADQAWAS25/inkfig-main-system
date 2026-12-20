# Main-system decisions

2026-12-20 - [INKFIG-DISCOVERY-1220](../collaboration/tasks/INKFIG-DISCOVERY-1220.md) Preserve unfamiliar words, including typos. Reject known profile names with no public artwork. Unmatched personal names cannot always be recognized.

2026-12-19 - [INKFIG-UNLIMITED-ENTRIES-1219](../collaboration/tasks/INKFIG-UNLIMITED-ENTRIES-1219.md). Remove count checks at preflight, listing, draft creation and publication. Retain the event lock and all participation safeguards.

2026-12-19 - [INKFIG-PARTICIPATION-OTP-1219](../collaboration/tasks/INKFIG-PARTICIPATION-OTP-1219.md). Check eligibility before access to verification, sending or confirming. Use the identity SES gateway with a separate per-student quota across exhibitions. Code delivery does not alter account verification.

2026-12-19 - [INKFIG-EXHIBITION-COLLEGES-1219](../collaboration/tasks/INKFIG-EXHIBITION-COLLEGES-1219.md). Keep admission separate from visibility and voting. A missing PUT field preserves existing restrictions for older clients. Explicit null reopens admission across colleges.

2026-12-19 - [INKFIG-FEED-1219](../collaboration/tasks/INKFIG-FEED-1219.md). Keep 13/4/3 and stable cursor snapshots. Blend available signals using stored vectors. Limit passive points to 20% of total input when explicit signals exist. Seeing a card never adds preference points.

2026-12-18 - [INKFIG-AUDIT-1218](../collaboration/tasks/INKFIG-AUDIT-1218.md). Keep private submission lineage, neutral recovery replies and grouped autocomplete. Retain the one-user policy. No new provider calls.

2026-12-18 - [INKFIG-SHARED-1218](../collaboration/tasks/INKFIG-SHARED-1218.md). Recognized bilingual art terms and tag words or an exact public artist name qualify after safety checks. Unknown phrases can be searched privately. This conservative vocabulary may omit legitimate phrases or admit ambiguous names. Score weights are 35% typed match, 25% popularity, 15% personal relevance, 10% trend, 10% result engagement and 5% eligible result volume.

2026-12-17 - [INKFIG-ACCESS-1217](../collaboration/tasks/INKFIG-ACCESS-1217.md). Never infer owner edit or delete from works.upload on the API. Require an explicit upload grant even for system.manage. Keep the existing distinction between regular and exhibition staff grants.

2026-12-17 - [INKFIG-REJECTION-1217](../collaboration/tasks/INKFIG-REJECTION-1217.md). Keep the decision per attempt. Check the stored choice for reuse and replacement, including final publication. Replayed decisions cannot flip the choice.

2026-12-16 - [INKFIG-MEDIA-096](../collaboration/tasks/INKFIG-MEDIA-096.md). Serialize large photo decodes per request while overlapping network calls. Prepare video posters alongside screening. Route outputs only after the checks finish. Keep sequential first-hit frame moderation and checkpoint reuse.

2026-12-15 - [INKFIG-RESTRICTIONS-070](../collaboration/tasks/INKFIG-RESTRICTIONS-070.md). The user SAM stack runs the restriction expiry Lambda every minute using EventBridge Scheduler. Each pass handles up to 100 due events and 10 account email retries. Database deadlines govern restricted actions. Sign-in can restore a due admin suspension. Delivery can follow the deadline. Keep a single schedule and no timer in the main API or browser.

2026-12-15 - [INKFIG-EC2-RETENTION-066](../collaboration/tasks/INKFIG-EC2-RETENTION-066.md). Use successful activation order for local rollback slots. Failed starts do not evict known-good releases. Only prune managed release directories on EC2.

2026-12-15 - [INKFIG-ASYNC-MEDIA-SES-061](../collaboration/tasks/INKFIG-ASYNC-MEDIA-SES-061.md). Each queue permits two concurrent invocations. Publication has a 90 second timeout, 540 second visibility and DLQ after five deliveries. A 15 minute scheduled repair requeues stale jobs and repairs missing embeddings outside interactive searches.

2026-12-15 - [INKFIG-ARTWORK-CATALOG-049](../collaboration/tasks/INKFIG-ARTWORK-CATALOG-049.md). Lock both tables in exclusive mode with NOWAIT inside the migration transaction. Retain old type rows and IDs. Never replay this reset after new assignments.

2026-12-15 - [INKFIG-STAFF-ARTWORK-EDITS-048](../collaboration/tasks/INKFIG-STAFF-ARTWORK-EDITS-048.md). Use existing submission and history membership to classify legacy exhibition entries independently of public badges. Keep owner checks and removal privileges separate.

2026-12-15 - [INKFIG-ACCOUNT-RESTRICTIONS-031](../collaboration/tasks/INKFIG-ACCOUNT-RESTRICTIONS-031.md). The global submission block only stops new entries and retries. It does not hide existing entries or affect votes. Keep the single-event block separate and retain its visibility and voting behavior.

2026-12-14 — Reuse the decision log with a participant filter. Keep mine and manager scopes compatible. Participant history excludes reviewer identities.

2026-12-14 (046) Independent private R2 objects keep rejection history readable and isolate cleanup. Retained bytes reuse analysis and reopen any exhibition content flag. Replacements use normal screening.

2026-12-14 [Watermarks](../collaboration/tasks/INKFIG-WATERMARK-SQS-045.md) use Standard SQS with a configurable concurrency cap of five. EventBridge reconciles missed jobs every 15 minutes.

2026-12-14 [R2 transfer](../collaboration/tasks/INKFIG-R2-CUTOVER-043.md) - Preserve mixed legacy storage by default. Enable the R2 setting only after verified copy and before public R2 retirement.
Updated: 2026-11-15. Current source wins over old feature-log implementation notes.

- Purpose: university art community, not a delivery/accounting application.
- Python 3.12 FastAPI + async SQLAlchemy/asyncpg; domain/service/HTTP/infrastructure
  boundaries in [ARCHITECTURE](../ARCHITECTURE.md). Preserve SnapStart-safe request-time initialization.
- Supabase supplies PostgreSQL/storage, not authentication. User service owns JWT issuance.
  Main validates the shared HS256 issuer/key contract; exhibition/rating repositories add live eligibility.
- New work images: width >=200 AND height >=300 after EXIF; 200x300 accepted,
  300x200 rejected. Owner approved 2026-10-20; [rule](../../src/entities/work_image_rules.py).
  Existing artworks, banner/avatar limits and legacy backfills are separate.
- Original media retained; responsive WebP feed variants do not change original source dimensions.
- Text search: Voyage generates query embedding, PostgreSQL pgvector compares stored
  compatible vectors. [service](../../src/app/services/work_service.py).
- Related works: stored image-to-image cosine >=0.20, descending exact similarity,
  creation/ID tie-breakers; no Voyage call at open and no same-category fallback.
  2026-10-20 follow-up supersedes earlier category/score-band fallback.
- Tag generation, multi-interest personal preferences and collaborative filtering remain
  design proposals, not production features or approved weights.
- Supervisors/admin/system-admin manage ALL exhibitions, per owner clarification.
  Supervisor is not allowed exhibition deletion; administrator/system-administrator only.
- Submission ownership, open participation window, blocks,
  approval/rejection reason and reviewed approved withdrawal are server rules.
  [Exhibitions](../exhibitions.md) is the detailed current contract.
- New event_ends_at supports Current/Upcoming/Past; default legacy duration 24h.
- Ratings: per exhibition/work/user integer1..5; live eligibility; no own/organizer vote.
  Public totals exclude ineligible voters; not frozen when exhibition ends.
  [Ratings](../exhibition-artwork-ratings.md), [leaderboard](../exhibition-leaderboard.md).
- Leaderboard excludes zero-count works, ranks unrounded average then vote count,
  competition ties, stable presentation tie-breakers; category filter precedes ranking/page.
- Original work deletion includes storage/variants and dependent data; exhibition deletion
  deletes membership/banner, NOT original works. Storage/SQL are not distributed transactions.
- 2026-11-15 owner workflow: independent checkouts, approved direct-main, bounded memory,
  issue/task claims, explicit manual operational approval. Supersedes full-log rereads,
  not append-only preservation. [Workflow](../collaboration/WORKFLOW.md).

2026-12-18 · [INKFIG-ERASURE-1218](../collaboration/tasks/INKFIG-ERASURE-1218.md) Commit deletion intent before external writes. Save exact public keys for retryable CDN purges. Never infer eligibility from a participant block.

2026-12-19 · [INKFIG-ACCOUNT-TYPE-1219](../collaboration/tasks/INKFIG-ACCOUNT-TYPE-1219.md) Derive account type from the existing primary address to avoid drift and classify current accounts without rewriting records. Teacher is a domain label, not a verified job title.

2026-12-20 - [INKFIG-ARTWORK-SIZE-1220](../collaboration/tasks/INKFIG-ARTWORK-SIZE-1220.md) Resize before upload to avoid transmitting the oversized source. Enforce the pixel limit independently on the server.
