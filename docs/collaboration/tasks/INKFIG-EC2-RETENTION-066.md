# INKFIG-EC2-RETENTION-066

2026-12-15. Codex owns the main backend change on feat/ec2-release-retention-1215. The owner approved retaining the active version and two previous working builds on EC2. Scope is the single API host and its launch template.

See [the EC2 runbook](../../../EC2_MIGRATION.md) for health gates, verification and rollback. The user backend, frontend, IAM, storage and database contracts remain unchanged.

The original host had just one release. Check the production health and feed through both origins before changing the mapping. Verify cleanup on synthetic releases outside the real cache, install both bootstrap files on the existing server, update the launch template and check the marker after startup. Archive the observed deployment results in the feature log.