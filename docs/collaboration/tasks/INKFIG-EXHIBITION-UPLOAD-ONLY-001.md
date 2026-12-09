# Upload-only exhibition participation

The InkFig owner approved upload-only participation on 2026-12-09. A participant opens an exhibition and uploads one new image or video. The target is set when the draft is created. Publication and the pending submission share one commit. Retrying the same draft is safe. The API rechecks the current participation permission, window, block status and 10 pending/approved work limit. Existing submissions keep their history. An approved work enters the exhibition gallery once the exhibition starts. The work keeps the established profile publication behavior.

Sources: main backend `35490df` and web frontend `26f1dce`, both on `feature/exhibition-upload-only`. The user backend is outside the change. The Flutter client still uses the former assignment contract.

The nullable UUID in migration 029 preserves the original intent if a target exhibition is later deleted. The exhibition is checked when a draft is created and when it is finalized. Existing artwork and submissions need no backfill.

Local verification: 633 web checks and production build; 222 backend tests with two opt-in checks skipped in the default run; mypy; one opt-in workflow test passed separately in a disposable PostgreSQL 18.6 cluster with the SQL migrations applied. Deployment order is migration, main backend, then frontend. This feature branch has no production deployment.
