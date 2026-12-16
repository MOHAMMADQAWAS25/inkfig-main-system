# INKFIG-SESSION-093

Cookie and bearer authentication both require a valid access token and current database version. Resolve role grants from PostgreSQL. The short lookup transaction closes before the main application starts upload transactions. Public browsing without credentials skips it. Existing action restrictions remain in the write paths.

Direct AWS Lambda package update and EC2 restart with the tested Lambda fallback. EC2 restored as primary. User API 571bfef, main API 794ac9e and web 9505681 are coordinated on main. No new environment variables or schema changes. The existing database token_version and role grants remain authoritative. Roll back the web before the APIs and keep the ticket issuer and socket handler compatible. Restoring old backend code would reintroduce the stale access window.

python -m pytest -q (443 passed, 5 skipped)

python -m mypy src tests (159 files)

Read-only PostgreSQL check of active and stale versions plus five synthetic SQL cases for inactivity, suspension, stale versions and verification

Verified Lambda and EC2 release digests, health and public catalog checks.

No real account was suspended to test this. WebSocket delivery is best effort. A disconnected browser can retain a stale view until its next authenticated request. Requests already authorized and previously issued signed media URLs are not retroactively canceled.
