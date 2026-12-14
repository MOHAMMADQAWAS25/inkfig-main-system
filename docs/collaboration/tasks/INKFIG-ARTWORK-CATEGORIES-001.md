# INKFIG-ARTWORK-CATEGORIES-001

- Human and integration owner: a7mad.ishaq.
- Frontend and Main API branches: feature/artwork-categories.
- System Administration contains the bilingual Artwork Categories section with create-only access.
- Apply Main API migration 20261214_041_create_work_type_permission.sql before release. The existing User API reads the grants when issuing access tokens.
- Frontend and API releases remain local. Reauthenticate or refresh administrator sessions after granting the permission.
- Browser verification used a fake admin and mock API. Database persistence was not tested against production.
