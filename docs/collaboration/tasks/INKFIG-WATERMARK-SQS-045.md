# INKFIG-WATERMARK-SQS-045

2026-12-14. Project owner approved activation. Codex owns integration on
feat/watermark-sqs-1214 in the main backend. No issue URL available (gh absent).
Scope is the watermark queue, renderer, post-commit triggers and SAM. No HTTP
or frontend contract changes. Verify retry, per-submission exclusion, R2 swap,
private delivery, SAM and live event mapping. Direct deployment only.

## Operations

Apply 045 before the main SAM stack. Keep the R2 settings. Queue URL injection
is automatic. Only the main API and worker need sqs:SendMessage. The worker
polls only WatermarkQueue. Future deployers need CloudFormation permissions
for SQS resources, Lambda event source mappings and execution role updates.
Tune WatermarkConcurrency on stack updates. Five is the default, subject to
the regional account limit and competing Lambda traffic. No reserved capacity.

Every message contains one submission UUID. Batch sending combines up to ten
messages per call. A worker takes a short transaction lock and commits a
three-minute processing lease before accessing R2. A replacement is staged
privately, then swapped in a single SQL update with the retired prefix saved
for cleanup. No gallery fallback to originals. New requests can still wait for
the current logo's render. After a crash, another worker can recover that prefix.

Monitor queue age, Lambda errors/throttles and WatermarkDeadLetters. After
five receives, a failing message can go to the dead-letter queue for 14 days.
The independent repair scan can requeue unresolved work even if a previous
message reached dead letters. Inspect recurring failures before redriving.
EventBridge scans up to 500 due submissions per 15 minutes, including orphans
following whole exhibition deletion and account status changes.

To roll back, stop new dispatch and the schedule, drain jobs and verify
cleanup_prefix is null and no leases are active. Preserve dead letters before
removing queues. Restore the previous R2-enabled stack and verify its original
minute schedule. Keep the compatible nullable column. Do not replay migrations.

## Release

Live on 2026-12-14 at 3ab0d17. Migration 045 confirmed once, both Lambda
hashes verified against SAM. Isolated PostgreSQL concurrency and recovery
tested. 352 backend tests passed, two skipped. mypy and SAM passed.
One live no-op SQS delivery confirmed by CloudWatch sent/received/deleted
counts of 1 each. Both queues empty. Existing 15 renders ready. HTTP 200 on
health, feed, exhibitions and web home. No live logo edits or load test.
