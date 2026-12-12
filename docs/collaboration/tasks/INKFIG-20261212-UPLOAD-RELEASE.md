# INKFIG-20261212-UPLOAD-RELEASE

- Owner and integration decision-maker ? Mohammad Qawasmi.
- Release revisions ? Main `408624c` with upstream `2fce378`, web `4320fd8` with upstream `bb434c7`, User upstream `489cd73` and its existing live release.
- Build ? Cloudflare Worker `cf6da72f-3fc7-4939-9114-69f804bf0e37` serves `index-DQFUzfZQ.js` at 100 percent. Main package and rollback are recorded in the deployment manifest.
- Verification ? pytest, mypy, web tests, production health and live Chrome checks. Main ledger 36/36, User ledger 27/27.
- Git ? Release branches remain local. GitHub deployment of a test-only follow-up temporarily replaced the integrated frontend. Restored and verified the integrated build after fetching that follow-up.
