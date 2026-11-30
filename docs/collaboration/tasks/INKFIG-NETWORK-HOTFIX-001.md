# Production network fixes

Completed 2026-11-30. The project owner requested a live browser Network audit and fixes. Source release: `51c1498`.

## Implementation

AWS Lambda releases each PostgreSQL connection when the session ends. Long-running servers keep the existing SQLAlchemy pool. This prevents idle Lambda connections from accumulating against the Supabase session pool.

## Verification

- [passed] `python -m pytest` (193 passed, 2 opt-in skips)
- [passed] `python -m mypy src tests`
- [passed] `sam validate --lint` and `sam build --cached`
- [passed] PostgreSQL connection release across two separate event loops.
- [passed] Production browser Network and console retest covering 28 visits. Two clean runs each recorded 19 successful WebSocket handshakes. The initial post-release pass showed intermittent missing CORS headers on four requests. The diagnostic pass observed valid CORS headers on all 45 targeted requests.
- [passed] CloudWatch showed no repeat of the original database pool saturation or event-loop exceptions after release.

## Deployment

The production AWS SAM stack updated in place and `/health` returned 200. Direct deployment followed GitHub Actions run 46486267633, which ended before executing job steps.

No migration required. The browser audit exercised read flows and sign-in. Active writes and sustained traffic were outside the audit. GitHub workflow execution remains a separate issue.
