# INKFIG-FEED-CATEGORIES-090

2026-12-16. Codex coordinated the owner request across main API fb50da5 and web 3a4f1cc on feat/feed-categories-090. Both commits are on main. Previously released Lens commits are now included.

The home feed shows a group when any active member category has a published, publicly visible work from an active owner. Both category slots qualify. Search terms, artists, pagination and personal ranking do not affect the list. Use GET /api/v1/works/types?feed_only=true on home only. Default GET, upload, administration and leaderboards keep the complete active list.

Live checks matched all 22 categories and 4 groups to individual public feed results. One category and one group populated. English 1440px and Arabic 390px Chrome navigation each used one filter request. Both live entry assets matched the build. Verified AWS Lambda and EC2 health and code, restored EC2 as primary, then published Cloudflare version bdff0e50-8cb2-4a84-a3b6-e79c7083ce97 directly. No migration required. Roll back web before API. The user backend and mobile client are unchanged.
