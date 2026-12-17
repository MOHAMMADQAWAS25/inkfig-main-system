# INKFIG-SHARED-1218

Codex integrates inkfig-main-system and inkfig-user-FE on feat/shared-search-1218 from main. The identity API is unchanged.

Shared autocomplete now uses eligible public tags, curated aliases and phrases learned from successful authenticated general searches. Work titles are excluded. Personal history remains separate.

Existing GET /works/suggestions and POST /works/suggestions/engagement remain compatible. GET and POST /works/suggestions/manage allow admins and system administrators to list statistics, seed from a tag, hide, approve or block. No extra Voyage calls.

After a first-page general search, post-response processing checks account age, privacy, limits and matching public work IDs. Other users can receive qualified phrases on matching prefixes. Three consecutive eligible empty searches retire a phrase. Successful matching searches restore it unless manually hidden or blocked.

System administration → Search suggestions, in English and Arabic. Filter, load more, review counts, approve, hide, block or link an alias to a tag. Existing autocomplete keeps a 200 ms debounce, 5 second cache and 8 results including private history.

061 adds inkfig_internal.search_policy (one eligible account, 24 hours minimum age, ten new phrases per rolling 24 hour quota window), search_candidates, search_votes and search_limits. No historical searches imported. Candidate links reference evidence through public work IDs. No raw account identifiers in shared tables.

Recognized bilingual art terms and tag words or an exact public artist name qualify after safety checks. Unknown phrases can be searched privately. This conservative vocabulary may omit legitimate phrases or admit ambiguous names. Score weights are 35% typed match, 25% popularity, 15% personal relevance, 10% trend, 10% result engagement and 5% eligible result volume.

495 backend tests passed, five skipped. mypy clean on 168 files. Disposable PostgreSQL 057 and 061 tests passed for eligibility, cross-account discovery, Arabic, repeats, counter limits, admin controls and retirement.

Migration 061 and RLS verified on the runtime database. Direct Lambda update and EC2 release dbef94f3096e verified. Cloudflare c502d616-9a70-4370-a146-cf3757635aa4 verified on both locales with all four JS/CSS hashes, health and anonymous management denial. Five requests per prefix from the same client gave medians mo 250 to 140 ms, قم 125 to 125 ms and flowr 266 to 125 ms. Network and cache variation apply.

Private history remains in its existing store. The shared feature saves display text and the normalized key only after validation. Pending evidence expires after 30 days. Published or moderated phrases persist. Voter HMACs are discarded on qualification. Separate blinded repeat markers expire after 30 days. Quota counters expire after 24 hours. EC2 cleanup every 15 minutes. No historical search import.

Quick rollback uses search_policy.enabled=false to suspend discovery and learned suggestions. For full restoration redeploy the former frontend then API package. Preserve 061 and its data. The previous title trigger and rows remain compatible.
