# INKFIG-FEED-MEDIA-20261205

The InkFig project owner is the integration owner. Codex worked in independent checkouts.
Affected repositories are inkfig-user-FE and inkfig-main-system. No issue was filed.

## Request and implementation

Resolve slow next-page thumbnails and partial wallpaper painting on the homepage.

The scheduled media worker generates private 236, 474, and 736 px previews from the watermarked still image, without scaling up smaller source images. It upgrades already-rendered stills incrementally. The full-resolution signed image remains available. Animations and videos retain their existing media delivery and stale-preview objects are cleaned up with their parent copy.

## Evidence and verification

In the second public feed page, nine of 20 works lacked responsive watermarked previews.
One was 5,764 px wide. The prior wallpaper was 2,891,740 bytes.

- [passed] `python -m pytest -q --tb=short` (213 passed, two opt-in skips)
- [passed] `python -m mypy src tests` (112 files)
- [passed] `sam validate --lint --region eu-west-1`
- [not run] `sam build` — Linux packaging is delegated to the deployment workflow.

## Release checkpoint

Implementation commit `0af74db`. Deploy the main API and existing exhibition worker via the AWS workflow. The scheduled worker picks up existing still images gradually. No environment changes. No migration required.
Verify the live wallpaper and signed feed thumbnails after the workflows finish.
## Git and deployment result

The release checkpoint 2ff0679 was pushed to main. GitHub Actions stopped before
executing any steps because the account is locked due to a billing issue.
[Deployment run](https://github.com/MOHAMMADQAWAS25/inkfig-main-system/actions/runs/47546566307).
Production has not received this fix through GitHub Actions.

A read-only test on a public 5,764 px watermarked document reduced its transfer
size from 2,165,168 bytes to 8,582 bytes for the 474 px preview. It was encoded
locally from the published watermarked copy.
