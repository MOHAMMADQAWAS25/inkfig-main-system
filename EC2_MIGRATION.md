# Main API migration checklist

For every direct main release or rollback, deploy the same package to ApiFunction, ImageWorker, VideoWorker and ExhibitionMediaWorker. Once the stack settles, run `python -m scripts.verify_media_release` from the main repository. Stop if worker package hashes differ or any queue mapping is disabled. The check reads CloudFormation stack resources, Lambda configurations and event source mappings. Check the active EC2 release separately. A healthy API alone does not verify asynchronous publishing.

Keep ExhibitionMediaWorker on Lambda during API switches. Verify WatermarkWorkerErrors, WatermarkQueueAge (180 seconds) and WatermarkDeadLettersVisible in CloudWatch. Check the submission and attempt in worker logs before redriving. The stack deployer needs CloudWatch alarm management permissions. No new runtime permissions or variables.

Apply 056 before enabling web checks. Mirror SERPAPI_WEB_DETECTION and GOOGLE_WEB_DETECTION on EC2 and Lambda. Select SerpApiWebDetection for Google Lens exact matches and leave GoogleWebDetection off. Only ImageWorker needs its SSM SecureString /inkfig/main/serpapi-api-key and HTTPS access to serpapi.com. The optional legacy Vision provider uses /inkfig/main/google-vision-api-key only when selected separately. There is no provider fallback. Preserve the 15-minute recovery schedule. Disable both flags and refresh EC2 to pause checks without affecting decisions.

Apply migration 051 before updating the API or publication workers. Preserve the scheduled repair trigger for pending rejected exhibition media deletions, R2 private list/delete access, and the shared database ledger across origin changes. No new environment variables.

## Main API and media release, 2026-12-15

The SAM stack owns the queues, three consumers and Lambda fallback. Apply 050 first. The browser uses background=true. The current mobile client can still request synchronous processing. The API signs private uploads and submits UUIDs via IMAGE_QUEUE_URL and VIDEO_QUEUE_URL. Keep these and WATERMARK_QUEUE_URL in every HTTP origin. Never run queue consumers on the web host. MEDIA_JOB_KIND selects the worker. Each consumer receives one message per invocation with concurrency two. Upload workers have 90 seconds, a two-minute media lease and 540 seconds of visibility. ImageWorker also repairs stale dispatch and missing embeddings every 15 minutes. Check the dead-letter queues before redriving. A new submission of a failed job changes its UUID.

The separate ec2-origin.yaml stack uses an Amazon Linux 2023 x86_64 AMI, a public subnet for outbound traffic, encrypted gp3, t3.micro with standard credits, IMDSv2, Systems Manager and no SSH ingress. Incoming TCP 8000 is limited to the private gateway link's security group. API Gateway terminates HTTPS. Cloud Map registers one private address. This is a single-host demo setup with no automatic failover. Use Systems Manager to check cloud-init, systemctl is-active inkfig, the release digest and memory. No secrets belong in user data or logs.

1. Release SAM to inkfig-main-system. Preserve the current TestedOriginApiId until the candidate passes. IAM on the instance permits lambda:GetFunction on the main API only. At service startup it reads the configuration into memory and verifies the ZIP against CodeSha256 before importing src.main:app. The host needs the same level of trust as the API. Do not print its environment.
2. For the first switch, use the GatewayId from inkfig-main-origin. On subsequent releases, switch to the verified Lambda gateway first or arrange a maintenance window. Restart inkfig through Systems Manager after the SAM update. Compare the logged digest against the new Lambda package. A Git push alone does not refresh the host. Check the retention log after startup as described below.
3. Test the candidate URL directly. Verify health, feed pagination, no-store, authentication, CORS, denial of anonymous publication and restart. Only then update the SAM TestedOriginApiId parameter to the candidate GatewayId with previous values for all other parameters. Verify both public domains. No DNS or frontend URL change is required.
4. Roll back by setting TestedOriginApiId to an empty string with all other stack parameters preserved. Check Lambda health and the feed on the public domain before removing an unused origin stack. Do not remove the workers or migration during HTTP rollback.

Exhibition retries (046) require the existing private R2 read, write, list and cleanup access, including server-side copies for originals, posters and sizes. Keep the existing queue consumer. Verify retries retain content warnings and private media. No new environment variables or worker triggers.

Upload concurrency (096) runs inside each publication job and the synchronous API path. Release ImageWorker, VideoWorker and ApiFunction from the tested source and refresh EC2 using the verified fallback procedure. Check CloudWatch for `media_stage`, `elapsed_ms` and `outcome` per invocation. Overlapping stages must not be added together. Compare `publication.total` separately from the subsequent web check and cold initialization. Keep SQS limits, memory and timeouts unchanged. If needed restore the previous artifact for each function and refresh EC2. No schema change.

**Baseline · 2026-12-14.** The gated release procedure above supersedes the earlier planning status. This checklist covers the main API only. The user API, its authentication and avatar jobs, and its WebSocket gateway remain on AWS Lambda/API Gateway. Maintain this file whenever a dependency, route, worker, setting, limit or release step changes.

## EC2 release retention

On each service start, /opt/inkfig/serve.py reuses the matching SHA-256 directory under /var/lib/inkfig or verifies and extracts the Lambda package. The new directory gets a .inkfig-release marker with its digest and order zero. The production launcher runs as the inkfig user. No cron job or extra AWS service is required.

Once Uvicorn has started, /opt/inkfig/retention.py checks the local main API at http://127.0.0.1:8000/health for HTTP 200, the expected service and status ok. It promotes the active digest and keeps the previous two distinct healthy digests in activation order. Reusing an existing release promotes it without duplicating it. A failed launch never evicts a working copy. At the next healthy start, failed staged copies and excess old releases are moved out of the cache path and removed. The helper skips symlinks, mount points, unrelated names and unmarked older directories. Cleanup failures are logged and the API keeps serving.

Check `journalctl -u inkfig -b --no-pager | grep 'InkFig retention'` and `du -sh /var/lib/inkfig` after restart. A new host receives both scripts through user data. Existing hosts need the same two scripts installed under /opt/inkfig from the rendered template before restart because first-boot provisioning does not repeat. Verify the launcher digest and use the tested Lambda fallback during maintenance.

For application rollback, restore the desired known-good Lambda package and compatible configuration, then restart the service and verify the digest and health before restoring EC2 routing. Keeping local copies speeds this up. The cache does not select a version automatically. If the launcher needs rollback, use the previous verified serve.py while traffic is on Lambda. Retention only concerns this instance's unpacked code. Uploaded media, database records and remote packages are outside its scope.

## Current entry points and triggers

- `template.yaml` maps HTTP API root and proxy routes, plus GET /api/v1/feed, to `src.lambda_handler.handler` (Mangum, lifespan disabled). The main API is Python 3.12 x86_64 with 512 MB and a 30-second timeout. Preserve the external routes, prefix, forwarded scheme, TLS, Cookie and Authorization headers and OPTIONS handling.
- On EC2 run the existing ASGI app `src.main:app` under a supervised server behind TLS termination. Install runtime requirements plus the compatible pinned Uvicorn server from requirements-dev.txt, excluding test tools. Verify PyAV codecs, Pillow, Arabic reshaping, bidi, bundled fonts, writable temporary space and outbound connectivity on the target Linux architecture. Do not run Mangum as the ASGI server.
- Keep the SQS event mapping and ExhibitionMediaWorker Lambda (2,048 MB and 105 seconds) during the API move. Configure WATERMARK_QUEUE_URL and sqs:SendMessage on the queue ARN for the EC2 API instance role. Allow HTTPS to regional SQS. Keep the EventBridge 15-minute repair scan active once. The scan only queues IDs.
- If moving the worker separately, drain and disable the Lambda mapping before starting supervised pollers. Preserve one submission per job, WatermarkConcurrency (default two), the three-minute DB lease and shorter processing timeout, 630-second visibility, retry and dead-letter handling. Allow sqs:ReceiveMessage, sqs:DeleteMessage, sqs:GetQueueAttributes and sqs:SendMessage on this queue. Acknowledge only success. Preserve migration 045 cleanup tracking and private R2 swaps. Verify duplicate deliveries, logo changes, pending videos, queue age, errors and cleanup. Never start timers or migrations in web workers.

## Configuration inventory

Supply values securely per environment. The following are names only. Reconcile against `src/infrastructure/config/settings.py`, `template.yaml` and the web build workflow before cutover.

| Purpose | Names |
|---|---|
| App and browser | APP_NAME, ENVIRONMENT, API_PREFIX, CORS_ORIGINS |
| Authentication shared with the user API | JWT_SECRET, JWT_ISSUER, ACCESS_COOKIE_NAME |
| PostgreSQL and Supabase Storage | DATABASE_URL, SUPABASE_URL, SUPABASE_SECRET_KEY, WORKS_BUCKET |
| Cloudflare R2 | R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_MEDIA_BASE_URL |
| Voyage | VOYAGE_SECRET_ID, VOYAGE_API_KEY, VOYAGE_MODEL, VOYAGE_EMBEDDING_DIMENSION, VOYAGE_MIN_SIMILARITY |
| WebSocket delivery | WEBSOCKET_MANAGEMENT_ENDPOINT |
| SDK region for EC2 | AWS_DEFAULT_REGION |
| Web build | VITE_MAIN_API_BASE_URL, VITE_USER_API_BASE_URL |

- Prefer the existing secret lookup over distributing a raw Voyage key. Do not copy Lambda runtime credentials. Leave AWS_LAMBDA_FUNCTION_NAME unset on EC2. In `src/infrastructure/db/postgres/session.py` Lambda uses NullPool and other environments use a pre-ping pool. Size the combined connection budget across web processes and the worker against the Supabase pooler. Keep engines and sessions local to the correct process and event loop.
- Stage and published R2 bucket names are currently constants in `work_video_rules.py` and `r2_video_storage.py`. Verify both mappings and scoped object permissions. Externalize the names together only if target buckets differ. Preserve signed URL expiry, watermark selection, storage CORS and private media behavior.

## Access, limits and operations

- Replace Lambda execution-role permissions with a least-privilege EC2 instance profile. Mirror secretsmanager:GetSecretValue for the main Voyage secret, rekognition:DetectModerationLabels in the intended region and execute-api:ManageConnections scoped to the user WebSocket API and stage for POST to connections. Scope log/metric publishing separately if needed. Use managed instance credentials and restrict inbound traffic to the proxy/load balancer. Check outbound TLS/DNS, database connectivity, Supabase, R2, Voyage and AWS service endpoints. Do not move the user gateway.
- Preserve the configured feed throttle of 20 requests per second with burst 40 at the edge or gateway. Inventory any additional effective gateway quotas before bypassing it. Preserve pagination (default 20, maximum 50 for GET /feed), authentication, moderation, role checks and error codes. Keep the signed upload flow. Validate request body limits at proxy and application layers, including any encoded payload overhead. Current work and banner declarations allow up to 10 MiB, videos 6 MiB and 1–20 seconds, video posters 512 KiB. These are media limits, not a universal HTTP body limit.
- Align application, proxy, load balancer and client timeouts. Check the current 30-second API budget against Voyage calls (30-second HTTPX timeout), R2, Supabase and moderation retries. Keep long-running work isolated. Avoid blind retries of mutating requests.
- Allow only the intended frontend origins with credentials. Confirm SameSite, domain and Secure cookie behavior across both APIs and test preflight. Keep the current main API hostname and path if possible, with a valid regional certificate and reversible DNS or routing change. If the endpoint changes, update VITE_MAIN_API_BASE_URL and rebuild the web client. Leave VITE_USER_API_BASE_URL alone.
- Apply gzip or Brotli at one proxy layer for eligible text and JSON with correct Vary handling. Preserve private/no-store, Vary on Cookie and Authorization, byte ranges and already compressed media. Never shared-cache personalized feed responses.
- Keep GET /api/v1/works/content-review/{work_id}/thumbnail behind the same reviewer authorization and private, no-store policy. Verify private Supabase photo and R2 staging poster reads. Size workers for concurrent Pillow decodes and test reviewer traffic separately. The route writes no derivatives and needs no new credentials.
- Use a service manager with restart on failure, bounded backoff, startup on boot, health checks and graceful connection draining. Set log rotation and metrics for CPU, memory, connections, p95, errors, worker backlog and restarts. Redact tokens and signed URLs. Validate restart and instance replacement before traffic.
- Apply migration 040 before serving the duration-aware API. The optional manual job is `python -m scripts.backfill_video_durations --apply` with database and original-media read access. Do not run it during boot or as part of the image backfill. Missing durations hide badges.
- Split future main releases from the current GitHub Actions SAM deployment. Review the existing migration and media backfill steps separately, keep a single migration owner and avoid automatic replays. Retain the pinned Lambda release and stack for rollback.

## Verification and rollback

1. In isolation run tests, mypy and a Linux ASGI smoke test. Check /health and /api/v1/health. Health returns app status only, so separately verify database access, a guest feed and a personalized feed with valid and expired cookies.
2. Verify search, pagination, saved/liked state, role restrictions, WebSocket notifications, signed access, moderation, exhibition previews and video playback. Test writes only with authorized staging data. Exercise failure and retry paths, peak concurrency, restart and the worker lock.
3. Before cutover record current DNS target, TTL, gateway mapping, web configuration, release IDs and scheduler state. Compare latency, error rate, resource usage and DB connections with Lambda. Agree rollback criteria and perform a small canary before increasing traffic.
4. To revert, reroute to the retained Lambda gateway, restore the previous web endpoint/build if changed, and drain EC2. If the worker moved, stop pollers and its timer, then drain before resuming the Lambda mapping and repair schedule. Verify both health paths, authenticated feed, CORS, uploads and queue progress. Preserve shared data and objects. No schema change is required by the compute move.

## File storage and exhibition media (manual 043)

Preserve MEDIA_STORAGE_MODE on both APIs, watermark worker and avatar cleanup. Keep R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_MEDIA_BASE_URL, CLOUDFLARE_ZONE_ID and CF_MEDIA_PURGE_TOKEN in backend configuration. Retain legacy Supabase settings for rollback. Allow outbound R2 and Cloudflare zone cache purge calls. Preserve server clock, no-store private responses, 60/300 second URLs and durable private prefixes. Use [the storage runbook](docs/PRIVATE_MEDIA.md) independently of compute migration. The mode helper targets two Lambda stacks. Adapt it before EC2 cutover so both processes and workers receive the same verified setting. Never run the transfer at startup.

## Timed restrictions, 2026-12-15

The user SAM stack runs the restriction expiry Lambda every minute using EventBridge Scheduler. Each pass handles up to 100 due events and 10 account email retries. Database deadlines govern restricted actions. Sign-in can restore a due admin suspension. Delivery can follow the deadline. Keep a single schedule and no timer in the main API or browser. Apply user 032 and main 052 and 053 before switching traffic. Both the EC2 service and Lambda fallback require the same visibility views and frozen boards. Check a past leaderboard after each switch. Keep the user schedule and the database records through any main host rollback. No new EC2 permissions or environment variables are needed.

## Shared search maintenance (061)

Keep ASGI lifespan enabled on the main EC2 service. Every 15 minutes the process removes expired
receipts, pending candidates, votes and replay limits. Failures log "Search retention cleanup deferred".
A permanent Lambda-only switch needs an independent schedule for expire_search_data because Mangum
disables lifespan. Expired votes and rate limits are ignored even before cleanup runs. No new IAM
grants. The existing JWT secret is used for purpose-separated HMACs. Rotation resets deduplication.
For a fast rollback set inkfig_internal.search_policy.enabled to false. To restore titles as well,
restore the prior API and frontend bundles. Leave the additive tables and migration ledger intact.

## Permanent media cleanup (migration 064)

Keep ImageWorker, its image SQS mapping and the one-minute ImageWorkerReconcileMediaDeletion EventBridge rule enabled when changing API hosts. Both API and worker require the existing R2 delete, CDN purge and database access. The dispatcher needs SQS SendMessage permissions. Check outstanding exhibition_media_deletions and deleted_exhibitions assets after switching. Rolling back API traffic cannot restore deleted objects.

## Feed personalization (migration 065)

Apply 065 before API rollout. Keep ASGI lifespan enabled on EC2. The existing 15-minute housekeeping task now expires passive engagement summaries after 30 days. Cleanup uses bounded batches and skip-locked rows for score expiry and deletes. Explicit feed dismissals persist until undone. On a prolonged switch back to Lambda, the request-time age predicates still apply but the lifespan loop needs a running host for physical cleanup. Check GET /api/v1/feed and authenticated POST /api/v1/feed/engagement and /feed/feedback/{work_id}. No new IAM grants, environment variables, queues or model requests.

## Artwork headers (2026-12-20)

Keep EC2 and Lambda media packages synchronized. Test that oversized headers return a permanent 422 before external checks, and an ordinary upload completes. No new settings or migration.
