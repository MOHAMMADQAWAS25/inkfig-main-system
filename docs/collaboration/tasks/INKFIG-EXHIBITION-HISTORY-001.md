# Exhibition submission decisions and removal

2026-12-14 · Integration owner Mohammad Qawasmi · Codex · No open GitHub issue at preflight.

The owner approved one final submission decision, retained originals, separate deletion requests, one History row per completed decision and scoped removal for all three reviewer roles. New requests alone never add history rows. The regular user can still withdraw pending submissions. Repeating an identical initial decision is harmless. Changing it returns 409.

- Main API f1f0cd6. Apply main migrations 038 and 039 before the API. The shared role store supplies permissions at authentication. Only the backend decides who may remove an approved entry. Removal leaves original work files intact and hidden from public exhibition surfaces. Regular pre-existing works with no exhibition upload target retain independent visibility. Watermark derivatives continue through existing lifecycle cleanup.
- Web 9625fb0. Reviewers see Pending, Deletion requests and History. The newest action comes first. History uses history_id for distinct rows and submission_id for private artwork preview. My Submissions remains one entry per submission. A new session picks up new permission grants.
- Tests use isolated PostgreSQL and synthetic browser data. Never change real decisions for verification. Existing reviewers may need to sign in again.

Completed and published on main. Main migrations 038 and 039 applied before the direct AWS main API update (revision ffda6a4d-1017-411f-bdf7-c9939811868e), then Cloudflare Worker 7ebbd5f5-7e1c-4fab-b647-a9cb7a77b13c. English and Arabic CSS and JS verified byte for byte. No configuration changes.
Verified 286 backend tests, isolated PostgreSQL, mypy, SAM, 126 Node and 559 Vitest tests and 56 browser layout combinations. Production imported 31 surviving decisions. Signed-in live mutations intentionally skipped.
