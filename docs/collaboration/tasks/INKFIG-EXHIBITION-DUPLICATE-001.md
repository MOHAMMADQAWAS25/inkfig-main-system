# Possible duplicate in Review Submissions

2026-12-13 · Owner and integration lead Mohammad Qawasmi · Codex
No open GitHub issues found. Independent checkouts from main API 8e9d0ed and web 1f01381.

- Add the strongest earlier exhibition match at cosine similarity >= 0.80 to manager submissions only.
- Deliver the main API before the bilingual web badge and private, read-only preview.
- No automatic rejection, new permission, database migration or mobile changes.

Completed on 2026-12-13. Both changes pushed to main. Direct releases verified.
- API 2a0f32a, Lambda revision d3ee4ce1-2d61-4c62-b5db-ca3460603cf1. Production keeps the three previous video files without the unrelated 1b8e852 logging changes.
- Web a9d9da2, Cloudflare e9a44d50-deb9-4c25-9871-b252c29c29a0. Both locales served the exact tested assets.
- Local PostgreSQL and UI tests exercised matching and preview. Anonymous review calls returned 401 and public responses omitted the field. No signed-in live review session or live fixtures used.
- Computed from stored whole-work embeddings for earlier submissions in the same exhibition or any finished exhibition. Equal scores prefer the earliest submission then its UUID. Missing vectors produce no badge.
- No authenticated issue writer available. The handoff is the task record.
