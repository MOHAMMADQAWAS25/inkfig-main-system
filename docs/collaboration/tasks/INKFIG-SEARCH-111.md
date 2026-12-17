# INKFIG-SEARCH-111

Owner request. Codex integrates inkfig-main-system and inkfig-user-FE. The main API supports bilingual prefix and typo suggestions. Migration 057 adds internal catalog triggers and anonymous short-lived interaction receipts. Do not import free text from private search history.

GET /api/v1/works/suggestions?query=mo returns up to eight visible matches scoped by type_id, type_code, group_id or owner_user_id. GET /api/v1/works/search may supply search_receipt for POST /api/v1/works/suggestions/engagement?receipt=UUID once per search. Errors must leave ordinary search usable.

Implementation c7e03d7. Migration 057, AWS Lambda and EC2 before Cloudflare. See AGENT_FEATURE_LOG.md for release checks, query plans and limitations. No changes to inkfig-user-system.
