# INKFIG-EXHIBITION-EDIT-044

2026-12-14. Owner and integration lead is the project owner. Codex branch
feat/exhibition-work-edit-1214. No issue URL available. Owner-approved task.

Limit exhibition metadata changes to the owner with works.upload and
exhibition_works.edit. Grant the additional permission to supervisor, admin and
system_administrator. Preserve regular edits, owner checks, media and review status.
Main API covers the database grant, repository guard and tests. Web covers the
profile, deep link and artwork menu, with tests. Release SQL then API then web.

## Release

Main API e5fe92c and frontend fec2805 are on main. Applied 044 and confirmed the three database grants. AWS code verified on both main Lambdas with R2 unchanged. Cloudflare effbdb70-9a61-44e8-9619-1e1b8622f784 verified against local JS. API health and public feed passed. Main pytest 348 passed and two skipped, mypy and SAM passed. Web 727 tests and build passed. Existing logins may need refreshed permissions. No live submissions edited.
