## INKFIG-EXHIBITION-COLLEGES-1219 · 2026-12-19

### Request
Restrict only exhibition submissions and resubmissions by college. The project owner and Codex handle integration. No issue link supplied.

### Changes
Exhibitions accept uploads from all eligible students by default. Admins can restrict submissions to one or more of the 13 colleges. Keep admission separate from visibility and voting. A missing PUT field preserves existing restrictions for older clients. Explicit null reopens admission across colleges.

### Repositories
inkfig-main-system and inkfig-user-FE. The existing identity service supplies the college.

### Files
src/entities/repositories/exhibitions.py, src/interface/api/routes/exhibitions.py, src/app/services/exhibition_service.py, src/infrastructure/repositories/exhibition_repository.py, tests/test_exhibition_database.py, tests/test_timed_restrictions.py, src/entities/dto/exhibitions.py, migrations/20261219_066_exhibition_colleges.sql, tests/test_exhibitions.py, tests/test_publishing_restrictions.py

### API
POST and PUT /exhibitions accept allowed_colleges as null or a nonempty list of distinct college codes. A targeted GET /exhibitions/eligible can explain an empty result with college_mismatch.

### Database
Main migration 066 adds nullable exhibitions.allowed_colleges text[] constrained to known college codes. Use the current user_profiles.college from identity migration 035. No per-user copies.

### Permissions and scope
Preserve existing admin creation and editing authorization, verified student checks, submission windows, blocks, reviewer decisions and capacity checks. Recheck college at draft creation, final admission and resubmission, including reused media. Existing work, withdrawals, review, viewing and rating retain their current permissions.

### Frontend
Create and Edit share a bilingual college picker. Upcoming exhibition details display eligible colleges. My submissions and upload pages explain college mismatch. English and Arabic use the existing signup college catalog.

### Verification
513 API tests passed, 7 skipped. Mypy passed. PostgreSQL rehearsal with rollback tested restricted creation, filters, old clients, disallowed direct upload and reuse, admin profile changes, public detail visibility and reopening. 131 Node and 818 Vitest tests passed. Production build passed. Chrome previews used sample accounts. Mobile, tablet and desktop checked.

### Deployment
Direct release sequence is main migration 066, Lambda and EC2 main API, then Cloudflare web. Verify the selected release and public endpoints. No changes to stored media or existing submission status.

### Git
Independent checkout from cede275. Direct deployment with CI skipped to avoid a duplicate rollout.

### Notes
Existing profiles were initialized to Information Technology by user migration 035. Administrators should check individual affiliations before restricting a real event. Keep the API and constraint aligned if the college catalog changes.
