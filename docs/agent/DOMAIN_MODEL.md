# Main domain model

2026-12-20 - [INKFIG-DISCOVERY-1220](../collaboration/tasks/INKFIG-DISCOVERY-1220.md) 069 sets minimum age to 0 and indexes normalized profile names. One eligible user, ten new phrases per 24 hours. Keep the search policy configurable.

2026-12-19 - [INKFIG-UNLIMITED-ENTRIES-1219](../collaboration/tasks/INKFIG-UNLIMITED-ENTRIES-1219.md). Main migration 068 replaces inkfig_internal.submission_denial and preserves access restrictions. Existing works and proofs are unchanged.

2026-12-19 - [INKFIG-PARTICIPATION-OTP-1219](../collaboration/tasks/INKFIG-PARTICIPATION-OTP-1219.md). Main migration 067 adds private challenge and proof tables scoped by student and exhibition, bound to the current primary email and its confirmation time. The main API checks proof on writes.

2026-12-19 - [INKFIG-EXHIBITION-COLLEGES-1219](../collaboration/tasks/INKFIG-EXHIBITION-COLLEGES-1219.md). Main migration 066 adds nullable exhibitions.allowed_colleges text[] constrained to known college codes. Use the current user_profiles.college from identity migration 035. No per-user copies.

2026-12-19 - [INKFIG-FEED-1219](../collaboration/tasks/INKFIG-FEED-1219.md). Migration 065 in the main backend adds private inkfig_internal.work_engagements per user/work. Retain best active duration and time of scoring separately from last seen. Passive signals expire after 30 days. Hide persists until undone.

2026-12-18 - [INKFIG-AUDIT-1218](../collaboration/tasks/INKFIG-AUDIT-1218.md). 062 submission closure and 063 indexed phrase groups. No media cleanup or duration changes. 20 unlinked uploads left intact.

2026-12-18 - [INKFIG-SHARED-1218](../collaboration/tasks/INKFIG-SHARED-1218.md). 061 adds inkfig_internal.search_policy (one eligible account, 24 hours minimum age, ten new phrases per rolling 24 hour quota window), search_candidates, search_votes and search_limits. No historical searches imported. Candidate links reference evidence through public work IDs. No raw account identifiers in shared tables.

2026-12-17 - [INKFIG-ACCESS-1217](../collaboration/tasks/INKFIG-ACCESS-1217.md). Migration 060 assigns works.edit_own and works.delete_own to user, supervisor, admin and system_administrator. 058 removes works.upload for the last two. 059 preserves resubmission for previous rejections.

2026-12-17 - [INKFIG-REJECTION-1217](../collaboration/tasks/INKFIG-REJECTION-1217.md). Main migration 059 adds exhibition_submissions.allow_resubmission, default false. Previously rejected entries retain permission. Only a rejected attempt can be retried.

2026-12-15 - [INKFIG-RESTRICTIONS-070](../collaboration/tasks/INKFIG-RESTRICTIONS-070.md). Current timers are keyed by account, scope and optional exhibition. A newer decision retires the previous timer. Closed boards retain scores independently of live artwork records.

2026-12-15 - [INKFIG-ASYNC-MEDIA-SES-061](../collaboration/tasks/INKFIG-ASYNC-MEDIA-SES-061.md). inkfig_internal.media_jobs has one row per work. A new job UUID fences failed retries. Authorization and work restrictions are rechecked on consumption. Queue messages contain UUIDs only.

2026-12-15 - [INKFIG-ARTWORK-CATALOG-049](../collaboration/tasks/INKFIG-ARTWORK-CATALOG-049.md). Migration 049 resets both category fields across all works, including unpublished entries. It does not change automatic tags or embeddings.

2026-12-15 - [INKFIG-STAFF-ARTWORK-EDITS-048](../collaboration/tasks/INKFIG-STAFF-ARTWORK-EDITS-048.md). works.edit_any grants Admin and System Administrator public editing. exhibition_works.edit_any also grants Supervisor exhibition editing. Existing exhibition_works.edit still governs owners.

2026-12-15 - [INKFIG-ACCOUNT-RESTRICTIONS-031](../collaboration/tasks/INKFIG-ACCOUNT-RESTRICTIONS-031.md). User migration 031 adds publishing_blocked and participation_blocked on user_accounts with independent actor and time fields. Both default false. The main API reads locked rows during admission and publication.

2026-12-14 — Count history by decision ID. The same submission can have multiple decisions. A pending withdrawal stays in current until decided.

2026-12-14 (046) Migration 046 links each new pending attempt to its rejected predecessor. Only one immediate child can exist. Removing a pending child releases its slot.

2026-12-14 Migration 045 adds a nullable cleanup_prefix to exhibition_media for unfinished or retired private derivatives. retry_at serves as a 3-minute processing lease.

2026-12-14 [R2 transfer](../collaboration/tasks/INKFIG-R2-CUTOVER-043.md) - Manual `scripts/043_private_exhibition_media.sql` after 042 adds nullable banner widths, a work history index and visibility views. No new external grants or foreign keys. Transfer populates widths and replaces affected links separately. Rollback restores original references before retirement and keeps schema. No SQL applied.
Updated: 2026-11-15. SQL migrations/DTOs/repositories remain authoritative.
See [migrations](../../migrations), [DTOs](../../src/entities/dto).

## Core relationships
- work_types: one primary category and an optional distinct secondary category per work.
  See migration 049 for the bilingual catalog at the time of the switch.
  Category existence is not proof its media publishing format is supported.
- works: UUID, owner -> user_accounts, type, title/description, storage path,
  MIME/status/time, media dimensions/variants and external links.
- work_links: multiple optional HTTP(S) links; existing validation/bounds retained.
- work_likes / work_saves: per-user/work state, active-user totals; save != notification.
- work_embeddings: stored model-compatible vectors; pgvector cosine similarity,
  not a replacement for original files or literal subject tags.
- work_deletion_audits: moderator actor/reason/target audit; preserve required reason.
- exhibitions: organizer, name/description, event start/end, participation window/banner.
- exhibition_submissions: exhibition/work/submitter, pending/approved/rejected decision
  and reason, optional approved-withdrawal request metadata.
- exhibition blocks: event/user restriction distinct from global account suspension.
- withdrawal audit: preserves manager decision context even when membership is removed.
- exhibition ratings: one score1..5 per event/work/voter; FK to submission and account.
- User tables, roles, report records and WebSocket connections are user-system-owned,
  not duplicate ORM entities to reinvent here. Services share the same database.

## Invariants
- Published works require owned uploaded image; decoded minimum width200/height300
  applies to new work publication, not old works/banners/avatars/backfills.
- Public work results require publication/active owner under their query scope.
- Same work cannot duplicate event membership; one upload operation creates one work;
  entry count is unrestricted for eligible students.
- Only open/unblocked/eligible submissions; approved public gallery starts at event time.
- Managers review with reason for rejection; all supervisors may manage all events.
- Pending withdrawal removes membership; approved withdrawal requires reason/manager
  decision and does not delete original work. Blocks hide event entries.
- Rating requires live active/verified/permitted voter, current event, eligible membership;
  owner/organizer cannot vote. Edits/removals only while eligible.
- Counted public averages exclude ineligible voters, stay event-specific, and can change
  after closing because moderation/account state remains relevant.
- Leaderboard excludes zero counted votes; ties share competition rank; selected
  category filters complete eligible set before rank/count/pagination.
- Delete work: storage + dependent rows/vectors under existing workflow.
  Delete event: banner/membership/ratings, preserve artists' original work.
- DB transactions do not make external storage deletion transactional; retain retry/error semantics.
- API approval/withdrawal/reporter restriction/global ban are different concepts.

2026-12-18 · [INKFIG-ERASURE-1218](../collaboration/tasks/INKFIG-ERASURE-1218.md) Migration 064 extends exhibition_media_deletions with cause and retry state. deleted_exhibitions holds private metadata and ended_media selects terminal, exclusively owned files.

2026-12-19 · [INKFIG-ACCOUNT-TYPE-1219](../collaboration/tasks/INKFIG-ACCOUNT-TYPE-1219.md) Primary email determines student (eight ASCII digits at students.hebron.edu), teacher (valid hebron.edu address) or no affiliation (legacy external account). Roles remain independent.

2026-12-20 - [INKFIG-ARTWORK-SIZE-1220](../collaboration/tasks/INKFIG-ARTWORK-SIZE-1220.md) Only the prepared source is submitted from the web form. Normal derived previews and watermarks remain. Previously failed uploads need a new selection.
