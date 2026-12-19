## INKFIG-FEED-1219 · 2026-12-19

### Request
Implement the approved hybrid personalized home feed and viewer controls. Integration owner is the project owner with Codex. No separate issue link available.

### Changes
Signed-in home and category pages retain stable 200-ID snapshots and 13 interests, 4 following, 3 discovery slots per 20 when possible. Use up to 12 topic-diversified examples and 40 compatible indexed neighbours per example. When both signals match, blend 45% tags, 40% visual similarity, 10% freshness and 5% artist affinity. Reallocate missing content signals. Prefer new experiences and vary artists and subjects. Discovery alternates recent, less seen artists and related interests. Own works stay in discovery. Self-interactions do not train the feed.

Like and save start at 1 and 3. A 30-day half-life applies above a 20% floor. Passive signals have a 7-day half-life and 30-day expiry. When explicit inputs exist, cap passive points to a quarter of explicit points, or 20% of combined input. Otherwise use views to start personalization. Downrank impressions for 72 hours. Two dismissals with a common tag in 30 days reduce similar recommendations. Exact hides persist until undone.

### Repositories
inkfig-main-system and inkfig-user-FE. No identity backend change.

### Files
EC2_MIGRATION.md, migrations/20261219_065_feed_engagements.sql, src/app/services/engagement.py, src/app/services/personalized_feed.py, src/entities/dto/engagement.py, src/entities/repositories/personalized_feed.py, src/infrastructure/repositories/engagement.py, src/infrastructure/repositories/personalized_feed_repository.py, src/infrastructure/repositories/work_repository.py, src/interface/api/routes/feed.py, src/interface/dependencies/works.py, src/main.py, tests/test_engagement.py. Includes agent memory and task handoff.

### API
POST /api/v1/feed/engagement accepts viewer_id and 1-40 events. POST /api/v1/feed/feedback/{work_id} accepts viewer_id and hidden. Both require the current session to match. Success is 204. GET /feed retains its response shape.

### Database
Migration 065 in the main backend adds private inkfig_internal.work_engagements per user/work. Retain best active duration and time of scoring separately from last seen. Passive signals expire after 30 days. Hide persists until undone. Current EC2 housekeeping runs every 15 minutes. There is no model invocation or media backfill.

### Permissions and scope
Auth is authoritative. The viewer identifier is checked against the active principal. Only eligible public works by others can be scored. Negative feedback applies only to the personalized feed. Server clamps values, deduplicates batches and stores the best qualifying score. Client reports are estimates, not proof of attention.

### Frontend
Minimum impression is half a loaded card visible for two continuous seconds. Photo details start scoring at three seconds and cap at 30 seconds or 0.5 points. Video uses unique attended intervals, validated against stored duration, up to 0.75. Skip automatic hover, reviewer screens and guests. Flush every 30 seconds, at 40 items or on backgrounding. Use an English or Arabic menu and ten-second Undo.

### Verification
506 backend tests passed, 7 skipped. Mypy clean. 131 Node and 815 Vitest checks passed and production build passed. Mocked account in Chrome verified menu layout, hide/undo and impression batching at 320, 390, 820 and 1280 pixels. Transactional SQL simulation covered both feedback actions, duplicate observations, category ranking and retention twice. Six personalized pages yielded 6/120 previously liked or saved cards versus 38/120 before. Planner plus execution median for candidate SQL increased from 12.63 to 28.92 ms on this small dataset. Measure real engagement and latency as activity grows.

### Deployment
Migration 065 applied with RLS and grants checked. AWS API checksum verified. EC2 loaded the release and passed health checks. Both health endpoints returned 200. Guest GET returned 20 distinct works and both new endpoints returned 401 without a session.

### Git
Independent checkout based on 060228e. Direct release and main push with CI skipped to avoid a second deployment.

### Notes
Check that current feed order stays stable and the next fresh feed reflects signals. Validate physical devices separately. Signed-in browser tests used mock responses. No claim of higher user satisfaction or production throughput.
