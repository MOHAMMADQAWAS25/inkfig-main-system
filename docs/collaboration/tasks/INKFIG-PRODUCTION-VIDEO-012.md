# Production video publishing

Completed 2026-11-30. Repository source commit `8436522`. Approved by the project owner for production.

MP4 and WebM clips of up to 20 seconds are published through the existing works API. The browser compresses larger clips. The backend checks media, prepares a short analysis clip for Voyage, and atomically stores the work, embedding, and automatic tags. Thumbnails and video are delivered through the existing Supabase works bucket. Management uses existing artwork permissions.

Migration `20261130_022_allow_work_videos.sql` was applied and verified. Live Edge testing covered upload, playback, content search, five stored tags, and cleanup of the test artwork and objects.

AWS `inkfig-main-system` reached `UPDATE_COMPLETE` in `eu-west-1`. GitHub Actions run 46511098270 stopped before job steps, so the inspected SAM change set was applied directly.

Production larger-file compression depends on browser encoding. The optional FFmpeg source compression remains available in the local review fixture.
