## INKFIG-WORKER-PARITY-1219 - 2026-12-19
### Request
Investigate the eleventh entry failing with a 409 after a student had ten pending works.
### Changes
Updated the CloudFormation package references for ImageWorker, VideoWorker and ExhibitionMediaWorker to the verified API package. Added a read-only release check and replaced a stale rejection expectation with an acceptance regression.
### Repositories
inkfig-main-system. Owner and Codex coordinate the direct release.
### Files
scripts/verify_media_release.py, tests/test_exhibition_resubmissions.py, EC2_MIGRATION.md and release notes.
### API
No endpoint changes. The asynchronous upload workers now run the same application sources as the API.
### Database
No migration required. Migration 068 was already applied. Temporary test transactions rolled back.
### Permissions and scope
Kept eligibility, deadlines, verification and blocks intact. No failed submissions replayed or files removed.
### Frontend
Unchanged. The existing browser uses asynchronous publication.
### Verification
513 passed and 7 skipped in the main suite. The isolated PostgreSQL resubmission suite passed all 6 tests including the normally skipped transaction. Mypy passed for src and tests. Rolled-back job processing accepted photo 11, video 12 and revision 13 with mock media. Verified deployed package digests and enabled SQS mappings. Simulated stale packages and disabled mappings were detected for all three workers.
### Deployment
Direct CloudFormation update completed. The API and all workers use package e224a76774 (SHA-256 prefix). No runtime source or client redeployment required.
### Git
Independent checkout based on 5754d88. Skip duplicate CI rollout after direct release.
### Notes
The previous API-only release left old code in the workers. Verify every consumer before reporting a successful release. The job check used synthetic records and simulated media, with no real file sent through SQS.
