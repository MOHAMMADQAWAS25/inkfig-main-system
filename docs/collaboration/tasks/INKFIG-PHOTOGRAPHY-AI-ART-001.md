# INKFIG-PHOTOGRAPHY-AI-ART-001

- Human and integration owner: a7mad.ishaq
- Agent session: photography-ai-art
- Scope: Add Photography and AI Art as top-level artwork categories and surface them in existing selectors.
- Shared contract: work type codes photography and ai-art. Main backend migration precedes frontend rollout.
- Acceptance: Both languages, upload type selection, and server-backed homepage filters. Preserve existing categories and media rules.
- Issue: Temporary task ID. GitHub issue CLI unavailable.

## Verification and rollout

- Main backend: 219 tests passed, two skipped, and mypy passed. The seed passed an in-memory SQL insert and repeat-run smoke check.
- Frontend: npm test and production build passed. Canonical list, bilingual keys and upload skeleton assertions cover both new types.
- Next: Publish through the normal workflows, apply the backend migration before releasing the frontend, then verify the live work-types response.

## Approved category order

Photography, Digital Art, Hand Art, AI Art, Video, Animation, Other. Keep the reference API and cached frontend results in this order. Applies to homepage filters, upload, work editing, and the exhibition leaderboard filter in both languages. Backend smoke check verified exact order and retired-category exclusion. Full suites and frontend build passed. User explicitly approved the migration and frontend release after verification.
