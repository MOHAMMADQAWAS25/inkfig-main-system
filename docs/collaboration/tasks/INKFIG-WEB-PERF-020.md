# InkFig website performance - 14 December 2026

Review branch `perf/inkfig-web-media-1214`. Main API 0371ca4 pairs with inkfig-user-FE 4b08ded. The public contract changes are additive. Consumers without new fields can use the same display URLs. No deployment, schema, storage, permission or AWS settings change.

The leaderboard and submission responses include optional preview_sizes. Exhibition list and detail responses include available banner_sizes from exact storage.objects keys when Supabase is configured. Check SELECT access and latency in any future target environment. Keep existing authorization and watermark behavior when testing both preview paths.

Backend verification passed with 290 tests, two optional integration checks skipped and 125 files checked by mypy. The read-only check found variants on 11/11 rated leaderboard records, 5/5 banners and 19/21 public gallery entries. Both gallery exceptions were video posters. No backfill.

See the [frontend performance report](https://github.com/MOHAMMADQAWAS25/inkfig-user-FE/blob/perf/inkfig-web-media-1214/docs/collaboration/tasks/INKFIG-WEB-PERF-020.md) for the controlled comparison, Lambda investigation, video proposal and manual checks. Await review before any operational work.
