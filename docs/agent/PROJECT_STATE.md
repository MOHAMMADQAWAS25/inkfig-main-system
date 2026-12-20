# Project state - inkfig-main-system

2026-12-20 - [INKFIG-DISCOVERY-1220](../collaboration/tasks/INKFIG-DISCOVERY-1220.md) New verified users can contribute safe phrases immediately. Migration 069 and backend only. Supersedes the age and vocabulary rules in INKFIG-SHARED-1218.

2026-12-20 - [INKFIG-ROLE-SYNC-1220](../collaboration/tasks/INKFIG-ROLE-SYNC-1220.md). Check live grants for shared suggestions and cross-exhibition moderation.

2026-12-20 - [INKFIG-ROLE-UNLOCK-1220](../collaboration/tasks/INKFIG-ROLE-UNLOCK-1220.md). Honor explicit grants for exhibitions and artwork actions.

2026-12-19 - [INKFIG-ROLE-EDITOR-1219](../collaboration/tasks/INKFIG-ROLE-EDITOR-1219.md). Separate exhibition organization and deletion from review permissions.

2026-12-19 - [INKFIG-WORKER-PARITY-1219](../collaboration/tasks/INKFIG-WORKER-PARITY-1219.md). All three workers now match the API. After every direct release run python -m scripts.verify_media_release before sign-off.

2026-12-19 - [INKFIG-UNLIMITED-ENTRIES-1219](../collaboration/tasks/INKFIG-UNLIMITED-ENTRIES-1219.md). Eligible students may submit any number of works to an exhibition while submissions are open.

2026-12-19 - [INKFIG-PARTICIPATION-OTP-1219](../collaboration/tasks/INKFIG-PARTICIPATION-OTP-1219.md). Eligible students confirm access to their primary university email once per exhibition before uploading or resubmitting.

2026-12-19 - [INKFIG-EXHIBITION-COLLEGES-1219](../collaboration/tasks/INKFIG-EXHIBITION-COLLEGES-1219.md). Exhibitions accept uploads from all eligible students by default. Admins can restrict submissions to one or more of the 13 colleges.

2026-12-19 - [INKFIG-FEED-1219](../collaboration/tasks/INKFIG-FEED-1219.md). Personalized home and type feeds combine visual neighbours, weighted tags, freshness, artist affinity, history and explicit dismissals. The identity backend is unchanged.

2026-12-18 - [INKFIG-AUDIT-1218](../collaboration/tasks/INKFIG-AUDIT-1218.md). Keep withdrawn submissions and private media. Record expiry on board freeze and check the deadline on review. Group conservative Arabic and English variants, admit semantic evidence for tags and limit empty signals to one per account and group per 24 hours.

2026-12-18 - [INKFIG-SHARED-1218](../collaboration/tasks/INKFIG-SHARED-1218.md). Shared autocomplete now uses eligible public tags, curated aliases and phrases learned from successful authenticated general searches. Work titles are excluded. Personal history remains separate.

2026-12-17 - [INKFIG-ACCESS-1217](../collaboration/tasks/INKFIG-ACCESS-1217.md). Integrate rejection choice with migrations 058–060. Admin upload removed. Ownership and staff edit rights remain separate. Account and mention search now start at one character.

2026-12-17 - [INKFIG-REJECTION-1217](../collaboration/tasks/INKFIG-REJECTION-1217.md). The feature branch adds a mandatory Yes/No choice to exhibition rejection. Release pending. Apply main migration 059 before either API and release web last.

2026-12-17 - [INKFIG-SEARCH-111](../collaboration/tasks/INKFIG-SEARCH-111.md). The main API supports bilingual prefix and typo suggestions. Migration 057 adds internal catalog triggers and anonymous short-lived interaction receipts. Do not import free text from private search history.

2026-12-16 - [INKFIG-OWNER-105](../collaboration/tasks/INKFIG-OWNER-105.md). My Submissions now permits owner metadata edits on pending exhibition uploads only using pending_submission_id. Decision locking is server-side. Existing staff privileges are unchanged.

2026-12-16 - [INKFIG-REPORTS-104](../collaboration/tasks/INKFIG-REPORTS-104.md). The protected Review Content counter response includes all three status totals. The sidebar uses pending only.

2026-12-16 - [INKFIG-REPORTS-100](../collaboration/tasks/INKFIG-REPORTS-100.md). User migration 034 replaces Reviewed with pending queues and action history. Reports share live totals. Exhibition removal uses its own permission and workflow. No reporter outcome notices.

2026-12-16 - [INKFIG-MEDIA-096](../collaboration/tasks/INKFIG-MEDIA-096.md). Overlap independent photo and video stages within each upload. Use media_stage timings in worker logs. No new queues, settings or migrations.

2026-12-16 - [INKFIG-SESSION-093](../collaboration/tasks/INKFIG-SESSION-093.md). Validate current permissions and account state on the main API.

2026-12-16 - [INKFIG-WATERMARK-092](../collaboration/tasks/INKFIG-WATERMARK-092.md). Use the input time base on the video encoder and reuse static watermark layers. Monitor SQS age, dead letters and worker errors in CloudWatch.

2026-12-16 - [INKFIG-FEED-CATEGORIES-090](../collaboration/tasks/INKFIG-FEED-CATEGORIES-090.md). The home feed shows a group when any active member category has a published, publicly visible work from an active owner. Both category slots qualify. Search terms, artists, pagination and personal ranking do not affect the list.

2026-12-16 - [INKFIG-EXHIBITION-LENS-087](../collaboration/tasks/INKFIG-EXHIBITION-LENS-087.md). Directly released 91c6fb2 (main backend) and a64a24b (web) on feat/exhibition-lens-087. SerpApiWebDetection is enabled for new exhibition photos. GoogleWebDetection remains off. No backfill. Keep both settings consistent on EC2 and Lambda.

2026-12-15 - [INKFIG-CATEGORY-079](../collaboration/tasks/INKFIG-CATEGORY-079.md). Applied main 055. Group filters cover both categories. Active and archived members prevent deletion. The main API and web client are live.

2026-12-15 - [INKFIG-GALLERY-073](../collaboration/tasks/INKFIG-GALLERY-073.md). The homepage retains frame positions during refresh, updates signed artwork URLs before expiry and hides removed work. Eligibility requests require exhibitions.participate and an active registration window. Only a visible countdown needs one-second updates.

2026-12-15 - [INKFIG-RESTRICTIONS-070](../collaboration/tasks/INKFIG-RESTRICTIONS-070.md). Shared DB requires user 032 and main 053. Exhibition blocks respect strength and expiry. Closed leaderboard results are frozen.

2026-12-15 - [INKFIG-PARTICIPANT-MENU-068](../collaboration/tasks/INKFIG-PARTICIPANT-MENU-068.md). Reviewer actions reflect the current event block separately from global participation restrictions.

2026-12-15 - [INKFIG-REJECTION-MEDIA-067](../collaboration/tasks/INKFIG-REJECTION-MEDIA-067.md). Flagged exhibition rejection can permanently remove private files. Keep the history and require a replacement file for a new attempt.

Updated: 2026-11-15. Evidence: synchronized source at 579effe plus this docs-only setup.
Start with [instructions](../../AGENTS.md) and [active handoff](../collaboration/tasks/INKFIG-COLLAB-001.md).

## Latest operational checkpoint

2026-12-15 - [INKFIG-EC2-RETENTION-066](../collaboration/tasks/INKFIG-EC2-RETENTION-066.md). The EC2 launcher retains the active build and two previous healthy builds after local readiness. See EC2_MIGRATION.md for verification and rollback.

2026-12-15 - [INKFIG-ASYNC-MEDIA-SES-061](../collaboration/tasks/INKFIG-ASYNC-MEDIA-SES-061.md). Migration 050 adds private job state. Photo, video and watermark work use separate Lambda consumers. The main HTTP API supports a separate EC2 origin.

2026-12-15 - [INKFIG-ARTWORK-CATALOG-049](../collaboration/tasks/INKFIG-ARTWORK-CATALOG-049.md). Migration 049 switches to 22 English/Arabic categories plus Other. Existing artworks start in Other with no secondary type.

2026-12-15 - [INKFIG-STAFF-ARTWORK-EDITS-048](../collaboration/tasks/INKFIG-STAFF-ARTWORK-EDITS-048.md). Main migration 048 grants two metadata permissions. Refresh existing sessions to expose the staff edit controls.

2026-12-15 - [INKFIG-ACCOUNT-RESTRICTIONS-031](../collaboration/tasks/INKFIG-ACCOUNT-RESTRICTIONS-031.md). Independent publishing and submission restrictions. Apply user migration 031 before releasing either backend, then release web.

2026-12-14 — INKFIG-PARTICIPANT-HISTORY-047. My Submissions separates active entries from participant decisions. Deploy main API before web. No database changes.

2026-12-14 [Exhibition resubmission](../collaboration/tasks/INKFIG-EXHIBITION-RESUBMIT-046.md) requires main migration 046 before API and web. Rejections retain their original media and decision.

2026-12-14 [Watermark SQS](../collaboration/tasks/INKFIG-WATERMARK-SQS-045.md) requires migration 045, the main SAM stack and no frontend changes.

2026-12-14 [Exhibition edits](../collaboration/tasks/INKFIG-EXHIBITION-EDIT-044.md) live. Migration 044 enables own metadata edits for supervisor, admin and system_administrator. Existing R2 settings unchanged.

2026-12-14 [R2 activation](../collaboration/tasks/INKFIG-R2-CUTOVER-043.md) supersedes preparation below. Both stacks live on R2 with schema 043. Legacy public copies remain accessible pending approval. Writes resumed. Use R2-compatible rollback only.

2026-12-14 [R2 transfer](../collaboration/tasks/INKFIG-R2-CUTOVER-043.md) - Branch storage/r2-cutover-1214 prepared only. Use the operator guide in inkfig-main-system/docs/PRIVATE_MEDIA.md. No production changes.

2026-12-14 [Stored video duration](../collaboration/tasks/INKFIG-VIDEO-DURATION-029.md) on perf/video-duration-1214. Reviewed locally and pushed for approval. Main backend migration 040 required before release. Duration backfill manual. No merge or deployment.

2026-12-14 direct release of 0406aa0 from perf/feed-lambda-1214. Main API and exhibition media worker released directly from the PC. Includes deferred SDK imports, preview sizes and authenticated review thumbnails. sam build, two Lambda SHA-256 and status checks and GET /health (HTTP 200, production).

2026-12-14: [Profile LCP, exhibition CLS and protected thumbnails](../collaboration/tasks/INKFIG-FEED-LAMBDA-022.md) on perf/feed-lambda-1214. Web 37a2a8c, main c07ef06. Verified locally and pushed. No merge or deployment.

2026-12-14: [Home feed and Lambda startup](../collaboration/tasks/INKFIG-FEED-LAMBDA-022.md) on perf/feed-lambda-1214 for review only. Keep EC2_MIGRATION.md in inkfig-main-system current when operational requirements change. No deployment or migration.

2026-12-14: [Website performance](../collaboration/tasks/INKFIG-WEB-PERF-020.md) on perf/inkfig-web-media-1214 for review only. No deployment or migration.

2026-12-14: [Exhibition review history](../collaboration/tasks/INKFIG-EXHIBITION-HISTORY-001.md) live. Main f1f0cd6 and web 9625fb0, migrations 038 and 039. Decisions are final. Only an approved work can be removed.

2026-12-14: [Approved duplicate references](../collaboration/tasks/INKFIG-EXHIBITION-DUPLICATE-002.md) restrict reviewer matches to earlier approved submissions. A pending work still gets checked. No migration required.

2026-12-13: [Review duplicate warning](../collaboration/tasks/INKFIG-EXHIBITION-DUPLICATE-001.md) live on AWS 2a0f32a. The strongest earlier exhibition match at 80% or above is advisory and private to reviewers.

2026-12-13: [Video first-match review](../collaboration/tasks/INKFIG-VIDEO-FIRST-MATCH-001.md) live. Stop AWS checks at first hit and keep full Voyage indexing.

2026-12-13: [AWS work moderation](../collaboration/tasks/INKFIG-AWS50-001.md) live for new photos and sampled video frames at 50%. No migration. Voyage still indexes works.

2026-12-13: [Video validation diagnostics](../collaboration/tasks/INKFIG-VIDEO-VALIDATION-LOGGING-001.md) implemented locally. The backend logs the rejection reason and publication work ID with the existing API responses.

2026-12-09: [background photo upload recovery](../collaboration/tasks/INKFIG-BACKGROUND-PHOTO-UPLOAD-001.md) is locally verified and awaiting coordinated release.

2026-12-09: [Exhibition upload-only and public visibility release](../collaboration/tasks/INKFIG-EXHIBITION-VISIBILITY-RELEASE-001.md) verified live. Main migrations 029 and 030 applied.

2026-12-09: Exhibition administration role checks in `217ce5b` are live on the main API. Supervisors retain review access. No migration required.

2026-12-08: [Photography and AI Art](../collaboration/tasks/INKFIG-PHOTOGRAPHY-AI-ART-001.md) add two main work categories. Apply the main-system seed before releasing the filter UI.

2026-12-08: [Bayesian exhibition leaderboard](../collaboration/tasks/INKFIG-LEADERBOARD-BAYESIAN-001.md) ranks eligible works using five baseline votes at 3.5 stars. The API retains the raw average and vote count. No migration required.

2026-12-07: [Owner original downloads](../collaboration/tasks/INKFIG-ORIGINAL-DOWNLOAD-001.md). The download endpoint verifies ownership and signs the saved source. Main backend rollout precedes the profile UI.

2026-12-05: [Account push rollback](../collaboration/tasks/INKFIG-ACCOUNT-REVERT-20261205.md) supersedes the earlier gallery and exhibition preview releases in this repository. Implementation 62dc08a.

2026-12-05: [Shared wallpaper and media reverts](../collaboration/tasks/INKFIG-SHARED-BACKGROUND-20261205.md). Production implementation 0ce785e verified.

2026-12-05: [Feed media readiness](../collaboration/tasks/INKFIG-FEED-MEDIA-20261205.md). Main backend responsive previews for still exhibition artwork. Implementation 0af74db, verified locally. Verify production delivery through the normal workflows.

2026-11-30: [Production network fixes](../collaboration/tasks/INKFIG-NETWORK-HOTFIX-001.md) deployed from `51c1498`. The browser diagnostic completed without failed requests. See the handoff for deployment and audit scope.


## Current objective and approved scope
Establish useful bounded project memory and three-person collaboration.
Owner's attached 2026-11-15 workflow authorizes documentation/instruction changes,
preserving application behavior and existing work. No runtime/config/data changes.
Status: rating-state read deployed15f56a3; CI tests/mypy/SAM/deployment passed.
Task: INKFIG-LEADERBOARD-VOTE-001; human a7mad.ishaq; agent /root leaderboard-vote-2026-11-22.
Default integration decision-maker: owner, until explicitly delegated.
No partner workstreams or checkout/session assignments have been approved.

## Implemented in current source (not a live certification)
- Works/types, signed image uploads/publication, original + responsive variants, links,
  chronological cursor feed, likes/saves, own collections, moderator deletion.
- Voyage text/image embeddings and pgvector search; stored-vector related images.
- Exhibitions: schedule/participation, submission review, blocks, withdrawals,
  banner lifecycle, live decision invalidations, ratings and category-filtered leaderboards.
- Recent changes: 496524a ratings, 3162130 exhibition names, 765ffef leaderboards,
  579effe leaderboard category filtering. See feature docs rather than old chat snapshots.

## Git and preserved work
- Baseline branch main, origin/main synchronized at 579effe.
- Local samconfig.toml modification preserved, not read/copied/staged. No branch switch.
- Git authors evidence: MOHAMMADQAWAS25/mohammadqawas25, a7mad.ishaq, anasmazen;
  contributions do not establish exclusive ownership.
- Public GitHub issue queries returned no open issues on 2026-11-15.
  Other checkouts, private conversations and unpublished changes are not visible.
- Setup task issue URL unavailable: no authenticated issue-writing tool/gh here.
  Repository handoffs are publishable coordination, not locks.

## Verification / deployment distinction
- This setup passed documentation links, memory size bounds, selected secret/path
  patterns, staged Markdown-only review and whitespace checks; see handoff.
- Application suites NOT rerun for docs-only changes. Last recorded results:
  178 pytest passed + two opt-in PostgreSQL skips; mypy 92 files, per 2026-11-01 log. Historical reports are not a new verification claim.
- Configured workflow: [.github/workflows/deploy.yml](../../.github/workflows/deploy.yml).
- No manual migrations, deployment, production writes or live browser tests authorized/run.
- [skip ci] on setup commits avoids existing automatic production workflows.
- Setup commit 09faaaee5b330e34d7f74bc5fa134a8b0c02d197 pushed successfully to origin/main.
  Final checkpoint/log commit follows it in Git history; no production deployment claimed.

## Applicable verification commands (not run for this docs-only setup)
python -m pytest; python -m mypy src tests. For SAM changes: sam validate --lint; sam build.
Do not run manual migrations/deployments or production fixtures without explicit approval.

## Partial / pending / known limits
- Home preference learning and automatic tags are not implemented by the current related-image endpoint.
- Related matching is exact vector scoring; monitor real query plans before promising ANN performance.
- Live offset-based related/leaderboard pages can shift under concurrent updates; client dedup is not snapshot isolation.
- Existing ratings totals can change with moderation/account activity; not immutable winner results.
- Deployment versions, pending production migrations and live health are unverified.
- No authenticated Search Console access/browser bridge established in this session.
- [Artwork tags](../artwork-tag-catalog.md) are assigned by the model and kept internal.
  [Personalized Home feed](../collaboration/tasks/INKFIG-PERSONALIZED-HOME-FEED-001.md) is live on AWS at b39f128. Migration 021 and signed-in paging were verified.
- [Tag cutoff change](../collaboration/tasks/INKFIG-ARTWORK-TAG-CUTOFF-001.md) is live at 068cb2d. The 104 added visual tags are available at the 0.30 minimum with a five-tag cap. Three fresh uploads and a rescore of 42 older works were verified.
- [Artwork tag evaluation](../artwork-tag-evaluation.md) tested 104 candidates on 34 works.
  Full moon, sports car, and fog are shortlisted for a separate validation batch.
- Expired/used email-code cleanup was deferred by owner until later; user service owns it.
- Physical-device and real PostgreSQL concurrency/plan certification are not implied by tests.

## Exact next actions
1. Setup is documented/published; preserve existing local files, do not repeat it.
2. Owner/partners each establish independent clones and publish one bounded task claim.
3. Confirm human -> checkout/session mappings and integration owner for shared changes.
4. On next implementation, inspect current source and relevant memory; update its handoff.
5. Request explicit approval for manual migration/deploy/production mutation if needed.

- WebSocket messages are restricted to counters and notification toasts on `fix/websocket-counters-only`. See the [task handoff](../collaboration/tasks/INKFIG-WEBSOCKET-COUNTERS-001.md). Production rollout verified on 2026-12-09.

2026-12-18 · [INKFIG-ERASURE-1218](../collaboration/tasks/INKFIG-ERASURE-1218.md) Delete exclusive R2 files for owner/admin post deletions, ended unapproved submissions and deleted exhibitions. Retain shared originals and audit history.

2026-12-19 · [INKFIG-ACCOUNT-TYPE-1219](../collaboration/tasks/INKFIG-ACCOUNT-TYPE-1219.md) Exhibition submissions and resubmissions require a verified student address and existing participation grants.

2026-12-20 - [INKFIG-ARTWORK-SIZE-1220](../collaboration/tasks/INKFIG-ARTWORK-SIZE-1220.md) Validate image headers before parallel rendering, moderation and embedding. Classify over-25 MP images as permanent 422 errors.
