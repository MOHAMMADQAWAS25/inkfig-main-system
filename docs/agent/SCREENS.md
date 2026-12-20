# Screens supported by the main backend

2026-12-20 - [INKFIG-DISCOVERY-1220](../collaboration/tasks/INKFIG-DISCOVERY-1220.md) The shared dropdown can show newly searched phrases as typed. Personal history and admin moderation controls are unchanged.

2026-12-19 - [INKFIG-UNLIMITED-ENTRIES-1219](../collaboration/tasks/INKFIG-UNLIMITED-ENTRIES-1219.md). Exhibition upload explains one work per request and no total cap in English and Arabic.

2026-12-19 - [INKFIG-PARTICIPATION-OTP-1219](../collaboration/tasks/INKFIG-PARTICIPATION-OTP-1219.md). On exhibition upload URLs, wait for the private status response before rendering the form. Show eligible students a masked email and code prompt, or show the reason for denial without the prompt.

2026-12-19 - [INKFIG-EXHIBITION-COLLEGES-1219](../collaboration/tasks/INKFIG-EXHIBITION-COLLEGES-1219.md). Create and Edit share a bilingual college picker. Upcoming exhibition details display eligible colleges. My submissions and upload pages explain college mismatch.

2026-12-19 - [INKFIG-FEED-1219](../collaboration/tasks/INKFIG-FEED-1219.md). Signed-in users can hide works by other artists via the home feed or detail menu and undo from the feedback message. Search results, profiles and exhibition listings retain the work.

2026-12-18 - [INKFIG-AUDIT-1218](../collaboration/tasks/INKFIG-AUDIT-1218.md). My submissions and review history include withdrawn and expired labels. Reset offers both destinations. Verification and reset explain conditional delivery.

2026-12-18 - [INKFIG-SHARED-1218](../collaboration/tasks/INKFIG-SHARED-1218.md). System administration → Search suggestions, in English and Arabic. Filter, load more, review counts, approve, hide, block or link an alias to a tag. Existing autocomplete keeps a 200 ms debounce, 5 second cache and 8 results including private history.

2026-12-17 - [INKFIG-ACCESS-1217](../collaboration/tasks/INKFIG-ACCESS-1217.md). Mobile and desktop hide upload for admins. Artwork management respects owner and staff grants. Staff removal of exhibition work remains in the exhibition flow. Rejection notifications show the retry decision.

2026-12-17 - [INKFIG-REJECTION-1217](../collaboration/tasks/INKFIG-REJECTION-1217.md). Review submissions resets the required choice on each rejection. Personal History, details and notifications explain the decision. A locked entry has no retry link.

2026-12-16 - [INKFIG-EXHIBITION-LENS-087](../collaboration/tasks/INKFIG-EXHIBITION-LENS-087.md). Pending reviewers with exhibitions.manage can open a blue Found online pill in the reserved middle warning slot for up to five external sources. No automatic decision. Public, personal, history, video and regular upload flows are excluded. Reused photos inherit completed results without another search.

2026-12-15 - [INKFIG-RESTRICTIONS-070](../collaboration/tasks/INKFIG-RESTRICTIONS-070.md). English and Arabic controls in System Administration, Reports and exhibition menus use Always by default, 1 hour, 1 day, 7 days or 30 days. Reviewer badges show scope and details. Notices include reasons, duration, local expiry and remaining restrictions. Account status changes also use SES.

2026-12-15 - [INKFIG-ASYNC-MEDIA-SES-061](../collaboration/tasks/INKFIG-ASYNC-MEDIA-SES-061.md). The browser keeps showing upload progress and awaits a final decision. A queued response does not imply public visibility.

2026-12-15 - [INKFIG-ARTWORK-CATALOG-049](../collaboration/tasks/INKFIG-ARTWORK-CATALOG-049.md). Active categories come from the API. Cached choices can persist for up to five minutes. No web bundle change.

2026-12-15 - [INKFIG-STAFF-ARTWORK-EDITS-048](../collaboration/tasks/INKFIG-STAFF-ARTWORK-EDITS-048.md). Shared metadata editor on profiles and artwork details, exhibition gallery, leaderboard and review menus. No file replacement or moderation actions in the editor.

2026-12-15 - [INKFIG-ACCOUNT-RESTRICTIONS-031](../collaboration/tasks/INKFIG-ACCOUNT-RESTRICTIONS-031.md). System Administration user row restrictions dialog covers all five controls. The reviewer menu adds all exhibitions for administrator roles. Reports retains its existing reporter restriction.

2026-12-14 — My Submissions has separate current and history tabs with counts, filters and pagination. Private details and attempt comparisons continue using mine.

2026-12-14 (046) My Submissions offers Resubmit for eligible latest rejections. The blue attempt badge opens private comparisons in submissions, review and history. It can coexist with duplicate and content warnings.

2026-12-14 [R2 transfer](../collaboration/tasks/INKFIG-R2-CUTOVER-043.md) - The web app follows server upload instructions and refreshes a failed signed URL in its original access scope. No new screens or Flutter changes.
No UI is rendered by this repository. Implementation is in
[frontend router](../../../inkfig-user-FE/src/app/AppRouter.tsx) and
[frontend screen inventory](../../../inkfig-user-FE/docs/agent/SCREENS.md).

- Home/profile collections: feed, semantic search, work types, likes/saves and public cards.
- Opened artwork: work detail, related images, exhibition flags/rating summary.
- Upload: signed upload -> storage -> inspected publication; error422 for small images.
- Exhibition listing/detail: Current/Upcoming/Past, banners, timing/eligibility.
- My submissions: paginated pending/approved/rejected; withdrawal/request states.
- Review: manager decisions/reasons/blocks and deletion-request review.
- Exhibition popup: public details plus permission/window-scoped rating state.
- Leaderboard: counted-vote ranking, category filtering, pages and no-vote empty state.
- Error/empty/loading/localization/responsive rendering belongs to frontend, not API mocks.
- Reports/admin-user UI depends on user-system, not a main-system reports endpoint.

2026-12-18 · [INKFIG-ERASURE-1218](../collaboration/tasks/INKFIG-ERASURE-1218.md) Deleted artwork becomes unavailable while review metadata survives. The web confirmation lists permanent effects.

2026-12-19 · [INKFIG-ACCOUNT-TYPE-1219](../collaboration/tasks/INKFIG-ACCOUNT-TYPE-1219.md) Signup and Settings show account type. Exhibition entry and retry controls are limited to students. Keep historical submission access.

2026-12-20 - [INKFIG-ARTWORK-SIZE-1220](../collaboration/tasks/INKFIG-ARTWORK-SIZE-1220.md) The browser tries to fit static artwork to 25 MP and 10 MiB. Oversized animations require manual resizing. No video conversion change.
