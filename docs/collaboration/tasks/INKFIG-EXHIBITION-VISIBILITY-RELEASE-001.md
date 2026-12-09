# Exhibition upload and visibility production release

2026-12-09. The owner authorized a production release of the three verified feature branches. The release includes upload-only participation, private submission history and previews, and the approved-and-started rule for public artwork reads.

Production release versions were main API source `464227a`, user API source `766cecf` and web source `026e0ba`. Cloudflare Worker version `f2da508d-4b86-44d5-a80b-31cb620c5399` serves 100% traffic. Both Lambda ZIPs were checked against their previously deployed Linux packages, and rollback artifacts were retained. Previous Cloudflare version `bd00f97b-4dbb-47cc-be35-826cfd02b92a` remains available.

Applied main SQL migrations `20261209_029_exhibition_upload_target.sql` and `20261209_030_gate_exhibition_artwork_visibility.sql` in order. Production ledgers report 31/31 main and 25/25 user migrations. Both API database connections were able to query the visibility view.

Passed 635 web checks, production build, 222 main backend checks with two skipped in that run and 151 user backend checks. Prior local PostgreSQL workflow covered the private and public transitions. Production API checks verified health, feed, artwork detail and related works, profiles, public gallery, private preview authentication and retirement of the assignment POST. Chromium verified eight first-paint cases and 11 unique exhibition cards before and after scroll and reload. No production artwork fixtures were created.
