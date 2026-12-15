# INKFIG-CATEGORY-079

Codex integrated partner changes through 3153d37 in inkfig-main-system and 9622c21 in inkfig-user-FE on fix/category-release-079. The user service remained at cf9b930. This task covers the category group API, migration 055, homepage filters, gallery layout, live banner countdown and administration feedback.

Group deletion requires work_type_groups.manage or system authority. Keep the group row lock and check all members, including archived rows. Both membership types protect historical references. Group conflicts and missing groups refresh the admin catalog. A fresh read bypasses the five-minute session cache. Feed, search and personalized lists use the same parameterized primary/secondary category filter and retain the existing cursor scope.

Apply 055 before the API. Ship the Lambda fallback, verify it, switch traffic for the EC2 restart, confirm the new digest and restore EC2. Publish the web client last. The old API silently ignores group_id. When rolling back, restore compatible clients first. The previous website already exposed the new UI. Preserve historical categories and never delete production data to test this flow.

Validation covers browser actions with mocked writes, isolated PostgreSQL contention, API permissions, both backend suites and mypy, Node, Vitest and Vite. See AGENT_FEATURE_LOG.md for the final deployment and verification record.
