# Exhibition media watermarks

- Branch in both changed repositories: feature/exhibition-media-watermarks.
- Backend dependency: migration 20261201_023 followed by the scheduled media worker and API in the same SAM stack. Production requires access to both published and private R2 buckets.
- New video submissions, from direct uploads or existing works, become worker candidates while pending. Images become candidates at approval. The worker renders the original logo and current banner into separate media and removes derivatives that are no longer eligible.
- Verify pending video and poster exist privately, approval exposes only the marked media, and rejection, block, or withdrawal makes the derivative ineligible and queues cleanup. Verify gallery context with a work approved in two exhibitions.
- The frontend is compatible with the previous backend. Verify no duplicate watermark once the new backend is live.
- Rollback can revert the API and UI releases without dropping the derivative table or touching originals. Stop the worker before any manual derivative cleanup.


## Watermark timing

The worker may pre-render a copy. The API selects that exhibition's watermark only at or after the database event start, including for preapproved works. Past exhibition copies remain eligible for delivery.


## 2026-12-01 production release

Applied migration 20261201_023 and rendered 15 approved image derivatives in private R2 before deploying the API and worker. The two past exhibitions account for six derivatives. AWS completed change set inkfig-watermark-50bec17 and enabled the one-minute worker schedule. Cloudflare serves frontend source 8b2c2e6 as Worker version 0252482e-7b55-49c0-a672-b83bd642480e. Verified all 15 signed media URLs, general artwork selection, and both archived galleries and artwork dialogs.

## 2026-12-01 artwork card follow-up

All 15 production derivative sizes matched the original files. Signed API media now supplies the original dimensions for card placement while omitting unsigned source variants. The frontend removes exhibition-name hover overlays from browsing cards. Existing details and voting remain available.


### Verified deployment

- Main source `aea1abc` deployed through the API-only change set `inkfig-release-aea1abc-api`. CloudFormation completed and the production health check succeeded.
- Frontend source `e51a145` was pushed and deployed as `5baac2da-1cba-4321-923c-81657dde9e1d`. Another Worker deployment `99fd7c3e-7c1c-4e96-9170-3cad0679769b` superseded that version. The public bundle and live browser both confirmed the card overlay remains absent.
- Both GitHub deployment workflows failed before their build steps and the release used direct AWS and Cloudflare deployment.
- Verified four signed home-feed items include dimensions and signed-only media. In the browser an 842 × 474 image displayed at about 246 × 138, with its type tag and no exhibition-name badge on hover.
- Verified the two past exhibitions still open their signed artwork in the popup.


## 2026-12-01 full exhibition banner

The renderer fits the full exhibition banner with its original aspect ratio and source opacity. Migration 024 enables the worker to refresh old copies as version 2 without temporarily hiding them or changing original assets. Apply the migration before publishing the worker. Local pytest and mypy passed.


## 2026-12-02 full-banner production rollout

Migration 024 is applied and 15 private copies now use render version 2. Verified exact signed full-banner renders and original dimensions on all six archived works, plus both gallery popups. AWS deployed source bf7e1cf through inkfig-banner-v2-bf7e1cf. The worker invocation passed and the EventBridge rule remains enabled at one minute.

## Exhibition name watermark

Render version 4 uses the official InkFig artwork, a thin white divider and the exhibition name, with the previous 62 percent mark opacity. The worker uses the bundled DejaVu Sans font and supports Arabic shaping. Apply migration 025 before updating the worker. Approved media stays available during regeneration and exhibition title changes queue updates. Verify a still image and a video poster from production after the scheduled refresh.

## 2026-12-02 migration 025 applied

Production has the nullable exhibition_name column and the committed migration ledger entry. The version 4 worker and media refresh remain separate.

## 2026-12-02 exhibition-name production release

All 17 ready eligible copies now show render version 4 and record their current exhibition name, including six archived works. Verified the signed archival images and both gallery popups. AWS worker b56d33e was deployed and its one-minute schedule and invocation passed. The refreshed set contained no videos.
