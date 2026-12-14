# INKFIG-VIDEO-DURATION-029

2026-12-14. Integration owner Codex. Branch `perf/video-duration-1214`. Backend c1ff488 from a4514e9 and frontend c38d36e from f5ebbb1. Both include the earlier feed performance branch. Source pushed for review only. No merge, deployment, migration or backfill.

## Contract

- Save the uploaded container duration in milliseconds during video publication or private review. Use the same duration when returning watermarked versions. Resume with the saved screening checkpoint or probe the downloaded original's header if the old checkpoint lacks a duration.
- Read nullable `video_duration_ms` alongside `video_url`. A missing duration has no badge. Do not fetch media for a badge. Hover preview still waits 500 ms. Opened works retain playback, read-only reviewers use manual playback.

## Verification

- Backend 300 tests passed and 2 opt-in database tests skipped. Mypy clean. Tested MP4/WebM, checkpoint duration, private review, leaderboard and related projections, original storage selection and guarded repeat writes in isolation. PostgreSQL migration and live end-to-end upload remain unverified.
- Web production build passed with the existing chunk warning. Node 126 and Vitest 582 passed.
- Chrome 158, 390x844 at DPR 3, 4x CPU slowdown, 100 ms latency and 500000 bytes/s down. Five alternating cold runs per local production build. Serve the same first 20 public feed items with pagination stopped, seven real video URLs and poster images. Use 12345 ms for videos in the new API fixture. CDP encoded transfer including partial downloads. No playback or hover. Wait 10 seconds, scroll ten times by 620 px at 550 ms intervals, then wait 5.2 seconds.

| Median | Before | After |
|---|---:|---:|
| Initial bytes | 1332870 | 1333238 |
| Initial HTTP requests / video requests | 29 / 1 | 28 / 0 |
| Cumulative bytes after scroll | 8095064 | 1380089 |
| Cumulative HTTP requests / video requests | 43 / 12 | 31 / 0 |

Chrome sometimes canceled early metadata requests. Baseline cumulative transfer varied from 4.48 to 14.56 MB. All new runs had zero video requests and seven badges. Desktop hover played videos with and without a duration. Leaving stopped previews. Separate mobile fixtures showed 0 video requests on profile (7 video cards), exhibition gallery (11) and leaderboard (7). Local profile used simulated sign-in and no live notification socket.

## Release when approved

1. Apply main backend migration 040 before any code reading the new column. GitHub main workflow runs migrations before SAM and unrelated image backfill after health if the workflow succeeds. A direct code upload does neither. Keep the nullable column and refreshed view if rolling back to the previous application.
2. Deploy backend then frontend. Check new public and exhibition MP4/WebM, private content review and approval, missing duration, hover countdown and exit, playback and scrolling in Network.
3. Optional separate job from the main backend with database, R2 and Supabase settings. `python -m scripts.backfill_video_durations` counts eligible rows. `python -m scripts.backfill_video_durations --apply` reads originals one at a time and only updates matching missing durations. Retry failures after addressing unreadable or unavailable originals. No storage writes and no embeddings. Do not schedule it or run on startup.
