# INKFIG-ARTWORK-SIZE-1220 - Artwork preparation and publication progress

### Request
Prevent slow failures for oversized artwork and fix stationary loading circles.
### Changes
Validate image headers before parallel rendering, moderation and embedding. Classify over-25 MP images as permanent 422 errors.
### Repositories
inkfig-main-system and inkfig-user-FE. Integration owner Codex.
### Files
src/app/services/media_jobs.py src/app/services/photo_content_screening.py src/entities/exceptions/works.py src/infrastructure/integrations/work_media.py src/interface/api/routes/works.py src/interface/dependencies/works.py tests/test_artwork_preflight.py
### API
No schema change. Artwork above 25 MP produces a permanent 422 on publication or in job status.
### Database
No migration required.
### Permissions and scope
Existing authorization and privacy rules apply. Ordinary posts, exhibition entries and replacements use the prepared image. Existing media reuse bypasses file selection.
### Frontend
The browser tries to fit static artwork to 25 MP and 10 MiB. Oversized animations require manual resizing. No video conversion change.
### Verification
519 passed, 7 skipped. mypy passed for 176 files. Verified API and three worker digests, queues, EC2 release and public health.
### Deployment
Direct API and worker release, EC2 refresh, then Cloudflare frontend. No new infrastructure.
### Git
Isolated checkout from main. Skip duplicate deployment on push.
### Notes
Only the prepared source is submitted from the web form. Normal derived previews and watermarks remain. Previously failed uploads need a new selection.
