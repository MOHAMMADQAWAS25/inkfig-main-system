# INKFIG-SUPERVISOR-EXHIBITION-EDITING-001

- Human owner and integration owner: a7mad.ishaq
- Agent session: fix/restrict-exhibition-editing
- Scope: reserve exhibition creation, editing, and deletion for Admin and System Administrator. Supervisor retains review access.
- Modules: exhibition service authorization and exhibition page controls.
- Dependencies: existing administrator role check. No migration required.
- Status: implementing in independent checkouts. The participation ticket stays on its own branches.

- Verification: diff reviewed. Backend tests and mypy could not start because the configured Python 3.12 interpreter is missing.
- Next: verify in a working backend environment and release backend first.
