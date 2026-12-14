# INKFIG-TWO-WORK-CATEGORIES-001

- Human and integration owner: a7mad.ishaq.
- Scope: select one or two different artwork categories in regular and exhibition uploads and in Edit post.
- The first selection stays in works.type_id. The second uses works.secondary_type_id. This keeps old clients and existing rows compatible without a backfill or an extra join table.
- Homepage, personalized feeds and search filter by either category without duplicating results. Category-based exhibition rankings use the first category.
- Apply migration 20261214_042_two_artwork_categories.sql before release. Earlier migrations must run in order.
- User API requires no changes.
- Local PostgreSQL verification covered migration, existing single-category rows, duplicate and foreign-key constraints, matching either category once, and clearing the optional category.
