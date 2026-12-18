# INKFIG-ERASURE-1218

Delete exclusive R2 files for owner/admin post deletions, ended unapproved submissions and deleted exhibitions. Retain shared originals and audit history.

499 tests passed and 7 skipped in the default suite. Separate database checks passed. mypy passed on 171 files. SAM template validated. Verified 149 R2 objects removed, all 79 protected objects present and no unexpected deletions.

Direct AWS release. Verified the API and ImageWorker code digests, EC2 primary, health, feed and minute job completions. Verified encrypted local backup before cleanup. No Supabase Storage deletions.
