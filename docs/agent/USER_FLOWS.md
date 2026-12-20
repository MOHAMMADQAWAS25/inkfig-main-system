# Main-system end-to-end flows

2026-12-20 - [INKFIG-DISCOVERY-1220](../collaboration/tasks/INKFIG-DISCOVERY-1220.md) After verification, submit an unfiltered search. If eligible, a second user can receive the entered wording on a matching prefix. No historical replay.

2026-12-19 - [INKFIG-UNLIMITED-ENTRIES-1219](../collaboration/tasks/INKFIG-UNLIMITED-ENTRIES-1219.md). An 11th or later work follows the same student, permission, college, block, deadline, email and review checks as the first. Resubmissions still require an eligible source.

2026-12-19 - [INKFIG-PARTICIPATION-OTP-1219](../collaboration/tasks/INKFIG-PARTICIPATION-OTP-1219.md). Recheck blocks, college, submission window, permissions and resubmission source. An existing proof cannot override eligibility. Public upload, viewing, ratings and withdrawals retain prior rules.

2026-12-19 - [INKFIG-EXHIBITION-COLLEGES-1219](../collaboration/tasks/INKFIG-EXHIBITION-COLLEGES-1219.md). Recheck college at draft creation, final admission and resubmission, including reused media. Existing work, withdrawals, review, viewing and rating retain their current permissions.

2026-12-19 - [INKFIG-FEED-1219](../collaboration/tasks/INKFIG-FEED-1219.md). Observe loaded cards in public browsing surfaces. Count intentional detail views and unique video playback only in focus. Skip previews, own work, guests and review surfaces. Batch telemetry without interrupting browsing.

2026-12-18 - [INKFIG-AUDIT-1218](../collaboration/tasks/INKFIG-AUDIT-1218.md). Pending withdrawal goes to history. At closing, pending reviews expire and existing approved removal requests remain actionable. Successful search evidence is rechecked against visible works.

2026-12-18 - [INKFIG-SHARED-1218](../collaboration/tasks/INKFIG-SHARED-1218.md). After a first-page general search, post-response processing checks account age, privacy, limits and matching public work IDs. Other users can receive qualified phrases on matching prefixes. Three consecutive eligible empty searches retire a phrase. Successful matching searches restore it unless manually hidden or blocked.

2026-12-17 - [INKFIG-ACCESS-1217](../collaboration/tasks/INKFIG-ACCESS-1217.md). Reviewers choose Yes or No when rejecting. Artists may resubmit only eligible attempts. Admins can edit other users’ eligible work without an upload button. Mention and sidebar searches cancel stale requests.

2026-12-17 - [INKFIG-REJECTION-1217](../collaboration/tasks/INKFIG-REJECTION-1217.md). A reviewer must choose Yes or No. An eligible artist can retry the latest allowed rejection. Deleted files require a replacement. Withdrawal decisions do not ask this question.

2026-12-16 - [INKFIG-EXHIBITION-LENS-087](../collaboration/tasks/INKFIG-EXHIBITION-LENS-087.md). Pending reviewers with exhibitions.manage can open a blue Found online pill in the reserved middle warning slot for up to five external sources. No automatic decision. Public, personal, history, video and regular upload flows are excluded. Reused photos inherit completed results without another search.

2026-12-15 - [INKFIG-RESTRICTIONS-070](../collaboration/tasks/INKFIG-RESTRICTIONS-070.md). Participation-only stops new submissions and resubmissions. Full additionally hides work across the affected exhibitions, suspends voting, review and withdrawal actions, and preserves media. Overlaps keep the stronger effect. Suspended pending submissions at close expire in history. Frozen positions remain stable when entries are subsequently hidden.

2026-12-15 - [INKFIG-ASYNC-MEDIA-SES-061](../collaboration/tasks/INKFIG-ASYNC-MEDIA-SES-061.md). Apply migration 050 before the main SAM release. Check both worker mappings, DLQs, owner-only status, approval and upload privacy. See EC2_MIGRATION.md before any HTTP origin switch.

2026-12-15 - [INKFIG-ARTWORK-CATALOG-049](../collaboration/tasks/INKFIG-ARTWORK-CATALOG-049.md). Existing artwork can be recategorized through the metadata editor. New uploads still require one or two active choices.

2026-12-15 - [INKFIG-STAFF-ARTWORK-EDITS-048](../collaboration/tasks/INKFIG-STAFF-ARTWORK-EDITS-048.md). Open the three-dot menu and select Edit post. Staff may change title, description, types and links on published regular posts or pending and approved exhibition works within their permission scope.

2026-12-15 - [INKFIG-ACCOUNT-RESTRICTIONS-031](../collaboration/tasks/INKFIG-ACCOUNT-RESTRICTIONS-031.md). Admins manage subordinate accounts. System administrators manage other accounts. Public restriction prevents new posts and pending approval, keeps published posts and permits rejection. Exhibition restriction covers retained and replacement media retries.

2026-12-14 — Current covers pending and approved entries including open deletion requests. Decision notifications open ?tab=history. A rejected attempt links to its successor or offers Resubmit when eligible.

2026-12-14 (046) Open a rejected submission, correct metadata or replace media, then resubmit. The server checks participation, ownership, blocks, deadlines and permission again. Only the new pending entry receives a decision.

2026-12-14 Logo/name changes, review decisions, pending videos and participation changes queue submission IDs after commit. Only a complete private render replaces the old prefix. Gallery access still checks eligibility and the current logo.

2026-12-14 [R2 transfer](../collaboration/tasks/INKFIG-R2-CUTOVER-043.md) - Route artwork originals, variants, video posters, banners, logos and moderation through the selected storage adapter. Archive hidden regular media privately and purge the public keys. Require approval and server-side release time for watermarked exhibition delivery.
Updated: 2026-11-15. [API](API_OVERVIEW.md), [exhibitions](../exhibitions.md).

## Browse and search
1. Anonymous or signed-in visitor requests chronological public feed/type/owner page.
2. Backend returns lightweight cards and bounded continuation; frontend paginates/deduplicates.
3. Text query -> Voyage query embedding -> stored-vector pgvector ranking -> ranked page.
4. Open work -> full detail + compatible stored-image similarity >=0.20; no new Voyage request.
5. Empty/missing vectors produce no related matches, not arbitrary category fallback.
   Provider/search failure keeps explicit retry/error; do not silently change ranking.

## Upload and publish
1. Signed-in permitted user selects type/title/image/optional description/links.
2. Frontend decodes/validates dimensions before draft creation.
3. Backend owns draft path/signed upload; browser writes file to scoped Supabase URL.
4. Publish verifies ownership/object, EXIF-aware dimensions/minimum, stores media and publishes.
5. Voyage image embedding may fail without undoing publication; existing backfill can retry.
6.422 small/invalid, missing object404 or storage503 keeps error/retry semantics.
   Backend-bypassing small originals may remain staged drafts; no new deletion policy invented.

## Artwork interactions and deletion
- Permitted like/unlike and save/unsave are distinct; only supported notification actions notify.
- Owner can edit metadata, not replace the work's original through that endpoint.
- Owned deletion respects approved exhibition memberships; manager deletion requires reason/audit.
- Storage cleanup and SQL may partially fail; preserve reported failure and recoverable retry.
  Do not report success merely after deleting one table/link.

## Exhibition lifecycle
1. Supervisor/admin/system-admin creates schedule/details/banner, manages all exhibitions.
2. User chooses eligible event from owned work or uploads a new work in event context.
3. Backend checks active user, open participation, not started/blocked, duplicate and quota.
4. Submission pending -> manager approves or rejects with reason; invalidations refresh UI.
5. Public exhibition work list remains gated until start; active owners/approved/unblocked only.
6. Pending withdrawal removes membership; approved requires reason + manager approval.
   Rejected request leaves approved membership; original work remains.
7. Managers may block/unblock event participants; only admin/system-admin deletes exhibition.

## Ratings and leaderboard
1. During active event, eligible signed-in visitor opens gallery rating controls.
2. Server authorizes actor, score/window/membership/no self or organizer vote; atomic upsert.
3. Change/remove while eligible; late/ineligible actions fail and recover by refetch.
4. Public leaderboard counts valid votes, filters category before rank/page and omits zero votes.
5. After end, results read-only for voting but moderation/account status can change totals.

## Cross-service recovery
User JWT/refresh/notification tickets belong to user-system. Main emits signals after
commits; socket delivery failure must not undo saved decisions. REST/open/reconnect recovers.

2026-12-18 · [INKFIG-ERASURE-1218](../collaboration/tasks/INKFIG-ERASURE-1218.md) A withdrawal request protects approved media. A completed removal becomes eligible after the exhibition ends. Deleting the exhibition also removes its exclusive approved media.

2026-12-19 · [INKFIG-ACCOUNT-TYPE-1219](../collaboration/tasks/INKFIG-ACCOUNT-TYPE-1219.md) New and reused uploads check student eligibility again at admission. Backup addresses do not confer eligibility.

2026-12-20 - [INKFIG-ARTWORK-SIZE-1220](../collaboration/tasks/INKFIG-ARTWORK-SIZE-1220.md) Ordinary posts, exhibition entries and replacements use the prepared image. Existing media reuse bypasses file selection.
