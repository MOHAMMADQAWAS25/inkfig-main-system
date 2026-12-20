# Main API overview

2026-12-20 - [INKFIG-DISCOVERY-1220](../collaboration/tasks/INKFIG-DISCOVERY-1220.md) No payload changes. Background discovery accepts unfamiliar wording on successful general searches with eligible public evidence.

2026-12-19 - [INKFIG-UNLIMITED-ENTRIES-1219](../collaboration/tasks/INKFIG-UNLIMITED-ENTRIES-1219.md). Existing eligible listing, identity status, send and verify calls and upload endpoints no longer exclude students based on entry count. Pagination is unchanged.

2026-12-19 - [INKFIG-PARTICIPATION-OTP-1219](../collaboration/tasks/INKFIG-PARTICIPATION-OTP-1219.md). Identity POST /settings/exhibitions/{exhibition_id}/participation accepts status, send or verify and optional source_id. Only verify accepts a six-digit code. The destination always comes from the account.

2026-12-19 - [INKFIG-EXHIBITION-COLLEGES-1219](../collaboration/tasks/INKFIG-EXHIBITION-COLLEGES-1219.md). POST and PUT /exhibitions accept allowed_colleges as null or a nonempty list of distinct college codes. A targeted GET /exhibitions/eligible can explain an empty result with college_mismatch.

2026-12-19 - [INKFIG-FEED-1219](../collaboration/tasks/INKFIG-FEED-1219.md). POST /api/v1/feed/engagement accepts viewer_id and 1-40 events. POST /api/v1/feed/feedback/{work_id} accepts viewer_id and hidden. Both require the current session to match. Success is 204. GET /feed retains its response shape.

2026-12-18 - [INKFIG-AUDIT-1218](../collaboration/tasks/INKFIG-AUDIT-1218.md). Exhibition history accepts withdrawn and expired. Suggestion routes retain the previous response shape and ranking weights.

2026-12-18 - [INKFIG-SHARED-1218](../collaboration/tasks/INKFIG-SHARED-1218.md). Existing GET /works/suggestions and POST /works/suggestions/engagement remain compatible. GET and POST /works/suggestions/manage allow admins and system administrators to list statistics, seed from a tag, hide, approve or block. No extra Voyage calls.

2026-12-17 - [INKFIG-ACCESS-1217](../collaboration/tasks/INKFIG-ACCESS-1217.md). Uploads, publication and status require works.upload explicitly. PATCH uses edit grants and checks the target. Owner DELETE requires works.delete_own. Profile search accepts 1–60 nonblank characters and treats wildcards literally.

2026-12-17 - [INKFIG-REJECTION-1217](../collaboration/tasks/INKFIG-REJECTION-1217.md). PATCH /api/v1/exhibitions/{id}/submissions/{sid} requires boolean allow_resubmission for rejection, alongside the reason. Private history, attempts and rejection notifications carry the decision.

2026-12-17 - [INKFIG-SEARCH-111](../collaboration/tasks/INKFIG-SEARCH-111.md). GET /api/v1/works/suggestions?query=mo returns up to eight visible matches scoped by type_id, type_code, group_id or owner_user_id. GET /api/v1/works/search may supply search_receipt for POST /api/v1/works/suggestions/engagement?receipt=UUID once per search. Errors must leave ordinary search usable.

2026-12-16 - [INKFIG-EXHIBITION-LENS-087](../collaboration/tasks/INKFIG-EXHIBITION-LENS-087.md). GET /api/v1/exhibitions/{id}/submissions?scope=manage retains the optional web_check contract. The image worker uses SerpApi Lens exact matches for new exhibition photo uploads only.

2026-12-15 - [INKFIG-GALLERY-073](../collaboration/tasks/INKFIG-GALLERY-073.md). GET /api/v1/works/most-liked returns up to six public photo previews, including signed watermarked exhibition sizes, with private, no-store headers. GET /api/v1/exhibitions?period=featured pages current and upcoming events, falling back to the latest event by end time only when the schedule is empty.

2026-12-15 - [INKFIG-RESTRICTIONS-070](../collaboration/tasks/INKFIG-RESTRICTIONS-070.md). Shared contracts follow.

- GET and PUT /api/v1/admin/users/{user_id}/restrictions read or change publishing and all-exhibition restrictions. PATCH /api/v1/admin/users/{user_id}/status controls suspension. PUT /api/v1/reports/reporters/{user_id}/restriction controls reporting.
- GET /api/v1/notifications includes optional restriction data. The browser uses expires_at for local time.
- PUT and DELETE /api/v1/exhibitions/{exhibition_id}/blocks/{user_id} manage a single exhibition. Block writes take a reason of 3–255 characters and optional duration_hours (1, 24, 168, 720 or null for Always). Exhibition level accepts participation or full. Invalid inputs return 422 and unauthorized operations return 401 or 403.
- GET /api/v1/exhibitions/{exhibition_id}/submissions includes reviewer restriction details in management scopes. GET /api/v1/exhibitions/{exhibition_id}/leaderboard preserves frozen positions with unavailable entries redacted.

2026-12-15 - [INKFIG-PARTICIPANT-MENU-068](../collaboration/tasks/INKFIG-PARTICIPANT-MENU-068.md). GET /exhibitions/{id}/submissions includes blocked_in_exhibition for reviewer scopes only. Repeated PUT to /exhibitions/{id}/blocks/{user_id} keeps the original decision.

2026-12-15 - [INKFIG-REJECTION-MEDIA-067](../collaboration/tasks/INKFIG-REJECTION-MEDIA-067.md). Submission review PATCH accepts delete_media only as a boolean, default false. True requires a flagged rejection. Private submissions and attempts expose media_removed. A removed file cannot be reused or previewed.

2026-12-15 - [INKFIG-ASYNC-MEDIA-SES-061](../collaboration/tasks/INKFIG-ASYNC-MEDIA-SES-061.md). POST /works/{work_id}/publish?background=true submits an owner-scoped job. GET /works/{work_id}/publication returns private status or a mapped validation error. Both require works.upload. The default remains synchronous for existing clients.

2026-12-15 - [INKFIG-ARTWORK-CATALOG-049](../collaboration/tasks/INKFIG-ARTWORK-CATALOG-049.md). GET /api/v1/works/types returns the new active catalog. Feed and leaderboard filters retain the existing API contract.

2026-12-15 - [INKFIG-STAFF-ARTWORK-EDITS-048](../collaboration/tasks/INKFIG-STAFF-ARTWORK-EDITS-048.md). PATCH /works/{id} retains the existing metadata schema and 204 success. A different artist's inaccessible work returns 404. Main rechecks staff grants against the active verified account.

2026-12-15 - [INKFIG-ACCOUNT-RESTRICTIONS-031](../collaboration/tasks/INKFIG-ACCOUNT-RESTRICTIONS-031.md). User GET/PUT /admin/users/{id}/restrictions uses users.status.manage. PUT changes publishing or participation with blocked boolean. Main GET /exhibitions/participant-blocks/{id} returns paginated exhibition choices and existing single-event reasons for administrators.

2026-12-14 — GET /api/v1/exhibitions/{id}/submissions accepts current and my_history scopes with cursor and status. First pages include unfiltered current and history counts. Both require exhibitions.participate and filter by authenticated owner.

2026-12-14 (046) Owner or manager reads GET /exhibitions/{eid}/submissions/{sid}/attempts?scope=mine|manage. POST /exhibitions/{eid}/submissions/{sid}/resubmit accepts work metadata for retained private media. Replacement uploads send resubmitted_from_id to POST /works/uploads.

2026-12-14 [Exhibition edits](../collaboration/tasks/INKFIG-EXHIBITION-EDIT-044.md) - PATCH /api/v1/works/{work_id} requires works.upload and ownership. Exhibition uploads, legacy submissions and historical entries also require exhibition_works.edit. Missing extra permission returns 403.

2026-12-14 [R2 transfer](../collaboration/tasks/INKFIG-R2-CUTOVER-043.md) - `POST /api/v1/works/uploads` uses raw PUT when R2 is selected. `GET /api/v1/works` and detail routes withhold originals for exhibition records. Missing renders fail closed.
Configured base: https://main-api.inkfig-hu.com/api/v1 (live availability not asserted).
Authoritative [routes](../../src/interface/api/routes), [DTOs](../../src/entities/dto),
[repositories](../../src/infrastructure/repositories). Consult them for full schemas.

## Authentication
User-system JWT issuer/key contract. Cookie inkfig_access; main also supports Bearer.
[Dependency](../../src/interface/dependencies/authentication.py) validates signature/
issuer/type/permissions; exhibition/rating paths additionally verify live DB eligibility.
Public read does not authorize any write. No browser Supabase service credentials.

## Artwork and discovery

- GET /works/most-liked returns up to six public photos with responsive gallery-wall thumbnails, dimensions, titles, artist names and active-account like counts. Exhibition photos use watermarked previews. Ties are ordered by newest artwork and ID.
- GET /feed: chronological cursor cards; optional type_code/owner_user_id.
- GET /works/types: published system art-type catalog.
- GET /works, /works/users/{id}: public work collections; GET /works/{id}: single work.
- GET /works/me, /works/likes, /works/saves: authorized own collections.
- GET /works/search: text query -> Voyage embedding -> pgvector similarity;
  rank/score and bounded pagination; owner/type filters.
- GET /works/{id}/related: stored-vector image similarity >=0.20 descending;
  snapshot/offset continuation; no provider call; no same-type fallback.
- POST /works/uploads: works.upload, draft metadata -> signed object upload.
- POST /works/{id}/publish: owned uploaded file inspected, dimensions >=200x300,
  media/publication;422 too small. Original storage and derived variants are distinct.
- PATCH /works/{id}, DELETE /works/{id}: owned edit/delete with backend guards.
- PUT/DELETE /works/{id}/like or /save: authorized idempotent state; saves do not notify.
- DELETE /works/{id}/moderation: works.delete_any, required reason; audited deletion.
- Public cards use lightweight has_exhibition/exhibition_rating; details hold full metadata.

## Exhibitions / ratings
[Full exhibition contract](../exhibitions.md), [ratings](../exhibition-artwork-ratings.md),
[leaderboard](../exhibition-leaderboard.md).
- GET/POST /exhibitions, GET/PUT/DELETE /exhibitions/{id}.
- GET /exhibitions/eligible: current participation, ownership, window/block/quota filters.
- GET /exhibitions/pending-counts: authorized management summary.
- POST/GET /exhibitions/{id}/submissions: owned submit or public/mine/manage page.
- PATCH /exhibitions/{id}/submissions/{submissionId}: review, reject requires reason.
- POST/PATCH .../submissions/{submissionId}/withdrawal: owner request/manager decision.
- PUT/DELETE/GET /exhibitions/{id}/blocks...: management participation restrictions.
- POST .../{id}/banner-uploads and /banner-uploads/complete: scoped storage lifecycle.
- GET /exhibitions/{id}/works/{workId}/rating: public-visible artwork only, session-scoped
  RatingState/eligibility; private no-store response, no mutation.
- PUT/DELETE /exhibitions/{id}/works/{workId}/rating: strict score1..5, actor from
  session, live eligibility, private my_rating; not a request-supplied user ID.
- GET /exhibitions/{id}/leaderboard: public counted-vote rank; type_id filter before page.

## Errors / integration
Keep401/403, scoped404, conflict409, validation422 and storage/provider503 distinct.
Do not replace backend errors with invented client schemas. JWT/WebSocket/notification
contracts are shared with user-system; REST remains canonical after invalidations.
- Root /health and prefixed /health are infrastructure checks, not DB-feature certification.

2026-12-18 · [INKFIG-ERASURE-1218](../collaboration/tasks/INKFIG-ERASURE-1218.md) No new HTTP routes. ImageWorker accepts identifier-only erase and assets jobs via SQS. EventBridge reconciles once per minute.

2026-12-19 · [INKFIG-ACCOUNT-TYPE-1219](../collaboration/tasks/INKFIG-ACCOUNT-TYPE-1219.md) Signup, session, settings and managed user responses expose read-only account_type. Non-students get no eligible exhibitions and admission fails with 403.

2026-12-20 - [INKFIG-ARTWORK-SIZE-1220](../collaboration/tasks/INKFIG-ARTWORK-SIZE-1220.md) No schema change. Artwork above 25 MP produces a permanent 422 on publication or in job status.
