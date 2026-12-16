# INKFIG-EXHIBITION-LENS-087

2026-12-16. Project owner requested deployment. Codex coordinated the main API, image worker and web. No linked GitHub issue. Supersedes the activation guidance in 086.

Directly released 91c6fb2 (main backend) and a64a24b (web) on feat/exhibition-lens-087. SerpApiWebDetection is enabled for new exhibition photos. GoogleWebDetection remains off. No backfill. Keep both settings consistent on EC2 and Lambda.

Pending reviewers with exhibitions.manage can open a blue Found online pill in the reserved middle warning slot for up to five external sources. No automatic decision. Public, personal, history, video and regular upload flows are excluded. Reused photos inherit completed results without another search.

440 backend tests passed, 5 skipped. mypy, SAM validation and build, web build, 126 Node and 699 Vitest tests passed. Localhost fixtures passed at 15 widths per language. Live AWS queue mapping, worker policy, runtime flags, EC2 digest, reviewer guard, migration 056 and Cloudflare bundle verified. No new photo sent to the provider during release. A real new upload remains unverified.

The image worker sends a metadata-free JPEG to SerpApi and searches Google Lens exact matches. Use SSM SecureString /inkfig/main/serpapi-api-key. Leave the legacy provider disabled. Existing schedule retries transient failures. Reopen pending review to refresh.

Direct deployment order was AWS then Cloudflare. Roll back by disabling both flags, refreshing EC2 and restoring the prior frontend if needed. No schema rollback. GitHub main push was declined by automatic approval review. Check upstream before the next main release.
