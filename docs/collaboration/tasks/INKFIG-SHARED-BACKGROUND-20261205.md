# INKFIG-SHARED-BACKGROUND-20261205

The owner requested reverting rows 1, 3 and 4 of the daily summary, applying the
homepage wallpaper across the web application, and retaining the responsive layout.
Work ran in independent frontend and main backend checkouts.

## inkfig-main-system

- Reverted the generated exhibition thumbnail delivery and worker changes in 0af74db.
- Restored full-size signed exhibition artwork delivery using the checksum-verified previous Lambda package.

## Verification and release

- [passed] `python -m pytest -q --tb=short` (210 passed, two opt-in skips)
- [passed] `python -m mypy src tests`
- [passed] `sam validate --lint --region eu-west-1`
- [passed] Both Lambda code hashes, production health, and signed full-size delivery for sampled exhibition works.

Restored the main API and exhibition worker directly on AWS. The previously generated preview objects remain in storage.

Implementation commit `0ce785e`. No new migration was required.
## Concurrent GitHub change

Main received 541d6f9 during the direct deployment. The local integration commit
62dc08a retains the independent exhibition-logo implementation while reverting thumbnail
delivery. AWS is running the requested rollback package from 0ce785e. The separate
logo change and its migration were outside this release. Automatic approval review
blocked publishing the local rollback to GitHub main without explicit approval.
