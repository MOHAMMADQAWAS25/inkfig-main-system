# INKFIG-DELETE-WORK-TYPES-001

- Human and integration owner: a7mad.ishaq.
- Add work_types.delete to the Admin and System Administrator roles. The existing User API reads these grants.
- Confirm deletion through System Administration in Arabic and English. Existing artwork retains the category and can still be edited. New assignments require an active category.
- Apply Main API migration 20261214_047_delete_work_type_permission.sql and refresh administrator sessions after release.
- Frontend and Main API changes are local.
