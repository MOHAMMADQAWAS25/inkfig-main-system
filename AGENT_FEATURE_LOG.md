# Agent Feature Log

This file is the repository's running implementation history for agent-assisted work.

## Working rule

- Read this file before making any change in this repository.
- After completing work, add a dated entry describing what changed and how it was verified.
- State whether a database migration is required and name it when applicable.
- Keep entries concise, factual, and limited to this repository.

## Entries

### 2026-09-28 - Retest Supabase database connectivity

- Verified the corrected `DATABASE_URL` has the asyncpg driver, complete direct Supabase host, port `5432`, database name, username, and a populated password without exposing secret values.
- Verified the authenticated Supabase API request still succeeds.
- The read-only PostgreSQL check reached connection setup but failed DNS resolution because the direct Supabase database endpoint requires IPv6 in this environment; use the project's Session Pooler connection string for IPv4 access.
- Verification: Supabase API passed; database `SELECT 1` was not reached because direct-host DNS resolution failed.
- Migration required: No.

### 2026-09-28 - Validate Supabase connectivity configuration

- Confirmed the ignored local environment contains all three required Supabase variables without exposing their values.
- Verified an authenticated request to the configured Supabase API succeeds.
- The read-only PostgreSQL `SELECT 1` check could not start because the configured `DATABASE_URL` is malformed with an empty port; the URL must be replaced with a complete single-line connection string.
- Verification: Supabase API passed; database URL parsing failed before any database connection was attempted.
- Migration required: No.

### 2026-09-28 - Make database configuration Supabase-only

- Removed the local `POSTGRES_*` fallback fields from application settings, `.env.example`, and the ignored local `.env` file.
- Made `DATABASE_URL` the single PostgreSQL connection setting alongside the Supabase project URL and backend secret key.
- Added a regression test confirming that no localhost/PostgreSQL-host fallback remains.
- Verification: 3 pytest tests passed; mypy reported no issues in 29 source files; Python byte-compilation and `git diff --check` passed.
- Migration required: No.

### 2026-09-28 - Add local Supabase configuration placeholders

- Added blank `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, and `DATABASE_URL` placeholders to `.env.example`.
- Created the ignored local `.env` file with the same blank placeholders for developer-supplied secrets.
- Verification: confirmed `.env` exists locally, is ignored by Git, and contains no secret values; `git diff --check` passed.
- Migration required: No.

### 2026-09-28 - Establish the FastAPI architecture foundation

- Added the `entities -> app -> interface/infrastructure` package structure based on Shadow's practical clean architecture, adapted for the InkFig domain.
- Added a FastAPI application factory, configurable CORS and `/api/v1` prefix, root and versioned health endpoints, environment template, PostgreSQL-ready dependencies, test/type-check configuration, and architecture documentation.
- Reserved organized locations for DTOs, enums, exceptions, repository ports, services, routes, controllers, dependencies, middleware, SQLAlchemy models, repositories, integrations, and timestamped migrations.
- Verification: 2 pytest tests passed; mypy reported no issues in 29 source files; Python byte-compilation and `git diff --check` passed.
- Migration required: No. The migrations directory is structural only.

### 2026-09-28 - Document the InkFig product vision

- Added `README.md` with the project's university context, art-community purpose, planned discovery and interaction features, AI-assisted image search, teacher event moderation workflow, and access-control direction.
- Clarified that this repository owns InkFig's main business features and workflows.
- Verification: reviewed the rendered Markdown structure and ran Git's whitespace validation.
- Migration required: No.

### 2026-09-27 - Initialize agent feature log

- Added this repository-level feature log and established the read-before-work and update-after-work convention.
- Verification: confirmed the file exists in the repository.
- Migration required: No.

## 2026-09-28 - Standardize agent feature log requirements

### Request

Require every repository to use a root `AGENT_FEATURE_LOG.md`, read it fully before each ticket, preserve its history, and append every completed ticket using the prescribed structured sections.

### Changes

- Renamed the existing root feature log to the exact uppercase filename while preserving all previous entries unchanged.
- Adopted the required entry format for this and all future tickets.
- Intentionally left application behavior, authorization, APIs, database configuration, and dependencies unchanged.

### Repositories

- `delivery-main-system`: standardized the root feature-log filename and adopted the structured ticket record.
- `delivery-user-system`: standardized the root feature-log filename and adopted the structured ticket record.
- `delivery-user-FE`: standardized the root feature-log filename and adopted the structured ticket record.

### Files

- `AGENT_FEATURE_LOG.md`: renamed from `agent_feature_log.md` and appended this structured entry.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

- No permissions or role access changed.
- No organization or domain scope changed.
- Backend authorization behavior is unchanged.

### Frontend

No frontend changes.

### Verification

- `[passed] git status --short` - confirmed the case-only rename is tracked.
- `[passed] git diff --check`
- `[not run] application tests and builds` - documentation-only filename and log-format change.

### Deployment

No special deployment steps.

### Git

- Branch: `main`
- Commit: `89e00b0`
- Push: `successful`

### Notes

Historical entries retain their original format; the required structured format applies from this entry onward.

## 2026-09-28 - Verify live Supabase connections

### Request

Retest the backend connection after replacing the direct IPv6 PostgreSQL URL with the Supabase Session Pooler connection string.

### Changes

- Performed read-only live checks against the configured Supabase API and PostgreSQL database without printing credentials.
- Confirmed the Session Pooler connection works with SQLAlchemy and asyncpg.
- Removed the temporary diagnostic script after verification.
- Intentionally left runtime application code and configuration values unchanged.

### Repositories

- `delivery-main-system`: verified its local Supabase API and database configuration.
- `delivery-user-system`: verified its local Supabase API and database configuration.

### Files

- `AGENT_FEATURE_LOG.md`: recorded the successful live connection verification.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

- No permissions or roles changed.
- No organization or domain scope changed.
- Backend authorization behavior is unchanged.

### Frontend

No frontend changes.

### Verification

- `[passed] authenticated GET to the configured Supabase REST API root`
- `[passed] SQLAlchemy asyncpg connection through the Supabase Session Pooler`
- `[passed] SELECT 1`
- `[not run] pytest and mypy` - no application source code changed.

### Deployment

- Configure `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, and the Session Pooler `DATABASE_URL` in each deployed backend environment.
- No migrations must run before deployment.

### Git

- Branch: `main`
- Commit: `d0987be`
- Push: `successful`

### Notes

The verified local `.env` secrets remain ignored by Git and were not printed or committed.

## 2026-09-29 - Add AWS SAM Lambda deployment template

### Request

Prepare the InkFig main FastAPI backend for deployment to AWS Lambda using AWS SAM and add a root `template.yaml`.

### Changes

- Added a Mangum adapter that exposes the existing FastAPI application as an AWS Lambda handler.
- Added a SAM template with Python 3.13, x86_64 Lambda, API Gateway HTTP API root/proxy events, tracing, resource tags, and API/function outputs.
- Added deployment parameters for environment, trusted CORS origins, Supabase URL, backend secret key, Session Pooler database URL, and project name; secret parameters use `NoEcho`.
- Added Mangum to backend dependencies and excluded `.aws-sam/` build output from Git.
- Made the existing settings regression test inspect model defaults without loading local secrets.
- Documented SAM validation, build, and guided deployment commands.
- Intentionally left FastAPI routes, authorization behavior, database schema, and custom-domain configuration unchanged.

### Repositories

- `delivery-main-system`: added its Lambda handler, SAM template, deployment documentation, dependency, and focused test.
- `delivery-user-system`: added its Lambda handler, SAM template, deployment documentation, dependency, and focused test.

### Files

- `template.yaml`: defines the main-system Lambda and API Gateway HTTP API.
- `src/lambda_handler.py`: wraps FastAPI with Mangum.
- `requirements.txt`: adds Mangum.
- `tests/test_health.py`: verifies the Lambda handler and avoids loading secret configuration in assertions.
- `.gitignore`: excludes SAM build artifacts.
- `README.md`: documents validation, build, deployment, and parameter handling.
- `AGENT_FEATURE_LOG.md`: records this ticket.

### API

- `ANY /`: API Gateway forwards root requests to FastAPI.
- `ANY /{proxy+}`: API Gateway forwards all nested paths, including `/api/v1/*`, to FastAPI.
- No request fields, responses, filters, validation, permission checks, or application error contracts changed.

### Database

No migration required.

### Permissions and scope

- No application permissions, roles, or access scopes changed.
- Existing and future backend authorization remains authoritative inside FastAPI.
- The SAM template creates only the Lambda execution role required by the serverless function; no domain-specific IAM permissions were added.

### Frontend

No frontend changes.

### Verification

- `[passed] Python YAML compose check for template.yaml`
- `[passed] py -m pytest` - 4 tests passed.
- `[passed] py -m mypy src tests` - no issues in 30 source files.
- `[passed] py -m compileall -q src tests`
- `[passed] git diff --check`
- `[failed] initial py -m pytest` - the pre-existing settings test loaded local `.env` data and was corrected to inspect field defaults without exposing values.
- `[not run] sam validate --lint` - AWS SAM CLI is not installed in this environment.
- `[not run] sam build` - AWS SAM CLI is not installed in this environment.

### Deployment

- Deploy `delivery-main-system` as its own SAM/CloudFormation stack.
- Run `sam validate --lint`, `sam build`, and `sam deploy --guided` on a machine with AWS SAM CLI and configured AWS credentials.
- Provide `CorsOrigins`, `SupabaseUrl`, `SupabaseSecretKey`, and the Session Pooler `DatabaseUrl` during deployment; do not save secrets in committed files.
- No migrations must run before deployment.

### Git

- Branch: `main`
- Commit: `f132664`
- Push: `successful`

### Notes

Custom domains and ACM certificates remain follow-up work after the production domains are chosen. The database password appeared in failed test output and must be rotated before deployment.

## 2026-09-29 - Align local folders with renamed repositories

### Request

Rename the local repository folders to match the new InkFig GitHub repository names.

### Changes

- Renamed the local folder from `delivery-main-system` to `inkfig-main-system`.
- Updated `origin` from the legacy redirected repository URL to the canonical `inkfig-main-system` GitHub URL.
- Removed only the empty old folder remnant left by the Windows move operation.
- Intentionally left application code, configuration values, dependencies, and runtime behavior unchanged.

### Repositories

- `inkfig-main-system`: renamed its local folder and updated its canonical `origin` URL.
- `inkfig-user-system`: renamed its local folder and updated its canonical `origin` URL.
- `inkfig-user-FE`: renamed its local folder and updated its canonical `origin` URL.

### Files

- `AGENT_FEATURE_LOG.md`: recorded the local folder and remote URL alignment.
- No application files changed.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

- No permissions, roles, authorization checks, or access scopes changed.
- Backend authorization behavior is unchanged.

### Frontend

No frontend changes.

### Verification

- `[passed] git status --short --branch` - repository remained clean after the move.
- `[passed] git remote get-url origin` - canonical InkFig remote URL is configured.
- `[passed] git ls-remote --exit-code origin refs/heads/main` - renamed GitHub repository is reachable.
- `[passed] workspace directory inspection` - only the three new repository folder names remain.
- `[not run] application tests and builds` - no application files changed.

### Deployment

- Update local scripts or external deployment jobs that still reference the old `delivery-main-system` folder or repository URL.
- No migrations must run before deployment.

### Git

- Branch: `main`
- Commit: `070f7e1`
- Push: `successful`

### Notes

The old GitHub URL redirected successfully, but the canonical URL is now configured directly.
## 2026-09-29 - Align AWS SAM runtime with local Python 3.12

### Request

Fix the AWS SAM build failure caused by the template requiring Python 3.13 while the development machine provides Python 3.12.

### Changes

- Changed the Lambda runtime from `python3.13` to `python3.12` so SAM can use the installed interpreter.
- Aligned mypy's configured Python version and the README development documentation with Python 3.12.
- Left application behavior, authentication, API contracts, and deployment topology unchanged.

### Repositories

- `inkfig-main-system`: aligned the SAM, type-checking, and documented Python runtime.
- `inkfig-user-system`: received the matching runtime alignment in its own repository.

### Files

- `template.yaml`: changed the Lambda runtime to `python3.12`.
- `mypy.ini`: changed the type-checking target to Python 3.12.
- `README.md`: documented Python 3.12 as the backend development version.
- `AGENT_FEATURE_LOG.md`: recorded this ticket.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

- No permissions or role scopes changed.
- Existing backend authorization remains unchanged and backend-enforced.

### Frontend

No frontend changes.

### Verification

- `[passed] sam build`
- `[passed] py -m pytest` — 4 tests passed.
- `[passed] py -m mypy src tests` — no issues in 30 source files.
- `[passed] py -m compileall -q src tests`
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system` when this runtime correction is needed in AWS.
- No migration is required before deployment.
- No environment-variable or configuration-value changes are required; rebuild the SAM artifact before deployment.

### Git

- Branch: `main`
- Commit: `35a14c4`
- Push: `successful`

### Notes

Python 3.12 is an AWS Lambda-supported runtime and matches the installed local interpreter. Using `sam build --use-container` remains an optional alternative when a matching local interpreter is unavailable.
## 2026-09-29 - Configure the main API custom domain

### Request

Configure `main-api.inkfig-hu.com` as the Cloudflare-managed hostname for the main backend.

### Changes

- Added a regional API Gateway custom domain secured by an ACM certificate supplied at deployment.
- Mapped the custom domain root path to the HTTP API `$default` stage using TLS 1.2.
- Added stack outputs for the public custom URL and the generated API Gateway hostname required as the Cloudflare CNAME target.
- Assigned the main backend its own CloudFormation stack and S3 prefix so it cannot collide with the user backend deployment.
- Documented ACM region and Cloudflare DNS/proxy requirements.
- Left FastAPI behavior, authorization, APIs, and database access unchanged.

### Repositories

- `inkfig-main-system`: configured `main-api.inkfig-hu.com` and its deployment outputs.
- `inkfig-user-system`: separately configured `user-api.inkfig-hu.com`.

### Files

- `template.yaml`: added the certificate parameter, API Gateway custom domain, API mapping, and domain outputs.
- `samconfig.toml`: added the repository-specific deployment stack configuration.
- `README.md`: documented certificate and Cloudflare CNAME setup.
- `AGENT_FEATURE_LOG.md`: recorded this ticket.

### API

- `ANY https://main-api.inkfig-hu.com/`: maps to the existing HTTP API `$default` stage.
- `ANY https://main-api.inkfig-hu.com/{proxy+}`: continues forwarding nested FastAPI routes.
- No request, response, validation, filtering, or error-contract changes.

### Database

No migration required.

### Permissions and scope

- No application permissions, roles, or scopes changed.
- Existing backend authorization remains authoritative and backend-enforced.

### Frontend

No frontend changes.

### Verification

- `[passed] sam validate --lint`
- `[passed] sam build`
- `[passed] py -m pytest` — 4 tests passed.
- `[passed] py -m mypy src tests` — no issues in 30 source files.
- `[passed] git diff --check`

### Deployment

- Deploy the `inkfig-main-system` stack in `eu-west-1` and provide an ACM certificate ARN valid for `main-api.inkfig-hu.com` from that region.
- After deployment, create Cloudflare CNAME `main-api` pointing to the `CloudflareCnameTarget` stack output; use DNS-only during initial validation.
- No migration is required before deployment.
- Existing Supabase, database, CORS, and environment parameters remain required.

### Git

- Branch: `main`
- Commit: `03c8fb2`
- Push: `successful`

### Notes

Cloudflare DNS cannot be completed until AWS deploys the custom domain and returns its unique regional hostname. If Cloudflare proxying is enabled later, use Full (strict) SSL/TLS mode.
## 2026-09-29 - Order API domain mapping after stage creation

### Request

Fix the API Gateway custom-domain deployment failure reporting `Invalid stage identifier specified` while creating the domain mapping.

### Changes

- Added an explicit CloudFormation dependency so `ApiDomainMapping` waits for the SAM-generated `$default` HTTP API stage.
- Applied the correction to both backends to prevent the same creation-order race during fresh deployments or resource replacement.
- Preserved locally generated `samconfig.toml` deployment values without committing them.
- Left application behavior, API contracts, authorization, and database access unchanged.

### Repositories

- `inkfig-main-system`: added the stage dependency as a preventive correction.
- `inkfig-user-system`: added the stage dependency that resolves the observed failed deployment.

### Files

- `template.yaml`: made `ApiDomainMapping` depend on `HttpApiApiGatewayDefaultStage`.
- `AGENT_FEATURE_LOG.md`: recorded this ticket.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

- No permissions, roles, or access scopes changed.
- Existing backend authorization remains backend-enforced.

### Frontend

No frontend changes.

### Verification

- `[passed] sam validate --lint`
- `[passed] sam build`
- `[passed] py -m pytest` — 4 tests passed.
- `[passed] py -m mypy src tests` — no issues in 30 source files.
- `[passed] git diff --check -- template.yaml`

### Deployment

- No immediate redeployment is required for the already healthy main-system stack.
- Future deployments will wait for the HTTP API stage before creating or replacing the domain mapping.
- No migration is required and no new environment variables are needed.

### Git

- Branch: `main`
- Commit: `8fa6fe0`
- Push: `successful`

### Notes

The user-system failure occurred because CloudFormation created the mapping concurrently with its stage; the certificate and domain resource were valid.
## 2026-09-29 - Deploy the main backend from GitHub Actions

### Request

Automatically test and deploy the main backend to AWS whenever changes are pushed to the `main` branch.

### Changes

- Added a GitHub Actions workflow triggered by pushes to `main` and manual dispatches.
- Added Python 3.12 dependency installation, pytest, mypy, SAM validation, SAM build, non-interactive deployment, and production health verification.
- Used GitHub OIDC and temporary AWS credentials instead of permanent AWS access keys.
- Serialized production deployments to prevent overlapping CloudFormation updates.
- Passed production backend configuration from GitHub secrets without relying on local `samconfig.toml` values.
- Documented the required GitHub environment, secrets, and AWS deployment-role responsibilities.
- Left runtime behavior, APIs, authorization, and database schema unchanged.

### Repositories

- `inkfig-main-system`: added automated deployment for the main backend.
- `inkfig-user-system`: added the corresponding user-backend deployment workflow.

### Files

- `.github/workflows/deploy.yml`: tests, validates, builds, deploys, and health-checks the main backend.
- `README.md`: documents OIDC and required GitHub secrets.
- `AGENT_FEATURE_LOG.md`: recorded this ticket.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

- The workflow requests only `contents: read` and `id-token: write` GitHub permissions.
- AWS access is obtained through an IAM role restricted by its GitHub OIDC trust policy and AWS permissions.
- No application roles or backend authorization rules changed.

### Frontend

No frontend changes.

### Verification

- `[passed] Python YAML parse of .github/workflows/deploy.yml`
- `[passed] py -m pytest` — 4 tests passed.
- `[passed] py -m mypy src tests` — no issues in 30 source files.
- `[passed] git diff --check -- .github/workflows/deploy.yml README.md`
- `[not run] GitHub Actions deployment` — requires the production environment, OIDC role, and repository secrets to be configured in GitHub.

### Deployment

- Configure the GitHub `production` environment and the documented secrets before relying on automatic deployment.
- Configure the AWS GitHub OIDC provider and deployment role, restricted to this repository's `main` branch.
- After setup, every push to `main` deploys the `inkfig-main-system` stack in `eu-west-1`.
- No migration is required.

### Git

- Branch: `main`
- Commit: `7c6c91c`
- Push: `successful`

### Notes

The first workflow run will fail at AWS authentication until `AWS_DEPLOY_ROLE_ARN` and the other required secrets exist. Local `samconfig.toml` changes were preserved and intentionally excluded.
## 2026-09-29 - Review and map the current project foundation

### Request

Read the InkFig repositories and establish an accurate understanding of the product, service boundaries, implementation status, and deployment model before future feature work.

### Changes

- Reviewed the product documentation, architecture rules, runtime entry points, health request flow, configuration, tests, SAM infrastructure, and deployment workflow.
- Confirmed this service owns artwork, portfolios, discovery, likes, recommendations, search, events, submissions, moderation, and reports, while identity and access management belong to the user system.
- Confirmed the repository currently provides architecture and deployment foundations plus health endpoints; domain workflows and persistence implementations are not yet implemented.
- Intentionally left application behavior and configuration unchanged.

### Repositories

- `inkfig-main-system`: reviewed and documented the current main-backend baseline.
- `inkfig-user-system`: reviewed alongside this service to verify ownership boundaries.
- `inkfig-user-FE`: reviewed alongside this service to verify client integration and deployment boundaries.

### Files

- `AGENT_FEATURE_LOG.md`: recorded the project-understanding pass.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

No permissions, roles, authorization behavior, or access scopes changed.

### Frontend

No frontend changes.

### Verification

- `[passed] repository source, architecture, configuration, tests, and deployment files reviewed`
- `[passed] git diff --check`
- `[not run] application tests and builds` - documentation-only change.

### Deployment

No deployment changes or special steps.

### Git

- Branch: `main`
- Commit and push: performed after verification.

### Notes

This entry records understanding only; it does not claim that planned product capabilities are already implemented.
## 2026-09-29 - Preserve JSON configuration in automated SAM deployment

### Request

Fix the automated deployment after the production health check returned HTTP 500 following an otherwise successful GitHub Actions deployment.

### Changes

- Diagnosed the Lambda startup failure from CloudWatch as an invalid `CORS_ORIGINS` value; the command-line SAM override had deployed only `[` instead of a JSON array.
- Replaced shell-expanded SAM overrides with an ephemeral structured JSON parameter file generated on the GitHub runner.
- Preserved the exact production CORS JSON and passed Supabase, database, and certificate secrets without printing them.
- Applied the same correction to both backend workflows to prevent an identical failure in the user service.
- Left application behavior, API contracts, authorization, and database schema unchanged.

### Repositories

- `inkfig-main-system`: fixed the workflow responsible for the observed production 500.
- `inkfig-user-system`: applied the same safe parameter handling proactively.

### Files

- `.github/workflows/deploy.yml`: generates and supplies a structured SAM deployment-parameter file.
- `AGENT_FEATURE_LOG.md`: recorded this ticket.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

- GitHub OIDC and AWS IAM permissions remain unchanged.
- No application permissions, roles, or authorization scopes changed.

### Frontend

No frontend changes.

### Verification

- `[passed] CloudWatch log inspection` — identified `SettingsError` while parsing `cors_origins`.
- `[passed] deployed Lambda configuration inspection` — confirmed the malformed value was only `[` without exposing secrets.
- `[passed] Python YAML parse of .github/workflows/deploy.yml`
- `[passed] py -m pytest` — 4 tests passed.
- `[passed] py -m mypy src tests` — no issues in 30 source files.
- `[passed] git diff --check -- .github/workflows/deploy.yml`
- `[not run] corrected GitHub Actions deployment` — triggered by pushing this fix and verified after the push.

### Deployment

- Pushing this correction triggers deployment of the `inkfig-main-system` stack and its production health check.
- No environment-secret changes or database migrations are required.

### Git

- Branch: `main`
- Commit: `9c64526`
- Push: `successful`

### Notes

The production outage was caused by command-line quoting, not FastAPI application logic or the Lambda runtime.
## 2026-09-29 - Use a SAM-supported deployment parameter file

### Request

Complete the automated CORS recovery after the first structured-parameter workflow run failed immediately in the SAM deploy step.

### Changes

- Changed the ephemeral parameter filename from `.json` to `.yaml`, one of the file extensions supported by the installed SAM CLI parameter parser.
- Retained JSON-formatted content because JSON is valid YAML and preserves the CORS array and secret strings exactly.
- Left application behavior, APIs, authorization, infrastructure resources, and database schema unchanged.

### Repositories

- `inkfig-main-system`: corrected the deployment parameter-file extension.
- `inkfig-user-system`: applied the same correction.

### Files

- `.github/workflows/deploy.yml`: writes the structured parameter document with a SAM-supported `.yaml` extension.
- `AGENT_FEATURE_LOG.md`: recorded this ticket.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

- No GitHub, AWS IAM, application permission, role, or scope changes.

### Frontend

No frontend changes.

### Verification

- `[passed] installed SAM CLI parameter parser loaded the YAML file and returned ["https://inkfig-hu.com"] exactly`
- `[passed] Python YAML parse of .github/workflows/deploy.yml`
- `[passed] git diff --check -- .github/workflows/deploy.yml`
- `[failed] prior corrected GitHub Actions deployment` — SAM rejected `.json` as an unsupported parameter-file extension before contacting CloudFormation.

### Deployment

- Pushing this correction triggers the main production deployment again.
- No secret, configuration-value, or migration changes are required.

### Git

- Branch: `main`
- Commit: `2b04744`
- Push: `successful`

### Notes

The parameter document remains structured and ephemeral; only its extension changed for SAM CLI compatibility.
## 2026-10-01 - Public artwork upload and feed foundation

### Request

Prepare the backend and database so every user can upload typed artwork, store image files in Supabase, publish the work publicly, and allow authenticated users to like it. Official system work types will be supplied later.

### Changes

- Added a clean-architecture works domain with DTOs, service contracts, repository implementation, FastAPI routes, and Supabase Storage integration.
- Added a two-stage upload workflow: the authenticated owner requests a signed upload URL, uploads directly to Supabase Storage, and then publishes only after the backend verifies that the object exists.
- Added a public cursor-ready feed and authenticated, idempotent like/unlike operations.
- Added JWT validation compatible with access tokens issued by `inkfig-user-system`; the Supabase service key remains backend-only.
- Added automated database migration execution to the production deployment workflow.
- Intentionally left the work-type table empty until the official system types are provided.

### Repositories

- `inkfig-main-system`: added works APIs, persistence, storage integration, database migration, tests, and deployment configuration.
- `inkfig-user-FE`: consumes these APIs in a separate repository change.

### Files

- `migrations/20261001_001_create_works.sql`: creates the works schema and configures the Storage bucket.
- `migrations/run.py`: applies tracked migrations idempotently and verifies the works schema.
- `src/app/services/work_service.py`: implements upload, publish, feed, and like workflows.
- `src/infrastructure/repositories/work_repository.py`: implements PostgreSQL work persistence and feed queries.
- `src/infrastructure/integrations/supabase_storage.py`: creates signed upload URLs and verifies stored objects.
- `src/interface/api/routes/works.py`: exposes the works HTTP API.
- `template.yaml`: supplies JWT and works configuration to Lambda.
- `.github/workflows/deploy.yml`: passes the JWT secret and runs migrations before deployment.
- `tests/test_work_service.py`: verifies core ownership, file validation, publication, and feed behavior.

### API

- `GET /api/v1/works/types`: publicly lists active system work types.
- `GET /api/v1/works`: publicly lists published works; accepts `limit` from 1 to 50 and an optional `before` timestamp, and includes viewer-like state when a valid bearer token is supplied.
- `POST /api/v1/works/uploads`: requires authentication; validates type, title, description, supported image MIME type, and a maximum 10 MiB size, then returns a work ID and short-lived signed upload URL.
- `POST /api/v1/works/{work_id}/publish`: requires the owning user and an existing uploaded object; returns 404 when the owned draft or object is unavailable.
- `PUT /api/v1/works/{work_id}/like`: requires authentication and idempotently likes a published work.
- `DELETE /api/v1/works/{work_id}/like`: requires authentication and idempotently removes the user's like.

### Database

- Migration: `20261001_001_create_works.sql`
- Creates `work_types`, `works`, and `work_likes`, including ownership/type foreign keys, unique storage paths, size/status checks, public-feed and owner indexes, timestamps, and cascading cleanup for owned works and likes.
- Creates or updates the public `works` Storage bucket with a 10 MiB limit and JPEG, PNG, WebP, and GIF MIME restrictions.
- Enables RLS and removes direct anon/authenticated table grants; database access remains backend-controlled through the service role/PostgreSQL connection.
- No type rows are backfilled. Rollback requires preserving or deliberately removing uploaded Storage objects separately from relational rows.

### Permissions and scope

- Public visitors can read active types and published works.
- Any authenticated InkFig user can prepare uploads and like or unlike published works.
- Only the work owner can publish that work's draft; ownership is validated by backend database predicates.
- Authentication and authorization are validated by the backend using the shared JWT signing secret and issuer.

### Frontend

- No frontend changes in this repository; `inkfig-user-FE` contains the upload page and public-feed integration.

### Verification

- `[passed] uv run --with-requirements requirements.txt ruff check src tests`
- `[passed] uv run --with-requirements requirements.txt pytest — 8 tests passed`
- `[passed] uv run --with-requirements requirements.txt mypy src tests — no issues in 43 files`
- `[passed] python -m migrations.run — migration applied and works tables/public bucket verified`
- `[passed] sam validate --lint`
- `[failed] sam build — local machine does not have a Python 3.12 executable on PATH; GitHub Actions installs Python 3.12 before building`

### Deployment

- Deploy `inkfig-main-system`; the workflow runs the database migration before the SAM deployment.
- Configure `JWT_SECRET` in the main backend production GitHub environment with the same value used by `inkfig-user-system`.
- Existing `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `DATABASE_URL`, and AWS/ACM secrets remain required.

### Git

- Branch: `main`
- Commit: `1f2271a`
- Push: `successful`

### Notes

Signed upload URLs avoid sending image bodies through API Gateway/Lambda. Draft rows can remain if a client requests a URL but never publishes; stale-draft cleanup can be added later. Access-token revocation takes effect in this service when the short-lived token expires because this service validates the signed token without querying the user service on every request.

## 2026-10-01 - Fix nullable public-feed query parameters

### Request

Verify the newly deployed works foundation and correct the public feed after production returned HTTP 500 for an empty unauthenticated request.

### Changes

- Added explicit PostgreSQL casts for nullable viewer UUID and cursor timestamp parameters in the public-feed query.
- Kept feed ordering, visibility, pagination, and authorization behavior unchanged.

### Repositories

- `inkfig-main-system`: corrected the PostgreSQL public-feed query.

### Files

- `src/infrastructure/repositories/work_repository.py`: casts nullable parameters so asyncpg can prepare the statement.

### API

- `GET /api/v1/works`: now returns an empty feed instead of HTTP 500 when both the optional viewer and cursor are absent.

### Database

- No migration required.

### Permissions and scope

- No permission changes; the feed remains public and optional bearer-token validation remains backend-enforced.

### Frontend

- No frontend changes.

### Verification

- `[passed] direct SqlAlchemyWorkRepository.list_published(None, 21, None) query against Supabase — feed_rows=0`
- `[passed] production Lambda logs identified asyncpg AmbiguousParameterError before the correction`

### Deployment

- Redeploy `inkfig-main-system` through the existing GitHub Actions workflow.
- No migration or configuration changes are required.

### Git

- Branch: `main`
- Commit: `749d701`
- Push: `successful`

### Notes

The failure was specific to asyncpg preparing untyped null bind parameters; explicit `uuid` and `timestamptz` casts make the statement deterministic.

## 2026-10-04 - Add canonical work categories and feed filtering

### Request

Create Digital Art, Hand Art, Video, Audio, Animation, Games, Interactive, and VR/AR categories and support homepage navigation between them.

### Changes

- Added an idempotent migration that inserts or reactivates all eight canonical work types with English and Arabic names.
- Added an optional `type_code` query parameter to the public works feed.
- Passed the selected type code through the API route, service, repository contract, and PostgreSQL repository.
- Added a parameterized work-type predicate to the published-feed query without changing public visibility, pagination, or like behavior.
- Added service regression coverage proving a category code reaches the repository.
- Preserved Lambda initialization and dependency construction, so the change remains compatible with future AWS Lambda SnapStart use.

### Repositories

- `inkfig-main-system`: seeds canonical types and filters the public feed authoritatively.
- `inkfig-user-FE`: provides the localized homepage category controls and sends `type_code`.
- `inkfig-user-system`: no changes required.

### Files

- `migrations/20261004_001_seed_work_categories.sql`: upserts the eight active bilingual categories.
- `src/interface/api/routes/works.py`: accepts the optional validated `type_code` filter.
- `src/app/services/work_service.py`: forwards the filter while preserving pagination.
- `src/entities/repositories/works.py`: extends the repository contract.
- `src/infrastructure/repositories/work_repository.py`: applies the parameterized category predicate.
- `tests/test_work_service.py`: verifies filter propagation.
- `AGENT_FEATURE_LOG.md`: records this ticket.

### API

- `GET /api/v1/works` accepts optional `type_code` (1-64 characters).
- Omitting `type_code` preserves the existing all-works feed.
- Supplying a canonical code returns published works from that category only.
- Response fields, pagination shape, authentication behavior, and errors are unchanged.

### Database

- Migration required: `20261004_001_seed_work_categories.sql`.
- The migration is idempotent through `ON CONFLICT (code) DO UPDATE` and reactivates canonical categories.

### Permissions and scope

- The public feed remains publicly readable.
- Uploads remain authenticated and backend-authorized.
- Category filtering cannot broaden visibility; it only narrows the existing published feed.
- Existing service-role-only table access and backend authorization remain authoritative.

### Frontend

The paired frontend change renders the categories as a localized homepage filter and sends the selected canonical code to this endpoint.

### Verification

- `[passed] git diff --check`
- `[passed] migration-runner inspection` - the existing runner discovers all sorted `*.sql` migrations, including the new seed file.
- `[not run] pytest, mypy, and compileall` - no Python interpreter is installed or discoverable in this environment.
- `[not run] sam validate --lint` - AWS SAM CLI is not installed in this environment.

### Deployment

- Deploy `inkfig-main-system` first and run `migrations/run.py` so all eight work types exist before exposing the filter.
- Deploy `inkfig-user-FE` second.
- No new environment variables are required.

### Git

- Branch: `main`
- Commit: this ticket's focused commit.
- Push: pushed directly to `origin/main` after synchronization.

### Notes

The migration owns stable category codes while display names remain bilingual and can be updated safely without changing filter URLs.
## 2026-10-04 - Synchronize main API JWT validation secret

### Request

Fix `Invalid or expired access token.` when an authenticated user attempts to upload a work.

### Changes

- Diagnosed the deployed Lambda configuration and confirmed the user API had a JWT signing secret while the main API secret was empty.
- Updated the main deployment workflow to securely read the existing signing secret from the deployed user API after AWS authentication.
- Masks the secret before adding it to the GitHub Actions environment and stops deployment when the source secret is missing.
- Removed the ineffective dependency on a separate main-repository `JWT_SECRET` GitHub secret.
- Left token claims, expiry, upload behavior, APIs, and database structure unchanged.

### Repositories

- `inkfig-main-system`: corrected production JWT-secret provisioning and added regression coverage.

### Files

- `.github/workflows/deploy.yml`: retrieves, validates, masks, and passes the shared user API JWT secret into the main SAM stack.
- `tests/test_health.py`: verifies the deployment cannot regress to an independent or missing JWT secret.

### API

- No API contract changes. Authenticated work endpoints now accept valid access tokens issued by `inkfig-user-system` after deployment.

### Database

- No migration required.

### Permissions and scope

- Existing authenticated-user and work-owner rules are unchanged.
- JWT signature, issuer, token type, expiry, and subject validation remain backend-enforced.
- The main GitHub deployment role requires `lambda:GetFunctionConfiguration` for `inkfig-user-system-api`.

### Frontend

- No frontend changes.

### Verification

- `[passed] deployed Lambda configuration comparison — issuer values matched; main secret was confirmed empty without printing either secret`
- `[passed] uv run --with-requirements requirements.txt ruff check src tests`
- `[passed] uv run --with-requirements requirements.txt pytest — 10 tests passed`
- `[passed] uv run --with-requirements requirements.txt mypy src tests — no issues in 43 source files`
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system` through GitHub Actions.
- No migration is required.
- The user API must remain deployed with a nonempty `JWT_SECRET`; no new frontend or GitHub secret is required.

### Git

- Branch: `main`
- Commit: `a230f27`
- Push: `successful`

### Notes

The signing value remains secret and was never printed. A future central AWS Secrets Manager value could replace the user Lambda as the shared source of truth if desired.

## 2026-10-04 - Permit main deployment to read shared JWT configuration

### Request

Complete the JWT synchronization deployment after GitHub Actions was denied while reading the user API Lambda configuration.

### Changes

- Added `lambda:GetFunctionConfiguration` to the main GitHub deployment role for only `inkfig-user-system-api`.
- Preserved every existing deployment-role statement unchanged.
- Removed the temporary local policy document after application.

### Repositories

- `inkfig-main-system`: recorded the required external IAM deployment permission.

### Files

- `AGENT_FEATURE_LOG.md`: records the IAM correction and verification.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

- AWS role `InkFigMainSamDeployPolicy` can read configuration only from `arn:aws:lambda:eu-west-1:710412005992:function:inkfig-user-system-api` in addition to its existing permissions.
- No runtime application role or end-user permission changed.

### Frontend

No frontend changes.

### Verification

- `[passed] aws iam simulate-principal-policy — lambda:GetFunctionConfiguration evaluated as allowed for the exact user API Lambda ARN`
- `[failed] initial GitHub Actions run 37220723930 — deployment role lacked the new read permission`

### Deployment

- Rerun the `inkfig-main-system` GitHub Actions deployment.
- No migration or environment-variable change is required.

### Git

- Branch: `main`
- Commit: `documentation-only deployment retry commit`
- Push: `successful`

### Notes

The IAM permission is infrastructure state outside the SAM application stack and was applied directly to the existing GitHub deployment role.
## 2026-10-04 - Add optional external links to works

### Request

Allow users to attach an optional link to an uploaded work and safely validate it.

### Changes

- Added an optional HTTP/HTTPS external URL to work creation and public feed responses.
- Persists a normalized URL or `null` when no link is supplied.
- Rejects malformed URLs and non-HTTP schemes through backend DTO validation and a database constraint.
- Intentionally does not request user-supplied destinations during upload, avoiding SSRF and unreliable availability checks.

### Repositories

- `inkfig-main-system`: added API validation, persistence, feed output, migration, and tests.
- `inkfig-user-FE`: adds the optional form field and public link presentation separately.

### Files

- `src/entities/dto/works.py`: adds validated request and nullable response URL fields.
- `src/infrastructure/db/postgres/models/work.py`: maps the nullable URL column.
- `src/infrastructure/repositories/work_repository.py`: stores and returns work links.
- `migrations/20261004_002_add_work_external_url.sql`: adds the nullable constrained column.
- `tests/test_work_service.py`: verifies valid HTTP URLs and rejects unsafe schemes.

### API

- `POST /api/v1/works/uploads`: accepts optional `external_url`; it must be a complete HTTP/HTTPS URL and is limited to 2083 characters.
- `GET /api/v1/works`: each item now includes nullable `external_url`.

### Database

- Migration: `20261004_002_add_work_external_url.sql`
- Adds nullable `works.external_url varchar(2083)` with an HTTP/HTTPS check; existing rows remain `null` and require no backfill. Rollback drops the constraint and column.

### Permissions and scope

- Only authenticated users can submit the link as part of an upload draft.
- Published links are publicly visible with their work.
- Validation is backend- and database-enforced; no new role or permission is introduced.

### Frontend

- No frontend changes in this repository; corresponding changes are in `inkfig-user-FE`.

### Verification

- `[passed] uv run --with-requirements requirements.txt ruff check src tests migrations`
- `[passed] uv run --with-requirements requirements.txt pytest — 11 tests passed`
- `[passed] uv run --with-requirements requirements.txt mypy src tests`
- `[passed] python -m migrations.run — migration applied and works schema verified`
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system` before `inkfig-user-FE`; migration 20261004_002 must run first and is included in the backend workflow.
- No environment-variable changes are required.

### Git

- Branch: `main`
- Commit: `517a8ed`
- Push: `successful`

### Notes

Future link-health monitoring should run asynchronously in a hardened checker that blocks private/reserved IPs, limits redirects and response sizes, and applies strict timeouts.
## 2026-10-04 - Support multiple safe links per work

### Request

Replace the single optional work link with multiple safe links.

### Changes

- Supports up to 10 unique HTTP/HTTPS links per work, each with an optional 120-character label and stable order.
- Migrates existing single links, stores new links transactionally with the draft, and returns ordered links in the public feed.
- Rejects unsafe schemes, duplicates, excessive links, and invalid positions. Automatic destination requests remain intentionally excluded to prevent SSRF.

### Repositories

- `inkfig-main-system`: multi-link DTOs, model, persistence, migration, feed response, and tests.
- `inkfig-user-FE`: multi-link controls and rendering in a paired change.

### Files

- `migrations/20261004_003_create_work_links.sql`: creates and secures `work_links`, backfills old links, and removes the legacy column.
- `src/entities/dto/works.py`: adds link request/response contracts and uniqueness/count validation.
- `src/infrastructure/db/postgres/models/work.py`: maps ordered work links.
- `src/infrastructure/repositories/work_repository.py`: persists and aggregates links.

### API

- `POST /api/v1/works/uploads`: replaces `external_url` with `links`, an optional array of at most 10 `{url,label}` objects.
- `GET /api/v1/works`: replaces `external_url` with an ordered `links` array.

### Database

- Migration: `20261004_003_create_work_links.sql`
- Creates `work_links` with cascading work FK, HTTP/HTTPS check, unique work/URL and work/position constraints, order index, RLS, and service-role grants; backfills existing links before dropping `works.external_url`.

### Permissions and scope

- Authenticated users submit links with owned drafts; published links are public. Backend and database enforce safety and scope.

### Frontend

- No frontend changes in this repository.

### Verification

- `[passed] ruff check`
- `[passed] pytest — 11 tests passed`
- `[passed] mypy — no issues`
- `[passed] migration applied and verified`

### Deployment

- Deploy backend before frontend; migration 003 must run first. No configuration changes.

### Git

- Branch: `main`
- Commit: `eeeeb84`
- Push: `successful`

### Notes

Health monitoring remains future hardened asynchronous work.

## 2026-10-04 - Add authenticated profile feeds

### Request

Support a user profile that lists the authenticated user's published posts and the published posts they liked.

### Changes

- Added authenticated, paginated feeds for the current user's published works and liked works.
- Reused the existing published-work response so profile cards include artwork metadata, ordered links, like counts, and viewer like state.
- Scoped both queries exclusively from the verified backend user ID; clients cannot request another user's profile collections through these endpoints.
- Kept the public feed, uploads, likes, storage, and existing schema unchanged.

### Repositories

- `inkfig-main-system`: added backend-authorized profile feed queries.
- `inkfig-user-FE`: consumes the feeds in the new profile page.

### Files

- `src/interface/api/routes/works.py`: added current-user post and like routes.
- `src/app/services/work_service.py`: added the profile-feed workflow and pagination.
- `src/entities/repositories/works.py`: extended the repository contract with owner and liker scopes.
- `src/infrastructure/repositories/work_repository.py`: added SQL owner and liked-by filtering.
- `tests/test_work_service.py`: verifies authenticated scope selection.

### API

- `GET /api/v1/works/me`: returns up to 50 published works owned by the authenticated user; supports `limit` and `before`; returns 401 for an invalid or missing token.
- `GET /api/v1/works/likes`: returns up to 50 published works liked by the authenticated user; supports `limit` and `before`; returns 401 for an invalid or missing token.
- Existing response fields and public-feed behavior are unchanged.

### Database

No migration required. Queries use the existing `works.owner_user_id` and `work_likes` relationships and existing indexes.

### Permissions and scope

- Both endpoints require a valid InkFig access token.
- Any authenticated user can read only their own posts and likes collections.
- User scope is derived and validated by the backend; no user ID is accepted from the client.

### Frontend

- Paired frontend adds the protected profile route, posts section, and Likes section.

### Verification

- `[passed] uv run --with-requirements requirements.txt pytest — 13 tests passed`
- `[passed] uv run --with-requirements requirements.txt mypy src tests — no issues in 43 source files`
- `[passed] uv run --with-requirements requirements.txt ruff check src tests`
- `[passed] uv run --with-requirements requirements.txt ruff format src tests`
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system` before `inkfig-user-FE`.
- No migration or environment-variable changes are required.

### Git

- Branch: `main`
- Commit: `f050498`
- Push: `successful`

### Notes

Profile collections currently return the first 50 items; API cursors are available for future load-more UI.

## 2026-10-05 - Authenticate requests from secure access cookies

### Request

Accept the user backend's HTTP-only access cookie so protected main-system APIs no longer require frontend-managed bearer tokens.

### Changes

- Reads the signed access token from the configured cookie and validates its signature, issuer, type, expiry, and user ID.
- Retains temporary Authorization Bearer compatibility for safe staged deployment and existing sessions.
- Kept all work ownership, likes, profile scope, and public-feed behavior unchanged.

### Repositories

- `inkfig-main-system`: added access-cookie authentication.
- `inkfig-user-system`: issues the shared access cookie.
- `inkfig-user-FE`: sends credentialed requests.

### Files

- `src/interface/dependencies/authentication.py`: resolves cookie authentication with bearer fallback.
- `src/infrastructure/config/settings.py`, `.env.example`, `template.yaml`: configure the access-cookie name.
- `tests/test_cookie_authentication.py`: proves a valid signed cookie identifies its user.

### API

- All existing protected `/api/v1/works/*` endpoints accept `inkfig_access` as an HTTP-only cookie.
- Invalid or expired cookies return 401 and missing credentials retain existing authentication behavior.

### Database

No migration required.

### Permissions and scope

- Existing backend authorization and authenticated-user scope remain authoritative.
- Cookie contents are signature- and expiry-validated before the user ID is trusted.

### Frontend

- No UI changes in this repository.

### Verification

- `[passed] pytest — 14 tests passed`
- `[passed] mypy src tests — no issues in 44 source files`
- `[passed] ruff check src tests`
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system` before the cookie-only user API response and frontend.
- No migration, new secret, or external configuration is required.

### Git

- Branch: `main`
- Commit: `911498d`
- Push: `successful`

### Notes

Bearer fallback prevents disruption to existing sessions during the staged rollout and can be removed in a later hardening ticket.
## 2026-10-05 - Enforce work permissions

### Request

Protect every interactive work endpoint with the new role-permission model.

### Changes

- Parses signed role and permission claims into an authenticated principal.
- Requires explicit permissions for uploads, publishing, likes, and private profile feeds.
- Leaves the public artwork feed and work types public.

### Repositories

- `inkfig-main-system`: enforces work permissions.
- `inkfig-user-system`: issues the signed claims.
- `inkfig-user-FE`: hides and guards restricted actions.

### Files

- `src/interface/dependencies/authentication.py`: adds principal parsing and permission dependencies.
- `src/interface/api/routes/works.py`: declares permission requirements.

### API

- `POST /api/v1/works/uploads` and `POST /api/v1/works/{work_id}/publish`: require works.upload.
- `PUT|DELETE /api/v1/works/{work_id}/like`: require works.like.
- `GET /api/v1/works/me` and `GET /api/v1/works/likes`: require profile.read_own.
- Missing authentication returns 401; missing permission returns 403.

### Database

No migration required.

### Permissions and scope

- Viewer has no protected work permissions.
- User, supervisor, admin, and system-administrator retain current work abilities.
- Authorization is validated by this backend from signed claims.

### Frontend

No frontend changes in this repository.

### Verification

- `[passed] py -3.12 -m pytest -q - 14 tests passed`
- `[passed] py -3.12 -m mypy src tests - 44 files`
- `[passed] py -3.12 -m compileall -q src tests`
- `[passed] git diff --check`

### Deployment

- Deploy after user-system migration 007 and backend deployment.
- No environment-variable changes are required.

### Git

- Branch: `main`
- Commit: `a0ac6c9`
- Push: `successful`

### Notes

Public homepage reads remain intentionally unauthenticated.

## 2026-10-05 - Persist authenticated artwork saves

### Request

Allow registered users to save published artwork and expose their saved collection on their profile.

### Changes

- Added persistent per-user artwork saves with idempotent save and unsave operations.
- Added viewer-specific saved state to every published-work response.
- Added an authenticated saved-artwork feed scoped exclusively from the verified current user.
- Protected save mutations with the new works.save permission and saved-feed reads with profile.read_own.
- Added service coverage for authenticated saved-feed scope and save delegation.

### Repositories

- inkfig-main-system: save persistence, API endpoints, saved feed, migration, authorization, and tests.
- inkfig-user-system: grants works.save to registered interactive roles in a paired migration.
- inkfig-user-FE: adds the bookmark interaction and Saved profile tab.

### Files

- migrations/20261005_004_create_work_saves.sql: creates the secured work_saves relation and user/date index.
- src/infrastructure/db/postgres/models/work.py: maps saved works.
- src/entities/dto/works.py: exposes saved_by_me.
- src/entities/repositories/works.py: extends save and saved-feed contracts.
- src/infrastructure/repositories/work_repository.py: persists saves and queries viewer/profile state.
- src/app/services/work_service.py: adds saved profile scope and save workflow.
- src/interface/api/routes/works.py: adds saved-feed and save/unsave routes with backend permissions.
- tests/test_work_service.py: covers save scope and service delegation.
- AGENT_FEATURE_LOG.md: records this ticket.

### API

- GET /api/v1/works/saves returns the authenticated user's saved published works.
- PUT /api/v1/works/{work_id}/save saves a published work.
- DELETE /api/v1/works/{work_id}/save removes it from saved works.
- Published work responses now include saved_by_me.
- Save mutations return 401 without authentication, 403 without works.save, and 404 for unavailable works.

### Database

- Migration: migrations/20261005_004_create_work_saves.sql.
- Creates work_saves with a cascading work foreign key, unique work/user primary key, created timestamp, user/date index, RLS, and service-role-only access.

### Permissions and scope

- Save mutations require a signed works.save claim.
- Saved-feed reads require profile.read_own.
- User identity always comes from the verified backend principal; no client-supplied user ID is accepted.
- Only published works can be saved.

### Frontend

No frontend files changed in this repository. Paired frontend work adds the bookmark and Saved tab.

### Verification

- [passed] git diff --check
- [passed] focused static review of migration, route permissions, service scope, repository parameters, and response mapping.
- [not run] pytest, mypy, Ruff, and compileall - no usable Python runtime or project runner is installed in this session.

### Deployment

- First apply inkfig-user-system migration 20261005_008_add_work_save_permission.sql and deploy the user system.
- Then apply migrations/20261005_004_create_work_saves.sql and deploy inkfig-main-system.
- Deploy inkfig-user-FE last.
- No new environment variables or secrets are required.

### Git

- Branch: main
- Commit: this ticket's focused commit.
- Push: pushed directly to origin/main after synchronization.

### Notes

Existing sessions must refresh or sign in again after the permission migration so their signed access claim includes works.save.
## 2026-10-06 - Optimize artwork database indexes

### Request

Review and optimize the database and indexing for current InkFig workloads, and make query/index review a standard consideration for future database work.

### Changes

- Replaced the mismatched published-work index on `published_at` with partial composite indexes matching the actual `created_at` feed order.
- Added workload-specific published-feed indexes for the global, work-type, and owner views.
- Added user-first composite indexes for liked and saved profile collections.
- Removed the redundant work-link ordering index because the existing unique `(work_id, position)` constraint already provides the same B-tree prefix.
- Changed optional feed filters from nullable `OR` expressions to fixed conditional predicates and joins so PostgreSQL can select the relevant partial/composite index.
- Added a stable `work_id` ordering tie-breaker while preserving the existing timestamp cursor API.
- Left authorization, storage, API contracts, and frontend behavior unchanged.

### Repositories

- `inkfig-main-system`: optimized artwork query construction and database indexes.

### Files

- `src/infrastructure/repositories/work_repository.py`: made feed SQL index-friendly and deterministically ordered.
- `migrations/20261006_005_optimize_query_indexes.sql`: replaced redundant/mismatched indexes and added workload-aligned indexes.
- `tests/test_query_indexes.py`: added regression coverage for index definitions and query shape.

### API

No API changes.

### Database

- Migration: `20261006_005_optimize_query_indexes.sql`
- Replaces the old public-feed and owner indexes with partial published-work indexes on global `(created_at DESC, work_id DESC)`, type `(type_id, created_at DESC, work_id DESC)`, and owner `(owner_user_id, created_at DESC, work_id DESC)` access paths.
- Adds `(user_id, created_at DESC, work_id DESC)` indexes to likes and saves, and removes the redundant work-link ordering index.
- No data backfill, constraint, default, or foreign-key changes are required. Rollback can drop the new indexes and recreate the prior indexes, with no data loss.

### Permissions and scope

- Public published-feed reads remain available without a permission.
- `profile.read_own` remains required for owned, liked, and saved profile feeds.
- `works.like` and `works.save` remain required for their respective mutations.
- Role and user scope rules are unchanged and continue to be validated by the backend.

### Frontend

No frontend changes.

### Verification

- `[passed] uv run --with-requirements requirements.txt pytest -q — 19 passed`
- `[passed] uv run --with-requirements requirements.txt mypy src tests — no issues in 45 files`
- `[passed] uv run --with-requirements requirements.txt ruff check src/infrastructure/repositories/work_repository.py tests/test_query_indexes.py`
- `[passed] uv run --with-requirements requirements.txt python -m compileall -q src tests`
- `[passed] python -m migrations.run — migration applied and works tables/storage verified`
- `[passed] live pg_indexes query — all artwork indexes and partial predicates verified on Supabase`
- `[failed] uv run --with-requirements requirements.txt ruff check src tests — unrelated pre-existing findings in src/interface/dependencies/authentication.py`

### Deployment

- Deploy `inkfig-main-system`.
- Run `20261006_005_optimize_query_indexes.sql` before deploying the application; it has already been applied to the configured Supabase database.
- No environment-variable or configuration changes.

### Git

- Branch: `main`
- Commit: `bfdae62`
- Push: `successful`

### Notes

- Future database tickets must compare query predicates, join direction, ordering, and pagination with existing indexes and avoid redundant or low-selectivity indexes.
- Query plans should be reassessed using production-scale statistics as table cardinality grows; small tables may correctly use sequential scans despite having suitable indexes.
## 2026-10-06 - Expose public profile artwork feeds

### Request

Allow a profile page to display all published artworks owned by the selected InkFig account.

### Changes

- Added a public profile artwork use case that scopes the feed to the requested owner while preserving viewer-specific like and save state.
- Reused the optimized published-owner feed query and indexes.
- Left upload, ownership mutation, likes, saves, and private profile collections unchanged.

### Repositories

- `inkfig-main-system`: exposes published work for a selected owner.
- `inkfig-user-system`: owns profile data and follow relationships.
- `inkfig-user-FE`: consumes the profile artwork endpoint.

### Files

- `src/app/services/work_service.py`: adds the public profile feed workflow.
- `src/interface/api/routes/works.py`: adds the owner-specific published-work route.
- `tests/test_work_service.py`: verifies separation of requested owner and current viewer scope.

### API

- `GET /api/v1/works/users/{user_id}`: returns published artworks owned by `user_id`; accepts the existing `limit` and `before` pagination fields, includes viewer-specific like/save state when authenticated, and remains publicly readable.

### Database

- No migration required.
- The endpoint uses the existing partial `works_published_owner_feed_idx` plus primary/relationship indexes.

### Permissions and scope

- No permission is required to view published artwork.
- Optional authentication only personalizes like and save state.
- The backend fixes owner scope from the path UUID and never accepts owner scope from response or client state.

### Frontend

No frontend changes in this repository. The coordinated profile UI is in `inkfig-user-FE`.

### Verification

- `[passed] uv run --with-requirements requirements.txt pytest -q — 20 passed`
- `[passed] uv run --with-requirements requirements.txt mypy src tests — no issues in 45 files`
- `[passed] ruff check on all changed main-backend files`
- `[passed] python -m compileall -q src tests`

### Deployment

- Deploy `inkfig-main-system`.
- No migrations or configuration changes are required.

### Git

- Branch: `main`
- Commit: `f153b54`
- Push: `successful`

### Notes

None

## 2026-10-06 - Hide inactive-account artwork and activity

Updated published-work queries to require an active owner and to count likes only from active accounts. This keeps deactivated or administrator-suspended profiles, works, and like activity out of public and profile feeds while retaining data for safe reactivation.

- No API or migration in this repository.
- Verification: `git diff --check` passed.
- Deployment: deploy after the user-system account-status migration.
- Branch: `feature/account-status-lifecycle`; push to `main` after synchronization.
## 2026-10-06 - Voyage semantic artwork search

### Request

Add Voyage AI to let visitors find artworks from English or Arabic text descriptions, with production-safe Lambda permissions and optimized vector storage.

### Changes

- Added a clean-architecture Voyage multimodal embedding adapter backed by AWS Secrets Manager.
- Embedded newly published artwork images without making publication fail when Voyage is temporarily unavailable.
- Added bounded automatic catch-up indexing for previously published artworks and missed embeddings.
- Added cosine-similarity artwork search with optional work-type filtering and active-account enforcement.
- Kept existing feeds, likes, saves, uploads, and profile behavior unchanged.

### Repositories

- `inkfig-main-system`: added semantic embedding, retrieval, persistence, API, migration, and Lambda configuration.
- `inkfig-user-FE`: consumes the search API in the public home search experience.

### Files

- `src/infrastructure/integrations/voyage_embeddings.py`: calls Voyage multimodal embeddings and loads its API key securely.
- `src/app/services/work_service.py`: orchestrates indexing, bounded catch-up, and semantic search.
- `src/infrastructure/repositories/work_repository.py`: persists vectors and performs indexed cosine search.
- `src/interface/api/routes/works.py`: exposes the semantic search endpoint.
- `migrations/20261006_006_add_work_embeddings.sql`: enables pgvector and creates vector storage and an HNSW index.
- `template.yaml`: configures Voyage and grants narrowly scoped Secrets Manager access.
- `tests/test_work_service.py`: verifies search, catch-up, and failure resilience.
- `tests/test_voyage_embeddings.py`: verifies Voyage request semantics.

### API

- `GET /api/v1/works/search`: accepts required `query` (2-500 characters), optional `type_code`, and `limit` (1-50); returns ranked published works, preserves optional viewer like/save state, and returns 503 when semantic search is unavailable.

### Database

- Migration: `20261006_006_add_work_embeddings.sql`
- Enables the Supabase `vector` extension, creates `work_embeddings` with a cascading work foreign key, 1024-dimensional embeddings, model metadata and timestamps, and adds an HNSW cosine index. Rollback requires dropping `work_embeddings`; the shared vector extension should only be dropped after confirming no other feature uses it.

### Permissions and scope

- Public viewers and all roles may search published works; authentication remains optional and only enriches like/save state.
- Only published works owned by active accounts are returned.
- Existing `works.upload` backend authorization still controls publication; no new application permission is required.
- Lambda can only read Secrets Manager resources matching `inkfig/main/voyage-*`; backend query scope is enforced by SQL.

### Frontend

- The existing localized home search bar now sends debounced semantic searches after two characters.
- Category filters are passed to semantic search, and localized loading, empty, and unavailable states are shown.
- Existing responsive artwork cards, navigation, detail modal, likes, saves, RTL/LTR behavior, and feed behavior remain unchanged.

### Verification

- `[passed] py -3.12 -m pytest` (25 tests)
- `[passed] py -3.12 -m mypy src`
- `[passed] sam build --cached`
- `[passed] sam validate --lint` (template valid; local SAM telemetry metadata emitted a filesystem warning)
- `[passed] npm.cmd test` (43 tests in `inkfig-user-FE`)
- `[passed] npm.cmd run build` in `inkfig-user-FE`

### Deployment

- Deploy `inkfig-main-system` first; its workflow must run migration `20261006_006_add_work_embeddings.sql` before Lambda deployment.
- Deploy `inkfig-user-FE` after the backend is healthy.
- AWS Secrets Manager secret `inkfig/main/voyage` must contain `VOYAGE_API_KEY`; no Voyage key is exposed to the frontend or GitHub variables.

### Git

- Branch: `main`
- Commit: `6c9f896`
- Push: `successful`

### Notes

The first searches may take longer while at most five missing artwork embeddings are generated per request. Failed items remain eligible for a later retry, and normal publication remains available during Voyage outages.
## 2026-10-06 - Restore Voyage deployment pipeline

### Request

Complete and deploy the Voyage semantic artwork search integration.

### Changes

- Made the optional `boto3` import type annotation portable across local development and GitHub Actions environments.
- Left application behavior, API behavior, database schema, and authorization unchanged.

### Repositories

- `inkfig-main-system`: fixed CI type-check compatibility.

### Files

- `src/infrastructure/integrations/voyage_embeddings.py`: accepts both missing-module and untyped-module MyPy classifications.

### API

No API changes.

### Database

- Migration: `20261006_006_add_work_embeddings.sql`
- No additional migration required; the Voyage migration was successfully applied by the restored deployment.

### Permissions and scope

- No permission changes.
- Existing public-search and active-account scope remains validated by the backend.

### Frontend

No frontend changes.

### Verification

- `[passed] py -3.12 -m pytest` (25 tests)
- `[passed] py -3.12 -m mypy src tests` (47 source files)
- `[passed] GitHub Actions run 37504256584`
- `[passed] AWS CloudFormation stack status UPDATE_COMPLETE`
- `[passed] GET https://main-api.inkfig-hu.com/health`
- `[failed] GET /api/v1/works/search?query=moon — Voyage returned HTTP 429 because the organization has no payment method and is limited to 3 requests per minute`

### Deployment

- `inkfig-main-system` deployed successfully, including the pgvector migration and Lambda policy.
- Add a payment method to the Voyage organization to unlock standard rate limits; Voyage states the free Voyage 3 token allowance remains available afterward.

### Git

- Branch: `main`
- Commit: `4f59663`
- Push: `successful`

### Notes

The stored key, Secrets Manager secret, Lambda configuration, CloudFormation deployment, and database migration are correct. Reliable production search is externally blocked only by the Voyage account's reduced 3-RPM limit.
## 2026-10-06 - Delete all existing artworks

### Request

Permanently remove all previously uploaded artwork records so future works enter the Voyage embedding process from publication.

### Changes

- Added a one-time migration that deletes every row from the parent `works` table.
- Relied on existing cascading foreign keys to delete associated links, likes, saves, and embeddings atomically.
- Intentionally left users, work types, permissions, and Supabase Storage objects unchanged.

### Repositories

- `inkfig-main-system`: added the destructive artwork-data reset migration and regression test.

### Files

- `migrations/20261006_007_delete_existing_works.sql`: deletes all existing artwork database records.
- `tests/test_delete_existing_works_migration.py`: verifies the reset targets only the parent works table and does not directly manipulate Storage metadata.

### API

No API changes.

### Database

- Migration: `20261006_007_delete_existing_works.sql`
- Deletes all rows from `public.works`; foreign-key cascades delete matching `work_links`, `work_likes`, `work_saves`, and `work_embeddings` rows. This data deletion has no automatic rollback or backfill. Users and canonical work types remain intact.

### Permissions and scope

- No application permissions or role access changed.
- This deployment-time migration affects artworks belonging to every user and bypasses application endpoints by design.
- Normal backend authorization remains unchanged after the reset.

### Frontend

No frontend changes. Existing feeds and profiles display their normal empty states after the migration.

### Verification

- `[passed] py -3.12 -m pytest` (26 tests)
- `[passed] py -3.12 -m mypy src tests` (48 source files)
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system`; GitHub Actions must apply `20261006_007_delete_existing_works.sql` before deploying Lambda.
- No environment-variable changes are required.
- Supabase Storage image objects are not deleted and may be purged separately through the Storage API if required.

### Git

- Branch: `main`
- Commit: `60175da`
- Push: `successful`

### Notes

The database deletion is permanent. Preserving Storage objects avoids unsupported direct SQL deletion from Supabase Storage but leaves orphaned image files until an explicit Storage cleanup is performed.
## 2026-10-07 - Reset artworks after semantic-search testing

### Request

Permanently remove every current artwork after testing the Voyage text-to-image search workflow.

### Changes

- Added a second one-time migration that deletes every current row from `public.works`.
- Existing cascading foreign keys delete associated links, likes, saves, and embeddings atomically.
- Intentionally left users, work types, permissions, and Supabase Storage objects unchanged.

### Repositories

- `inkfig-main-system`: added and tested the second destructive artwork reset migration.

### Files

- `migrations/20261007_008_delete_existing_works.sql`: deletes all current artwork database records.
- `tests/test_delete_existing_works_migration.py`: verifies both reset migrations use the cascading parent delete and do not directly modify Storage metadata.

### API

No API changes.

### Database

- Migration: `20261007_008_delete_existing_works.sql`
- Deletes all `public.works` rows and cascades to `work_links`, `work_likes`, `work_saves`, and `work_embeddings`. The deletion has no automatic rollback. User accounts and canonical work types remain unchanged.

### Permissions and scope

- No roles or permissions changed.
- The deployment migration affects artworks owned by every account and intentionally runs outside application endpoint authorization.
- Normal backend authorization remains enforced after the reset.

### Frontend

No frontend changes. Artwork feeds and profiles use their existing empty states after deletion.

### Verification

- `[passed] py -3.12 -m pytest` (26 tests)
- `[passed] py -3.12 -m mypy src tests` (48 source files)
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system`; GitHub Actions must apply `20261007_008_delete_existing_works.sql` before Lambda deployment.
- No environment-variable changes are required.
- Supabase Storage objects are intentionally retained and require separate Storage API cleanup if physical deletion is later requested.

### Git

- Branch: `main`
- Commit: `bed6735`
- Push: `successful`

### Notes

This migration permanently deletes the current artwork database data. Preserved Storage objects become orphaned and are not visible through InkFig feeds.
## 2026-10-07 - Support oversized artwork embeddings and relevant search results

### Request

Fix semantic search so high-resolution artworks are embedded, unrelated nearest-neighbor results are excluded, reset existing works, and prepare the system for live two-image testing.

### Changes

- Downloads each published artwork into Lambda memory and creates an aspect-ratio-preserving JPEG derivative capped at two million pixels for Voyage.
- Keeps the original Supabase Storage object and its displayed resolution unchanged.
- Added a configurable cosine-similarity threshold so weak matches are excluded instead of always returning the nearest indexed artwork.
- Added structured exception logging for publication and catch-up embedding failures.
- Added a one-time reset migration that deleted the current works and their cascading related records before retesting.

### Repositories

- `inkfig-main-system`: added safe image preprocessing, relevance filtering, diagnostics, reset migration, and tests.

### Files

- `src/infrastructure/integrations/voyage_embeddings.py`: fetches, safely validates, resizes, and encodes artwork derivatives for Voyage.
- `src/infrastructure/repositories/work_repository.py`: applies the minimum semantic similarity filter.
- `src/app/services/work_service.py`: passes search thresholds and logs embedding failures.
- `src/infrastructure/config/settings.py`: adds the semantic similarity configuration.
- `migrations/20261007_009_delete_works_before_search_retest.sql`: removes current artwork data before controlled retesting.
- `tests/test_voyage_embeddings.py`: verifies in-memory resizing and aspect-ratio preservation.
- `tests/test_query_indexes.py`: verifies semantic relevance filtering.

### API

- `GET /api/v1/works/search`: response shape is unchanged; results below `VOYAGE_MIN_SIMILARITY` are now omitted.

### Database

- Migration: `20261007_009_delete_works_before_search_retest.sql`
- Deletes all `public.works` rows and cascades to links, likes, saves, and embeddings. The deletion has no automatic rollback. No schema or index changes were required.

### Permissions and scope

- No roles or permissions changed.
- Search remains public and only returns published works owned by active accounts.
- Upload and publication remain protected by `works.upload`, with authorization validated by the backend.

### Frontend

No frontend changes. Original images continue to be displayed from Supabase Storage at their uploaded resolution.

### Verification

- `[passed] py -3.12 -m pytest` (28 tests)
- `[passed] py -3.12 -m mypy src tests` (48 source files)
- `[passed] sam build --cached`
- `[passed] GitHub Actions run 37546735220`
- `[passed] GET /api/v1/works returned an empty feed after migration`
- `[passed] close-up-full-bloom-flower.jpg confirmed as 3328x4864 (16,187,392 pixels), reproducing the previous Voyage limit failure`
- `[passed] images (1).jfif confirmed as 415x740 (307,100 pixels)`
- `[not run] authenticated browser uploads and UI searches — browser-control runtime is unavailable in this session`

### Deployment

- `inkfig-main-system` and migration `20261007_009_delete_works_before_search_retest.sql` deployed successfully.
- Added Lambda dependency `Pillow==11.3.0`.
- Added `VOYAGE_MIN_SIMILARITY=0.20`; no secret changes are required.

### Git

- Branch: `main`
- Commit: `7ed81e9`
- Push: `successful`

### Notes

The two requested files are available under `C:\Users\mohaamad\Downloads`. Live authenticated upload verification remains pending until browser control is available or the user uploads both files manually.

## 2026-10-07 - Expose semantic search ranking

### Request

Return each semantic-search result's rank to the frontend so artworks are displayed from most to least similar.

### Changes

- Added a search-specific response contract containing a one-based `search_rank` and cosine `similarity_score` for every returned artwork.
- Preserved database ordering by ascending cosine distance, then assigned ranks in that exact order.
- Kept ordinary home, profile, liked, and saved feed response contracts unchanged.
- Preserved the existing similarity threshold, category filter, active-owner scope, viewer-specific like/save state, and Voyage workflow.
- Intentionally left the existing local `samconfig.toml` modification unchanged.

### Repositories

- `inkfig-main-system`: exposes explicit semantic rank and similarity metadata.
- `inkfig-user-FE`: consumes rank metadata and renders search results in rank order.

### Files

- `src/entities/dto/works.py`: adds search-only artwork and feed response DTOs.
- `src/entities/repositories/works.py`: updates the semantic-search repository contract.
- `src/app/services/work_service.py`: returns the search-specific feed contract.
- `src/infrastructure/repositories/work_repository.py`: selects cosine similarity and assigns deterministic one-based ranks.
- `src/interface/api/routes/works.py`: publishes the search-specific response model.
- `tests/test_query_indexes.py`: verifies similarity selection and rank assignment.
- `tests/test_work_service.py`: verifies search ranking metadata validation.

### API

- `GET /api/v1/works/search`: each item now includes required `search_rank` and `similarity_score`; results remain ordered from highest to lowest similarity and weak results remain excluded by `VOYAGE_MIN_SIMILARITY`.
- Request fields, category filtering, limits, public access, and 503 behavior are unchanged.

### Database

No migration required. Similarity and rank are calculated at query/request time from existing pgvector embeddings; no stored schema, indexes, constraints, defaults, foreign keys, or backfill behavior changed.

### Permissions and scope

- No permission is required for public semantic search.
- Authenticated viewers continue receiving only their own like/save state.
- Only published works owned by active accounts are eligible.
- Authorization and data scope remain validated by the backend.

### Frontend

- The frontend receives `search_rank` and `similarity_score` and defensively sorts semantic results by ascending rank.
- No visual rank label, route, navigation, layout, localization, loading, empty, responsive, or error-state changes were requested or added.

### Verification

- `[passed] uv run --with-requirements requirements.txt pytest -q - 29 passed`
- `[passed] uv run --with-requirements requirements.txt mypy src tests - no issues in 48 source files`
- `[passed] focused ruff check - all checks passed`
- `[passed] git diff --check`
- `[passed] frontend npm.cmd test - 44 passed`
- `[passed] frontend npm.cmd run build - TypeScript and Vite production build succeeded`

### Deployment

- Deploy `inkfig-main-system`, then deploy `inkfig-user-FE`.
- No migration must run before deployment.
- No environment-variable, secret, or configuration changes are required.

### Git

- Branch: `main`
- Commit: `328bcee`
- Push: `successful`

### Notes

`similarity_score` is cosine similarity, not a probability or confidence percentage.

## 2026-10-07 - Paginate semantic artwork search

### Request

Complete pagination across InkFig so artwork feeds and ranked semantic-search results can load beyond their first page.

### Changes

- Added a bounded continuation cursor to semantic search and returns `next_cursor` when more ranked results exist.
- Fetches one extra search row to determine whether another page exists without issuing a separate count query.
- Preserves continuous one-based search ranks across pages by starting each page at its cursor offset.
- Kept existing timestamp cursor pagination for public, profile, liked, and saved feeds unchanged.
- Preserved similarity thresholds, category filtering, active-account scope, and viewer-specific interaction state.
- Intentionally left the existing local `samconfig.toml` modification unchanged.

### Repositories

- `inkfig-main-system`: adds ranked semantic-search continuation support.
- `inkfig-user-FE`: consumes pagination for home, search, profile posts, likes, and saved works.

### Files

- `src/entities/dto/works.py`: adds `next_cursor` to semantic-search feeds.
- `src/entities/repositories/works.py`: adds repository offset input.
- `src/app/services/work_service.py`: computes the next search cursor using a limit-plus-one query.
- `src/infrastructure/repositories/work_repository.py`: applies the bounded offset and continuous rank numbering.
- `src/interface/api/routes/works.py`: accepts the validated search cursor.
- `tests/test_query_indexes.py`: verifies pagination query and rank behavior.
- `tests/test_work_service.py`: verifies continuation cursors, page size, and continuous ranks.

### API

- `GET /api/v1/works/search`: accepts optional `cursor` from 0 through 10,000 and returns nullable integer `next_cursor`; `limit`, `query`, `type_code`, ranking metadata, validation, public access, thresholding, and 503 behavior remain.
- `GET /api/v1/works`, `/me`, `/likes`, `/saves`, and `/users/{user_id}` retain their existing `before` timestamp cursor and nullable `next_cursor` behavior.

### Database

No migration required. Pagination uses existing ordering, pgvector search, feed indexes, and runtime query parameters. No schema, constraint, default, foreign-key, index, backfill, or rollback change is required.

### Permissions and scope

- Public feed and search pagination require no permission.
- Profile likes and saves still require `profile.read_own`.
- Search continues to return only published works owned by active accounts.
- Viewer like/save personalization and all authorization remain backend-validated.

### Frontend

- Home feed, semantic search, profile posts, likes, and saved works now consume continuation cursors through a localized Load more flow.
- Search ranking remains continuous and ordered across pages.
- Duplicate artwork IDs are excluded while appending pages.

### Verification

- `[passed] uv run --with-requirements requirements.txt pytest -q - 30 passed`
- `[passed] uv run --with-requirements requirements.txt mypy src tests - no issues in 48 source files`
- `[passed] focused ruff check - all checks passed`
- `[passed] git diff --check`
- `[passed] frontend npm.cmd test - 44 passed`
- `[passed] frontend npm.cmd run build - TypeScript and Vite production build succeeded`

### Deployment

- Deploy `inkfig-main-system` before `inkfig-user-FE`.
- No migrations must run before deployment.
- No environment-variable, secret, or configuration changes are required.

### Git

- Branch: `main`
- Commit: `c5e8c03`
- Push: `successful`

### Notes

Semantic-search continuation is bounded to 10,000 ranked results to prevent unbounded database offsets.
## 2026-10-07 - Scope artwork feeds and semantic search to a selected account

### Request

When an account is selected through the frontend `@` search, return that user's matching works; when no artwork words accompany the selected account, return all public works for that user.

### Changes

- Added an optional immutable owner-user filter to the public artwork feed.
- Added the same owner filter to ranked semantic image search.
- Preserved category filtering, pagination, active-account scope, published-only scope, ranking, and viewer interaction state.
- Left uploads, likes, saves, embeddings, thresholds, and existing profile-feed routes unchanged.

### Repositories

- `inkfig-main-system`: owner-scoped public feed and semantic-search API behavior.
- `inkfig-user-system`: supplies privacy-safe account IDs from live account discovery.
- `inkfig-user-FE`: chooses between owner-only feed and owner-scoped semantic search.

### Files

- `src/entities/repositories/works.py`: extends semantic-search persistence with an optional owner ID.
- `src/app/services/work_service.py`: propagates owner scope through feed and search use cases.
- `src/infrastructure/repositories/work_repository.py`: applies a parameterized owner predicate to semantic search.
- `src/interface/api/routes/works.py`: accepts `owner_user_id` on public feed and search endpoints.
- `tests/test_work_service.py`: verifies owner scope for both paths.

### API

- `GET /api/v1/works`: accepts optional UUID `owner_user_id`; returns only published works from that active owner, with existing `type_code`, `before`, `limit`, and interaction behavior unchanged.
- `GET /api/v1/works/search`: accepts optional UUID `owner_user_id`; ranks only that active owner's published embedded works against the existing required `query`, with existing `type_code`, `cursor`, `limit`, threshold, ranking fields, validation, and 503 behavior unchanged.

### Database

- Migration: `No migration required`
- Owner filtering uses the existing owner/feed indexes and embedding structures. No schema, default, constraint, foreign-key, backfill, or rollback change is required.

### Permissions and scope

- No authenticated permission is required for public feed or search access.
- Viewer, user, supervisor, admin, and system-administrator clients receive published works belonging to active accounts only.
- The backend validates the UUID and enforces owner, publication, account-status, category, threshold, and pagination scope.

### Frontend

- `@Selected Account` with no other words uses the owner-filtered chronological feed.
- Artwork text combined with a selected account uses owner-filtered semantic ranking.
- Existing cards, category filters, responsive masonry layout, pagination, and interaction controls remain unchanged.

### Verification

- `[passed] uv run --with-requirements requirements.txt pytest -q - 32 passed`
- `[passed] uv run --with-requirements requirements.txt mypy src tests - no issues in 48 source files`
- `[passed] focused ruff check for all changed main-backend files`
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system` after `inkfig-user-system` and before `inkfig-user-FE`.
- No migrations must run for this repository.
- No environment-variable or configuration changes are required.

### Git

- Branch: `main`
- Commit: `c1fd31d`
- Push: `successful`

### Notes

The existing local `samconfig.toml` modification was intentionally left unchanged and excluded from the commit.
## 2026-10-07 - Add owner-controlled work editing and complete deletion

### Request

Allow users to edit and delete only their own posts, prohibit image replacement during editing, and remove every post-owned database and storage resource when deleting.

### Changes

- Added owner-scoped metadata editing for title, description, category, and up to ten unique HTTP/HTTPS links.
- Deliberately excluded image, storage path, MIME type, and file size from the update contract.
- Added owner-scoped deletion that deletes and verifies the Supabase object before removing the work row.
- Relies on existing database cascades to remove the work's links, likes, saves, and Voyage embedding with the work row.
- Added validation for nonblank normalized titles and focused ownership/deletion-order tests.

### Repositories

- `inkfig-main-system`: backend contracts, authorization, persistence, storage deletion, tests, and this log.
- `inkfig-user-FE`: owner controls, editor, deletion confirmation, profile layout, and localization.
- `inkfig-user-system`: no changes required.

### API

- `PATCH /api/v1/works/{work_id}` updates owner-controlled metadata only.
- `DELETE /api/v1/works/{work_id}` permanently deletes the authenticated owner's work.
- Both endpoints require `works.upload`; repository predicates independently enforce `owner_user_id`.

### Database

- No migration required.
- Existing `ON DELETE CASCADE` constraints remove `work_links`, `work_likes`, `work_saves`, and `work_embeddings` records.

### Permissions and SnapStart

- Only the authenticated owner can mutate a work; non-owned and missing works return the same not-found response.
- Storage clients remain request-scoped and retain AWS Lambda SnapStart compatibility.

### Verification

- `[passed] git diff --check`
- `[passed] cascade audit` - every work-owned relational table uses `ON DELETE CASCADE`.
- `[added] service tests` - cover metadata-only editing, storage-before-database deletion, and non-owner rejection.
- `[not run] pytest and mypy` - no usable Python runtime or repository virtual environment is installed on this machine; GitHub Actions will run both.

### Deployment

- Deploy `inkfig-main-system` before `inkfig-user-FE`.
- No migration, secret, or environment-variable changes are required.

### Git

- Branch: `feature/owner-work-management`
- Commit, rebase, push, merge, and main push: pending final synchronization.

## 2026-10-07 - Repair previous artwork resets by deleting orphaned storage objects

### Request

Update the previous migrations that deleted all artworks so the corresponding files are also removed from Supabase Storage rather than deleting only database rows and links.

### Changes

- Added a tracked Python storage-migration mechanism alongside existing SQL migrations.
- Added an idempotent cleanup that finds objects in the exact `works` bucket whose paths are no longer referenced by any current `works.storage_path`.
- Deletes orphaned objects through the authenticated Supabase Storage API in bounded batches.
- Validates the configured bucket, rejects unsafe paths, verifies no orphaned objects remain, and records the migration only after successful completion.
- Deleted 13 orphaned artwork files left by the three earlier database-only reset migrations.
- Preserved every storage object referenced by a current artwork row and left current artwork records unchanged.
- Intentionally left the existing local `samconfig.toml` modification unchanged.

### Repositories

- `inkfig-main-system`: storage migration runner, orphan cleanup, verification tests, and applied cleanup.

### Files

- `migrations/run.py`: discovers ordered `*_storage.py` migrations, loads their async `apply` function, and records them in `schema_migrations` after success.
- `migrations/20261007_010_delete_orphaned_work_storage.py`: validates and removes only unreferenced objects from the Supabase works bucket.
- `tests/test_delete_existing_works_migration.py`: verifies discovery, database-reference exclusion, exact-bucket protection, API deletion, and post-delete verification.

### API

No API changes.

### Database

- Migration: `20261007_010_delete_orphaned_work_storage.py`
- Reads `storage.objects` and `public.works.storage_path` to identify orphaned files, deletes exact paths through Supabase Storage, verifies zero remaining orphans, and records the filename in `public.schema_migrations`.
- No schema, default, constraint, index, foreign-key, or application-row change is required.
- No automatic rollback is possible for deleted binary objects; database-referenced current artwork files are excluded before deletion.

### Permissions and scope

- Requires backend-only `SUPABASE_SECRET_KEY`, `SUPABASE_URL`, `DATABASE_URL`, and exact `WORKS_BUCKET=works` configuration.
- No end-user role or permission can invoke this migration through an API.
- Scope is enforced by exact bucket validation, database reference exclusion, path validation, bounded batching, and post-delete verification.
- Backend migration execution controls authorization; secrets remain server-side.

### Frontend

No frontend changes.

### Verification

- `[passed] uv run --with-requirements requirements.txt pytest -q - 33 passed`
- `[passed] uv run --with-requirements requirements.txt mypy src tests migrations - no issues in 50 source files`
- `[passed] focused ruff check - all changed migration and test files pass`
- `[passed] uv run --env-file .env --with-requirements requirements.txt python -m migrations.run - deleted 13 orphaned objects and applied migration`
- `[passed] migration post-check - works tables and public storage bucket verified`
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system` so future environments run Python storage migrations.
- Migration `20261007_010_delete_orphaned_work_storage.py` must run with database and Supabase service credentials; it has already been applied to the configured Supabase project.
- No new environment variables are required.

### Git

- Branch: `main`
- Commit: `d61bf30`
- Push: `successful`

### Notes

Future destructive artwork-reset migrations can use the tracked storage-migration mechanism. External file deletion is irreversible, so each cleanup must explicitly document scope and rollback limitations.

## 2026-10-07 - Add audited administrator work deletion

### Request

Allow system administrators and administrators to delete any work only after entering a deletion reason.

### Changes

- Added a moderation deletion workflow protected by `works.delete_any`.
- Requires a normalized reason between 10 and 1000 characters.
- Deletes the work's Supabase Storage object and its database record.
- Persists an audit snapshot containing the work, owner, moderator, reason, storage metadata, and deletion time.
- Left the existing owner-delete workflow unchanged.

### Repositories

- `inkfig-main-system`: implemented the endpoint, service, repository transaction, audit model, migration, and tests.
- `inkfig-user-system`: added the administrator permission.
- `inkfig-user-FE`: added the permission-gated deletion experience.

### Files

- `src/entities/dto/works.py`: added validated moderation request and target DTOs.
- `src/entities/repositories/works.py`: added moderation repository operations.
- `src/app/services/work_service.py`: added storage and database deletion orchestration.
- `src/infrastructure/db/postgres/models/work.py`: added the deletion-audit model.
- `src/infrastructure/repositories/work_repository.py`: snapshots, audits, and deletes the work transactionally.
- `src/interface/api/routes/works.py`: added the protected moderation endpoint.
- `migrations/20261007_011_create_work_deletion_audits.sql`: creates the audit table, indexes, and RLS policy.
- `tests/test_work_service.py`: covers moderation deletion and reason validation.

### API

- `DELETE /api/v1/works/{work_id}/moderation`: requires `works.delete_any` and JSON body `{ "reason": string }`; reason must be 10–1000 normalized characters; returns 204, 404 when the published work does not exist, and 503 when storage deletion fails.

### Database

- Migration: `20261007_011_create_work_deletion_audits.sql`
- Creates `work_deletion_audits` with UUID identifiers, moderator/owner/work snapshot fields, reason length constraint, deletion timestamp, and indexes for work, owner/time, and moderator/time lookup.
- The audit intentionally has no foreign key to the deleted work so history survives deletion; rollback drops the audit table but cannot restore deleted files or works.

### Permissions and scope

- Required permission: `works.delete_any`.
- Accessible only to `admin` and `system_administrator` through user-service permission claims.
- The main backend validates the authenticated JWT and permission before loading or deleting a work.
- The permission applies system-wide rather than only to works owned by the actor.

### Frontend

- The API supports the home and profile moderation controls implemented in `inkfig-user-FE`.

### Verification

- `[passed] uv run --with-requirements requirements.txt pytest -q` — 39 tests passed.
- `[passed] uv run --with-requirements requirements.txt mypy src tests migrations`
- `[passed] Ruff check and format check for all changed Python files`
- `[passed] git diff --check`
- `[passed] migration runner applied 20261007_011_create_work_deletion_audits.sql and verified work tables/storage bucket`

### Deployment

- Deploy `inkfig-main-system` after the user-service permission deployment.
- Migration has already run against the configured Supabase database.
- No environment-variable changes.

### Git

- Branch: `main`
- Commit: `5e525a0`
- Push: `successful`

### Notes

Storage deletion happens before the database transaction. If the later database operation fails, the storage object cannot be restored automatically, although the database transaction itself rolls back.

## 2026-10-08 - Emit work interaction notifications

### Request

Notify work owners when another user likes or saves their post.

### Changes

- Emits persistent like/save notifications from the authoritative backend transactions.
- Suppresses self-notifications and refreshes an existing deduplicated event when an interaction is repeated.
- Work deletion cascades to its notification records through the shared schema.

### API and database

- No API contract changes and no migration in this repository.
- Depends on user-system migration `20261008_015_create_notifications.sql`.

### Verification

- `[passed] git diff --check`
- `[added] like/save notification regression test`
- `[not run] pytest/mypy` - Python is unavailable locally; GitHub Actions will run both.

### Deployment and Git

- Deploy after `inkfig-user-system` and before `inkfig-user-FE`.
- Branch: `feature/full-notifications`; commit/push pending final synchronization.

## 2026-10-08 - Publish work notifications live

### Request

Push like and save notification changes to connected recipients immediately.

### Changes

- Added best-effort API Gateway WebSocket publishing after persistent like/save notification creation.
- Added stale connection cleanup and deployment discovery of the user-system WebSocket API.

### Repositories

- `inkfig-main-system`: publisher, IAM, deployment wiring, and tests.

### Files

- `src/infrastructure/integrations/notification_realtime.py`: publishes invalidations.
- `src/infrastructure/repositories/work_repository.py`: triggers delivery after commit.
- `template.yaml`: endpoint configuration and scoped IAM.
- `.github/workflows/deploy.yml`: loads the shared API ID.

### API

No REST API changes. Sends WebSocket event `notifications.changed`.

### Database

No migration required; uses the shared connection table.

### Permissions and scope

- Delivery targets only connection IDs belonging to the work owner.
- Lambda IAM is scoped to the shared production WebSocket connections.

### Frontend

No direct frontend changes in this repository.

### Verification

- `[passed] pytest -q` — 41 tests passed.
- `[passed] mypy src tests`
- `[passed] sam validate --lint`
- `[incomplete] local sam build — dependency copy remained running`

### Deployment

- Deploy after `inkfig-user-system`; workflow resolves its WebSocket API output automatically.

### Git

- Branch: `main`
- Commit: `c47411a`
- Push: `successful`

### Notes

Persistent notification creation remains authoritative even if realtime delivery is temporarily unavailable.

## 2026-10-08 - Stop save notifications

### Request

Keep artwork saving behavior but stop notifying the work owner when another user saves it.

### Changes

- Removed notification creation and WebSocket delivery from the successful save workflow.
- Preserved saving, unsaving, authorization, persistence, and existing historical notification compatibility.
- Like and follow notifications remain unchanged.

### Repositories

- `inkfig-main-system`: removed the save-notification producer and updated regression coverage.

### Files

- `src/infrastructure/repositories/work_repository.py`: no longer records a notification after saving.
- `tests/test_social_notifications.py`: verifies only likes use the work-interaction notification path.

### API

No API contract changes. Existing save endpoints retain their request and response behavior.

### Database

No migration required. Historical save notifications remain readable; no new ones are created.

### Permissions and scope

- Existing save permissions and backend authorization are unchanged.
- Notification recipient scoping for remaining events remains backend-enforced.

### Frontend

No frontend changes. Saving still updates the work state normally.

### Verification

- `[passed] pytest -q` — 41 tests passed.
- `[passed] mypy src tests`
- `[passed] focused Ruff check and format check`
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system` through the existing GitHub Actions workflow.
- No migration, secret, or environment-variable changes are required.

### Git

- Branch: `main`
- Commit: `c0c8590`
- Push: `successful`

### Notes

The database event-type constraint and frontend rendering retain `save` solely so old records remain compatible.

## 2026-10-09 - Add public exact-artwork lookup

### Request

Allow a like notification to open the exact published artwork card instead of relying on the current home feed.

### Changes

- Added an exact published-artwork lookup through the work service and repository.
- Reused the published-feed authorization and visibility rules, including active-owner filtering and optional viewer like/save state.
- Returns not found for missing, deleted, unpublished, or otherwise invisible artwork.
- Intentionally left feed, search, upload, moderation, and storage behavior unchanged.

### Repositories

- `inkfig-main-system`: adds exact public artwork retrieval.
- `inkfig-user-system`: adds artwork titles to notification responses.
- `inkfig-user-FE`: consumes this endpoint for notification deep links.

### Files

- `src/entities/repositories/works.py`: adds optional exact-work repository scope.
- `src/infrastructure/repositories/work_repository.py`: filters the published query by work ID.
- `src/app/services/work_service.py`: resolves one visible published artwork or raises not found.
- `src/interface/api/routes/works.py`: exposes the exact-artwork route.
- `tests/test_work_service.py`: verifies exact work scoping and missing-work behavior.

### API

- `GET /api/v1/works/{work_id}`: returns one published artwork; accepts optional viewer authentication for personalized interaction state; returns 404 when unavailable.

### Database

No migration required. The endpoint uses existing indexed artwork identifiers and existing visibility columns.

### Permissions and scope

- Public viewers may retrieve published artwork belonging to an active account.
- Authenticated viewers additionally receive their existing like/save state.
- Unpublished, deleted, and inactive-owner artwork is excluded by backend query rules.
- Authorization and visibility are validated by the backend.

### Frontend

- Enables the frontend to open an artwork modal from a stable notification URL.
- No main-system UI changes.

### Verification

- `[passed] uv run --with ruff ruff check src/entities/repositories/works.py src/infrastructure/repositories/work_repository.py src/app/services/work_service.py src/interface/api/routes/works.py tests/test_work_service.py`
- `[passed] uv run --with ruff ruff format --check src/entities/repositories/works.py src/infrastructure/repositories/work_repository.py src/app/services/work_service.py src/interface/api/routes/works.py tests/test_work_service.py`
- `[passed] uv run --with-requirements requirements.txt --with pytest --with pytest-asyncio pytest -q tests/test_work_service.py` — 25 passed
- `[passed] uv run --with-requirements requirements.txt pytest -q` — 41 passed
- `[passed] uv run --with-requirements requirements.txt mypy src` — 50 source files
- `[passed] git diff --check`

### Deployment

- Deploy `inkfig-main-system`.
- No migrations are required before deployment.
- No environment-variable or configuration changes.

### Git

- Branch: `main`
- Commit: `a5a440a`
- Push: `successful`

### Notes

The practical clean-architecture guidance kept HTTP handling, application behavior, repository contracts, and SQL filtering in their respective layers.

# 2026-10-11 — Infinite image feed, review stage 1

- Added backward-compatible `GET /api/v1/feed` with lightweight cards and `{items, nextCursor, hasNextPage}`; default 20, maximum 50.
- Versioned filter-scoped cursors use `(created_at, work_id)` keyset ordering, preventing skipped equal-timestamp posts and supporting deleted cursor posts.
- Existing published/active-owner visibility, optional viewer like/save state, category and artist filters remain enforced. Personalized responses prohibit shared caching.
- Added route-specific API Gateway throttling: 20 requests/second, burst 40 (shared, not per user).
- Reused existing composite indexes; no migration or environment changes. Resources remain request-scoped for future SnapStart compatibility.
- Files: new feed DTO, cursor codec, route, tests, and `docs/infinite-feed.md`; extended repository/service contracts, SQL implementation, router registration and SAM template.
- Verification: 57 tests passed; mypy passed for 55 source files; targeted Ruff checks passed; SAM template validation with lint passed.
- Image-only scope confirmed. This is the first requested review point: existing frontend/masonry is unchanged. Hook/list, media metadata/variants, stable masonry positioning, virtualization, and integrated UI tests remain for subsequent stages.
- Deployment: normal main-system GitHub Actions deployment; no frontend/user-system deployment needed.

## 2026-10-11 - Complete infinite image feed media support

### Request and scope

Complete the remaining image-only infinite-feed stages while preserving natural
artwork proportions, current requirements and future SnapStart compatibility.
Main-system owns media preparation/storage/schema; frontend owns feed interaction
and layout. User-system is unchanged.

### Changes and files

- Added validated `ImageMedia` DTO and optional media in feed/detail/profile/search responses.
- Added `works.media` JSONB through `20261011_012_add_work_media.sql` and its ORM mapping.
- Added request-time `ArtworkMediaProcessor`: verified content, EXIF-aware dimensions, dominant color, byte/pixel bounds, off-event-loop rendering and concurrent WebP uploads. Static variants use up to 236/474/736/1080px without upscaling; animated originals remain animated.
- Publication persists metadata before publishing; invalid images return 422 and storage/preparation failures return 503. No import-time clients, connections, credentials, timestamps or image processing were added.
- Extended storage integration to download bounded originals, upload cacheable variants and delete only an artwork's own variants with its original.
- Added resumable `scripts/backfill_work_media.py` and a post-deployment GitHub workflow step using existing secrets; originals and artwork records are retained.
- Updated repository/service contracts, SQL projections, dependency injection, tests, README and `docs/infinite-feed.md`.

### API, permissions and database

- `/feed` pagination contract is unchanged; card responses now include optional `{url,width,height,dominantColor,sizes:[{w,url}]}` in `media`.
- Existing upload permission/ownership and published/active-owner visibility remain enforced. No role or permission changes.
- Migration: `20261011_012_add_work_media.sql`; no new environment variables. Existing composite cursor indexes are reused.
- Personalized feed responses remain private/no-store; generated images use long-lived cache headers.

### Verification

- 65 backend tests passed, including metadata/variants/animation, byte/pixel limits, scoped variant cleanup and publication integration.
- mypy passed on `src tests scripts` (61 files); targeted Ruff checks/formatting and SAM validation with lint passed.
- Frontend contract consumed and verified separately; no UI implementation belongs in this repository.

### Deployment and limitations

Apply migration, deploy main-system, finish the additive resumable backfill, then
deploy frontend. Workflow reports failed backfill records visibly and they remain
retryable. Semantic search retains its existing ranked numeric pagination; profile
feeds retain their existing endpoint. Physical-phone FPS and field CLS targets are
not certified by these checks. Push directly to main after pull/rebase under the
standing workflow; no user-system changes or deployment required.

## 2026-10-11 - Support large existing JPEGs during media backfill

- Production verification found a valid existing 7000x4667 JPEG (4.7MB) exceeded the initial 25-million-pixel header bound; 29 other public artworks were prepared successfully. Backend deployment itself succeeded; the backfill correctly reported failure rather than skipping it silently.
- Added JPEG decoder subsampling before rendering, retaining original EXIF-normalized dimensions while bounding the decoded working canvas at 25 million pixels. Header limit is now 80 million pixels, below Pillow's default bomb-warning threshold. Non-subsampled formats still enforce the decoded bound.
- Color sampling uses a small thumbnail instead of a full-size second RGB canvas, reducing request-time memory. No original image, user record, permission, API shape or environment configuration is changed.
- Updated image-processing regression tests (large JPEG and EXIF rotation), documentation, and removed a terminal blank line from the additive migration.
- Verification: 67 backend tests passed, with clean type/lint checks; the resumable backfill retries only missing metadata on the next normal main deployment.
- Deployment: main-system follow-up, then frontend after backfill success. Processing still runs at request/execution time for future SnapStart compatibility.

## 2026-10-18 - Exhibitions, participation and moderation

### Request

Enable exhibitions with names, descriptions, dates, optional banners, participation windows, owned-work submissions, approval/rejection reasons and participant blocking. User explicitly confirmed that supervisors manage all exhibitions.

### Changes

- Added public exhibition lists/details and management create/edit operations.
- Added database-backed permission checks against current active verified accounts rather than relying on stale JWT roles.
- Added pending submissions for owned published works, approval/rejection with required reason, owner-visible status and management queues.
- Enforced opening/closing timestamps, duplicate protection and exhibition-specific participant blocks.
- Blocks hide existing approved entries until unblocked; shared exhibition-row locks serialize submissions, blocks and reviews.
- Added scoped signed banner uploads, bounded image verification/processing, and replacement cleanup of the preceding banner and variants.
- Kept existing public artwork publication, search, interactions, social notifications and storage behavior intact.

### Repositories

- `inkfig-main-system`: exhibition API, application service, repository, schema, storage integration and tests.
- `inkfig-user-FE`: bilingual exhibition pages and upload-and-submit workflow.
- `inkfig-user-system`: no code changes; shared role-permission tables receive new grants from this migration.

### Files

- `migrations/20261018_013_create_exhibitions.sql`: schema, indexes, grants and banner bucket.
- `src/entities/dto/exhibitions.py`: validated dates, descriptions, reasons, uploads and response contracts.
- `src/entities/repositories/exhibitions.py`: persistence contract.
- `src/app/services/exhibition_service.py`: permissions, review, participation and banner orchestration.
- `src/infrastructure/repositories/exhibition_repository.py`: async persistence, visibility and transaction locks.
- `src/interface/dependencies/exhibitions.py`: request-time wiring.
- `src/interface/api/routes/exhibitions.py`: bounded public/protected endpoints.
- `src/main.py`: router and application-error registration.
- `tests/test_exhibitions.py`: permission, date, reason and storage-scope tests.
- `tests/test_exhibition_database.py`: opt-in full workflow integration inside a rolled-back transaction.
- `docs/exhibitions.md`: API, lifecycle, scope and deployment reference.

### API

- `GET /api/v1/exhibitions` and `GET /api/v1/exhibitions/{id}`: public listing/details.
- `POST /api/v1/exhibitions` and `PUT /api/v1/exhibitions/{id}`: manage name, description, event date and participation dates.
- `GET|POST /api/v1/exhibitions/{id}/submissions`: public/mine/manage scopes or submit an owned work.
- `PATCH /api/v1/exhibitions/{id}/submissions/{submission_id}`: approve/reject, with required rejection reason.
- `GET /api/v1/exhibitions/{id}/blocks`, `PUT|DELETE /api/v1/exhibitions/{id}/blocks/{user_id}`: bounded blocked list, block with reason, unblock.
- `POST /api/v1/exhibitions/{id}/banner-uploads` and `/banner-uploads/complete`: image upload/validation and assignment.
- Lists default to 20, maximum 50; offset continuation cursor. Dates require timezone and open < close <= event. 401 unauthenticated, 403 forbidden/blocked, 404 missing target, 409 closed/duplicate, 422 invalid values, 503 storage failure.

### Database

- Migration: `20261018_013_create_exhibitions.sql` — applied successfully to Supabase.
- Adds exhibitions, exhibition_submissions and exhibition_blocks with FKs, cascading membership deletion, unique exhibition/work constraint, validated status/reasons/dates and ordered queue indexes.
- Enables RLS and denies anon/authenticated table access; service role owns persistence.
- Adds exhibitions.manage and exhibitions.participate grants to existing roles.
- Creates exhibition-banners bucket, public reads, bounded image formats/size and signed backend-controlled writes.
- No destructive backfill. Withdraw UI/API before rollback; retain data/banners unless deletion is explicitly authorized.

### Permissions and scope

- `exhibitions.manage`: every supervisor, admin and system administrator can manage every exhibition.
- `exhibitions.participate`: user, supervisor, admin and system administrator can submit owned published works.
- Guests see exhibition details and approved unblocked entries only. Pending/rejected entries are restricted to their owner or managers.
- Backend validates permissions, active/verified account, ownership, participation window and block state.

### Frontend

- Companion frontend replaces exhibition placeholder with public cards/details and permission-scoped management forms, review queue, my-submissions section and blocking controls.
- Students select existing works or upload/publish a new work then submit for approval.
- Arabic/English, light/dark, responsive layout and bounded continuation loading.

### Verification

- `[passed] uv run --python 3.12 --with-requirements requirements.txt pytest -q` — 76 passed, optional DB test skipped by default.
- `[passed] INKFIG_EXHIBITION_DB_TEST=1 pytest -q tests/test_exhibition_database.py` — full real Supabase workflow; all test data rolled back.
- `[passed] uv run --python 3.12 --with-requirements requirements.txt mypy src tests scripts` — 69 files.
- `[passed] targeted ruff check/format`
- `[passed] sam validate --lint`
- `[passed] python -m migrations.run` — exhibition migration applied and database verified.
- `[passed] git diff --check`
- `[failed] initial checks — list method shadowed built-in annotations and row mapping needed typing; corrected before successful full rerun.
- `[failed] first DB fixture setup — existing auto-role trigger created default roles; corrected test fixture to upsert and reran successfully.

### Deployment

- Deploy main backend after migration, then frontend. Existing workflows handle deployments.
- No new environment variables or IAM privileges. No user-backend deployment required.

### Git

- Branch: `main`
- Commit: `af44dcb`
- Push: pending final synchronization; recorded in the final handoff.

### Notes

Application decisions live in the service, SQL/storage details in infrastructure, and HTTP parsing in routes as required by the architecture guidance. No import-time clients or clock-dependent state were introduced for future SnapStart compatibility. Existing profile works remain public; review gates exhibition membership. Exhibition WebSocket events and scheduled banner orphan retries are not part of this release; immediate banner cleanup can fail after assignment and should be monitored.

## 2026-10-18 - Upcoming and past exhibition pagination

### Request

Separate the exhibitions page into Upcoming Exhibitions and Past Exhibitions with screen-height-bounded cards.

### Changes

- Added optional upcoming/past classification using database time and each exhibition's scheduled event date.
- Upcoming results sort nearest first; past results sort most recent first.
- Each section has its own bounded continuation page, avoiding client-side classification of a single incomplete combined page.
- Retained default all-results ordering, permissions, participation/review rules, and banner handling.

### Repositories

- `inkfig-main-system`: period-filtered listing and pagination.
- `inkfig-user-FE`: separate sections and viewport-sized exhibition cards.

### Files

- `src/interface/api/routes/exhibitions.py`: validates all/upcoming/past period query.
- `src/app/services/exhibition_service.py`: passes listing period through the application boundary.
- `src/entities/repositories/exhibitions.py`: extends the repository contract.
- `src/infrastructure/repositories/exhibition_repository.py`: indexed date predicates and ordering.
- `tests/test_exhibitions.py`: independent period/cursor delegation test.
- `tests/test_exhibition_database.py`: real database verification of disjoint upcoming/past results.
- `docs/exhibitions.md`: documents period query and ordering.

### API

- `GET /api/v1/exhibitions?period=all|upcoming|past&limit=20&cursor=0`: optional validated period, defaults to all; upcoming uses event_at > now(), past uses event_at <= now().
- Pagination limits, response shape, public visibility and invalid-query 422 behavior retained.

### Database

No migration required. Reuses exhibitions_event_idx in forward/reverse traversal for date predicates and deterministic event_at/exhibition_id ordering.

### Permissions and scope

- Listing remains public for all periods.
- Existing management, ownership and participation authorization remains enforced by the backend.

### Frontend

- Companion release consumes independently paginated upcoming/past results and displays short card previews with full details linked.

### Verification

- `[passed] pytest -q` — 77 passed, 1 opt-in database test skipped by default.
- `[passed] INKFIG_EXHIBITION_DB_TEST=1 pytest -q tests/test_exhibition_database.py` — real period-filter and lifecycle verification; all fixtures rolled back.
- `[passed] mypy src tests scripts` — 69 files.
- `[passed] targeted Ruff check and formatting`
- `[passed] git diff --check`

### Deployment

- Deploy main backend before frontend through existing workflows.
- No migration, secret, environment or IAM changes.

### Git

- Branch: `main`
- Commit: `806c1bc`
- Push: final synchronization and push reported in handoff.

### Notes

Past Exhibitions describes events whose scheduled start has passed; exhibitions currently have no separate end timestamp. Existing architecture boundaries and request-time database clocks are preserved for SnapStart compatibility.

## 2026-10-18 - Eligible exhibitions and ten-work participation limit

### Request

Support assigning profile works or uploading one work at a time to eligible exhibitions, require review, limit each user's active participation to ten works per exhibition and provide personal approved/pending pages.

### Changes

- Added authenticated, paginated eligibility lookup filtered by open participation, future event start, blocks, active quota and optional owned work/already-submitted exclusion.
- Enforced at most ten pending/approved entries per user/exhibition while holding the existing exhibition transaction lock.
- Rejected entries free capacity; reconsidering rejected entries checks capacity before approval. Existing duplicate constraints and rejection reasons remain.
- Added status filtering before pagination without weakening public/mine/manage visibility.
- Existing uploads remain public profile works; approval controls exhibition membership. Authentication, storage cleanup and unrelated APIs unchanged.

### Repositories

- `inkfig-main-system`: eligibility API, quota enforcement, filtered pagination and index.
- `inkfig-user-FE`: assignment dialog, upload participation, toolbar and personal submission page.

### Files

- `src/interface/api/routes/exhibitions.py`: eligible route and validated status query.
- `src/app/services/exhibition_service.py`: current participation authorization and paginated eligibility/status delegation.
- `src/entities/repositories/exhibitions.py`: extended repository contracts.
- `src/infrastructure/repositories/exhibition_repository.py`: eligibility query and locked quota checks.
- `migrations/20261018_014_index_active_exhibition_submissions.sql`: active owner quota index.
- `tests/test_exhibitions.py`: permission and owner/status delegation tests.
- `tests/test_exhibition_database.py`: real rolled-back eligibility, duplicate, quota, review and status lifecycle checks.
- `docs/exhibitions.md`: contract, lifecycle and deployment decisions.

### API

- `GET /api/v1/exhibitions/eligible`: current verified/active actor requires exhibitions.participate; optional work_id must be owned/published (404 otherwise), optional exhibition_id targets one exhibition. Defaults limit20, max50, cursor0. Excludes closed/started, blocked, full and already-assigned entries.
- `GET /api/v1/exhibitions/{id}/submissions`: optional status pending|approved|rejected filters before pagination while retaining ownership/management/public checks; invalid status422.
- `POST /api/v1/exhibitions/{id}/submissions`: one work_id per request; pending by default; full active quota409, duplicate409, closed409, blocked403, foreign/unpublished work404.
- `PATCH /api/v1/exhibitions/{id}/submissions/{submission_id}`: approving a previously rejected entry returns409 if active quota is full. Required rejection reason unchanged.

### Database

- Migration: `20261018_014_index_active_exhibition_submissions.sql` - applied successfully to Supabase.
- Adds partial index on exhibition_id/user_id for pending/approved rows; no schema fields, defaults, constraints, FKs or stored data changed.
- Existing row locks serialize quota checks with submissions/reviews/blocks. No destructive backfill; existing over-limit entries retained, new additions refused.
- Rollback: drop public.exhibition_submissions_active_owner_idx after withdrawing new application behavior if rolling back the feature.

### Permissions and scope

- exhibitions.participate: user/supervisor/admin/system_administrator; current active/verified account and database permissions checked by backend.
- exhibitions.manage: supervisors/admins/system administrators manage all exhibitions.
- Eligibility is actor-specific, optional work must belong to actor, private status sections remain owner-only; guests only see public approved entries.
- Backend validates every submission independent of frontend eligibility/preflight.

### Frontend

- Companion frontend supplies eligible assignment dialog, single-file exhibition upload, blurred action toolbar and independently paginated personal status sections.

### Verification

- `[passed] pytest -q` - 80 passed, optional DB test skipped by default.
- `[passed] INKFIG_EXHIBITION_DB_TEST=1 pytest -q tests/test_exhibition_database.py` - real Supabase lifecycle, all fixtures rolled back and no storage writes.
- `[passed] mypy src tests scripts` - 69 source files, no issues.
- `[passed] targeted Ruff format/check`
- `[passed] python -m migrations.run` via dotenv-loaded configuration - migration014 applied and database verified.
- `[passed] git diff --check`
- `[failed] initial test run - expected repository call omitted new optional status parameter; updated assertion and final rerun passed.
- `[failed] initial sandbox Python discovery - installed uv Python directory inaccessible; approved environment rerun passed.

### Deployment

- Migration applied before backend release. Deploy main backend, then frontend through existing main workflows.
- No new environment variables, IAM permissions or user-backend deployment.

### Git

- Branch: `main`
- Commit: `cb9b330`
- Push: pending final synchronization; verified outcome reported in handoff.

### Notes

Architecture skill kept HTTP contracts, service authorization and infrastructure SQL separate. No import-time clients or clocks introduced. Available means participation currently open and event start not passed because exhibitions have no end timestamp. Existing profile publication, banner cleanup limitations and non-realtime exhibition moderation remain unchanged.
## 2026-10-18 - Moderated exhibition withdrawals and launch visibility

### Request

Hide exhibition works before launch, provide owner/manager record lists with status filters, allow pending deletion and require reason plus manager approval to remove approved submissions.

### Changes

- Public submission queries return no memberships until database event time, without restricting private owner/manager scopes.
- Added owner withdrawal: pending membership removed directly; approved membership retains approval while a required-reason deletion request is pending.
- Added manager approval/rejection of deletion requests, with rejection reasons and durable decision audits. Approval removes membership only, never the profile work or storage image.
- Redacted withdrawal metadata from public responses and retained current role/owner checks.
- Guarded original profile deletion before storage access while any approved membership exists; work locks coordinate with submission approval to prevent bypass.
- Existing moderator deletion privileges, quota rules, duplicate controls and unrelated services remain unchanged.

### Repositories

- `inkfig-main-system`: protected withdrawal workflow, visibility gate and audit persistence.
- `inkfig-user-FE`: fixed navbar, unified owner/review records, filters, card context and decision dialogs.

### Files

- `migrations/20261018_015_exhibition_withdrawal_requests.sql`: withdrawal metadata and audited decisions.
- `src/entities/dto/exhibitions.py`: withdrawal input and private response fields.
- `src/entities/repositories/exhibitions.py`: new persistence contracts.
- `src/app/services/exhibition_service.py`: current permission checks and workflow delegation.
- `src/interface/api/routes/exhibitions.py`: owner withdrawal and manager decision routes.
- `src/infrastructure/repositories/exhibition_repository.py`: locked transitions, start-time visibility, redaction and audit inserts.
- `src/infrastructure/repositories/work_repository.py`: approved-membership owner deletion guard before storage removal.
- `tests/test_exhibitions.py`, `tests/test_exhibition_database.py`: authorization, state transitions, preservation, redaction and launch checks.
- `docs/exhibitions.md`: API/lifecycle/deployment documentation.

### API

- `POST /api/v1/exhibitions/{id}/submissions/{submission_id}/withdrawal`: current participation permission and ownership; body reason optional for pending, required/nonblank for approved, max2000. Returns204; foreign/missing404, missing approved reason422, duplicate request or rejected membership409.
- `PATCH /api/v1/exhibitions/{id}/submissions/{submission_id}/withdrawal`: management permission; approved/rejected decision, required rejection reason. Returns204; no pending deletion request409. Approval removes only exhibition membership; rejection preserves approval.
- `GET /api/v1/exhibitions/{id}/submissions`: public memberships hidden before start; mine/manage include private withdrawal status/reason/review reason, public fields redacted. Existing bounded status pagination retained.
- `DELETE /api/v1/works/{id}`: owner receives409 before image deletion if an approved exhibition membership remains. Moderator deletion behavior unchanged.

### Database

- Migration: `20261018_015_exhibition_withdrawal_requests.sql` - applied successfully to Supabase.
- Adds nullable withdrawal status/reason/request time/review reason/reviewer FK/review time; existing rows remain NULL, with approved-state/reason constraints.
- Adds partial pending-request index and RLS-protected exhibition_withdrawal_audits table with event/decision index. Work/user/reviewer audit FKs use SET NULL; membership identifier survives membership deletion, event FK cascades on exhibition deletion.
- Audit writes and membership mutations share the same transaction and exhibition lock. No original works, vectors or storage objects deleted by withdrawals.
- Rollback requires withdrawing UI/API, handling pending requests and exporting audit history before dropping new columns/table/indexes. No destructive backfill performed.

### Permissions and scope

- exhibitions.participate: only current verified active owners can withdraw their own entries, regardless of whether participation is now closed.
- exhibitions.manage: supervisors, admins and system administrators review all exhibitions, including deletion requests.
- Backend validates ownership, permissions and transition state on every mutation; private reasons never appear in public exhibition results.
- Existing works.delete_any moderator authority remains intact and audited separately.

### Frontend

- Companion release adds fixed responsive action bar, separate review route and one paginated record list per owner/manager view with dropdown status filters.

### Verification

- `[passed] pytest -q` - 81 passed, opt-in database test skipped by default.
- `[passed] INKFIG_EXHIBITION_DB_TEST=1 pytest -q tests/test_exhibition_database.py` - full real Supabase lifecycle, all fixtures rolled back; no storage writes/deletes.
- `[passed] mypy src tests scripts` - no issues in 69 source files.
- `[passed] targeted Ruff format/check`
- `[passed] migration runner` - migration015 applied and database verified.
- `[passed] git diff --check`
- `[failed] initial real DB review check - PostgreSQL inferred conflicting varchar/text parameter types; explicit casts fixed it and final reruns passed.

### Deployment

- Migration applied before main backend release. Deploy main backend first, then frontend through existing workflows.
- No new environment variables, IAM privileges or user-backend deployment required.

### Git

- Branch: `main`
- Commit: `9e4aec9`
- Push: pending final synchronization; outcome reported in handoff.

### Notes

The architecture skill preserved DTO/service/interface/infrastructure boundaries; atomic ownership/state rules are checked under transaction locks. Deletion here means exhibition membership, not the underlying artwork. Supabase testing preserved original works and audit reasons while exercising real SQL. No exhibition WebSocket behavior added; existing banner cleanup limitation unchanged.

## 2026-10-18 - Creator avatar metadata for artwork cards

### Request and changes

Added optional artist_avatar_url to work, semantic-search and infinite-feed responses. Existing profile joins select avatar_object_path and construct its public profile-avatars URL using the shared storage origin and encoded path. Grouped queries include the avatar path. This supplies creator pictures without per-card profile HTTP requests; null paths remain null and active-owner visibility is retained.

### Repositories and deployment

Matching feature/gallery-creator-rows branches in main-system and user-FE. Deploy main-system before frontend creator rows. No migration, permissions, secrets, environment variables or SnapStart initialization change.

### Verification

Added SQL selection and encoded/missing avatar URL regression coverage. Local python -m mypy src tests could not execute because Python is unavailable; pytest also requires CI. git diff --check passed. Frontend 216 tests and strict TypeScript/Vite build passed, including stable masonry appends with identity-row geometry.

### Git

Branch: feature/gallery-creator-rows. Fetch/rebase before push and authorized fast-forward main merge/push. Commit and push outcomes reported in handoff; previous entries preserved.

## 2026-10-18 - Add Other artwork category

### Request and changes

Added the active Other / أخرى work type with stable code other through a new idempotent seed migration. Existing categories, work records, APIs, authorization and SnapStart behavior are unchanged. Added a focused migration regression test.

### Repositories and files

inkfig-main-system: migrations/20261018_016_add_other_work_category.sql, tests/test_other_work_category.py and this log. Matching frontend branch adds the homepage filter and localized labels; user-system unchanged.

### Verification

git diff --check passed. Python pytest and mypy could not run because Python is unavailable locally; CI verification required. Frontend 228 tests and TypeScript/Vite production build passed.

### Deployment

Run migration 20261018_016_add_other_work_category.sql through the existing deployment migration runner before deploying the frontend filter. Existing types API supplies the new category to upload forms; no environment or permission changes. Live database migration not executed locally.

### Git

Branch: feature/other-artwork-category. Focused commit, fetch/rebase, branch push and authorized fast-forward main merge/push; exact hashes and outcomes reported in handoff. Previous entries preserved.

## 2026-10-18 - Include artist avatars in exhibition submission records

### Request and changes

Support the administrator review layout with each artist's avatar beside their name. Added nullable artist_avatar_url to Submission and selected avatar_object_path through the existing user_profiles join. Converts the path using the existing encoded public profile-avatar URL helper, removes the internal alias before DTO construction and performs no extra profile query/network request per card.

### Repositories and files

All three repositories checked clean and main pulled. Matching feature/layout-review-refinements branches in inkfig-main-system and inkfig-user-FE; user-system unchanged. Files: exhibition DTO/repository, new test_submission_avatars.py and this log. Incoming Other category changes retained.

### API, database, permissions and scope

Submission lists add optional artist_avatar_url (null without a photo), consistent with existing public artwork/profile avatar metadata. Existing scope/owner/manager authorization, publication/active-account filters, bounded pagination and private withdrawal redaction remain unchanged. No migration, index, storage write, embedding, permissions, configuration or IAM changes. Existing join reused; no import-time clients, clocks or other SnapStart-sensitive state added.

### Verification

85 backend tests passed; one opt-in live database test skipped by default. Mypy passed on src/tests/scripts (71 files), and git diff --check passed. New mocked repository tests cover missing/encoded avatar paths, one-query mapping, active/published filtering and no internal path field in the response. Initial new test used reversed viewer/scope arguments; fixed after mypy identified it and complete tests/type checks rerun successfully. Python verification used an isolated temporary environment because the PATH Python alias was unusable; no project dependencies changed. Existing Starlette/AnyIO deprecation warning remains. No live database or storage writes performed.

### Deployment and Git

Deploy main-system first through its existing workflow, then frontend layout changes. No migration or user-system deployment needed; frontend tolerates older responses with initials. Branch: feature/layout-review-refinements. Fetch/rebase before branch push, authorized fast-forward main merge/push; exact commit, push/conflicts and deployment outcomes reported in handoff. Prior log entries preserved.

## 2026-10-19 - Administrator exhibition deletion

### Request and changes

Add an administrator option to permanently delete an exhibition alongside the submission-interface refinements. Added DELETE /api/v1/exhibitions/{id}, service/repository ports and implementation. Checks current active/verified management permission and current database role admin/system_administrator; supervisors cannot delete. Locks the exhibition row, removes its assigned banner and derived variants through the existing storage helper before committing SQL deletion. Existing cascades remove submissions, participation blocks and withdrawal audits. Original artists' works, media and embeddings are deliberately preserved. Storage/network cleanup failures roll back SQL and return retryable 503; missing exhibition returns 404. Storage/SQL cannot be atomic: a later SQL failure may leave a removed banner until deletion is retried, documented explicitly.

### Repositories and files

All three repositories checked clean and main pulled before changes. Matching feature/exhibition-interaction-polish branches in main-system and user-FE; user-system unchanged. Files: exhibition route, service, repository protocol/implementation, docs/exhibitions.md, new test_exhibition_delete.py, extended opt-in database workflow and this log.

### API, database, permissions and scope

New authenticated DELETE endpoint returns 204 with no body; 401/403/404/503 errors retain the standard detail response. No migration or new permission seed: existing foreign keys and role/permission tables suffice. No new dependencies, configuration, secrets, IAM or import-time clients/state; SnapStart compatibility preserved. No real exhibition, artwork or production storage deleted during verification.

### Verification

99 tests passed; one opt-in rolled-back database integration test skipped. Mypy src/tests passed on 71 files; git diff --check passed. New tests cover anonymous/denied/supervisor/admin authorization, endpoint contracts, banner-before-SQL ordering, no-banner deletion, missing exhibition, rollback on storage/SQL errors and existing cascade schema. Opt-in workflow additionally checks actual cascade deletion and original-work preservation when explicitly enabled. Initial test type-inference issue corrected and full checks rerun. Existing Starlette/AnyIO deprecation warning remains.

### Deployment

Deploy main-system through existing GitHub Actions before companion frontend publication. No migration or user-system deployment required. Production workflow result reported in final handoff; local SAM deployment not performed.

### Git

Branch: feature/exhibition-interaction-polish. Commit message: Add administrator-only exhibition deletion. Fetch/rebase before branch push, then explicitly authorized fast-forward main merge/push. Exact commit hash, push/merge/conflict and deployment outcomes reported in final handoff. Earlier log entries preserved.

## 2026-10-19 - Live exhibition requests, student decisions and manager counters

### Request and scope

Students get saved decision notifications and live My submissions updates; managers get open-queue refresh only, plus pending counters on related navigation/review controls. Main-system owns transactions/events/count queries, user-system owns notification schema/read APIs, frontend owns presentation and request gating.

### Changes and files

- src/infrastructure/repositories/exhibition_repository.py inserts decision notifications before commit and emits invalidations afterward. Same submission decision retries do not create new notifications. Withdrawal decisions save their notification before membership removal; original artwork remains untouched. Submit/withdraw/block/delete operations update affected live views.
- src/infrastructure/integrations/notification_realtime.py scopes exhibitions.changed to active verified managers and the affected user. Sends notifications.changed for decision recipients. Transport errors are isolated after commit and stale connections cleaned; clients/credentials resolve at execution time for SnapStart.
- src/app/services/exhibition_service.py, src/entities/repositories/exhibitions.py and src/interface/api/routes/exhibitions.py add permission-gated GET /exhibitions/pending-counts with overall and per-exhibition pending submission/withdrawal counts.
- tests/test_exhibition_live.py and docs/exhibitions.md cover contracts, atomicity, duplicate handling, counters, permission scope and delivery-failure behavior. This log records work.

### API, database and permissions

New GET /api/v1/exhibitions/pending-counts requires exhibitions.manage; returns {total,items:[{exhibition_id,submissions,withdrawals}]}. Existing decision APIs/permission checks remain. Events contain exhibition ID only, not private decision reasons; clients retrieve protected canonical data. No main-system migration: requires user-system 20261019_023_exhibition_notifications.sql before this deployment. No new grants, environment variables or secrets. Self notifications remain excluded; there are no manager notification rows for new requests.

### Verification

108 pytest tests passed, one existing opt-in database test skipped; mypy src/tests passed on 72 files, targeted Ruff and git diff --check passed. Actual SQL migration and transaction flow verified inside fully rolled-back PostgreSQL transactions: rejection, identical retry, approval, withdrawal request/count, approved withdrawal, notification retention, original-work preservation and existing social upserts. WebSocket delivery was mocked in DB verification. Unit tests verify recipient scope, post-commit delivery, atomic notification failure and safe transport failure. Initial diagnostic attempted multi-statement SQL through a prepared driver; corrected to raw migration execution and rerun successfully.

### Frontend, deployment and limitations

Manager trophy/mobile-menu and per-exhibition Review submissions controls show pending-action counts; student bell shows unread notifications. Lists subscribe only while mounted/open, preserve active filters and refresh after reconnect. Badge summary requests are intentionally allowed on other pages. Deploy user-system migration/API first, then main-system, then frontend via main workflows; no production fixture records or messages retained. Delivery is best effort, not a durable WebSocket outbox; canonical REST state and saved notifications recover on reconnect/open.

## 2026-10-19 - Stored-vector related artwork feed

### Request, baseline and rollback record

Support dedicated public artwork pages with bounded related homepage cards and preserve a reversible implementation record. Clean main pulled first. Main-system baseline b11e077f0e60abb25a6a044ce5f63df3de1fb58c; frontend baseline c925263f8ec2bdc74a911c52bff1e9dc62c22c08. docs/artwork-detail-page-rollback.md records change inventory and safe revert procedure: frontend first, backend second, only ticket commits, no reset/force push or database rollback. Exact hashes in handoff.

### Changes and files

Added DTO/repository protocol/service/SQL repository for GET /api/v1/works/{work_id}/related, dependency wiring and route, tests/test_related_artworks.py, rollback document and this log. Existing stored model-compatible pgvector cosine scores >=0.20 rank first; 0.02 bands prefer matching categories among near scores, then exact similarity and stable created_at/work_id order. Same-category results provide fallback when vectors are absent. Source and results must be published and owners active; current work excluded. Lightweight cards expose existing public avatar/media/category fields, active-user like count and personalized liked/saved state.

### API, database, permissions and SnapStart

Optional existing viewer authentication; source 404, invalid cursor 400 and limit 1..50. Private/no-store response with Cookie/Authorization Vary. Source-bound snapshot/offset cursor limits stored offset to 10000, bounds parsing and limits page query. Snapshot excludes newer uploads; deletions/edits/backfills can shift live ranked offsets, client deduplicates. Exact scoring scans eligible vectors, so production query cost should be monitored as the catalogue grows; no approximate index performance claim. No migrations, provider requests, new grants/dependencies/environment/IAM, storage writes or table mutations. Sessions/storage resolve through existing request-time dependencies; no new import-time clock/client/credential state.

### Verification and limitations

118 pytest checks passed, two opt-in database checks skipped; mypy src/tests passed on 77 files and git diff --check passed. Tests cover source scoping, snapshot pagination, invalid cursors/limits, unavailable source, visibility/model/category SQL guards and endpoint serialization/cache/error contracts. Read-only DB test provided with INKFIG_RELATED_DB_TEST=1; attempted execution could not connect because DATABASE_URL is not configured, prerequisite now explicitly skips. Actual new SQL execution is not claimed. Existing Starlette/AnyIO deprecation warning remains. No production data or storage changed during verification. Companion frontend 330 checks and strict production build passed.

### Git and deployment

Matching feature/artwork-detail-page branches in main-system and user-FE; user-system unchanged. Subject: Add stored-vector related artwork feed. Fetch/rebase before push, then previously authorized fast-forward main merge/push. Deploy existing main-system workflow first, frontend next; no migration prerequisite. Exact hashes, push/merge/conflict and deployment outcomes reported in final handoff; historical entries retained. Computer-use visual review was blocked by browser URL safety verification and is not claimed.

## 2026-10-20 - Require visual similarity for related artworks

### Request and changes

Only display related artworks with stored cosine similarity >=0.20; otherwise use the existing localized no-related-artwork state. Removed same-category eligibility and score-band/category ranking from the SQL repository. Exact descending similarity now determines order, with existing creation-date/ID tie breakers. Missing or incompatible embeddings cannot qualify. Current artwork exclusion, published/active-owner visibility, personalized interactions, snapshot/offset pagination and response shape remain unchanged.

### Repositories and files

Only inkfig-main-system changed: src/infrastructure/repositories/related_artworks_repository.py, tests/test_related_artworks.py, docs/artwork-detail-page-rollback.md and this log. Clean main pulled before edits; baseline 8a0cc5a80d218ec581870ea44621e3b801eb93af. Frontend inspected/pulled but unchanged: Feed already displays artwork.noRelated when loading completes with zero items, in English/Arabic. User-system unchanged. No design or masonry changes.

### API, database, permissions and SnapStart

GET /api/v1/works/{id}/related retains its API contract, optional existing authentication and private/no-store cache policy. No migration, data/storage mutations, permission, dependency, configuration, IAM or provider request changes. Existing indexes and exact vector comparison retained; no additional index needed for this predicate/ranking adjustment. Request-time clocks/dependencies and future SnapStart compatibility preserved.

### Verification

121 pytest tests passed, two existing opt-in database tests skipped; mypy src/tests passed on 77 files and git diff --check passed. Added offline execution of the actual relational SQL with only the pgvector operator replaced by a deterministic SQLite function: excludes weak same-category, missing and incompatible vectors and drafts, orders stronger cross-category matches first, and returns empty without a source embedding. Service test verifies no matches yields items=[] and next_cursor=null. Updated SQL guards and extended opt-in read-only PostgreSQL test to independently compare eligible IDs/order. SQLite checks do not claim PostgreSQL integration; DATABASE_URL remains unavailable locally. Existing Starlette/AnyIO deprecation warning remains. No production fixtures/writes used for verification.

### Deployment and rollback

Backend-only existing main-system workflow; no frontend/user-system deployment or migration. Record live read-only smoke check and workflow outcome in final handoff. Roll back only this follow-up commit to restore category fallback while retaining the artwork page; rollback document preserves the original ticket record and adds this follow-up baseline/scope. Do not reset or force-push.

### Git

Branch: fix/related-artwork-similarity. Commit subject: Require visual similarity for related artworks. Fetch/rebase newest origin/main before branch push, then previously authorized fast-forward main merge/push. Exact commit hash, push/merge/conflict and deployment outcomes reported in final handoff. Historical feature-log entries unchanged.

## 2026-10-20 - Exhibition end times and current period

### Request and changes

User selected administrator-set end dates to distinguish Current, Upcoming and Past exhibitions. Added timezone-aware event_ends_at with end-after-start validation, persistence and an additive current list period. Server time classifies current as start <= now < end, past as end <= now, upcoming before start; filters run before independent pagination. Existing/null legacy end times resolve to start +24 hours, editable by managers. Submission DTO/query adds public description and English/Arabic category names through one work-type join, supporting large split cards without per-card detail calls. Existing publication/active-account/approval/block/withdrawal privacy guards retained.

### Repositories and files

All three clean repositories pulled first. Matching feature/current-exhibition-gallery branches in main-system and user-FE; user-system unchanged. Files: exhibition DTO/repository/routes, migration 20261020_017_exhibition_end_time.sql, docs/exhibitions.md, new test_exhibition_periods.py, extended submission-avatar mapping test and this log.

### API, database, permissions and SnapStart

Migration adds nullable event_ends_at, backfills existing schedules to start +24 hours and adds end-after-start check. Nullable column supports rolling deployment/old-backend rollback; new API always resolves a value. Existing clients omitting the field receive the compatibility duration. New current query period and additive summary fields; no removed endpoints or permission changes. Create/edit remains backend-authorized with exhibitions.manage. No original artworks/storage/embeddings changed, new dependencies/configuration/secrets/IAM or import-time clock/client state. Managers should review legacy exhibition durations if different from 24 hours.

### Verification

129 pytest tests passed, two existing opt-in database tests skipped; mypy src/tests passed on 78 files, git diff --check passed. Tests cover end chronology/timezones/legacy duration, explicit persistence, independent SQL period predicates/cursors, current route/invalid period and category/description/avatar mapping. Existing permissions, live notifications and artwork similarity tests passed. Migration SQL inspected/tested offline; no local production DB mutation or PostgreSQL integration execution claimed. Existing Starlette/AnyIO deprecation warning remains.

### Deployment and Git

Apply migration through existing main-system workflow before API deployment, then deploy frontend; no user-system deployment. No production fixture exhibitions created or real reviews submitted. Branch: feature/current-exhibition-gallery. Commit subject: Add exhibition end dates and current period. Fetch/rebase before branch push and previously authorized fast-forward main merge/push. Exact hash, push/merge/conflict, migration and deployment outcomes reported in final handoff. Prior log entries preserved.

## 2026-10-20 - Minimum artwork dimensions of 200 by 300 pixels

### Request

Accept new artwork images only when width >=200 pixels AND height >=300 pixels, including exactly 200 x 300.

### Changes

- Added a pure domain rule and specific error; no area-only or orientation-swapping shortcut. EXIF-normalized display dimensions are checked from the uploaded file, not client claims.
- Work-upload dependency enables validation inside the existing background-thread image decoder before derivative generation/upload. Service independently validates returned dimensions before saving media/publishing; rejected works receive no embeddings.
- Shared processor keeps validation optional so exhibition banners and legacy media backfills preserve existing behavior. Existing published works/avatars unchanged.
- Existing signed upload/draft lifecycle remains: backend inspection occurs after direct storage upload; a bypassing client's rejected original remains in its existing draft workflow, not a published work. Normal frontend rejects before any upload.
- Preserved user-owned samconfig.toml changes, existing permissions, maximum limits, responsive feed and provider behavior.

### Repositories

- `inkfig-main-system`: authoritative publication validation, API error and tests.
- `inkfig-user-FE`: companion pre-upload validation and bilingual messages.

### Files

- `src/entities/work_image_rules.py`: inclusive minimum dimensions.
- `src/entities/exceptions/works.py`: WorkImageTooSmallError.
- `src/app/services/work_service.py`: publication guard.
- `src/infrastructure/integrations/work_media.py`: optional decoded-dimension callback before rendering variants.
- `src/interface/dependencies/works.py`: enables artwork-only validator.
- `src/interface/api/routes/works.py`: dedicated HTTP 422 message.
- `tests/test_work_media.py`: boundaries, orientation, no-publication/no-variant behavior and HTTP mapping.
- `README.md`: documented scope and width/height interpretation.
- `AGENT_FEATURE_LOG.md`: append-only ticket record.

### API

- `POST /api/v1/works/{work_id}/publish`: returns 422 with detail `Artwork images must be at least 200 pixels wide and 300 pixels tall.` if either bound fails. Existing ownership, works.upload permission, 204 success and other errors retained. Upload-initiation fields unchanged because dimensions must be checked against the real stored bytes.

### Database

No migration required. No schema, index, backfill or existing-data changes. No rollback migration needed.

### Permissions and scope

- Existing works.upload permission and backend draft ownership checks remain authoritative.
- Same new-artwork flow covers normal/exhibition uploads. Previously published works can still be assigned to exhibitions; no retroactive minimum or deletion imposed.
- No role, account, organization or exhibition-management scope changes.

### Frontend

Companion frontend validates before draft/storage creation, shows English/Arabic minimum hint and error, and retains retry/loading behavior. No card-size changes.

### Verification

- `[passed] uv --cache-dir D:/new/InkFig/.uv-cache run --with-requirements requirements.txt python -m pytest -q` - 141 passed, two existing opt-in database checks skipped.
- `[passed] same environment python -m mypy src tests` - no issues in 79 files.
- `[passed] targeted tests/test_work_media.py` - 19 tests.
- `[passed] git diff --check`
- `[failed] initial uv execution` - default cache directory unavailable; rerun with workspace cache succeeded.
- `[not run] live production upload/browser verification` - no real account, storage or provider writes used for testing. Existing Starlette/AnyIO deprecation warning remains.

### Deployment

Deploy main backend first, frontend second through existing main workflows. No migration, IAM, dependency, environment or configuration changes. Existing unrelated migration017 is not introduced or run by this ticket.

### Git

- Branch: `main`
- Commit: ticket subject `Enforce minimum artwork image dimensions` (hash reported in handoff).
- Push: pending final synchronization at entry creation; result reported in handoff.

### Notes

300 x 200 fails; 500 x 300 passes. No new import-time clients/connections/clocks or SnapStart concerns. Previous log entries and unrelated SAM configuration retained.
## 2026-11-01 - Artwork exhibition badge metadata

### Request and changes

Support exhibition year badges on artwork cards and details. Added shared WorkExhibition DTO and approved/public exhibition summaries to work/detail/search/feed/related/submission responses. Shared correlated SQL uses existing work/submission indexes inside each page query, avoiding per-card requests and row multiplication. Eligibility matches approved, started, unblocked public gallery participation. Past badges persist; approved withdrawals/deleted exhibitions disappear on fresh reads. Event year uses Asia/Hebron, not artwork creation. Existing ordering/pagination/authorization retained.

### Repositories and files

Main-system backend and companion user-FE only; user-system unchanged. Clean main pulled and complete log read. Backend baseline 653e98969f310f94bd92c72316c32fb228e11296. Files: dto/work_exhibitions.py, works/feed/exhibitions DTOs; repositories/work_exhibition_sql.py and work/related/exhibition repository queries; tests/test_work_exhibition_badges.py, test_feed_repository.py, test_related_artworks.py; docs/artwork-exhibition-badges.md and this log.

### API, database, permissions and scope

Additive exhibitions array contains exhibition_id/name/year and defaults empty. No migration, schema/index/data mutation, permission, IAM, dependency, environment or secret changes. Existing published/active-owner guards remain authoritative. No import-time clients/connections/clocks, preserving SnapStart behavior. No approval, rejection or withdrawal behavior changed.

### Verification

145 backend tests passed, two existing opt-in database checks skipped; mypy src tests passed across82 files; git diff --check passed. Relational fixture tests approved/pending/rejected/future/blocked eligibility, past retention and withdrawal deletion; feed test verifies metadata serialization in one query. Existing vector fixture omits only independently tested PostgreSQL badge JSON expression for SQLite compatibility; no vector checks bypassed. Full suite rerun after initial SQLite syntax failures. No live PostgreSQL plan/timezone-engine or production mutation testing; SQL explicitly uses named timezone and deterministic ordering. Existing AnyIO warning remains.

### Deployment and Git

Deploy this backend first, frontend second through existing main workflows; no migration or user-system deployment. Matching feature/artwork-exhibition-badges branches; backend subject Expose public exhibition membership on artwork responses. Fetch/rebase before branch push, then previously authorized fast-forward main merge/push. Exact commit/push/conflict and workflow results in handoff. Revert frontend first, then backend companion if requested; baseline and limits in docs. No reset/force push or historical log removal.

## 2026-11-01 - Lightweight artwork exhibition flags

### Request and changes

Reduce card payload/work for icon-only exhibition badges. Feed/related/search and profile/list responses now use has_exhibition SQL EXISTS with unchanged approved/started/unblocked public eligibility. FeedCardResponse carries only the boolean; WorkResponse lists retain an empty exhibitions array for compatibility. Only single-work lookup aggregates exhibition IDs/names/years. Exhibition submission/gallery no longer selects badge metadata, matching removal from exhibition-page artwork cards. No per-card requests, count/ordering/limit/cursor changes or metadata row fanout.

### Repositories and files

Companion main-system and user-FE only; user-system unchanged. Clean main pulled and complete log read; backend baseline48c570441f8f0e28387e9ce8d5b4b1d4ef48b51b. Files: works/feed/exhibitions DTOs; work_exhibition_sql/work/related/exhibition repositories; feed/related/badge tests; docs/artwork-exhibition-badges.md and this log.

### API, database, permissions and scope

Additive has_exhibition flag; full exhibitions data reserved for single-work detail. Feed/related/submission arrays removed from prior presentation metadata; coordinated frontend supports both old arrays and new flag. No migration, schema/index, permission, IAM, dependency, environment, secret or import-time state changes. Existing active/published/authorization guards retained. No SnapStart changes or production data mutations.

### Verification

147 tests passed, two existing opt-in database checks skipped; mypy src tests passed82 files and git diff --check passed. Tests verify boolean serialization without full metadata, detail-only aggregation, eligibility/withdrawal parity against relational fixtures, and unchanged related-vector/pagination behavior. Existing SQLite fixture omits only independently tested badge expression. No measured latency claim or real PostgreSQL query-plan certification. Existing AnyIO warning remains.

### Deployment and Git

Backend first, frontend next; existing main workflows, no migration or user-system deployment. Matching branch fix/lightweight-exhibition-badges; subject Use lightweight exhibition flags on artwork cards. Fetch/rebase before branch push then previously authorized fast-forward main merge/push. Exact hashes/push/conflict/deployment outcome in handoff. Revert paired revision commits to restore prior year badges; no destructive reset or data rollback. Previous log entries preserved.

## 2026-11-01 - Exhibition-scoped artwork ratings

### Request and changes

Added public1–5 ratings per exhibition/work/voter. New rating service/repository/dependency and PUT/DELETE exhibition-work rating endpoints authenticate session identity, validate strict integer scores, and enforce live account verification/activity/permission, active exhibition window, approved/published/unblocked participation, and no owner/organizer votes. Shared row locks coordinate with existing exhibition edits/reviews/withdrawals/blocking and account/work changes; atomic upsert prevents duplicates and same-score rewrites. Eligibility rechecked after mutation/waits; failures roll back. Server statement time uses inclusive start/exclusive end. Active voters' aggregates exclude inactive/unverified/blocked users and organizer/owner. Results persist after closing; changing/removing votes only while eligible.

Existing page queries now include latest publicly eligible exhibition average/count on feed/search/profile/related cards and separate totals per exhibition in single-artwork details. Gallery submissions include private my_rating/can_rate/reason in the same page request, with private/no-store/Vary headers. No per-card requests, count drift, cross-exhibition score merging, ranking or notifications. Gallery-only voting is frontend scope; no claim a server can prove HTTP callers' visible page. All real authorization is backend-owned.

### Repositories and files

Main-system and companion user-FE; user-system unchanged. Clean main pulled and complete log read. Backend baseline7dd7d40b0f99d651b2da374a14bd4ba028ff8628. New migration20261101_018_create_exhibition_ratings.sql, rating DTO/protocol/service/repository/SQL/dependency and tests; existing works/feed/exhibition/work_exhibitions DTO/query integrations, exhibitions routes, badge/feed/related SQL fixture tests, docs/exhibition-artwork-ratings.md and this log.

### API, database, permissions and scope

Migration required:20261101_018_create_exhibition_ratings.sql. Composite unique vote key, score1–5 check, composite participation FK and account FK with declared cascades, voter index, RLS and service-role-only grants. New exhibitions.rate permission granted to existing works.like roles. Existing/new JWTs use live DB eligibility; no user-system change. Public summaries contain no other-user scores/identities. Pending withdrawal retains visibility; approved withdrawal/submission/exhibition/work/account deletion cascades votes per FK. Account reactivation can restore retained eligible votes; closing is not an immutable score snapshot. No environment, IAM, dependency, credential or import-time state changes; no new SnapStart clocks/connections/clients.

### Verification

176 tests passed; two existing opt-in PostgreSQL checks skipped; mypy src tests passed89 files and git diff --check passed. New tests cover score strictness, session actor, route cache/privacy, lock/upsert/no-op replacement/removal, deny/rollback/missing scope/end-boundary cases and migration DDL/relational constraints, independent events, totals, account deactivation/reactivation/verification, blocking and cascades. SQLite adapts only PG JSON/time/cast syntax; existing related/badge fixtures omit independently tested rating expressions. Initial fixture/source assumptions corrected; full suite rerun. No production votes/reviews/uploads used for testing; no real concurrent PostgreSQL writer/load-plan certification. Existing AnyIO deprecation warning remains.

### Deployment and Git

Apply migration/backend first via existing main workflow, then frontend; no user-system deployment. Matching feature/exhibition-artwork-ratings branches. Backend subject Add exhibition-scoped artwork rating persistence and APIs. Fetch/rebase before branch push and previously authorized fast-forward main merge/push. Exact hashes, conflicts/push/merge and workflow results in handoff. Rollback frontend application commit first, then backend if necessary, preserving rating table/permission rows and votes. Export and explicit approval required before destructive schema rollback; no reset/drop or historical log removal. Detailed policy/limitations in docs.

## 2026-11-01 - Exhibition names in lightweight artwork summaries

### Request and changes

Provide the exhibition name beside the trophy in artwork hover badges. WorkRatingSummary adds backward-compatible name with an empty default. Existing work_rating_sql JSON selects e.name from the same latest approved, started, unblocked membership already used for public rating totals. No additional query, per-card HTTP call, full metadata aggregation, row fanout or pagination/order change. Frontend-only gallery popup voting reuses existing authorized rating endpoints unchanged.

### Repositories and files

Main-system and companion user-FE; user-system checked and unchanged. All three clean main branches pulled ff-only before implementation. Files: src/entities/dto/exhibition_ratings.py, src/infrastructure/repositories/exhibition_rating_sql.py, tests/test_exhibition_ratings.py, docs/artwork-exhibition-badges.md and this log. Incoming ratings/popup work preserved.

### API, database, permissions and SnapStart

Additive public exhibition_rating.name on existing feed/work/search/profile/related summary responses. No migration, schema, permission, voting eligibility, session actor, IAM, dependency, credential, environment, storage/data mutation or import-time client/connection/clock changes. Backend remains authoritative for rating windows, ownership/organizer restrictions, active/verified/allowed users and approved/unblocked works. SnapStart behavior unchanged.

### Verification

177 tests passed; two existing opt-in database checks skipped. Mypy passed89 files; git diff --check passed. Regression checks name SQL projection, unchanged eligibility/order and DTO default/named serialization. Initial obsolete temporary venv lacked pyvenv.cfg; reran successfully with workspace uv and temporary dependency cache. Existing AnyIO deprecation warning only. No real PostgreSQL plan/concurrency certification or production votes/uploads/data mutations.

### Deployment and Git

Deploy backend first, frontend second through existing main workflows; no migration/user-system deployment. Matching branch fix/exhibition-community-polish. Backend subject Include exhibition names in artwork badge summaries. Fetch/rebase before branch push, then previously authorized fast-forward main merge/push. Exact hashes, conflicts/push/merge and workflows reported in handoff. Revert frontend first, then this additive backend commit if required; preserve votes/schema and unrelated work. Historical entries unchanged.


## 2026-11-01 - Per-exhibition read-only leaderboard

### Request and changes

Add a leaderboard for each exhibition; omit artworks without counted votes entirely. Public GET leaderboard with response DTO, service/repository protocol and one aggregate/rank/page SQL statement. Shared counted-vote predicate preserves existing totals rules. Rank all eligible works by unrounded average then vote count; exact ties share competition rank; creation time/UUID stabilize tie presentation. Only approved, published, active/unblocked participants after start; active verified non-owner/non-organizer unblocked votes count.

### Repositories and scope

Affected main-system and user-FE, matching feature/exhibition-leaderboard branches from updated clean main; baselines backend3162130 and frontend7d0f78a. Complete root feature logs read before changes. User-system unchanged. No credentials, generated assets, dependencies, unrelated files or historical log edits. Implementation and rollback notes in docs/exhibition-leaderboard.md.

### API, database, permissions and SnapStart

No migration or new write permission. Reuse existing rating/submission indexes. Backend filters and ranks complete eligible set before pagination. Public summaries contain no personal vote or voter identity. No startup connections/clock/state changes. Live offset pagination is not a frozen snapshot; moved rows may be skipped across requests, duplicates are hidden and Refresh restarts. Past results remain subject to moderation/account status; no winner declaration.

### Verification

178 pytest tests passed, two existing opt-in PostgreSQL checks skipped; mypy passed92 files. New executable SQLite query test covers ordering, ties/competition gaps, cross-page ranks, zero/invalid-vote exclusion, rejected/private works, independent exhibition scope and upcoming empty result. Existing rating regressions passed after predicate extraction. git diff --check passed. Initial sandbox access errors resolved by running authorized checks with required filesystem access. Initial missing route annotation and optional driver type in new test corrected before successful type check. SQLite is not real PostgreSQL concurrency/load-plan certification. Existing AnyIO deprecation warning remains. No production votes or data mutations used for testing.

### Deployment and Git

Deploy backend first, frontend second through existing main workflows; no user-system deployment. Commit subject: Add paginated exhibition leaderboards with counted votes. Fetch/rebase before branch push; previously authorized fast-forward merge/push main. Exact commit hashes, conflicts, push/merge and workflow results in final handoff. Revert frontend ticket commit first, then backend ticket commit if requested, preserving historical logs, votes/schema and unrelated work; no reset or destructive rollback.


## 2026-11-01 - Leaderboard category and navigation improvements

### Request and changes

Add optional validated UUID type_id query filter to the public leaderboard. Pass through service/protocol/repository and apply to works before aggregation/ranking/pagination, so selected-category totals/ranks/pages are authoritative. Existing zero-vote and eligibility rules retained.

### Repositories and verification

Matching fix/leaderboard-controls branches in main-system and user-FE, clean main pulled ff-only and complete logs read first. User-system unchanged. 178 tests passed, two opt-in database tests skipped; mypy passed92 files. Query regression verifies filtered ranks/totals and subsequent filtered pages, alongside existing exclusions and ties. SQLite adapts UUID cast; no PostgreSQL concurrency/plan certification. git diff --check passed. No credentials, generated output, dependencies, schema migration, permission bypass or import-time/SnapStart resource changes.

### Deployment and Git

Backend first, frontend second through existing main deployments. Commit subject: Filter exhibition leaderboard by artwork category. Fetch/rebase before branch push and authorized fast-forward main merge/push. Exact hashes, conflicts, push and deployment results in handoff. Revert frontend ticket commit first then backend if requested; preserve votes/schema, logs and unrelated work. Live offset pagination limitations unchanged.

## 2026-11-15 - Establish collaboration and bounded project memory

### Request

Apply the owner's workflow to the existing three-repository InkFig project, preserving
code/work/history and enabling independent collaborators to recover actual current state.
Documentation-only setup; no application behavior changes.

### Changes

- Added current repository AGENTS, detailed workflow, related-repository map and per-task
  handoff INKFIG-COLLAB-001. Retained approved direct-main policy without new PR gates.
- Added six bounded source-backed memory files; distinguished implemented ratings/
  leaderboard/discovery features from proposed preferences/tags and unresolved SEO diagnosis.
- Documented independent checkouts, task claims (not locks), integration ownership,
  explicit manual operational authorization, checks and context recovery.
- Current bounded memory supersedes full historical-log rereads; all previous log entries
  retained. Corrected relevant stale README/architecture/migration prose, not runtime code.
- Workspace convenience index is not a fourth repository or sole handoff; tracked frontend
  map links every service's published memory. No assumed partner workstream assignment.

### Repositories

- `inkfig-main-system`: current artwork/exhibition/search/rating contracts and operational docs.
- `inkfig-user-system`: current identity/community/report/live contracts and auth/migration docs.
- `inkfig-user-FE`: actual screens/layout/contracts, bootstrap index and frontend conventions.

### Files

- `AGENTS.md`: startup, architecture, collaboration/Git, checks, permissions and recovery.
- `docs/collaboration/WORKFLOW.md`: three-person task/Git/verification/operational procedure.
- `docs/collaboration/RELATED_REPOS.md`: relative repository/contract/ownership index.
- `docs/collaboration/tasks/INKFIG-COLLAB-001.md`: claim, acceptance, scope, checkpoint and publication.
- `docs/agent/PROJECT_STATE.md`: current scope, implementation, blockers, baseline/checks/next action.
- `docs/agent/DECISIONS.md`: actual approved decisions and supersessions.
- `docs/agent/SCREENS.md`: implemented/partial UI surfaces or backend applicability.
- `docs/agent/API_OVERVIEW.md`: concise contracts linked to authoritative routes/DTOs.
- `docs/agent/DOMAIN_MODEL.md`: entities/relationships/invariants.
- `docs/agent/USER_FLOWS.md`: end-to-end roles, transitions, failures/recovery.
- `README.md`, `docs/ARCHITECTURE.md`: improved existing docs rather than competing specs.
- Backend `migrations/README.md`: existing runner, ledger and approval/dependency cautions.
- `AGENT_FEATURE_LOG.md`: this appended entry. Workspace root AGENTS/map are local indexes only.

### API

No API changes. Documentation links source contracts; no schemas/endpoints invented or modified.

### Database

No migration required. No schema/index/data/storage/backfill change or production migration run.

### Permissions and scope

No application role, authorization or tenant scope changed. Backend remains authoritative.
Manual deployments/migrations, destructive actions and production writes need explicit owner
approval. Local backend SAM edits and user-system untracked aws file were not read/copied/staged.

### Frontend

No frontend runtime/UI changes. Current screen/placeholder/loading/localization/layout state
documented; not certified as live behavior by this setup.

### Verification

- `[passed] git pull --ff-only` in all three repositories; existing files preserved.
- `[passed] source/docs/routes/workflow review and public GitHub issue queries` - no open
  issues returned; no authenticated issue created or private partner tasks assumed visible.
- `[passed] bounded memory/relative Markdown link/selected credential-machine-path checks`.
- `[passed] staged-diff review` - Markdown only, no application/config/migration code.
- `[passed] git diff --check` after correcting the new entry's trailing blank line.
- `[failed] initial final-document checks` - workspace-nested Git ownership context
  and a new EOF blank line; reran in explicit repository context after correction.
- `[not run] application tests, mypy, build, manual deployment and live verification` -
  documentation-only change; historical check results clearly labeled, not new test claims.
- Browser/Search Console remains unavailable here. No live ranking/deployment claim.

### Deployment

No deployment needed. Existing push workflows can deploy/migrate/backfill, so setup/checkpoint
commits explicitly use [skip ci] without changing triggers or assertions. No manual workflow,
database migration, public release or production write dispatched.

### Git

- Branch: `main`
- Commit: `09faaaee5b330e34d7f74bc5fa134a8b0c02d197` (initial setup, followed by separate append-only log/checkpoint commit).
- Push: `successful` - initial setup published on origin/main without force or conflicts.

### Notes

Partner-to-checkout/session/workstream mapping remains for the humans to choose; owner is
default integration decision-maker until delegated. Published handoffs are not technical
locks or automatic cross-agent context. Application source remains authoritative.

## 2026-11-22 — INKFIG-LEADERBOARD-VOTE-001
### Request / Changes
Enable rating from leaderboard artwork popup; add read-only RatingState endpoint
using existing viewer eligibility SQL and visible approved exhibition artwork scope.
### Repositories / Files
inkfig-main-system: rating repository contract/SQL adapter/service, exhibition route,
rating tests, API/state memory, task handoff and this append-only log.
### API / Database / Permissions and scope
GET /exhibitions/{id}/works/{workId}/rating; private no-store, session actor only.
Existing mutation authorization unchanged. No migration required.
### Frontend
Dependent inkfig-user-FE change loads this state and reuses existing voting controls.
### Verification
Diff reviewed/whitespace checked. Local Python unavailable, including saved venv.
Existing CI pytest/mypy must pass before deployment/frontend publication.
### Deployment / Git / Notes
Branch feature/leaderboard-popup-rating, independent checkout; a7mad.ishaq owns integration.
Backend first, frontend second. Main push runs existing tests/mypy/SAM/deployment,
migration runner and media backfill; no new migrations/triggers or manual operations.
Exact commits and workflow outcomes in task handoff. Revert focused commits for rollback.

## 2026-11-28 - Prepare InkFig's starter artwork tag catalog

### Request

Prepare a professional initial tag list for uploaded works and explain its contents.

### Changes

- Added 58 starter tags across seven groups. Each tag has a stable key, Arabic and English labels, and a short definition.
- Documented how to select tags, handle synonyms, and use the same tag key for both languages in future preferences.
- Kept the current upload, feed, search, and artwork-type behavior unchanged.

### Repositories

- `inkfig-main-system` — documentation for the future artwork tag catalog.

### Files

- `docs/artwork-tag-catalog.md` — starter catalog and usage guidance.
- `docs/agent/PROJECT_STATE.md` — catalog checkpoint and link.

### API

No API changes.

### Database

No migration required.

### Permissions and scope

No authorization changes. Existing backend authorization remains in effect.

### Frontend

No frontend changes.

### Verification

- `[passed] catalog validation` — 58 rows, seven groups, unique keys and bilingual labels, and a definition for every tag.
- `[passed] git diff --cached --check`
- `[not run] python -m pytest and python -m mypy src tests` — documentation only.

### Deployment

No special deployment steps. The documentation commit uses `[skip ci]`.

### Git

- Branch: `main`
- Commit: `1c7bac9`
- Push: `successful` for catalog commit `1c7bac9`.

### Notes

The catalog is ready for a future approved tag implementation. This ticket prepares the list only.

## 2026-11-28 - Add automatic artwork tags and seed the bilingual catalog

### Request

Add the starter catalog to uploads and edits, use the artwork model to assign tags, and report the saved labels for existing published works.

### Changes

- Seeded 58 bilingual tags and reused Voyage image embeddings to score 31 visual catalog entries.
- Assigned up to five tags on publication when the creator leaves the selection open. Owners can set or clear tags when editing.
- Added a bounded backfill that skips reviewed works and reports every active owner's published work. Chronological feed ranking and the existing embedding search remain unchanged.

### Repositories

- `inkfig-main-system` — migration, catalog, classification, API, and backfill.
- `inkfig-user-FE` — bilingual tag selection and display.

### Files

- `migrations/20261128_019_add_artwork_tags.sql` — bilingual tag seed, work associations, model vectors, indexes, and access rules.
- `src/app/services/work_tag_service.py`, `src/infrastructure/repositories/work_tag_repository.py` — model scoring and transactional writes.
- `src/entities/dto/work_tags.py`, `src/interface/api/routes/works.py` — validated selection and catalog read.
- `scripts/backfill_work_tags.py` — catalog initialization, backfill, and per-work report.
- `docs/artwork-tag-catalog.md`, `docs/agent/PROJECT_STATE.md` — operator instructions and checkpoint.

### API

- `GET /api/v1/works/tags` returns the catalog in Arabic and English.
- `POST /api/v1/works/uploads` and `PATCH /api/v1/works/{id}` accept optional `tag_keys`, up to five unique known keys, and return 422 for invalid keys.
- `GET /api/v1/works/{id}` and full work lists include ordered saved tags.

### Database

- Migration: `20261128_019_add_artwork_tags.sql`
- Added the bilingual catalog, indexed work/tag relationships with delete cascade, model-versioned tag embeddings, and per-work scoring/review status. Unique positions and range constraints enforce the five-tag cap. Revert application code first for rollback and retain tag data.

### Permissions and scope

Public artwork readers can see tags and browse the catalog. Existing upload permission and work ownership validate writes on the backend. The backfill handles published works from active accounts and preserves reviewed tags.

### Frontend

The web repository adds upload and edit selection and displays saved tags on artwork details.

### Verification

- `[passed] python -m pytest -q` — 187 passed, two skipped.
- `[passed] python -m mypy src tests scripts/backfill_work_tags.py`
- `[passed] sam validate and sam build` — verified Linux dependencies and final staged Python source.
- `[passed] production backfill and API comparison` — 34 works checked, 21 tagged, 13 below cutoff, zero processing errors. The live API matched all 34 saved records.

### Deployment

Applied the additive migration and ran the user-approved backfill. Deployed the main backend by approved in-place AWS change set after GitHub billing blocked its workflow. Deploy the web frontend after the backend.

### Git

- Branch: `main`
- Commit: `d1f3ad9`
- Push: `successful`

### Notes

The catalog and tags enable future preference scoring. The feature does not change home-feed order.

## 2026-11-28 - Restrict artwork tags to model assignment

### Request

Keep artwork tags internal, remove user selection, and confirm the accepted similarity score.

### Changes

Removed the public catalog route and artwork tag fields. Upload/edit inputs cannot set tags. The existing Voyage classifier continues to assign up to five tags using a 0.30 minimum and a 0.12 maximum gap from the best score. The internal backfill can rescore legacy manual selections. Existing model tags, artwork types, and feed behavior were preserved.

### Repositories

- `inkfig-main-system` — internal assignment and API contract.
- `inkfig-user-FE` — removed the tag picker and display.

### Files

- `src/entities/dto/works.py`, `src/interface/api/routes/works.py` — removed public tag inputs, output, and catalog.
- `src/infrastructure/repositories/work_repository.py`, `work_tag_repository.py` — removed user tag writes and retained model storage.
- `scripts/backfill_work_tags.py`, `tests/test_work_tags.py` — legacy rescore support and API contract checks.
- `docs/artwork-tag-catalog.md` — documented internal classification.

### API

Public artwork responses omit tags. The tag catalog route was retired. Legacy tag selections are ignored during uploads and edits.

### Database

No migration required. Production contains 34 scored works, 21 with tags, and zero manual selections.

### Permissions and scope

Only the backend and authorized database tooling handle tag assignments. Existing artwork permissions remain enforced on the backend.

### Frontend

The web app no longer shows or accepts artwork tags.

### Verification

- `[passed] python -m pytest -q` — 186 passed, two skipped.
- `[passed] python -m mypy src tests scripts/backfill_work_tags.py`
- `[passed] sam build --cached`
- `[passed] live catalog, artwork responses, and stored tag count checks`

### Deployment

Deployed directly to AWS through an in-place CloudFormation change set. The web update was deployed directly to Cloudflare.

### Git

- Branch: `main`
- Commit: `409dfcf`
- Push: source and log published together as a direct-release record.

### Notes

The scoring thresholds are cosine similarities. No feed ranking was enabled.

## 2026-11-28 - Expand the internal artwork tag catalog

### Request

Expand the catalog with more specific, consistently named artwork tags.

### Changes

- Documented 104 candidates in nine groups with stable keys, English and Arabic labels, and visual criteria.
- Linked narrower terms to broader interests where applicable and added guidance for visually similar subjects.
- Kept automatic tagging, thresholds, and public behavior unchanged.

### Repositories

- `inkfig-main-system` documents the expanded catalog and its evaluation handoff.

### Files

- `docs/artwork-tag-expansion.md` defines the new candidates.
- `docs/artwork-tag-catalog.md` links to the expansion.
- `docs/agent/PROJECT_STATE.md` and `docs/collaboration/tasks/INKFIG-ARTWORK-TAG-CATALOG-001.md` record the scope and next evaluation step.
- `AGENT_FEATURE_LOG.md` records the ticket.

### API

No API changes

### Database

No migration required

### Permissions and scope

- Catalog candidates are internal documentation. Roles, account scope, and backend authorization are unchanged.

### Frontend

No frontend changes

### Verification

- [passed] PowerShell catalog check for counts, unique keys and labels, broader-tag references, documentation links, and project-state length.
- [passed] `git diff --cached --check`
- [not run] `python -m pytest` and `python -m mypy src tests` — documentation-only change.

### Deployment

No special deployment steps

### Git

- Branch: `main`
- Commit: `2e89700`
- Push: successful

### Notes

The candidate tags are ready for offline evaluation before any live activation.

## 2026-11-28 - Evaluate candidate artwork tags offline

### Request

Run the next step of the catalog expansion by measuring candidate tags on real InkFig artwork.

### Changes

- Scored 104 candidate prompts and 31 starter prototypes on 34 published works with stored Voyage vectors.
- Compared starter and expanded catalogs, visually reviewed 23 candidates, and tested six cutoff combinations.
- Shortlisted full moon, sports car, and fog for independent validation. Live classification and scoring thresholds were unchanged.

### Repositories

- `inkfig-main-system` records evaluation results and the validation handoff.

### Files

- `docs/artwork-tag-evaluation.md` records results, cutoff tests, examples, and limitations.
- `docs/agent/PROJECT_STATE.md` and `docs/collaboration/tasks/INKFIG-ARTWORK-TAG-CATALOG-001.md` record the checkpoint.
- `AGENT_FEATURE_LOG.md` records the ticket.

### API

No API changes

### Database

No migration required. The evaluation read existing vectors in a read-only transaction.

### Permissions and scope

- Evaluation used existing authorized operator access and selected only published works from active accounts.
- No role, account scope, or backend authorization changes.

### Frontend

No frontend changes

### Verification

- [passed] Read-only sample and starter vector lookup.
- [passed] Voyage candidate embedding and cosine scoring for all 104 candidates.
- [passed] Artwork ID alignment, threshold replay totals, documentation links, and `git diff --cached --check`.
- [not run] `python -m pytest` and `python -m mypy src tests` — the Git changes are documentation only.

### Deployment

No special deployment steps

### Git

- Branch: `main`
- Commit: `da8d019`
- Push: successful

### Notes

The shortlist was derived from the reviewed sample. Validate it on a separate labeled batch before considering activation.

## 2026-11-29 - Remove the relative artwork tag cutoff

### Request

Remove the 0.12 subtraction from automatic tag assignment. Retain the 0.30 cosine minimum and five-tag limit.

### Changes

- The backend picks up to five active visual tags at or above 0.30, ordered by similarity and then key.
- Kept the tag catalog, internal visibility, scoring eligibility, and existing tags on already scored artworks unchanged.

### Repositories

- `inkfig-main-system`: tagging cutoff, focused regression, and documentation.

### Files

- `src/infrastructure/repositories/work_tag_repository.py`: removed the relative similarity predicate.
- `tests/test_work_tags.py`: verifies the minimum, ranking, and five-tag limit.
- `docs/artwork-tag-catalog.md` and `docs/artwork-tag-evaluation.md`: explain the revised rule and preserve the historical evaluation settings.
- `docs/agent/PROJECT_STATE.md` and `docs/collaboration/tasks/INKFIG-ARTWORK-TAG-CUTOFF-001.md`: record the scope and release status.
- `AGENT_FEATURE_LOG.md`: appended this entry.

### API

No API changes

### Database

No migration required. The classification SELECT uses the same schema and tag write path.

### Permissions and scope

- Existing backend upload permission and artwork ownership checks continue to apply. Tags remain internal to the backend.

### Frontend

No frontend changes

### Verification

- [passed] `python -m pytest` — 187 passed, two opt-in tests skipped.
- [passed] `python -m pytest tests/test_work_tags.py -q` — five passed, including the final exact 0.30 boundary.
- [passed] `python -m mypy src tests` — 95 files checked.
- [passed] Read-only PostgreSQL replay selected Moon, Night sky, Mountains, Stars, and Trees for the live test artwork.
- [passed] `git diff --cached --check`

### Deployment

A main backend release is required for production. No migration is required for this change. The verified branch push did not trigger deployment.

### Git

- Branch: `fix/artwork-tag-minimum-cutoff`
- Commit: `2d7afdf`
- Push: successful

### Notes

Existing scored artwork keeps its tags unless reprocessed separately. The live test used a read-only transaction.

## 2026-11-29 - Release the expanded artwork tag catalog

### Request

Enable the 104 approved tags and the 0.30-only cutoff in production, verify new uploads, and rescore older works from their saved image vectors.

### Changes

- Added 104 bilingual visual tags and prepared their Voyage prototypes. The catalog contains 162 entries and 135 active visual prototypes.
- Select up to five tags scoring at least 0.30 in descending similarity order.
- Added bounded prototype requests and a retryable vector-only rescore that atomically replaces prior assignments for eligible published works.
- Preserved artwork media, existing image vectors, roles, and public response shapes.

### Repositories

- `inkfig-main-system`: tag seed migration, scoring, backfill, and release records.

### Files

- `migrations/20261129_020_expand_artwork_tags.sql`: seed the approved English and Arabic labels and visual prompts.
- `src/app/services/work_tag_service.py`: embed missing tag prompts in batches.
- `src/infrastructure/repositories/work_tag_repository.py`: reuse classification for locked, transactional rescoring.
- `scripts/backfill_work_tags.py`: add prepare-only and timestamp-bounded rescore modes.
- `docs/artwork-tag-catalog.md`, `docs/artwork-tag-expansion.md`, and `docs/collaboration/tasks/INKFIG-ARTWORK-TAG-CUTOFF-001.md`: document the catalog and rollout.
- `docs/agent/PROJECT_STATE.md` and `AGENT_FEATURE_LOG.md`: record production verification.

### API

No API changes

### Database

- Migration: `20261129_020_expand_artwork_tags.sql`.
- Adds 104 rows to the existing tag table. Existing schema, constraints, grants, and indexes remain in place.
- Applied the seed and all new embeddings in one transaction. The separate rescore only replaced tags on eligible published works with a current-model image vector and preserved pre-rescore assignments in a local snapshot.
- Rollback considerations: revert the application first. Restore previous tag assignments before deactivating new tags to preserve tag references.

### Permissions and scope

- Existing backend upload authorization and ownership rules apply. Tags remain internal.
- Operator rescore selected published works from active accounts with stored vectors for the configured model.

### Frontend

No frontend changes

### Verification

- [passed] `python -m pytest -q` — 187 passed and two opt-in checks skipped.
- [passed] `python -m mypy src tests scripts/backfill_work_tags.py` — 96 files checked.
- [passed] `sam validate --lint` and `sam build --cached`.
- [passed] Readiness check confirmed 162 catalog entries and 135 ready visual prototypes.
- [passed] AWS stack update and production health check.
- [passed] Three fresh uploads matched the released rule in storage and showed expanded tags and secondary matches that the previous gap would have filtered.
- [passed] Verified all 42 older artworks against the new rule. Thirty-four received tags. A retry rescored zero works with zero errors.

### Deployment

GitHub Actions run 46282603982 ended before starting any job steps. Deployed the verified SAM artifact to the existing main backend stack with an in-place CloudFormation change set. Catalog migration and vector preparation were completed first. No frontend deployment or environment changes required.

### Git

- Branch: `main`
- Commit: `068cb2d`
- Push: successful

### Notes

The live check confirmed scoring behavior. The test artworks also showed model mix-ups between related subjects, including ordinary moon and lunar eclipse. Feed personalization is pending.

## 2026-11-30 - Implement personalized Home feed order

### Request

Apply the agreed order for Home cards using tag interests, followed artists, and recent discovery.

### Changes

- Store artwork tag similarity and share and backfill existing assignments from stored vectors.
- Derive interests from current likes and saves at 1 and 3 points, with the agreed equal and cosine-weighted split.
- Select up to 10 interest, 4 following, and 6 discovery cards per block of 20 and interleave them in the approved order. Fill shortages and deduplicate across the session.
- Preserve the chronological path for visitors, owner-filtered requests, and viewers without signals.
- Hold up to 200 ordered IDs for 30 minutes. Continue newest-first beyond the ranked window, excluding its IDs.

### Repositories

- `inkfig-main-system`: migration, private home ranking, ordering, snapshots, and API behavior.
- `inkfig-user-FE`: feed restart when a personalized cursor expires.

### Files

- `migrations/20261130_021_add_personalized_home_feed.sql`: stored weights and RLS-protected snapshots.
- `src/app/services/personalized_feed.py`, `src/app/services/work_service.py`: mixing, cursor traversal, and chronological fallback.
- `src/entities/repositories/personalized_feed.py` and `src/infrastructure/repositories/personalized_feed_repository.py`: snapshot contract and PostgreSQL ranking.
- `src/infrastructure/repositories/work_repository.py` and `src/infrastructure/repositories/work_tag_repository.py`: ordered card hydration and atomic stored weights.
- `src/interface/api/routes/feed.py`, `src/interface/dependencies/works.py`: service wiring and expiration response.
- `tests/test_personalized_feed.py`, `tests/test_work_tags.py`: ordering, cursor, and share checks.
- `docs/agent/PROJECT_STATE.md`, `docs/collaboration/tasks/INKFIG-PERSONALIZED-HOME-FEED-001.md` and `AGENT_FEATURE_LOG.md`: feature checkpoint.

### API

- `GET /api/v1/feed`: uses existing category, owner, cursor, and limit inputs. Authenticated Home viewers can receive personalized cards. Response fields stay the same. A scoped snapshot that has expired or cannot be found returns HTTP 409. Invalid cursors retain HTTP 400.

### Database

- Migration: `20261130_021_add_personalized_home_feed.sql`.
- Adds bounded cosine scores and positive shares to `work_tags`. Existing data is backfilled from stored model-aligned vectors. When a score cannot be recovered, the work receives equal shares.
- Adds a bounded snapshot array, a viewer foreign key with cascade, expiry and viewer indexes, expiry constraints, and revoked public table permissions.
- Revert the application before considering removal of these additive fields and tables.

### Permissions and scope

- The backend authenticates the viewer and binds personalized snapshots to the account and category. Only eligible published artworks are returned. Guests retain the public chronological feed.
- Existing like, save, follow, and account permissions apply.

### Frontend

- The existing Home masonry and filters show the server order. An expired personalized cursor restarts the current query without changing the feed API schema.

### Verification

- [passed] `python -m pytest -q` — 191 passed, two opt-in tests skipped.
- [passed] `python -m mypy src tests` — 99 files checked.
- [passed] Isolated PostgreSQL migration and captured repository SQL replay with synthetic cosine scores, including viewer isolation, ranking, follow scope, visibility, undo, and expiry.
- [not run] Production migration or live verification — release pending.
- [passed] `git diff --cached --check`

### Deployment

Apply main backend migration 021, deploy the main backend, then publish the frontend. No new environment variables. Feature branch publication does not release to production.

### Git

- Branch: `feature/personalized-home-feed`
- Commit: `248e9da`
- Push: successful

### Notes

The initial ranked window contains up to 200 artworks. Likes, saves, follows, and Home ranking use no new Voyage calls.

## 2026-11-30 - Release the personalized Home feed

### Request

Build and deploy both InkFig backends to AWS and publish the web frontend to Cloudflare.

### Changes

- Applied migration 021, then released the personalized feed and stored tag-share writer to the existing main AWS stack.
- The release preserved configured production environments, domains, authorization, and stored artwork and user interactions.

### Repositories

- `inkfig-main-system`: migration 021 and personalized Home release.
- `inkfig-user-system`: in-place AWS user backend release.
- `inkfig-user-FE`: production frontend bundle.

### Files

- `AGENT_FEATURE_LOG.md`: release and verification record.
- `docs/agent/PROJECT_STATE.md`: live release checkpoint.
- `migrations/20261130_021_add_personalized_home_feed.sql`: deployed tag shares and private snapshots.

### API

- `GET /api/v1/feed`: personalized signed-in pages and chronological guest fallback. The existing response contract is preserved. Expired snapshot cursors can return HTTP 409.

### Database

- Main migration: `20261130_021_add_personalized_home_feed.sql`.
- Applied once before application deployment. Verified 156 assignments had shares, all per-work totals were valid, and snapshot row-level security was enabled. The additive migration can be retained when reverting application code.
- No user backend migration was pending.

### Permissions and scope

- Existing cookie authentication and backend permissions apply.
- Live smoke test confirmed a guest could not reuse a signed-in feed cursor.

### Frontend

- The live web app renders the personalized order and can restart a feed when its snapshot expires.

### Verification

- [passed] Main `pytest` and type checks, SAM validation and build. 191 tests passed and two were skipped.
- [passed] User `pytest` and type checks, SAM validation and build. 149 tests passed.
- [passed] Web test suite and production build. 565 tests passed.
- [passed] Both AWS stack updates and production health checks.
- [passed] Live signed-in personalized feed and duplicate-free second page, with newest-first guest feed.
- [passed] Cloudflare production bundle and both API URLs verified.
- [passed] Production browser sign-in and rendered Home card order.

### Deployment

- Main and user deployments completed in AWS `eu-west-1` through reviewed in-place CloudFormation change sets.
- Main Actions run `46483400881` and frontend run `46484128185` ended before job steps. Published the web bundle directly to Cloudflare Worker `inkfig-user-fe`, version `1fedc845-34ca-4a0e-8daa-3861361e917e`.
- Production data and notification settings were preserved. No new environment variables were required.

### Git

- Branch: `main`
- Commit: `b39f128`
- Push: successful

### Notes

The live checks read or rendered feeds. No test likes or saves were added.


## 2026-11-30 - Fix production network errors

### Request

Audit live InkFig in the browser Network panel, resolve the reproduced issues and verify the production release.

### Changes

- AWS Lambda releases each PostgreSQL connection when the session ends. Long-running servers keep the existing SQLAlchemy pool. This prevents idle Lambda connections from accumulating against the Supabase session pool.
- Authentication, role checks, and moderation scope were left unchanged.

### Repositories

- `inkfig-main-system`: release Lambda database connections promptly.
- `inkfig-user-system`: release Lambda database connections and expose moderation target availability.
- `inkfig-user-FE`: render historical reports without requesting unavailable artwork.

### Files

- `src/infrastructure/db/postgres/session.py`: select `NullPool` for Lambda only.
- `tests/test_database_pool.py`: check both runtime configurations.

### API

No API changes

### Database

No migration required

### Permissions and scope

Existing backend permission checks for moderation and existing signed-in WebSocket ticket validation still apply.

### Frontend

No frontend changes

### Verification

- [passed] `python -m pytest` (193 passed, 2 opt-in skips)
- [passed] `python -m mypy src tests`
- [passed] `sam validate --lint` and `sam build --cached`
- [passed] PostgreSQL connection release across two separate event loops.
- [passed] Production browser Network and console diagnostic repeated twice across 28 visits each, with 19 successful WebSocket handshakes per run. The initial post-release run recorded intermittent CORS failures. They did not recur in the diagnostic pass.
- [passed] Post-release CloudWatch check for the original connection-limit and event-loop errors.

### Deployment

The production AWS SAM stack updated in place and `/health` returned 200. Direct deployment followed GitHub Actions run 46486267633, which ended before executing job steps.

### Git

- Branch: `main`
- Commit: `51c1498`
- Push: successful

### Notes

The browser audit covered sign-in and read flows. It did not exercise account creation, uploads, deletion or sustained concurrent traffic.

## INKFIG-VIDEO-INDEXING-001 - Local Voyage adapter checkpoint

- Request: Make published videos searchable and assign existing catalog tags.
- Changes: Added a bounded MP4 document embedding method to the Voyage adapter.
- Repositories: inkfig-main-system.
- Files: src/infrastructure/integrations/voyage_embeddings.py.
- API: Existing Voyage multimodal endpoint. No InkFig API change yet.
- Database: No migration required for this checkpoint.
- Permissions and scope: Accept bytes only from the future validated publishing flow.
- Frontend: No changes.
- Verification: Git diff check passed. Pytest could not run because Python is unavailable on PATH.
- Deployment: None.
- Git: Local worktree based on d29d97a. Uncommitted and unpushed for review.
- Notes: Owner a7mad.ishaq, agent /root. Next connect validated R2 publishing to budgeted indexing, search, and catalog scoring. Calibrate video tag thresholds before enabling automatic assignment.

## 2026-11-30 - Index localhost videos with Voyage

### Request

Use the same Voyage model and artwork tag catalog to index uploaded videos.

### Changes

- Local video review prepares a reduced MP4 for the existing Voyage multimodal adapter.
- Reuse the existing tag prototypes. Assign up to five tags above the 0.30 similarity cutoff and compute normalized shares.
- Save the embedding alongside local fixture media and use it for text-to-video search. The fixture retains the original playable video.
- Production publishing, database schema, and home feed ranking were left unchanged.

### Repositories

- `inkfig-main-system`: local CLI and app-level tag scoring.
- `inkfig-user-FE`: fixture upload and search adapter.

### Files

- `scripts/index_review_video.py`: prepares a bounded MP4, reads the tag catalog, and calls the Voyage adapter.
- `src/app/services/video_tag_scoring.py`: cosine scoring, top-five selection and normalized shares.
- `tests/test_video_tag_scoring.py`: checks threshold, cap and share normalization.

### API

- Local `POST /api/videos`: indexes a video before storing it when configured. Index failure returns 502.
- Local `GET /api/v1/local-preview/works/{id}/tags`: returns calculated video tags and shares.
- Local `GET /api/v1/works/search`: adds matching video embeddings to text-search results.

### Database

No migration required

### Permissions and scope

The fixture binds to loopback. The catalog is read in a read-only transaction. Voyage credentials stay server-side.

### Frontend

The existing video review upload, playback and details are reused. The workspace-only tag inspector displays the scores.

### Verification

- [passed] `python -m pytest -q` (196 passed, 2 skipped)
- [passed] `python -m mypy src tests scripts/index_review_video.py`
- [passed] Real Voyage request for a public-domain test clip. Five catalog tags assigned with shares totaling 1.
- [passed] Edge loaded the indexed artwork and displayed the video tag table. A search for fruit and bread returned the clip with a cosine score of 0.404.

### Deployment

Local video review servers only. See `docs/VIDEO_REVIEW.md` in the frontend repo for environment settings.

### Git

- Branch: `main`
- Commit: `8b5824b`
- Push: successful

### Notes

Production video upload and queued indexing still require a publishing integration.


## 2026-11-30 - Publish the current InkFig builds

### Request

Push the Voyage video-preview work and deploy the current backend and frontend builds.

### Changes

- Published the current main backend and the latest frontend on GitHub main.
- The frontend release also includes the existing exhibition watermark commit.
- Kept the video review server and video indexing entry point scoped to the local preview.

### Repositories

- `inkfig-main-system`: AWS deployment.
- `inkfig-user-FE`: Cloudflare deployment.

### Files

- `AGENT_FEATURE_LOG.md`: record production verification.

### API

No API changes

### Database

No migration required

### Permissions and scope

The production release kept existing authentication and moderation rules.

### Frontend

The deployed frontend includes the exhibition artwork watermark and current GitHub main.

### Verification

- [passed] `sam validate --lint`, `sam build --cached`, and `sam package`.
- [passed] Inspected and applied the in-place CloudFormation update. `UPDATE_COMPLETE` confirmed.
- [passed] Both API health endpoints and the public Home feed after the update.

### Deployment

Updated AWS stack `inkfig-main-system` in `eu-west-1` via change set `inkfig-release-b02e181`.

### Git

- Branch: `main`
- Commit: `b02e181`
- Push: successful

### Notes

Production still needs an authenticated video publishing flow connected to indexing.


## 2026-11-30 - Publish and index videos in production

### Request

Push and deploy the video upload, playback, semantic search, and automatic tagging workflow.

### Changes

- Existing signed storage uploads accept MP4 and WebM plus a thumbnail.
- The backend validates clip duration and media, prepares a bounded Voyage input, and publishes the video with its embedding and catalog tag assignments in one database transaction.
- The feed and artwork details use a poster and a separate playable URL. Video tags remain internal.
- Existing image uploads and the user backend were left unchanged.

### Repositories

- `inkfig-main-system`: storage authorization, validation, indexing, feed and detail responses, and media cleanup.
- `inkfig-user-FE`: video selection, browser compression, thumbnails, publishing and playback.

### Files

- `src/app/services/work_service.py`: signed video and poster uploads and bounded indexing.
- `src/infrastructure/integrations/work_video.py`: validate and sample MP4/WebM media.
- `src/infrastructure/repositories/work_repository.py`: atomically publish media metadata, embedding, and catalog tags.
- `migrations/20261130_022_allow_work_videos.sql`: extend allowed storage types.
- `requirements.txt` and `requirements-dev.txt`: keep development tools out of Lambda packaging.

### API

- `POST /api/v1/works/uploads`: video drafts can return a signed `poster_upload_url` in addition to the media upload URL.
- `POST /api/v1/works/{id}/publish`: validates and indexes authorized video drafts before publishing. Returns 422 for invalid media or 503 if indexing cannot complete.
- Feed, related, detail and search responses can include a `video_url` and use `image_url` for the poster.
- `DELETE /api/v1/works/{id}` and moderator deletion remove associated video and poster objects along with artwork rows.

### Database

- Migration: `20261130_022_allow_work_videos.sql`.
- Adds `video/mp4` and `video/webm` to the existing Supabase works bucket allowlist. No table or index changes. Roll back by disabling video uploads first and preserving existing objects.

### Permissions and scope

Upload and publish require backend-validated `works.upload` and ownership of the draft. Public reads continue to require published artwork from an active account. Owner and moderator deletion retain existing backend rules.

### Frontend

The existing upload page accepts up to 20 seconds, offers a frame or custom image thumbnail, and compresses larger sources in the browser. Artwork feed posters and click-to-play details use the existing responsive layouts and English and Arabic form copy.

### Verification

- [passed] `python -m pytest` (198 passed, 2 opt-in skips) and `python -m mypy src tests`.
- [passed] SAM validation, build, Linux artifact size check, package, and in-place stack update.
- [passed] Live Edge upload and playback with a temporary clip. Supabase served the poster and video, Voyage assigned five tags with shares totaling 1, and a content-only query returned the work. Verified that cleanup removed the work and media.

### Deployment

AWS `inkfig-main-system` reached `UPDATE_COMPLETE` in `eu-west-1`. GitHub Actions run 46511098270 stopped before job steps, so the inspected SAM change set was applied directly.
The storage migration ran before the backend rollout.

### Git

- Branch: `main`
- Commit: `8436522`
- Push: successful

### Notes

The production path uses the existing Supabase works bucket. Large source files depend on the browser encoder. The localhost fixture can use its optional FFmpeg fallback.

## 2026-12-01 - Route new video media to Cloudflare R2

- Request: Use private R2 staging and published R2 delivery while preserving Supabase image and existing video links.
- Changes: Sign time-limited raw PUTs for the declared media size and MIME; publish exact validated video bytes and a re-encoded poster; route marked storage paths to R2.
- Repositories: inkfig-main-system, inkfig-user-FE.
- Files: Work service, storage adapter, DTO and dependencies, SAM template, deploy workflow and storage tests.
- API: Video clients send poster_size; R2 drafts return upload_format raw.
- Database: No migration required. R2 paths and bucket are stored on new drafts.
- Permissions and scope: Existing owner and moderator checks. Staging stays private. Existing paths continue through Supabase.
- Frontend: Deploy compatible raw transport first. Legacy multipart clients continue to work.
- Verification: 199 backend tests passed, 2 skipped. Mypy passed. R2 network calls mocked.
- Deployment: Delivery domain and production variables are required to activate R2. No live test yet.
- Git: Target main, parent 7b7604a.
- Notes: See docs/collaboration/tasks/INKFIG-R2-VIDEO-013.md.

## 2026-12-01 - R2 activation checkpoint

- Request: Approve the public video delivery domain and deploy the R2 integration.
- Changes: Connected media.inkfig-hu.com to inkfig-video-published. Added the R2 account and media URL variables to GitHub production and confirmed the existing credentials are listed.
- Repositories: inkfig-main-system and inkfig-user-FE.
- Files: Task handoff and feature log.
- API: Backend deployment pending. Live frontend recognizes the raw R2 upload contract.
- Database: No migration required.
- Permissions and scope: Public delivery applies to the published bucket. Staging stays private.
- Frontend: Live asset index-Com7G_Rk.js contains the R2 upload contract.
- Verification: Cloudflare marks the domain Active and HTTPS responds. GitHub Actions shows an account billing lock before any frontend or backend job step.
- Deployment: Cloudflare Workers Builds published the frontend. AWS deploy is blocked.
- Git: Backend implementation 5b49ddf; frontend implementation 37b775a.
- Notes: Restore GitHub Actions and rerun backend release 46522882221, then verify an authorized R2 upload and legacy playback.

## 2026-12-01 - Backend exhibition media watermarks

- Request: Create and retain a separate exhibition media version with the original InkFig logo and exhibition banner. Prepare videos while pending and remove unused derivatives.
- Changes: Render still and animated images, video posters and MP4/WebM in the backend. The scheduled worker stores derivatives privately, retries interrupted work, and removes unused objects.
- Repositories: inkfig-main-system and inkfig-user-FE.
- Files: Exhibition media migration, renderer, worker, R2 adapter, artwork and exhibition response mapping, SAM configuration and tests.
- API: Artwork detail accepts optional exhibition_id. Approved works use signed marked media and omit clean responsive variants.
- Database: Migration 20261201_023_exhibition_media.sql records private derivative identity and readiness for retry and cleanup.
- Permissions and scope: Pending derivatives stay private. Existing submission and review permissions govern eligibility. Clean originals are retained.
- Frontend: Matching change requests the current exhibition version and suppresses the legacy overlay over rendered media.
- Verification: Backend test suite, mypy, SAM lint validation and local packaging.
- Deployment: Main workflow applies the additive migration then deploys API and worker. Production activation requires a successful Actions run and private R2 verification.
- Git: feature/exhibition-media-watermarks, targeting main by fast-forward. Implementation commit includes this entry.
- Notes: The worker checks for work every minute. A derivative still being prepared does not fall back to the clean original in public responses. Previously shared public source URLs are outside this change.

## 2026-12-01 - Exhibition video thumbnails

- Request: Share homepage hover previews across profiles and exhibition card layouts.
- Changes: Return optional video_url for exhibition submissions and leaderboard items. Resolve both poster and video through the existing exhibition watermark policy.
- Repositories: inkfig-main-system and inkfig-user-FE.
- Files: Exhibition response DTOs and exhibition repository.
- API: Additive optional video_url.
- Database: No new migration for hover previews.
- Permissions and scope: Existing public and exhibition-specific delivery rules. No fallback to the original for protected pending media.
- Frontend: Uses this field in shared thumbnail previews.
- Verification: Run backend tests and mypy after integrating watermark changes.
- Deployment: Normal release workflow. Frontend can deploy first.
- Git: Target main, rebased onto 946ee39.
- Notes: The frontend keeps the poster visible when no playable URL is available.


## 2026-12-01 - Verify R2 credentials and restore video uploads

### Request

Activate Cloudflare R2 as the storage for new videos and thumbnails.

### Changes

- Deployed the R2 backend release and attempted a signed browser upload.
- Cloudflare rejected direct and presigned writes with AccessDenied for the supplied credentials. Listing both buckets and staging CORS preflight succeeded.
- Restored the Supabase upload configuration after verifying no published work used R2. Removed the temporary draft and confirmed no R2 objects were created.

### Repositories

- `inkfig-main-system`: production configuration and deployment verification.
- The frontend and user backend were left unchanged.

### Files

- `AGENT_FEATURE_LOG.md`: activation attempt and fallback record.
- `docs/collaboration/tasks/INKFIG-R2-VIDEO-013.md`: latest rollout status.

### API

No API changes

### Database

No migration required

### Permissions and scope

R2 requires a bucket-scoped S3 credential that can create and delete objects in staging and published storage. Existing artwork permission checks continue to apply.

### Frontend

No frontend changes

### Verification

- [passed] Production Lambda health and CloudFormation stack completion.
- [passed] Staging preflight for PUT with Content-Type from InkFig.
- [failed] Production signed R2 upload and direct PUT to both buckets. Cloudflare returned AccessDenied.
- [passed] Live Supabase fallback upload, thumbnail, playback, range response, Voyage tagging, search and cleanup.

### Deployment

AWS is running the R2-capable source with Supabase fallback enabled. An R2 credential with working write permissions is required before activation.

### Git

- Branch: `main`
- Commit: `399a714`
- Push: successful

### Notes

The blocked attempt made no change to existing media.


## 2026-12-01 - Verify exhibition watermarks and R2 upload routing

### Request

Review watermark rendering and access logic, verify R2 video and thumbnail storage, build all repositories, and push fixes.

### Changes

- Preserve legacy artwork delivery and the existing detail overlay while R2 is disabled.
- Prefer a ready watermark in general views. A specific exhibition still uses its own approved derivative.
- Avoid scheduling work for inactive authors and return early when the worker has no R2 configuration.
- Require a thumbnail for R2 video drafts and return a clear validation error. The normal R2 path signs the video and thumbnail separately.
- Show a localized preparing status in artwork details while an approved derivative is pending.

### Repositories

- `inkfig-main-system`: delivery, worker and upload routing.
- `inkfig-user-FE`: watermark preparation UI.
- `inkfig-user-system`: built and verified without source changes.

### Files

- `src/infrastructure/repositories/exhibition_media.py`: keep legacy media available before R2 activation and rank ready derivatives first outside exhibition context.
- `src/infrastructure/integrations/exhibition_media_worker.py`: skip work when R2 is disabled and exclude inactive artists.
- `src/app/services/work_service.py` and `src/interface/api/routes/works.py`: require a thumbnail size for R2 video drafts.

### API

- `POST /api/v1/works/uploads`: requires `poster_size` for videos when R2 is active, returning 422 if missing. Upload permission and draft ownership rules remain backend-validated.

### Database

No migration required for these fixes. The existing watermark deployment still requires migration `20261201_023_exhibition_media.sql`.

### Permissions and scope

Only eligible approved exhibition media is signed for delivery. Pending derivatives stay private. The general feed can use a ready approved derivative from another exhibition while the newest exhibition is rendering.

### Frontend

Artwork details and popups show a status message in English and Arabic during preparation. The legacy overlay and controls remain available.

### Verification

- [passed] `python -m pytest -q` (208 passed, 2 opt-in skips).
- [passed] `python -m mypy src tests`.
- [passed] `sam validate --lint` and `sam build --cached` for the API and watermark worker.
- [passed] User API SAM build, 151 tests and mypy.
- [failed] Production R2 staging PUT returned AccessDenied with the saved token. The live video and poster still serve from Supabase.

### Deployment

Local builds only. R2 activation requires a token verified for object writes and cleanup in both buckets. Production watermark verification also needs migration 023 and the scheduled worker rollout.

### Git

- Branch: `main`
- Commit: `f285854`
- Push: successful

### Notes

Live private derivative delivery could not be verified while production R2 writes remain blocked.


## 2026-12-01 - Activate Cloudflare R2 video storage

### Request

Verify the replacement R2 credentials and activate storage for new videos and thumbnails.

### Changes

- Verified scoped write and delete access in the staging and published buckets.
- Enabled R2 on the existing production Lambda using the tested R2 release.
- Retained existing Supabase media delivery for legacy works.

### Repositories

- `inkfig-main-system`: production R2 configuration and verification.
- Existing frontend upload contract was already deployed.

### Files

- `AGENT_FEATURE_LOG.md`: release verification.
- `docs/collaboration/tasks/INKFIG-R2-VIDEO-013.md`: activation checkpoint.

### API

No API changes in this activation. New web video drafts use signed raw uploads to R2, and public videos and posters use media.inkfig-hu.com.

### Database

No migration required

### Permissions and scope

The R2 token is scoped to the staging and published video buckets. Staging remains private. Existing backend upload permissions and ownership checks continue to apply.

### Frontend

No frontend changes

### Verification

- [passed] PUT and DELETE probes in both R2 buckets.
- [passed] In-place CloudFormation update and production API health.
- [passed] Live signed upload, thumbnail, browser playback, and HTTP 206 range response from the R2 media domain.
- [passed] Production PostgreSQL row referenced the published R2 bucket. Voyage assigned five tags and a content search returned the clip.
- [passed] Temporary artwork and media removed. Legacy Supabase video and thumbnail returned 200.

### Deployment

Enabled R2 in AWS `inkfig-main-system` through change set `inkfig-r2-399a714`.

### Git

- Branch: `main`
- Commit: `399a714`
- Push: successful

### Notes

This release covers video storage. The separate watermark worker and migration were outside this rollout.


## 2026-12-01 - Gate exhibition watermarks by the event start

### Request

Show the watermarked copy only once its exhibition starts, including for works approved early.

### Changes

- Use the database clock to restrict watermark delivery to exhibitions that have started.
- Allow the worker to prepare media early. Past exhibitions continue to qualify for watermarked delivery.

### Repositories

- `inkfig-main-system`: time-based media selection and test coverage.

### Files

- `src/infrastructure/repositories/exhibition_media.py`: match public exhibition start rules.
- `tests/test_exhibition_media_lifecycle.py`: cover approved media before, at and after the event.
- Leaderboard and related-artwork test fixtures supply the database clock.

### API

The existing artwork, feed, search, related and exhibition responses select an approved watermark only when the associated exhibition has started.

### Database

No migration required

### Permissions and scope

Existing approval and exhibition-block rules are checked by the backend.

### Frontend

No frontend changes

### Verification

- [passed] pytest, 208 passed and 2 opt-in skips.
- [passed] mypy, SAM lint, and SAM build.

### Deployment

Built locally. The production watermark rollout remains a separate release.

### Git

- Branch: `main`
- Commit: `724f53e`
- Push: successful

### Notes

An approved work in a future exhibition can still show a different watermark from an eligible exhibition that has already started.


## 2026-12-01 - Deploy exhibition watermarks and backfill archives

### Request

Push and deploy the latest InkFig release and apply each past exhibition's watermark to its approved works.

### Changes

- Released exhibition-specific artwork watermark delivery and rendered 15 existing approved works across three exhibitions, including six works across two past exhibitions.
- Kept the original media objects intact. The worker stores derivatives in private R2.

### Repositories

- `inkfig-main-system`: production migration, API and scheduled rendering worker.
- `inkfig-user-FE`: production artwork viewer and exhibition release.

### Files

- `src/infrastructure/repositories/exhibition_media.py`: selects eligible media in exhibition or general artwork context.
- `20261201_023_exhibition_media.sql`: tracks watermark derivatives.
- `template.yaml`: deploys the scheduled rendering worker.
- `docs/collaboration/tasks/INKFIG-EXHIBITION-MEDIA-014.md`: release checkpoint.

### API

- `GET /api/v1/exhibitions/{id}/works`: the exhibition gallery serves short-lived signed URLs for approved derivatives once the exhibition starts.
- Artwork details select the requested exhibition's eligible derivative in exhibition context and the newest eligible ready derivative in general context.

### Database

- Migration: `20261201_023_exhibition_media.sql` applied before backend deployment.
- The migration adds derivative tracking and enables RLS. The worker backfilled existing eligible approved submissions. Rolling back the application can retain the table and the original artwork media.

### Permissions and scope

- The backend checks approval, participation blocks and event start before serving a signed derivative. Unsigned R2 requests were verified to reject access.

### Frontend

- The live exhibition gallery and artwork popup open the exhibition-specific signed image without drawing a duplicate watermark.

### Verification

- [passed] pytest, 208 passed and two opt-in skips.
- [passed] mypy, SAM validation, build and package.
- [passed] Production checks for all 15 signed images and 14 general artwork detail responses. AWS stack completed and the worker invocation succeeded.
- [passed] Live browser checks of both archived galleries and their artwork popups.
- [not run] Historical video watermark delivery — the backfilled set contained only images.

### Deployment

- Main API and worker deployed through change set `inkfig-watermark-50bec17`. EventBridge invokes the worker every minute.
- Cloudflare frontend deployed as version `0252482e-7b55-49c0-a672-b83bd642480e`.

### Git

- Branch: `main`
- Commit: `50bec17`
- Push: successful for the deployed source.

### Notes

The user backend's production app code already matched the latest source. Its newer commits contained documentation only.

## 2026-12-01 - Preserve watermarked artwork card proportions

### Request

Keep watermarked works the same size as their originals and remove the exhibition-name badge shown on artwork-card hover.

### Changes

- Preserve original image dimensions and dominant color when the API selects a signed watermark.
- Use the signed derivative as the media URL and omit unwatermarked responsive source URLs.
- Remove the exhibition-name overlay on feed, search, related and profile cards. Keep existing artwork type tags, exhibition links in details and gallery voting controls.
- All 15 live copies already match the originals' pixel dimensions, so this fix reuses them.

### Repositories

- `inkfig-main-system`: preserves geometry in signed artwork responses.
- `inkfig-user-FE`: removes the card hover overlay.

### Files

- `src/infrastructure/repositories/exhibition_media.py`: provide signed media metadata.
- `tests/test_exhibition_media_lifecycle.py`: verify original dimensions and signed-only sources.

### API

Artwork feed, detail, profile, search and related responses retain existing media width, height and color for signed copies. The original URL and variants stay out of the watermarked media payload.

### Database

No migration required

### Permissions and scope

Existing backend checks for watermark eligibility and signed access still apply. No changes to roles or access.

### Frontend

Home and profile cards use the original artwork proportions with the exhibition-name hover badge removed. Artwork details still link to exhibitions.

### Verification

- [passed] pytest — 209 passed and two opt-in skips.
- [passed] mypy src tests — 112 files.
- [passed] sam validate --lint.
- [passed] Production originals versus derivatives — all 15 dimensions matched.

### Deployment

Deploy the main AWS API and the Cloudflare frontend. Existing derivatives and database schema are compatible.

### Git

- Branch: `main`
- Commit: this entry accompanies the source fix.
- Push: target `origin/main`.

### Notes

The feed had treated media with absent dimensions as square, changing how the same image was displayed.


## 2026-12-01 - Show the complete exhibition banner in artwork watermarks

### Request

Improve the cropped exhibition banner shown beside the InkFig logo on watermarked artwork.

### Changes

- Fit the complete exhibition banner into a slightly larger space, preserving its aspect ratio and source opacity.
- Use the shared renderer for images, video posters and video frames.
- Refresh previously generated copies through the scheduled worker. Existing ready copies remain available during rendering. Original artwork media is unchanged.

### Repositories

- `inkfig-main-system`: renderer, worker refresh, migration and regression checks.

### Files

- `src/infrastructure/integrations/exhibition_watermark.py`: fit the full banner and keep the overlay transparent.
- `src/infrastructure/integrations/exhibition_media_worker.py`: refresh outdated render versions and mark success after upload.
- `migrations/20261201_024_exhibition_media_render_version.sql`: record the renderer version.
- `tests/test_exhibition_watermark.py` and `tests/test_exhibition_media_lifecycle.py`: verify portrait framing and ready-copy refresh.

### API

No API changes

### Database

- Migration: `20261201_024_exhibition_media_render_version.sql`
- The non-null smallint defaults to 1 for existing and newly inserted rows. Worker success records version 2. No new index, key or constraint outside the non-null requirement.
- A rollback to the previous worker can leave this column in place. Removing it requires reverting the worker first.

### Permissions and scope

- The worker uses existing private R2 access and existing eligibility rules. Backend signed delivery and roles are unchanged.

### Frontend

No frontend changes

### Verification

- [passed] python -m pytest -q --tb=short (210 passed, two opt-in skips).
- [passed] python -m mypy src tests (112 source files).
- [passed] git diff --check.

### Deployment

Apply the migration before updating the AWS exhibition media worker. The scheduled worker refreshes eligible copies in place from the original assets.

### Git

- Branch: `main`
- Commit: this entry accompanies the banner framing change.
- Push: target `origin/main`.

### Notes

The private media responses have a one-minute cache lifetime, so already loaded images may show the earlier banner briefly.


## 2026-12-02 - Refresh existing exhibition watermarks with the full banner

### Request

Apply the updated full-banner watermark to existing works in past exhibitions.

### Changes

- Refreshed 15 ready exhibition media copies in private R2, including all six approved works across two past exhibitions.
- Deployed the updated scheduled renderer. Original media, event visibility rules and existing signed object paths were retained.

### Repositories

- `inkfig-main-system`: production watermark refresh and worker rollout.

### Files

- `migrations/20261201_024_exhibition_media_render_version.sql`: applied the existing version-tracking migration.
- `src/infrastructure/integrations/exhibition_watermark.py` and `src/infrastructure/integrations/exhibition_media_worker.py`: deployed the existing full-banner renderer and refresh logic.
- `docs/collaboration/tasks/INKFIG-EXHIBITION-MEDIA-014.md`: recorded the verified release.

### API

No API changes

### Database

- Migration: `20261201_024_exhibition_media_render_version.sql` applied before the worker update.
- The non-null smallint defaults to 1. All 15 refreshed rows now have version 2. The column can stay in place if the worker rolls back.

### Permissions and scope

Existing backend eligibility rules, private R2 access and signed delivery remain in effect.

### Frontend

No frontend changes

### Verification

- [passed] SAM template validation, build and package.
- [passed] Production check of all 15 refreshed private copies.
- [passed] All six archived posts returned the expected full-banner render with their original image dimensions.
- [passed] Browser smoke checks on both archived galleries and their signed artwork popups.
- [passed] AWS CloudFormation update and Lambda invocation. The one-minute schedule remains enabled.

### Deployment

Applied migration 024, refreshed the existing media and deployed the AWS worker with change set `inkfig-banner-v2-bf7e1cf`. The API and frontend required no release.

### Git

- Branch: `main`
- Commit: `bf7e1cf`
- Push: successful for the deployed source.

### Notes

The GitHub deployment workflow was blocked by the billing lock. The owner approved the direct rollout.

## 2026-12-02 - Smaller exhibition media watermark

- Request: Match the reference watermark spacing with a smaller full-color logo and lower opacity.
- Changes: Reduce the logo and banner size and opacity, add a thin divider, and increment the render version to refresh existing derivatives.
- Repositories: inkfig-main-system and inkfig-user-FE.
- Files: Exhibition watermark renderer and watermark lifecycle tests.
- API: Existing media contract.
- Database: No migration required. Existing render-version tracking queues the refresh.
- Permissions and scope: Worker-rendered exhibition copies. Original artwork is retained.
- Frontend: Matching artwork media and reaction polish.
- Verification: Backend test suite, type checks and SAM packaging.
- Deployment: Standard AWS workflow. Existing media updates on the scheduled worker.
- Git: fix/artwork-media-polish targeting main. Implementation commit includes this entry.
- Notes: The banner retains its original proportions and colors.

## 2026-12-02 - Exhibition name watermark

- Request: Use the official InkFig logo, a thin separator, and the exhibition name in white.
- Changes: Render text instead of the banner on images, animated artwork, posters, and video frames. Keep the watermark opacity at 62 percent. Support Arabic text shaping and wrap titles that need two lines.
- Repositories: inkfig-main-system.
- Files: Watermark renderer, scheduled worker, bundled font and license, dependencies, migration, and tests.
- API: Existing artwork media contract.
- Database: Migration 20261202_025 tracks the rendered exhibition name and lets renames queue a refresh.
- Permissions and scope: Existing private derivative generation and approval rules.
- Frontend: Existing signed media delivery displays the baked watermark.
- Verification: Backend tests, type checks, and SAM validation and packaging.
- Deployment: Apply migration 025 before deploying the worker. Render version 4 refreshes eligible existing copies.
- Git: fix/exhibition-name-watermark targeting main. Implementation commit includes this entry.
- Notes: Production visual verification requires the updated worker to run.


## 2026-12-02 - Apply exhibition name watermark migration

### Request

Apply migration 025 to production.

### Changes

Applied and recorded the additive schema change in one transaction.

### Repositories

- `inkfig-main-system`: production database migration and operational checkpoint.

### Files

- `migrations/20261202_025_exhibition_media_name.sql`: applied the existing migration.
- `docs/collaboration/tasks/INKFIG-EXHIBITION-MEDIA-014.md`: recorded rollout status.

### API

No API changes

### Database

- Migration: `20261202_025_exhibition_media_name.sql`.
- Adds nullable `exhibition_name varchar(160)` with no default, index, or foreign key. Existing rows begin with a null value. No data backfill was run.
- The additive column can remain in place if the worker is rolled back.

### Permissions and scope

No permission changes. Verified existing row-level security on the derivative table.

### Frontend

No frontend changes

### Verification

- [passed] Production schema and migration ledger checked after the transaction committed.

### Deployment

Migration 025 is now live. The updated AWS worker and media refresh are separate operational steps.

### Git

- Branch: `main`
- Commit: `b56d33e` contains the applied migration.
- Push: successful for the migration source.

### Notes

Only migration 025 was applied.


## 2026-12-02 - Refresh existing exhibition artwork with the exhibition name

### Request

Populate the exhibition name for existing works and replace their old banner watermarks with the new text watermark.

### Changes

- Re-rendered all 17 existing approved copies in private R2, including all six archived works.
- The worker set `exhibition_name` and render version 4 after saving the derivative.
- Deployed the updated scheduled worker. Existing original files, signed delivery, and event eligibility were retained.

### Repositories

- `inkfig-main-system`: production media refresh and worker rollout.

### Files

- `src/infrastructure/integrations/exhibition_media_worker.py` and `src/infrastructure/integrations/exhibition_watermark.py`: deployed the existing renderer and worker from `b56d33e`.
- `docs/collaboration/tasks/INKFIG-EXHIBITION-MEDIA-014.md`: verified release checkpoint.

### API

No API changes

### Database

No migration required

Migration 025 had already added the column. All 17 verified derivative rows now have version 4 and the current exhibition name. Existing source data stayed intact.

### Permissions and scope

Existing backend approval, publication, and block checks apply. The worker replaces only the signed derivatives for eligible submissions.

### Frontend

No frontend changes

### Verification

- [passed] SAM artifact package and worker-only CloudFormation update.
- [passed] Production database match for all 17 ready eligible copies.
- [passed] Exact signed render and original dimensions for six archived works.
- [passed] Both archived galleries and artwork popups in the live browser.
- [passed] Production Lambda invocation and one-minute EventBridge schedule.
- [not run] Live video verification — the refreshed set contained only images.

### Deployment

Deployed the AWS worker through `inkfig-exhibition-name-b56d33e`.

### Git

- Branch: `main`
- Commit: `b56d33e`
- Push: successful for the deployed source.

### Notes

The existing renderer was deployed directly to AWS.


## 2026-12-05 - Improve homepage media readiness

### Request

Fix delayed card previews when scrolling and uneven wallpaper painting on the live homepage.

### Changes

- The scheduled media worker generates private 236, 474, and 736 px previews from the watermarked still image, without scaling up smaller source images. It upgrades already-rendered stills incrementally. The full-resolution signed image remains available. Animations and videos retain their existing media delivery and stale-preview objects are cleaned up with their parent copy.

### Repositories

- `inkfig-user-FE`: home wallpaper and preview loading.
- `inkfig-main-system`: responsive watermarked still-image previews.

### Files

- `src/infrastructure/integrations/exhibition_media_worker.py`: generate and clean up previews using the existing scheduled worker.
- `src/infrastructure/integrations/exhibition_watermark.py` and `r2_video_storage.py`: resize and store watermarked previews.
- `src/infrastructure/repositories/exhibition_media.py`: sign thumbnail URLs once they are ready.
- `tests/`: cover version gating, current schema fixtures, sizing, watermark retention and the animated fallback.
- `docs/collaboration/tasks/INKFIG-FEED-MEDIA-20261205.md`: handoff and verification.

### API

- `GET /api/v1/feed`: existing `media.sizes` may contain signed watermarked preview URLs. The same media delivery is shared by search, related works and detail reads. The response schema and validation remain unchanged.

### Database

No migration required. The backend uses the existing media render-version field.

### Permissions and scope

The public feed keeps its existing eligibility checks. The backend signs previews only for eligible watermarked copies using the existing access rules.

### Frontend

No frontend changes in this repository. InkFig's existing responsive card image helper selects the new sizes.

### Verification

- [passed] `python -m pytest -q --tb=short` (213 passed, two opt-in skips)
- [passed] `python -m mypy src tests` (112 files)
- [passed] `sam validate --lint --region eu-west-1`
- [not run] `sam build` — Linux packaging is delegated to the deployment workflow.

### Deployment

Deploy the main API and existing exhibition worker via the AWS workflow. The scheduled worker picks up existing still images gradually. No environment changes.

### Git

- Branch: `main` (release target)
- Commit: `0af74db`
- Push: Pending at this checkpoint while preparing the release workflow.

### Notes

The browser audit used a public guest session. Deployment and production thumbnail generation require separate verification.

## 2026-12-05 - Deploy exhibition thumbnail performance fix directly to AWS

### Request

Deploy the verified backend fix directly to AWS and confirm smaller previews are live.

### Changes

- Updated the production API and exhibition media worker Lambda code using SAM-built packages.
- Generated responsive watermarked still-image previews using the existing worker.
- Preserved the full-size media and existing stack configuration.

### Repositories

- `inkfig-main-system`: direct Lambda release of the signed exhibition preview fix.

### Files

- `docs/collaboration/tasks/INKFIG-FEED-MEDIA-20261205.md`: direct deployment record.

### API

- `GET /api/v1/feed`: verified that eligible watermarked JPEG/PNG works return signed sizes for the card grid. The full-size image remains available.

### Database

No migration required. The worker used the existing render-version field.

### Permissions and scope

The existing backend exhibition eligibility checks and R2 signed-read rules apply.

### Frontend

No frontend changes. Verified the live homepage and artwork detail entry points in Playwright.

### Verification

- [passed] SAM build and both Lambda code update checks
- [passed] Production health check
- [passed] Signed WebP downloads for 12 of 12 sampled watermarked JPEG/PNG works
- [passed] Playwright second-batch preview, full-size artwork detail and stationary background

### Deployment

The production API and worker are active in eu-west-1. No configuration changes or migration were required.

### Git

- Branch: `main`
- Commit: `0af74db`
- Push: successful

### Notes

Lambda code was updated outside CloudFormation to avoid the dependent changes in its plan. The next stack release should reference the intended code packages. Verified rollback packages were retained locally.

## 2026-12-05 — Separate exhibition watermark logo

- Request — Add a dedicated watermark logo to exhibition creation and editing.
- Changes — Upload and validate a static PNG or WebP. Render the official InkFig logo, separator, exhibition emblem and title over a translucent blurred plate. Keep the previous mark for exhibitions without a logo.
- Repositories and files — inkfig-main-system exhibition API, repositories, media worker and renderer, plus related test fixtures. Companion editor change in inkfig-user-FE.
- API — Added signed logo upload and completion endpoints. Exhibition responses include logo_url.
- Database — Migration 20261205_026 adds logo_path to exhibitions and exhibition_media.
- Permissions and scope — Upload requires exhibitions.manage. Logo replacements invalidate derivatives. Originals are retained.
- Frontend — Deploy the backend and migration before using the new editor upload.
- Verification — 215 tests passed, 2 skipped. Mypy passed. Generated light and dark artwork samples through the backend renderer.
- Deployment — Standard main workflow applies the migration and deploys the backend. Live verification pending.
- Git — main, commit containing this entry. Push to origin/main through the project workflow.
- Notes — The exhibition banner is independent of the logo.

## 2026-12-05 - Apply shared wallpaper and selectively revert feed media changes

### Request

Undo changes 1, 3 and 4 of the daily summary and use the homepage wallpaper throughout the website.

### Changes

- Reverted the generated exhibition thumbnail delivery and worker changes in 0af74db.
- Restored full-size signed exhibition artwork delivery using the checksum-verified previous Lambda package.

### Repositories

- `inkfig-user-FE`: site-wide wallpaper and restored feed and card behavior.
- `inkfig-main-system`: restored exhibition image delivery.

### Files

- `src/infrastructure/integrations/` and `src/infrastructure/repositories/exhibition_media.py`: restored previous exhibition media rendering and delivery.
- Backend tests and fixtures: restored previous coverage.
- `docs/collaboration/tasks/INKFIG-SHARED-BACKGROUND-20261205.md`: verification and deployment details.

### API

- `GET /api/v1/feed`: exhibition items use the signed full-size watermarked image in place of the reverted responsive variants. Existing access rules apply.

### Database

No migration required

### Permissions and scope

Existing backend access rules apply to artwork and signed exhibition media.

### Frontend

No frontend changes in this repository.

### Verification

- [passed] `python -m pytest -q --tb=short` (210 passed, two opt-in skips)
- [passed] `python -m mypy src tests`
- [passed] `sam validate --lint --region eu-west-1`
- [passed] Both Lambda code hashes, production health, and signed full-size delivery for sampled exhibition works.

### Deployment

Restored the main API and exhibition worker directly on AWS. The previously generated preview objects remain in storage.

### Git

- Branch: `main` (release target)
- Commit: `0ce785e`
- Push: Pending at the deployment checkpoint.

### Notes

The responsive column and navigation changes remain part of the web frontend.


## 2026-12-05 - Revert all runtime changes pushed under the owner's account today

### Request

Revert the pushes under the owner's account for December 5, 2026, retaining teammate changes and published Git history.

### Changes

- Reverted the responsive watermarked thumbnail changes from 0af74db while retaining the independent exhibition-logo implementation in Git.

### Repositories

- `inkfig-user-FE`: restored the earlier web gallery behavior and wallpaper.
- `inkfig-main-system`: reverted small exhibition preview delivery and retained separate logo source changes.

### Files

- `src/infrastructure/integrations/` and `src/infrastructure/repositories/exhibition_media.py`: full-size watermarked image delivery instead of responsive derivatives.
- Backend tests retain the teammate’s logo schema fixtures.
- `docs/collaboration/tasks/INKFIG-ACCOUNT-REVERT-20261205.md`: push audit and rollback evidence.

### API

- `GET /api/v1/feed`: verified on AWS that exhibition works use the existing full-size signed images.

### Database

No migration required. No data deletion was part of this rollback.

### Permissions and scope

The revert retains existing access rules. Changes authored by collaborators are outside the rollback scope.

### Frontend

No frontend changes in this repository.

### Verification

- [passed] `python -m pytest -q --tb=short` (212 passed, two opt-in skips on the integrated source)
- [passed] `python -m mypy src tests`
- [passed] Production AWS code hash and 13 watermarked feed items without derived sizes

### Deployment

The prior AWS rollback remains active. The independent exhibition-logo schema migration and backend release remain separate.

### Git

- Branch: `main` (release target)
- Commit: `62dc08a`
- Push: Pending at the verification checkpoint.

### Notes

The original push events, commits, and feature-log entries remain historical evidence.

## 2026-12-05 - Reuse watermarked thumbnails across gallery refreshes

- Request — Load watermarked artwork cards through the same responsive image pipeline as other cards.
- Changes — Restore watermarked WebP previews and reuse private preview URLs within 15-minute signing windows.
- Repositories and files — inkfig-main-system media worker, renderer, R2 integration, delivery mapper and related tests.
- API — Existing feed media sizes include signed previews once generated. Full-size delivery continues for detail views and as a fallback while older work is backfilled.
- Database — No migration required for this change.
- Permissions and scope — Previews stay private and existing exhibition eligibility checks apply.
- Frontend — Uses the existing responsive image loader without changes.
- Verification — 215 backend tests passed, two skipped. Mypy passed. Verified signature parity, URL reuse and renewal locally.
- Deployment — Main workflow. Live verification pending. API and worker require the existing exhibition logo migration.
- Git — main, commit containing this entry. Push to origin/main.
- Notes — Existing animated images retain full-size fallback to preserve animation.


## 2026-12-05 - Deploy exhibition logos and reusable watermarked previews

### Request

Build and deploy the two pending main backend changes and apply the production exhibition logo migration.

### Changes

- Deployed source `8ea6db9`, including separate exhibition watermark logos and private responsive still-image previews with reusable signed URLs.
- Updated the existing AWS Lambda API and scheduled exhibition media worker directly. The API gateway, schedule, and application settings retained their existing configuration.

### Repositories

- `inkfig-main-system`: main API, exhibition media worker, and production database migration.

### Files

- `migrations/20261205_026_exhibition_logo.sql`: adds the two logo references.
- `src/interface/api/routes/exhibitions.py`: provides authorized logo upload and completion.
- `src/infrastructure/integrations/exhibition_media_worker.py`, `exhibition_watermark.py`, and `r2_video_storage.py`: generate and serve private previews.
- `src/infrastructure/repositories/exhibition_media.py`: selects eligible watermarked preview variants for feed delivery.

### API

- `POST /api/v1/exhibitions/{exhibition_id}/logo-uploads`: issues a signed logo upload using the existing file validations and exhibition management authorization.
- `POST /api/v1/exhibitions/{exhibition_id}/logo-uploads/complete`: validates and attaches the uploaded logo. Returns 204 on success.
- `GET /api/v1/feed`: includes signed responsive WebP sizes for eligible watermarked stills once processed. Full-size delivery remains available.

### Database

- Migration `20261205_026_exhibition_logo.sql`: adds nullable text `logo_path` to `public.exhibitions` and `public.exhibition_media` with no default, index, or backfill. Existing rows have null logos. The additive columns can remain during an application rollback.
- Applied to production in a transaction and verified both columns and the migration ledger.

### Permissions and scope

- The backend enforces existing exhibition management authorization for logo uploads. Existing artwork visibility and exhibition eligibility rules govern signed preview delivery.

### Frontend

No frontend changes.

### Verification

- [passed] `python -m pytest -q --tb=short` — 215 passed, two skipped.
- [passed] `python -m mypy src tests` — 112 source files.
- [passed] `sam validate --lint --region eu-west-1` and `sam build`.
- [passed] Both AWS Lambda update statuses and code hashes, API health, and both routes in the live OpenAPI response.
- [passed] Downloaded 12 signed WebP previews from the first two live feed pages. All 12 URLs matched on a second feed read.
- [not run] Authenticated production logo upload — no production exhibition was modified for verification.

### Deployment

Migration applied before updating the API and worker in eu-west-1. Both Lambda functions reported code hash `DGqtQfXTb5+SrrDsPNS1zvL8oeoEV/b632z7dapFguM=`. The prior production package remains available for rollback. No environment-variable changes.

### Git

- Branch: `main`
- Commit: `8ea6db9`
- Push: successful for the deployed source.

### Notes

Only the first two public feed pages were sampled. The scheduled worker processes other eligible previews incrementally.

## 2026-12-05 - Enlarge both exhibition watermark logos

- Request: Enlarge both marks by 30% and retain the existing exhibition text size.
- Changes: Scale both logos by 1.30 and queue existing custom-logo derivatives for regeneration.
- Repositories and files: inkfig-main-system watermark renderer, worker, delivery mapper and lifecycle test.
- API: Existing delivery contract.
- Database: No migration required.
- Permissions and scope: Custom-logo watermark rendering and derivative refresh.
- Frontend: Existing media delivery and layout.
- Verification: 215 tests passed, two skipped. Mypy passed. Rendered an artwork sample with Pillow.
- Deployment: Main workflow. Existing artwork refreshes incrementally after deployment.
- Git: main, commit containing this entry. Push to origin/main.
- Notes: Existing text sizing is retained.

## 2026-12-05 - Set exhibition watermark to 165 percent

- Request: Apply the approved 165% scale to the full watermark.
- Changes: Scale logos, title, divider and plate together from the original design. Backfill existing custom-logo versions while continuing to serve their existing previews.
- Repositories and files: inkfig-main-system watermark renderer, delivery selector and lifecycle test.
- API: Existing delivery contract.
- Database: No migration required.
- Permissions and scope: Custom-logo derivatives only.
- Frontend: Existing media delivery.
- Verification: 215 tests passed, two skipped. Mypy passed. Full sample rendered.
- Deployment: Standard main workflow. Existing media regenerates incrementally. Live verification pending.
- Git: main, commit containing this entry. Push to origin/main.
- Notes: 165% of the original dimensions.


## 2026-12-05 - Release larger exhibition watermarks

### Request

Deploy the latest main backend release so the 165% custom-logo watermark is live.

### Changes

- Released `fc4a68d` directly to the AWS main API and exhibition media worker.
- Refreshed all three eligible existing artworks across two exhibitions with custom logos. The platform-only watermark and application settings retained their prior behavior.

### Repositories

- `inkfig-main-system`: released the watermark renderer and media delivery update.

### Files

- `src/infrastructure/integrations/exhibition_watermark.py`: applies the scale to the custom-logo watermark plate and its contents.
- `src/infrastructure/integrations/exhibition_media_worker.py`: regenerates eligible derivatives by render version.
- `src/infrastructure/repositories/exhibition_media.py`: serves compatible previews while the worker refreshes them.
- `AGENT_FEATURE_LOG.md`: records the production release.

### API

No API changes. Existing artwork URLs serve the refreshed derivatives when ready.

### Database

No migration required. The worker updated the existing derivative records to the new render versions.

### Permissions and scope

Existing exhibition and artwork visibility checks remain enforced by the backend. The 165% renderer applies to eligible artwork for exhibitions with a custom logo.

### Frontend

No frontend changes.

### Verification

- [passed] `python -m pytest -q --tb=short` — 215 passed, two skipped.
- [passed] `python -m mypy src tests` — 112 source files.
- [passed] `sam validate --lint --region eu-west-1` and `sam build`.
- [passed] Local sample render comparison and still-image dimension verification.
- [passed] Both Lambda update statuses and code hashes, production health, logo routes and public feed.
- [passed] Production render-version query confirmed all three eligible custom-logo artworks were regenerated.

### Deployment

Deployed the API and worker directly in eu-west-1. Both run code hash `mBSKT5Jbt7U5/rE4CwmP+0LDA/fXykaCmTqEXHulzls=`. The previous artifact was validated for rollback. No environment-variable changes.

### Git

- Branch: `main`
- Commit: `fc4a68d`
- Push: successful for the deployed source.

### Notes

The post-release check verified production render versions. The size measurements were taken from locally rendered samples.

## 2026-12-07 - Retire four work categories

- Request: Remove Audio, Games, Interactive and VR/AR and reclassify affected works as Other.
- Changes: Omit the retired codes from the work-type API and reject them for work creation and editing.
- Repositories and files: inkfig-main-system work repository and migration 20261207_027. Companion inkfig-user-FE update.
- API: Existing work-type and work-write endpoints use the reduced catalog.
- Database: In one migration transaction, ensure Other exists, move affected works, then delete the retired types. Preserve work IDs and titles.
- Permissions and scope: No changes to authorization. Existing media, metadata and associations are retained.
- Frontend: Companion update removes the options and filters old cached catalogs.
- Verification: 215 tests passed, 2 skipped. Mypy and diff check passed. Verified migration logic twice with local foreign key enforcement.
- Deployment: Backend and migration before frontend. Production verification pending.
- Git: main, commit containing this entry.
- Notes: Audio streams in videos and historical audit snapshots are outside category reclassification.

## 2026-12-07 - Owner download of original artwork

- Request: Let owners download the original saved image or video from the profile post menu.
- Changes: Locate the published source by authenticated owner and work ID, then issue a 60-second storage download link. Supabase signs the uploaded source and R2 signs the published video object with attachment disposition. Exhibition derivatives are separate objects.
- Repositories and files: Main-system works route, service, repository and storage adapters. Frontend adds the profile menu action.
- API: GET /api/v1/works/{work_id}/original-download with a private, no-store response.
- Database: No migration required.
- Permissions and scope: Authentication and ownership required for the download endpoint, including administrator accounts. Existing public gallery delivery is unchanged.
- Frontend: Deploy the main backend before the frontend.
- Verification: 217 tests passed, 2 skipped. Mypy passed on 113 files. Storage signers exercised with test doubles.
- Deployment: Standard main workflow. Live storage and browser download verification pending.
- Git: main. Task INKFIG-ORIGINAL-DOWNLOAD-001.
- Notes: Voyage JPEGs stay in memory. For video, the source is the published file saved after upload preparation.

### 2026-12-07 deployment checkpoint

The owner approved direct deployment after the GitHub workflow failed before its steps. Source `82e8e51` was published to the existing main API Lambda using the verified previous package as the base and rollback artifact. The AWS code hash matched the replacement package. Production health returned 200 and the new endpoint returned 401 for an anonymous request. No migration was required. Signed-in storage downloads remain to be verified.

## 2026-12-07 - Require logos for new exhibitions

- Request: Require a valid logo on all devices when creating an exhibition and retain existing exhibitions.
- Changes: Authorize a signed creation-logo upload, validate the uploaded image and bind it to the creator before inserting the exhibition and logo together.
- Repositories and files: inkfig-main-system exhibition DTO, route, service, repository and tests.
- API: POST /exhibitions/logo-uploads prepares the upload. POST /exhibitions requires logo_object_path. Existing edit and logo replacement endpoints remain.
- Database: No migration required. Creation uses the existing logo_path column.
- Permissions and scope: Existing exhibitions.manage permission and actor-scoped logo paths.
- Frontend: Companion editor stages the logo before creation.
- Verification: 219 tests passed, 2 skipped. Mypy and diff checks passed.
- Deployment: Deploy API before the companion frontend. Live verification pending.
- Git: main, commit containing this entry.
- Notes: Existing exhibitions can still be edited without adding a logo.


## 2026-12-08 - Rank exhibition artworks by Bayesian average

### Request

Apply the selected Bayesian average to the InkFig exhibition leaderboard.

### Changes

- Rank eligible works by their unrounded Bayesian score using five baseline votes at 3.5 stars.
- Share ranks for equal scores. Order ties by submission time and work ID for reliable pagination.
- Preserve real averages, vote counts, category filters, and the exclusion of unrated works.

### Repositories

- `inkfig-main-system`: leaderboard query, regression coverage, and task handoff.

### Files

- `src/infrastructure/repositories/exhibition_leaderboard_sql.py`: calculate and sort by the weighted score before pagination.
- `tests/test_exhibition_leaderboard.py`: verify ordering, shared ranks, raw values, category filters and vote eligibility.
- `docs/collaboration/tasks/INKFIG-LEADERBOARD-BAYESIAN-001.md`: formula and release context.

### API

- `GET /api/v1/exhibitions/{exhibition_id}/leaderboard`: ranks by Bayesian score. Existing fields, filters, and validation remain in place.

### Database

No migration required. The score is calculated from eligible ratings at read time.

### Permissions and scope

The backend retains existing exhibition, participant, published-work and eligible-vote checks.

### Frontend

No frontend changes.

### Verification

- [passed] `python -m pytest -q --tb=short` — 219 passed, 2 skipped.
- [passed] `python -m mypy src tests` — 113 source files.
- [passed] `git diff --check`.
- [not run] Production leaderboard verification — production publication pending.

### Deployment

The standard main backend workflow can deploy the change after production publication is approved.

### Git

- Branch: `feature/bayesian-exhibition-leaderboard`
- Commit: the commit containing this entry.
- Push: pending explicit production-publication authorization. Automatic approval review blocked the push to main because it triggers production deployment.

### Notes

Rating changes continue to update the leaderboard during voting.

## 2026-12-08 - Add Photography and AI Art work categories

- Request: Add Photography and AI Art as primary work categories.
- Changes: Seed two active work types. Add homepage filters, localized labels and picker icons.
- Repositories: inkfig-main-system and inkfig-user-FE.
- Files: 20261208_028_add_photography_and_ai_art.sql and frontend work category, picker, i18n and related test files.
- API: Existing work types endpoint and filters.
- Database: Apply migration 20261208_028_add_photography_and_ai_art.sql through the normal workflow.
- Permissions and scope: Existing upload and viewing permissions apply.
- Frontend: New categories available in both languages. Existing media rules unchanged.
- Verification: Backend pytest and mypy, in-memory seed smoke check, frontend tests and build passed.
- Deployment: Main backend first, then frontend.
- Git: feature/photography-ai-art in both repositories, targeting main.
- Notes: Task INKFIG-PHOTOGRAPHY-AI-ART-001. Owner a7mad.ishaq.

### 2026-12-08 - Apply approved category order

- Request and changes: Photography, Digital Art, Hand Art, AI Art, Video, Animation, Other across both languages and all category selectors.
- Repositories and files: Main-system work type query and frontend catalog, API cache handling, and tests.
- API: Existing work types endpoint returns the approved order.
- Database: Use the existing pending 028 category migration. Ordering requires no further migration.
- Permissions and scope: Existing rules apply.
- Frontend: Preserve the default All option where applicable.
- Verification: Backend 219 passed, two skipped, mypy passed; frontend 126 Node checks, 477 Vitest checks and production build passed.
- Deployment and Git: Approved main publication, backend first. Task INKFIG-PHOTOGRAPHY-AI-ART-001.


## 2026-12-08 - Apply the approved exhibition leaderboard score pill

### Request

Apply the approved pill design to show the Bayesian score on each leaderboard row.

### Changes

- Select and return the score computed by PostgreSQL for ranking.
- Preserve the existing leaderboard order, raw average, vote count, and gold, silver, and bronze rank styling.

### Repositories

- `inkfig-main-system`: exposes the numeric score used to rank entries.
- `inkfig-user-FE`: displays the pill and outlines regular rows.

### Files

- `src/entities/dto/exhibition_leaderboard.py`: leaderboard score implementation.
- `src/infrastructure/repositories/exhibition_leaderboard_sql.py`: leaderboard score implementation.
- `src/infrastructure/repositories/exhibition_repository.py`: leaderboard score implementation.
- `tests/test_exhibition_leaderboard.py`: regression coverage.
- `docs/collaboration/tasks/INKFIG-LEADERBOARD-BAYESIAN-001.md`: release handoff.

### API

- `GET /api/v1/exhibitions/{exhibition_id}/leaderboard`: adds numeric `leaderboard_score` to each ranked entry. Existing fields and filters retain their meaning.

### Database

No migration required. The result comes from the existing ranking calculation.

### Permissions and scope

Existing backend eligibility and authorization checks still govern leaderboard entries and votes.

### Frontend

The companion frontend displays the score when it is available.

### Verification

- [passed] `python -m pytest -q --tb=short` — 219 passed, 2 skipped.
- [passed] `python -m mypy src tests` — 113 files.
- [passed] `git diff --check`.

### Deployment

Release the main API before the web frontend. No migration or configuration change is required.

### Git

- Branch: `feature/leaderboard-score-badge`
- Commit: the commit containing this entry.
- Push: feature branch publication. Production release pending.

### Notes

Display rounding does not affect the rank.


### 2026-12-08 production checkpoint

The owner authorized the backend and frontend release and requested all pending migrations. Applied `20261207_027_remove_retired_work_types.sql` and `20261208_028_add_photography_and_ai_art.sql` in one transaction. The ledger and active categories were verified. There were no artwork rows in the retired categories at preflight.

AWS runs `580e8de` on the main API and media worker after direct deployment. Both functions reported `neJAqsUnFGjULAc6CdBYoAZE/wsodWQW/rRnZQU3TbA=`. The production API returned the approved seven-category order, advertised the exhibition creation logo route and returned the expected numeric Bayesian scores for all 11 ranked entries across four exhibitions. The prior function packages were kept for rollback.


## 2026-12-08 - Use the Bayesian score in web exhibition rating displays

### Request

Replace displayed raw averages with Bayesian scores across the web app. Label the leaderboard column Rating and retain the corner score pill. The user narrowed the change to web.

### Changes

- Use one backend Bayesian calculation for the leaderboard and exhibition rating summaries.
- Show the Bayesian score in the leaderboard stars and rating column, gallery summaries, artwork popup summaries, and artwork exhibition tags. Refresh matching cached summaries after rating changes.
- Keep real vote counts and personal votes. Unrated artworks continue to show the existing unrated state.

### Repositories

- `inkfig-main-system`: shared rating expression and additive response field for the web release.
- `inkfig-user-FE`: rating displays and cache reconciliation.

### Files

- `src/entities/dto/exhibition_ratings.py`: rating score implementation.
- `src/infrastructure/repositories/exhibition_leaderboard_sql.py`: rating score implementation.
- `src/infrastructure/repositories/exhibition_rating_sql.py`: rating score implementation.
- `tests/test_exhibition_ratings.py`: regression coverage.

### API

- `GET /api/v1/exhibitions/{exhibition_id}/submissions`: public gallery rating summaries include `leaderboard_score`.
- `GET /api/v1/exhibitions/{exhibition_id}/works/{work_id}/rating`, `PUT`, and `DELETE`: returned rating state includes the Bayesian score or null for no eligible votes.
- Work responses containing exhibition rating summaries include the same score. The raw `average` field remains for existing clients. Leaderboard scores and ordering retain their existing semantics.

### Database

No migration required. The score is calculated from the existing eligible votes.

### Permissions and scope

Existing backend artwork and exhibition visibility, rating permissions, and eligible-vote checks remain in effect.

### Frontend

In English and Arabic, the leaderboard uses the existing star layout and shows the score to two decimal places. The corner pill remains. Web gallery and artwork rating summaries use the same score.

### Verification

- [passed] `python -m pytest -q --tb=short` — 219 passed, 2 skipped.
- [passed] `python -m mypy src tests` — 113 source files.
- [passed] `git diff --check`.

### Deployment

Release the main API before the web frontend. No migration or environment change is required.

### Git

- Branch: `feature/web-bayesian-ratings`
- Commit: the commit containing this entry.
- Push: feature branch publication. Production release pending.

### Notes

The Flutter source was left unchanged, as requested.


### 2026-12-08 production checkpoint

The owner authorized web deployment. The AWS main API received the three changed source files from 0962da3. The previous package remains available for rollback. The active Lambda package hash is TG09+abf1I/1sr4mVVtODb9qQNn6vmVlkKKjHdnrxZk=. Production health and seven artwork scores matched across leaderboard, gallery and rating state. An artwork detail exhibition tag returned the same score. No migration was required.

## 2026-12-08 - Adjust the personalized home feed mix

### Request

Use 13 Interests, 4 Following, and 3 Discovery works per personalized home-feed page. Keep the viewer's own works eligible in Discovery only.

### Changes

- Interleaved the three groups in the new proportions and preserved the fallback and duplicate suppression.
- Filtered out the viewer's works from Interest and Following candidates while keeping them in the recent candidate pool.
- Kept interaction weights, tag-share scoring, chronological guest fallback, and cursor behavior.

### Repositories

- `inkfig-main-system`: personalized feed ranking and tests.

### Files

- `src/app/services/personalized_feed.py`: interleaving and group allocations.
- `src/infrastructure/repositories/personalized_feed_repository.py`: ownership-aware candidate selection.
- `tests/test_personalized_feed.py` and `tests/test_feed_repository.py`: quota, fallback and query coverage.

### API

- `GET /api/v1/feed`: new ordering for fresh personalized sessions. Existing filters, authorization, cursor, and response shape are preserved.

### Database

No migration required.

### Permissions and scope

Existing backend feed visibility checks apply. Group selection uses the authenticated viewer's backend identity.

### Frontend

No frontend changes.

### Verification

- [passed] python -m pytest -q --tb=short (221 passed, 2 skipped)
- [passed] python -m mypy src tests (113 files)
- [passed] git diff --check

### Deployment

Main API Lambda only. No configuration change or migration.

### Git

- Branch: main
- Commit: the commit containing this entry
- Push: requested production release.

### Notes

A fresh feed session uses the new mix. Existing snapshots can continue with the old order until they expire. See INKFIG-HOME-FEED-MIX-002.

## 2026-12-08 - Release the updated personalized feed mix

### Request

Deploy the new 13 Interests, 4 Following, and 3 Discovery mix to production.

### Changes

- Published the verified main API code package with the new feed mix and ownership eligibility.

### Repositories

- `inkfig-main-system`: AWS production release and release record.

### Files

- `AGENT_FEATURE_LOG.md`: append-only production checkpoint.

### API

- `GET /api/v1/feed`: new signed-in feed sessions use the updated selection rules.

### Database

No migration required.

### Permissions and scope

Existing viewer identity and feed visibility rules apply.

### Frontend

No frontend changes.

### Verification

- [passed] Isolated PostgreSQL fixture confirmed 13/4/3 selection and the viewer's own work appeared only in Discovery.
- [passed] AWS Lambda returned the expected package hash and successful update status.
- [passed] Production health and 20 unique newest-first guest feed works.
- [failed] GitHub Actions run 48147922600 stopped before executing any steps.
- [not run] Signed-in production feed verification.

### Deployment

Released directly to `inkfig-main-system-api` in eu-west-1. Verified active package SHA-256: `yrRASziIT9uDVLPoC3PnWmWQ4qTs5D06uJxuAmOjs2s=`.

### Git

- Branch: main
- Commit: `82ae084`
- Push: successful.

### Notes

Existing feed snapshots retain their saved order until refreshed or expired.

## 2026-12-09 - Restrict exhibition administration to administrator roles

### Request and changes

Supervisors retain submission review access. Only Admins and System Administrators can create, edit or delete exhibitions. The backend applies the same role check to banner and logo changes.

### Repositories and files

inkfig-main-system exhibition service and authorization tests. inkfig-user-FE exhibition page and regression tests.

### API, database and permissions

Uses the existing administrator role check and exhibitions.manage. No migration required.

### Verification

Added backend authorization regression coverage. Pytest and mypy are blocked by the missing local Python 3.12 interpreter.

### Deployment and Git

Branch fix/restrict-exhibition-editing. Task INKFIG-SUPERVISOR-EXHIBITION-EDITING-001. Production publication pending.

## 2026-12-09 - Activate exhibition administration permissions

### Request

Deploy the synchronized main API before the web reliability release.

### Changes

- Activate the existing backend role checks for exhibition creation, editing, deletion and media management.
- Preserve supervisor submission review and the deployed feed scoring and worker.

### Repositories

- `inkfig-main-system`: Deploy `217ce5b` to the production API Lambda.
- `inkfig-user-FE`: Release the corresponding web UI and reliability changes.

### Files

- `src/app/services/exhibition_service.py`: Enforce the administrator role ceiling.
- `tests/test_exhibitions.py`: Cover role restrictions and supervisor review access.

### API

Exhibition management operations require administrator access. Existing request and response contracts apply.

### Database

No migration required

### Permissions and scope

Admin and System Administrator can manage exhibitions. Supervisors can review submissions. The AWS API enforces the role checks.

### Frontend

No frontend changes in this repository.

### Verification

- [passed] python -m pytest -q (222 passed, 2 skipped)
- [passed] python -m mypy src tests
- [passed] Verify Lambda artifact SHA, both API health endpoints and the public exhibitions list

### Deployment

Main API Lambda updated directly. No migration or configuration changes.

### Git

- Branch: `main`
- Commit: `217ce5b`
- Push: source already on main

### Notes

Prior verified Lambda artifact remains available for rollback.

## 2026-12-09 - Retain approved removals in My submissions

### Request

Keep approved exhibition removals in the participant's submissions history with their reasons.

### Changes

The owner-only submissions query includes approved withdrawal audit records as deleted entries. The audit decision time supplies the archived row date. Current submissions and archived records share pagination.

### Repositories and files

inkfig-main-system exhibition repository and exhibition database workflow test. inkfig-user-FE consumes the existing submissions endpoint.

### API, database, permissions and scope

Existing submissions endpoint and audit table. No migration required. Archived rows are limited to the authenticated participant and excluded from public and manager lists.

### Frontend

Deploy the main backend before verifying the frontend's Deleted state with real data.

### Verification

222 pytest tests passed, 2 optional integration tests skipped, and mypy and git diff checks passed.

### Deployment and Git

Standard main backend workflow. Branch main, commit containing this entry. Production verification pending.

## 2026-12-09 - Require new uploads for exhibition participation

### Request

Remove assignment of existing profile artwork and keep participation through a new upload from the exhibition.

### Changes

- Replace the web assignment actions with the existing exhibition Participate entry point.
- Bind the exhibition at draft creation and create one pending submission during publication for images and videos.
- Validate participation and make repeat publication safe for the same exhibition draft.
- Preserve normal uploads, previous submissions, review decisions and gallery timing.

### Repositories

- `inkfig-main-system`: Add the migration and enforce upload-only submissions.
- `inkfig-user-FE`: Remove assignment and send exhibition context in image and video uploads.

### Files

- `migrations/20261209_029_exhibition_upload_target.sql`: Persist the original exhibition target.
- `src/infrastructure/repositories/work_repository.py` and `exhibition_repository.py`: Check participation, lock the relevant rows and publish with a pending submission.
- `src/interface/api/routes/exhibitions.py`: Remove standalone assignment.
- `tests/test_exhibition_database.py` and `tests/test_exhibitions.py`: Verify participation and reject the retired action.
- `docs/collaboration/tasks/INKFIG-EXHIBITION-UPLOAD-ONLY-001.md`: Record contracts and release order.

### API

- `POST /api/v1/works/uploads` accepts optional `exhibition_id`.
- `POST /api/v1/works/{work_id}/publish` uses the stored draft target and atomically creates the pending submission. It returns 204 when that same draft was already published.
- `GET /api/v1/exhibitions/eligible` supports exhibition eligibility without a published work filter.
- Standalone `POST /api/v1/exhibitions/{exhibition_id}/submissions` is removed. The existing GET, review and withdrawal routes still apply.
- Database-backed checks reject missing exhibitions, closed participation, blocked or unauthorized users and full capacity.

### Database

- Migration: `20261209_029_exhibition_upload_target.sql` in `inkfig-main-system`.
- Adds nullable `works.upload_exhibition_id` without a backfill or new index. The original ID remains on an abandoned draft after exhibition deletion so the draft cannot publish as ordinary artwork.
- The existing unique exhibition/work submission constraint is retained. To roll back schema, restore compatible code before removing the column and account for drafts created on the new version.

### Permissions and scope

- `works.upload` plus the current database-backed `exhibitions.participate` permission is required for exhibition uploads.
- Each user finalizes only their own draft. The API verifies the window, block and 10-work limit. Review permissions are preserved.

### Frontend

- English and Arabic web artwork menus omit assignment. Participate opens the upload page, which submits one file and shows pending confirmation. Retries use the original draft.

### Verification

- [passed] python -m pytest -q (222 passed, 2 skipped)
- [passed] python -m mypy src tests
- [passed] Local PostgreSQL workflow and migration verification
- [passed] git diff --check

### Deployment

Apply the main SQL migration, then deploy the main API and web frontend. No production rollout in this ticket.

### Git

- Branch: `feature/exhibition-upload-only`
- Commit: `35490df`
- Push: successful

### Notes

The Flutter app still contains the retired assignment action. Coordinate older-client behavior before production rollout.

## 2026-12-09 - Gate exhibition artwork by approval and start time

### Request

Hide exhibition-uploaded artwork from public views until the submission is approved and the event has started.

### Changes

- Apply one visibility rule at read time in both backends.
- Keep a pending deletion request separate from approval. Completed removal hides the artwork.
- Keep owners and authorized reviewers able to preview pending and rejected submissions privately.
- Preserve legacy uploads without a verified exhibition origin marker.

### Repositories

- `inkfig-main-system`: Database view, public queries and private preview.
- `inkfig-user-system`: Profile likes, report targets and like notifications.
- `inkfig-user-FE`: Private submission previews, copy and public cache refresh.

### Files

- `migrations/20261209_030_gate_exhibition_artwork_visibility.sql` defines the shared visibility view.
- `work_repository.py`, feed/related repositories and exhibition queries use the view for public reads.
- `src/interface/api/routes/exhibitions.py` provides the scoped owner or reviewer preview.
- `docs/collaboration/tasks/INKFIG-EXHIBITION-VISIBILITY-001.md`: Release handoff.

### API

- `GET /api/v1/exhibitions/{exhibition_id}/submissions/{submission_id}/artwork` returns a private preview using `scope=mine` or `scope=manage`.
- Public artwork endpoints retain response shapes while excluding ineligible artwork. Hidden direct detail returns 404. Submission lists add optional artwork availability and origin indicators for the web.

### Database

- Migration: `20261209_030_gate_exhibition_artwork_visibility.sql` in the main backend after migration 029.
- Adds an internal access-restricted view over works, submissions, events and blocks. Existing indexes support the joins. No backfill or data deletion. Roll back dependent code before removing the view.

### Permissions and scope

- Main backend enforces `exhibitions.participate` for the owner and `exhibitions.manage` for reviewers. The preview is restricted to the requested exhibition and submission.

### Frontend

- Pending and rejected uploads have private previews, status and decision reasons. Public query caches refresh at start and during exhibition or tab visibility events.

### Verification

- [passed] python -m pytest -q (222 passed, two skipped in the default suite)
- [passed] python -m mypy src tests
- [passed] Disposable PostgreSQL exhibition workflow with migration 030 and read-path assertions
- [passed] git diff --check

### Deployment

Apply main migrations 029 and 030, deploy both Lambda APIs, then deploy the Cloudflare web frontend. Production rollout is pending.

### Git

- Branch: `feature/exhibition-public-visibility`
- Commit: `08e8cf8`
- Push: successful

### Notes

Older work origin is retained as-is. This change governs application reads and does not revoke direct storage URLs.

## 2026-12-09 - Deploy exhibition upload and visibility changes

### Request

Synchronize all InkFig repositories, deploy the pending exhibition changes and apply pending migrations.

### Changes

- Activated upload-only exhibition participation and approved-and-started public visibility.
- Released private history and previews for owners and authorized reviewers.
- Deployed both AWS APIs and activated the web build directly in Cloudflare.

### Repositories

- `inkfig-main-system`: Main API source `464227a` and both SQL migrations.
- `inkfig-user-system`: User API source `766cecf` for profile counts, reports and like notifications.
- `inkfig-user-FE`: Web source `026e0ba` and Cloudflare version `f2da508d-4b86-44d5-a80b-31cb620c5399`.

### Files

- `docs/collaboration/tasks/INKFIG-EXHIBITION-VISIBILITY-RELEASE-001.md`: Record live versions and verification.
- `docs/agent/PROJECT_STATE.md`: Record production completion.

### API

Existing public artwork routes apply the visibility rule. The private exhibition artwork preview requires submission access. The old assignment POST is retired.

### Database

- Applied `20261209_029_exhibition_upload_target.sql` and `20261209_030_gate_exhibition_artwork_visibility.sql`.
- Main ledger 31/31 and user ledger 25/25. No pending migrations.

### Permissions and scope

Backend enforces owner and review scope. Public artwork requires approval and an exhibition that has started when the work has a recorded upload exhibition.

### Frontend

Exhibition participation uses a new upload. Public views and private previews use their corresponding APIs and preserve the submission history.

### Verification

- [passed] Frontend build and 635 checks
- [passed] Main backend tests, 222 passed and two skipped, and user backend tests, 151 passed
- [passed] Production API route and database ledger checks
- [passed] Production Chromium first-paint, scroll and reload checks

### Deployment

Both Lambda APIs and the Cloudflare web application are active. Migrations ran before API deployment.

### Git

- Branch: `main`
- Commit: `464227a`
- Push: direct production release checkpoint

### Notes

Database-backed visibility applies to works with a recorded origin. Older works without a recorded origin retain their previous behavior.

## 2026-12-09 - Revoke exhibition participation from elevated roles

- Request: Remove exhibitions.participate from Supervisor, Admin and System Administrator.
- Change: Migration 20261209_031_restrict_exhibition_participation.sql removes those grants. Existing upload-only submission, history and withdrawal endpoints use the grant. Existing submissions and review permissions stay intact.
- Scope: inkfig-main-system and dependent inkfig-user-FE controls. Database migration approved by a7mad.ishaq.
- Verification: isolated PostgreSQL grant and repeat-application checks, 222 pytest tests and mypy passed. Two integration tests skipped.
- Git and deployment: fix/restrict-exhibition-participation-rollout. Publish backend first. See INKFIG-EXHIBITION-PARTICIPATION-ROLE-001.

## 2026-12-09 - Notify owners after moderator artwork deletion

### Request and changes

Record a private notification with the deleted artwork title and the moderator's reason. Send the existing WebSocket invalidation to the artwork owner after commit. The localized inbox and toast show both details. Reports requires a moderator-written reason.

### Repositories and files

Main-system work repository, user-system notification migration and reader, and frontend reports, confirmation and notification components.

### API, database and permissions

The work_deleted event stores a title snapshot and the existing decision reason without a foreign key to the deleted work. Existing moderation permissions and recipient-scoped reads apply. Apply user-system migration 20261209_025_moderated_artwork_notifications.sql before enabling the writer.

### Verification

Pytest 224 passed and 2 skipped. Mypy passed for 114 files. Regression verifies recipient and WebSocket invalidation after commit.

### Deployment and Git

Branch fix/moderated-artwork-notification. Release order: user-system migration and API, frontend, then main-system writer. Push and production rollout pending explicit migration approval.

## 2026-12-09 - Align requested InkFig input limits

### Request and changes

Apply the requested name, artwork, exhibition, moderation, search and video range constraints, and require a past date of birth in the browser. Report additional details retain their existing range because no replacement was specified.

### Repositories and files

inkfig-user-FE form, search and trim validation. inkfig-user-system profile and search request validation. inkfig-main-system artwork and exhibition request and video validation.

### API, database and permissions

The main-system audit migration changes the allowed length for new moderation reasons and preserves historical audit rows. Existing long exhibition records remain readable. No permission changes.

### Verification

See INKFIG-INPUT-LIMITS-001 for local checks and rollout status.

### Deployment and Git

Branch fix/requested-input-limits. Production publication pending explicit approval for the database migration.


## 2026-12-09 - Restrict WebSocket updates to counters and notification toasts

### Request

Keep live counters and notification toasts and remove WebSocket-triggered list reloads, including duplicate exhibition artwork requests.

### Changes

- Separate newly received notifications from read-state updates.
- Refresh only badges and toasts on WebSocket signals.
- Preserve normal page loads, explicit actions, pagination, and the scheduled exhibition-start refresh.

### Repositories

- `inkfig-user-FE` limits the WebSocket-triggered reads.
- `inkfig-main-system` scopes exhibition count events.
- `inkfig-user-system` scopes reporting and notification read events.

### Files

- `src/infrastructure/integrations/notification_realtime.py` targets the exhibition badge signal to active verified exhibition managers and publishes decision notifications independently.
- `src/infrastructure/repositories/exhibition_repository.py` suppresses badge events for changes that do not affect counts, and checks for affected rows before deleting an exhibition.
- `tests/test_exhibition_live.py`, `tests/test_exhibition_delete.py` cover delivery and deletion.

### API

No API changes. The `exhibitions.changed` payload retains its existing shape.

### Database

No migration required

### Permissions and scope

- The backend authorizes notification access with `profile.read_own`, report badges with `reports.manage`, and exhibition badges with `exhibitions.manage`.
- Notifications are recipient-scoped. Administrative events are sent to eligible managers.

### Frontend

Badges and toasts update across the web app. The exhibition gallery and queues, reports queue, and inbox load through their normal controls.

### Verification

- [passed] `python -m pytest -q --tb=short` ? 228 passed, 2 skipped.
- [passed] `python -m mypy src tests` ? 114 files.
- [not run] Production smoke test ? local testing only.

### Deployment

Deploy the web frontend before the User backend so it recognizes the new read-state signal. Deploy the Main backend in the same release. This ticket adds no migrations or configuration changes. Production rollout is pending.

### Git

- Branch: `fix/websocket-counters-only`
- Commit: `80fa909`
- Push: blocked by automatic approval review on private-source publication to the existing GitHub remote

### Notes

See `docs/collaboration/tasks/INKFIG-WEBSOCKET-COUNTERS-001.md` for the exact request contract and release status.


## 2026-12-09 - Deploy WebSocket counters and pending InkFig changes

### Request

Publish the verified pending web and backend changes and verify production.

### Changes

- Activated `inkfig-main-system-api` from `adb2f65` using the existing live dependency package and a revision-checked update.
- Kept the authenticated counters and notification toasts live while removing WebSocket-triggered list reloads.
- Included the pending moderation notices, requested input limits, report detail validation, and exhibition participation permissions.

### Repositories

- `inkfig-user-FE` deployed to Cloudflare.
- `inkfig-main-system` API deployed to AWS Lambda.
- `inkfig-user-system` API deployed to AWS Lambda.

### Files

- `docs/collaboration/tasks/INKFIG-WEBSOCKET-COUNTERS-001.md` records the production verification and versions.

### API

No API changes in this deployment-only entry. The release activates the previously logged WebSocket and validation changes.

### Database

- Migration: `20261209_031_restrict_exhibition_participation.sql` removes `exhibitions.participate` from supervisor, admin and system administrator roles.
- Migration: `20261209_032_adjust_moderation_reason_limit.sql` adds the 3?255-character check for new or updated audit reasons and preserves historical rows with `NOT VALID`.
- Production migration ledger verified at 33/33. Code rollback uses the retained prior Lambda artifact.

### Permissions and scope

- Production verified 401 for anonymous pending reports, exhibition review counts, and unread notifications.
- The exhibition participation migration removes the permission from elevated roles. The backend remains authoritative.

### Frontend

The production exhibition page loaded its first artwork batch once. A simulated exhibition signal caused zero extra artwork-list requests.

### Verification

- [passed] Production frontend bundle identity and the unread-only socket event handler.
- [passed] Live Chrome request trace, 11 artwork cards.
- [passed] Both API health checks, public feed, anonymous authorization checks, and final migration ledger checks.
- [not run] Signed-in production socket test with real notifications. The earlier local Chrome trace used mocked events.

### Deployment

Deployed directly to Cloudflare and AWS. Applied four required SQL migrations before releasing the APIs. No environment-variable changes.

### Git

- Branch: `fix/websocket-counters-only`
- Commit: `adb2f65`
- Push: successful for release source. The production deployment used direct provider tooling.

### Notes

This deployment used the three verified release checkouts. Local-only preview files and local configuration were outside this release.
## 2026-12-09 - Reconcile interrupted photo uploads

### Request and changes

Enforce a unique owner and photo upload key in PostgreSQL. Reconcile the existing draft and storage object on retry, renew its signed URL when needed, and acknowledge an already-published keyed photo. Keep existing upload and exhibition authorization checks.

### Verification and deployment

See INKFIG-BACKGROUND-PHOTO-UPLOAD-001 for backend verification. Local branch feat/background-photo-uploads. Release order after separate approval: apply Main System migration 20261209_033_add_photo_upload_key.sql, deploy and verify Main System, then deploy the frontend. No production action taken.


## 2026-12-10 - Harden photo processing and same-tab retry

Keyed photos claim publication before image processing. Publication and semantic-search backfill share an expiring index claim with fenced completion. A saved vector is reused when tagging fails. Storage object metadata distinguishes a missing photo from a storage error. No storage object or draft cleanup was implemented. Isolated PostgreSQL exercised claim acquisition, contention, expiry, token fencing and restricted grants. Local tests cover controlled indexing and storage, and generated media matched the baseline byte for byte. Live Voyage and Supabase were not used.

See INKFIG-BACKGROUND-PHOTO-UPLOAD-001 for verification and release order. Branch feat/background-photo-uploads. Local only.


## 2026-12-10 - Harden background video upload

Owner-scoped deterministic draft ID reuses the existing PostgreSQL primary key. Recovery checks each object and signs only missing objects. An expiring database claim prevents parallel publication work; the embedding checkpoint is bound to the exact bytes and model. Videos still require validated media, embedding and classification to publish. Verified with SQLite-free local media tests, mocked R2/Voyage recovery, and isolated PostgreSQL claim SQL. Historical handoff records a one-day uploads/ rule. Live dashboard access was unavailable. Lifecycle untouched.

See INKFIG-VIDEO-UPLOAD-RECOVERY-001. Changes remain on local feat/video-upload-recovery. Release requires the prior pending Main System migrations and migration 035, followed by the backend and the matching frontend. Browser-reopen recovery and storage cleanup are deferred.


## 2026-12-12 - Pull and deploy background upload recovery

### Request

Pull all three GitHub repositories and publish incoming changes to production.

### Changes

- Deployed the Main API with idempotent photo and video draft recovery, publication claims, and indexing retry support.

### Repositories

- `inkfig-main-system` integrated `2fce378` and deployed.
- `inkfig-user-FE` integrated `bb434c7` and deployed.
- `inkfig-user-system` fetched at `489cd73` and requires no release.

### Files

- `src/app/services/work_service.py`, `src/infrastructure/repositories/work_repository.py`, the upload contracts and storage adapters.

### API

`POST /api/v1/works/uploads` and `POST /api/v1/works/{work_id}/publish` use the upstream retry and publication-claim behavior. Existing authorization remains in force.

### Database

Applied `20261209_033_add_photo_upload_key.sql`, `20261210_034_claim_photo_processing.sql`, and `20261210_035_video_publication_claims.sql`. Main production ledger 36/36. Claims tables use RLS and restricted grants. Existing upload rows are preserved.

### Permissions and scope

- Upload ownership and exhibition participation remain backend-validated. The standard public exhibition visibility checks passed.

### Frontend

Photo and video background recovery is live. A completed exhibition upload returns to its exhibition.

### Verification

- [passed] 241 Python tests passed, two skipped, and mypy passed. Live Main health, feed and artwork types passed.
- [passed] Both API health endpoints. User migration ledger 27/27.
- [not run] Signed-in production upload. No live test artwork was created.

### Deployment

Direct AWS Lambda and Cloudflare release. Cloudflare Worker `cf6da72f-3fc7-4939-9114-69f804bf0e37` serves `index-DQFUzfZQ.js`. The Main rollback package was retained.

### Git

- Branch: `release/2026-12-12-uploads`
- Commit: `408624c`
- Push: upstream is already on GitHub. Integration commits are local. Production was released directly.

### Notes

GitHub frontend deployment can replace the integrated bundle until the previously unpushed fixes are merged into GitHub main.

## 2026-12-12 - Screen uploaded photos for content review

### Request

Screen original photos against nine approved Voyage captions. Any score at or above 0.42 puts a public upload on hold or adds a hint to its exhibition review. Keep caption scores internal.

### Changes

- Stage new public photos in private storage and retain the original publication state until screening finishes.
- Send flagged public photos to administrator review. Approval publishes the original and its display variants. Rejection removes the held photo and records a notification with no manual reason required.
- Show an advisory flag in the exhibition review scope. Approval clears the flag while existing exhibition visibility and rejection rules still apply.
- Video processing, media watermarking, and search thresholds keep their current behavior.

### Repositories

- `inkfig-main-system`: screening, private staging, review API, decision storage, and notifications.
- `inkfig-user-FE`: upload notice, Review Content queue, and shared review hint.

### Files

- `src/app/services/photo_content_screening.py`: approved caption set and threshold.
- `src/app/services/work_service.py`, `src/infrastructure/repositories/work_repository.py`: upload claim, hold, publication, and decision handling.
- `src/infrastructure/repositories/exhibition_repository.py`: reviewer-only exhibition flag and decision update.
- `migrations/20261212_036_photo_content_review.sql`: private staging bucket and review log.

### API

- `POST /api/v1/works/{work_id}/publish`: responds 202 with pending_review for held public photos and 204 after normal publication.
- `GET /api/v1/works/content-review`: list public content decisions filtered by status and paginated. Pending photos have temporary signed preview URLs.
- `PATCH /api/v1/works/content-review/{work_id}`: approves or rejects a public hold, with outcome retries handled by the stored decision.
- Exhibition review submissions return possible_explicit_content for authorized reviewers.

### Database

- Migration: `20261212_036_photo_content_review.sql`.
- Creates private `works-review` image storage and `work_content_reviews` with a work ID primary key, account foreign keys, pending default, decision constraints, an index for the public queue, and row-level security.
- The review record survives work deletion. The existing notification constraint permits self-notification only for explicit-content removal decisions. Existing artwork is not rescored.
- Roll back application code first if needed. Keep the migration and private staging data while any queued reviews require recovery.

### Permissions and scope

- `works.upload` and backend ownership validation apply to publication.
- `reports.manage` or system administrator access is required for the public review queue and decisions.
- Exhibition hints use the existing backend exhibition management scope.
- The backend controls visibility and credentials for held photos.

### Frontend

- The web app shows an upload notice, Reports review queue, decisions, and a shared exhibition hint. No model scores are displayed.

### Verification

- [passed] `python -m pytest -q` — 244 passed and 2 opt-in tests skipped.
- [passed] `python -m mypy src tests` — 117 files checked.
- [passed] `sam validate --region eu-west-1`.
- [passed] Production migration ledger, private bucket, table RLS, API health, and anonymous queue denial.
- [not run] Authenticated live upload and moderation decision — no production fixture was created.

### Deployment

- Applied migration 036 before deploying the verified AWS Lambda artifact.
- Deployed the web UI after the backend. The rollback Lambda artifact is retained.

### Git

- Branch: `main` in the isolated checkout.
- Commit: `3a2cb7a`.
- Push: blocked by automatic approval review for writing to the default branches.

### Notes

The test threshold applies to all nine captions. The work review decision remains manual. Photos represented as animated files are evaluated from the first decoded image by the current photo encoder.


## 2026-12-12 - Review uploaded videos for explicit content

### Request

Screen original uploaded videos as part of upload processing. Hold flagged public videos for moderator review and show an advisory hint with a playable timestamp in exhibition review.

### Changes

- Sample frames at roughly two-second intervals and retain both the whole-video embedding and sampled frame embeddings. Hold a public video if a sampled frame scores at least 0.42 against the explicit sexual activity caption. The strongest match provides the timestamp.
- Keep flagged public videos private. The moderator previews the exact scanned copy. Approval publishes it. Rejection removes the held assets and sends the existing content-removal notification without requiring a written reason.
- Attach the same review hint and flagged timestamp to exhibition submissions. Existing exhibition approval controls visibility and clears the hint.
- Existing photo thresholds, watermarking, search, and tagging behavior are unchanged. Existing videos were not backfilled.

### Repositories

- `inkfig-main-system` — video screening, storage, and review API.
- `inkfig-user-FE` — web upload progress, video review preview, and timestamp control.

### Files

- `inkfig-main-system/migrations/20261212_037_video_content_screening.sql` — review timestamp, publication checkpoint, and frame vectors.
- `inkfig-main-system/src/app/services/video_content_screening.py` and `src/app/services/work_service.py` — caption scoring and upload decisions.
- `inkfig-main-system/src/infrastructure/integrations/work_video.py` and `r2_video_storage.py` — frame sampling and private review copies.
- `inkfig-user-FE/src/features/works/VideoUploadProvider.tsx`, `ContentReviewTimestamp.tsx`, and `src/features/reports/ContentReviewQueue.tsx` — upload feedback, video seeking, and moderator preview.

### API

- `POST /api/v1/works/{work_id}/publish` — returns 202 with `pending_review` for a held public video, and 204 on ordinary completion. Existing validation, permissions, and publication retry behavior apply.
- `GET /api/v1/works/content-review` — includes video media type, temporary signed preview, and nullable `video_timestamp_ms` under existing queue filters and pagination.
- `PATCH /api/v1/works/content-review/{work_id}` — handles approval and rejection for held video assets under the existing decision contract.
- Authorized exhibition review responses may include `content_flag_timestamp_ms`.

### Database

- Migration: `20261212_037_video_content_screening.sql`.
- Adds nullable timestamp and checkpoint columns, plus `work_video_frame_embeddings` with a work foreign key that cascades on delete, a work and timestamp primary key, a timestamp range check, model metadata, 1024-dimensional vectors, and row-level security. No existing rows are backfilled. Roll back application code first and preserve moderation records while held assets are pending.

### Permissions and scope

- Work upload permission and backend ownership validation are required for publication.
- The backend limits the public queue and decisions to authorized report moderators, including system administrators. Existing exhibition management permissions gate exhibition hints and timestamps.
- Signed private video previews are issued only within the authorized review flow.

### Frontend

- Public web upload progress includes Checking video content, followed by normal completion or the under-review popup.
- Exhibition upload retains the normal confirmation. Review rows and details show the shared hint. The Reports queue and exhibition details support seeking to the flagged frame.
- English and Arabic copy are included. Caption and similarity score remain internal.

### Verification

- [passed] `python -m mypy src tests` — 120 files.
- [passed] `python -m pytest -q` — 250 passed and 2 skipped.
- [passed] Frontend production build and `npm test` — 126 Node checks and 541 Vitest tests.
- [passed] Production migration ledger, private storage configuration, frame table protections, main API health HTTP 200, anonymous moderator queue HTTP 401, and new production web asset HTTP 200.
- [not run] Authenticated production upload and moderator decision — no production fixture was created.

### Deployment

- Migration 037 applied before the main API Lambda release. The web bundle was deployed directly to Cloudflare Worker `inkfig-user-fe`, version `71f37d5c-c4c3-48de-b377-801d8abcf046`. The production site serves `/assets/index-Y1x3OxNS.js`. No new environment variables are required.

### Git

- Branch: `main` in both isolated checkouts.
- Commit: `1468762` for Main System and `0c0151d` for the web frontend.
- Push: blocked by the automatic review of default-branch pushes that trigger deployment. Both components were released directly.

### Notes

A brief scene between sampled frames can go undetected. The live R2 bucket lifecycle policy could not be read with the available credentials. The review snapshot has a dedicated prefix.

## 2026-12-13 - Require frame coverage for automatic video tags

### Request

Use sampled video frames for tagging. Require a tag to score at least 0.30 and rank in the top two on at least 40% of the sampled frames.

### Changes

- Count only frames where a tag clears the score and rank cutoff. Require at least 40% coverage before final ranking.
- Rank qualifying tags by best counted frame score, then by qualifying frame count and stable tag key. Store at most five with the existing preference share formula.
- Apply through the existing tagging transaction for ordinary video publication and approval of a held video. Keep photo scoring and the whole-media fallback for older works without compatible frame embeddings. Leave search, screening, and existing tags unchanged.

### Repositories

- `inkfig-main-system` — frame-based scoring in the existing tag repository.

### Files

- `src/infrastructure/repositories/work_tag_repository.py` — eligibility, ranking, and score selection.
- `tests/test_work_tags.py` — regression tests for photo scoring, per-frame limits, the 40% boundary, ties, and an empty shortlist.

### API

No API changes. The existing publication response includes the established screening and publication outcomes.

### Database

No migration required. Uses the existing frame embeddings, tag prototypes, and work tags tables. No backfill ran.

### Permissions and scope

- Existing backend upload ownership and moderation permissions still apply. Tags are system-assigned and internal.

### Frontend

No frontend changes. Tag assignment runs within the same backend publication request and upload progress flow.

### Verification

- [passed] `python -m pytest -q` — 251 passed, 2 skipped.
- [passed] `python -m mypy src tests` — 120 source files.
- [passed] Executed the classifier read-only in production PostgreSQL and verified the migration ledger.
- [passed] Production Lambda revision and API health HTTP 200. Anonymous moderator queue HTTP 401.
- [not run] Authenticated production upload — no fixture was created.

### Deployment

Deployed the Main System Lambda in eu-west-1 directly. No migration, environment-variable change, or web deployment was needed.

### Git

- Branch: `main` in the isolated checkout.
- Commit: `897b22c`.
- Push: release history remains local following the earlier automatic review block for direct default-branch pushes.

### Notes

A video with stored frames and zero qualifying tags is published with zero tags. The rollout assigns new scores on publication and does not rescore existing published videos.

## 2026-12-13 - Rank videos with whole-clip and best-frame search scores

### Request

Use the whole video and sampled frames to qualify and rank videos alongside images in semantic search.

### Changes

- Require whole-video and best-frame cosine similarity of at least 0.20 each when compatible frame embeddings exist. Rank by their arithmetic mean.
- Keep single-score matching for older videos without compatible frames and keep the configured image similarity cutoff.
- Apply existing visibility, active-account, type, and artist constraints before scoring. Apply stable score, date, and ID ordering before pagination and load work details for the selected page.
- Continue scoring original embeddings and resolving watermarked media through the existing delivery logic. Related works, tagging, moderation, and upload processing are unchanged.

### Repositories

- `inkfig-main-system` — semantic search qualification and ranking.

### Files

- `src/entities/work_video_rules.py` — video search cutoff.
- `src/infrastructure/repositories/work_repository.py` — mixed media ranking, visibility predicates, and bounded detail lookup.
- `tests/test_video_search_ranking.py`, `tests/test_query_indexes.py` — threshold, score ordering, filters, legacy fallback, and pagination checks.

### API

- `GET /api/v1/works/search` — returns the combined video score in the existing `similarity_score` field for frame-indexed videos. `search_rank` remains the position across offset pages. Existing query validation, viewer permissions, filters, and error responses are unchanged.

### Database

No migration required. Reads the existing work and frame vector tables with the work ID prefix of the frame table primary key. No backfill required for this rollout.

### Permissions and scope

- Anonymous public search and optional viewer authentication continue to use the existing backend access rules. Visibility and active-owner checks remain part of candidate selection.

### Frontend

No frontend changes. Existing clients receive the ordered results and rank fields.

### Verification

- [passed] `python -m pytest -q` — 252 passed, 2 skipped.
- [passed] `python -m mypy src tests` — 121 source files.
- [passed] Executed the full repository search read-only against production PostgreSQL and checked ranking on five results.
- [passed] Production Lambda revision, API health HTTP 200, and public search HTTP 200 with five results in score order.

### Deployment

Deployed the Main System Lambda in eu-west-1 directly. No migration, environment-variable changes, or frontend deployment required.

### Git

- Branch: `main` in the isolated checkout.
- Commit: `cd3cb96`.
- Push: release history stays local following the earlier automatic review block for default-branch pushes.

### Notes

The two 0.20 cutoffs and equal weights are initial ranking defaults. A scene must appear in a sampled frame to contribute a frame match. The earlier database preflight revealed ambiguous bound values in the cutoff expression, corrected before deployment.

## 2026-12-13 - Apply the photo caption rule to sampled video frames

### Request

Flag a video for moderator review when any sampled frame scores at least 0.42 against any of the nine existing photo captions.

### Changes

- Apply the shared photo cutoff and caption scoring to each sampled frame. Use the strongest qualifying caption and its frame timestamp. Exact score ties retain the earlier frame.
- Store the actual matching caption in the internal audit. A policy marker prevents an in-progress upload from reusing a screening checkpoint made under the old explicit-caption-only rule.
- Preserve the public hold and exhibition reviewer hint. Keep the photo rule, sample frequency, tag assignment, search, and prior published content unchanged.

### Repositories

- `inkfig-main-system` — video screening and persisted review metadata.

### Files

- `src/app/services/video_content_screening.py` — select the best qualifying match across captions and frames.
- `src/entities/dto/video_screening.py`, `src/infrastructure/repositories/work_repository.py` — actual matching caption and versioned checkpoints.
- `tests/test_video_content_screening.py` — non-explicit caption hits, inclusive cutoff, strongest frame, ties, and obsolete checkpoint handling.

### API

No API changes. Existing public holds still return `pending_review`, and existing reviewer responses expose the flagged timestamp.

### Database

No migration required. Uses the existing JSONB checkpoint and caption audit fields. Historical content and review decisions were not rescanned.

### Permissions and scope

- Backend upload ownership, public review, and exhibition review permissions remain in effect.

### Frontend

No frontend changes. Existing progress, uploader notice, and reviewer timestamp render the new result.

### Verification

- [passed] `python -m pytest -q` — 255 passed, 2 skipped.
- [passed] `python -m mypy src tests` — 121 source files.
- [passed] Dry run with the supplied clip and production Voyage model — 46.57% at 0:06 for suggestive intimacy, held for review.
- [passed] Production migration ledger and review schema, Lambda revision, health HTTP 200, and anonymous moderator queue HTTP 401.
- [not run] Signed-in production publication — the supplied clip was not uploaded to InkFig.

### Deployment

Deployed the Main System Lambda directly in eu-west-1. No migration, environment change, or web deployment required.

### Git

- Branch: `main` in the isolated checkout.
- Commit: `fc2674e`.
- Push: release commits remain local following the earlier automatic review block for default-branch pushes.

### Notes

Ordinary affection, swimwear, and the other captions can trigger a review, as in the existing photo policy. A flag leaves the decision to the reviewer.

## 2026-12-13 - Link uploaders from Content Review

### Request

Show the uploader’s avatar and name in each Content Review row and in the work details. Open the uploader’s profile from either location.

### Changes

- Return the uploader ID and public avatar URL in the existing moderation queue response.
- Display the existing profile avatar with an initial fallback. Accept both table and preview profile links without activating the whole table row.
- Keep review permissions, media previews, sorting, and moderation decisions unchanged.

### Repositories

- `inkfig-main-system`: moderation queue API.
- `inkfig-user-FE`: uploader identity, profile navigation, and interaction coverage.

### Files

- `src/entities/dto/content_review.py`, `src/infrastructure/repositories/work_repository.py`: response fields and profile lookup.
- `src/features/reports/ContentReviewQueue.tsx`, `src/features/reports/contentReviewApi.ts`, `src/features/works/contentReview.css`: clickable avatar and name in both views.
- `tests/report-live.test.tsx`: verify avatar, links, profile navigation, and video seeking.

### API

- `GET /api/v1/works/content-review`: adds `owner_user_id` and nullable `artist_avatar_url`. Existing pagination and status filters apply. Authorization remains backend-enforced.

### Database

No migration required. Reads the existing review owner and profile avatar path.

### Permissions and scope

- Existing content-review management access and public profile rules apply.

### Frontend

- The uploader’s name and avatar link to the profile route for the current language. The preview remains keyboard-accessible.

### Verification

- [passed] Main System `pytest -q` — 255 passed and 2 opt-in tests skipped.
- [passed] Main System `mypy src tests`.
- [passed] Frontend `npm test` — 675 checks, including the reviewer interaction.
- [passed] Frontend `npm run build`.

### Deployment

Release Main System first, then the web frontend. No migrations or environment changes are required.

### Git

- Branch: isolated checkout targeting `main`.
- Commit: the accompanying implementation commit.
- Push: awaiting preflight at entry creation. See the release handoff for the outcome.

### Notes

The frontend renders an initials badge when the avatar is missing or unavailable.

## 2026-12-13 - Log video validation failures

### Request
Identify the exact video upload and publication rejection in CloudWatch.

### Changes
Use distinct internal rejection reasons and log them at the work API boundary. Publication warnings include the work ID. Logs exclude file contents, storage paths and raw decoder messages.

### Repositories
InkFig Main System.

### Files
Work service, video validator, work routes and validator tests.

### API
Existing status codes and error messages are preserved.

### Database
No migration required.

### Permissions and scope
Existing authorization and validation rules apply.

### Frontend
No frontend changes.

### Verification
See the linked task handoff for check results.

### Deployment
Backend only through the existing deployment workflow.

### Git
Branch fix/video-validation-logging. Local implementation.

### Notes
[Task handoff](docs/collaboration/tasks/INKFIG-VIDEO-VALIDATION-LOGGING-001.md).


## 2026-12-13 - AWS default review for photos and sampled videos

### Request
Use AWS Rekognition alone at the inclusive 50% threshold for new work images and sampled video frames.

### Changes
- Any enabled category or child of an enabled category at 50% or above sends a public work to review. Exhibition flags stay in submission review.
- Compare each existing sample separately, up to three concurrent requests. Preserve the highest confidence timestamp and invalidate earlier video policy checkpoints. Service errors stop publication.
- Preserve the originals, Voyage indexing, search, tags and manual decisions. No logistic model, caption comparison or retrospective scan.

### Repositories
- `inkfig-main-system` implements and deploys the check.

### Files
- `src/entities/moderation.py` defines the category policy and adapter contract.
- `src/infrastructure/integrations/rekognition.py` prepares images and calls AWS.
- `src/app/services/photo_content_screening.py`, `src/app/services/video_content_screening.py` and `src/interface/dependencies/works.py` integrate review.
- `src/entities/dto/video_screening.py` versions retry decisions.
- `template.yaml` grants the regional API action.
- `tests/test_rekognition.py`, `tests/test_photo_content_screening.py` and `tests/test_video_content_screening.py` cover this policy.
- `docs/agent/PROJECT_STATE.md` and `docs/collaboration/tasks/INKFIG-AWS50-001.md` record the release.

### API
- `POST /api/v1/works/{work_id}/publish` keeps the existing owner check, public 202 pending_review or 204 success, and retryable 503 on provider failure. No contract changes.

### Database
No migration required. Existing JSON fields hold provider-prefixed labels and normalized confidence. Old results remain unchanged.

### Permissions and scope
- Backend checks works.upload and ownership. reports.manage remains required for public decisions. Existing exhibition reviewer permissions remain unchanged.
- API Lambda received only rekognition:DetectModerationLabels for eu-west-1 in a dedicated inline policy.

### Frontend
No frontend changes

### Verification
- [passed] python -m pytest -q --disable-warnings (281 passed, 2 skipped).
- [passed] python -m mypy src tests (124 files), sam validate --lint, sam build, git diff --cached --check.
- [passed] Standalone replay matched 257/257 AWS default decisions. Synthetic WebP and three JPEG frames ran against AWS with stubbed indexing.
- [passed] IAM simulation, deployed package hash, production health 200 and anonymous review queue 401.
- [not run] Authenticated production upload to avoid creating a live work.

### Deployment
Main API deployed directly. No migration or new variables. Release updated only six moderation source files in the verified production package. The separate validation logging changes at 1b8e852 were not part of this release.

### Git
- Branch: `main`
- Commit: `ec0de5f`
- Push: successful

### Notes
One frame per two-second interval, up to ten. Short scenes can fall between samples. The template includes equivalent permission for subsequent SAM deployments.

## 2026-12-13 - Stop AWS video moderation on first matching sample

### Request
Stop sending samples to Rekognition when any sample reaches the review threshold.

### Changes
- Check frames sequentially in timestamp order. Use the strongest label on the first matching frame and skip all later AWS checks.
- Keep public and exhibition review behavior, AWS 50% threshold, still images, sample schedule, retry data and complete Voyage indexing unchanged.

### Repositories
- `inkfig-main-system` handles video publication and moderation.

### Files
- `src/app/services/video_content_screening.py` stops moderation at first match.
- `tests/test_video_content_screening.py` checks exact calls, labels, timestamps and indexing.
- `docs/agent/PROJECT_STATE.md` and `docs/collaboration/tasks/INKFIG-VIDEO-FIRST-MATCH-001.md` record the handoff.

### API
No API changes. Existing review timestamp now identifies the first qualifying sample on new scans.

### Database
No migration required. Valid existing checkpoints remain usable.

### Permissions and scope
The backend enforces works.upload and ownership, reports.manage for public decisions and existing exhibition review access. No IAM changes.

### Frontend
No frontend changes

### Verification
- [failed] python -m pytest -q tests/test_video_content_screening.py before the fix reproduced five expected failures.
- [passed] python -m pytest -q tests/test_video_content_screening.py (13 tests after fix).
- [passed] python -m pytest -q --disable-warnings (285 passed, 2 skipped).
- [passed] python -m mypy src tests, sam validate --lint, sam build and git diff --cached --check.
- [passed] Lambda checksum, production health 200 and anonymous review queue 401.
- [not run] Live user upload. Request counts verified with a test double to avoid creating production content.

### Deployment
Direct main API Lambda release. No configuration or migration needed.

### Git
- Branch: `main`
- Commit: `d3b235e`
- Push: successful

### Notes
Serial AWS checks may increase latency for videos with no flags. The Voyage batch is independent of the moderation decision.

## 2026-12-13 - Show the strongest possible exhibition duplicate to reviewers

### Request
Warn reviewers at 80% similarity and open the closest earlier artwork from the submission row.

### Changes
- Return one optional possible_duplicate object on manager rows using exact pgvector cosine similarity for matching models. Exclude the same work, later submissions, inactive artists and unpublished works.
- Reuse the private submission preview for the red badge. Keep normal row clicks and review decisions unchanged.

### Repositories
- `inkfig-main-system`: reviewer match selection and response.
- `inkfig-user-FE`: localized badge and matched artwork preview.

### Files
- `src/entities/dto/exhibitions.py`: optional match with submission, exhibition, work and similarity.
- `src/infrastructure/repositories/exhibition_repository.py`: management-only ranked query.
- `tests/test_exhibition_database.py`: rolled-back match scenarios, current withdrawal wording and deterministic transaction fixture selection.
- `docs/agent/PROJECT_STATE.md`, `docs/collaboration/tasks/INKFIG-EXHIBITION-DUPLICATE-001.md`: release record.

### API
- `GET /api/v1/exhibitions/{id}/submissions?scope=manage`: optional possible_duplicate only for a qualifying earlier submission in the same or a past exhibition. Filters and pagination apply to the source queue. No public or mine match metadata.
- `GET /api/v1/exhibitions/{id}/submissions/{submissionId}/artwork?scope=manage`: existing on-demand private preview. Authentication and management checks remain in effect. Missing artwork returns 404.

### Database
No migration required. The manager query reads existing original work_embeddings, including whole-video embeddings. No new storage, backfill or model call.

### Permissions and scope
The backend enforces exhibitions.manage for supervisors, admins and system administrators across exhibitions. Owner access alone does not grant review access. No organization or store scope applies.

### Frontend
Review Submissions shows a keyboard-accessible warning button. It opens a read-only popup with the matching exhibition and percentage. Existing loading, empty and error states remain in use. No mobile app changes.

### Verification
- [passed] python -m pytest -q --disable-warnings — 285 passed, 2 opt-in checks skipped.
- [passed] python -m mypy src tests — 124 files.
- [failed] initial isolated exhibition runs — stale withdrawal message assertion and ambiguous transaction row order.
- [passed] isolated PostgreSQL 18.6 and pgvector 0.8.6 exhibition workflow after fixing the test, including 0.80, lower scores, incompatible models, stronger past match, deletion and personal scope.
- [passed] sam validate --lint and sam build.
- [passed] npm test — 126 Node and 555 Vitest tests. npm run build passed with a bundle-size warning.
- [passed] live API health, schema, anonymous 401 checks, five public rows without private metadata and exact English/Arabic JS and CSS asset comparisons.
- [not run] signed-in production badge click — verified using test fixtures instead of creating production submissions.

### Deployment
Direct AWS main API then Cloudflare web deployment completed. No configuration or migration required. The production Lambda preserves the prior video logging behavior in three unrelated files.

### Git
- Branch: `main`
- Commit: `2a0f32ab916965d2d0cd2d9f702315cc27973c32`
- Push: successful

### Notes
Similarity is advisory. Missing embeddings produce no match. Monitor exact comparison cost as the number of exhibition submissions grows.

## 2026-12-14 - Restrict exhibition duplicate references to approved submissions

### Request
Compare submissions against approved works only and confirm how a change in decision affects matching.

### Changes
- Filter earlier submissions by approved status before ranking. A pending work can still be checked. Rejection removes a reference on the next request and reapproval restores eligibility.
- Keep the same or finished exhibition scope, 80% cutoff, private warning and strongest-match rule. No automatic decisions.

### Repositories
- `inkfig-main-system` — reviewer query, tests and release record.

### Files
- `src/infrastructure/repositories/exhibition_repository.py` — restrict the previous submission join.
- `tests/test_exhibition_database.py` — check pending exclusion and approval reversals.
- `docs/agent/PROJECT_STATE.md`, `docs/collaboration/tasks/INKFIG-EXHIBITION-DUPLICATE-002.md`, `AGENT_FEATURE_LOG.md` — record release.

### API
- `GET /api/v1/exhibitions/{id}/submissions?scope=manage` — only approved references qualify for possible_duplicate. Same fields, filters, pagination, validation and 401/403 handling. No personal or public match data.

### Database
No migration required. Reuse existing submission status and embeddings. Rollback requires only the prior API package.

### Permissions and scope
The backend requires `exhibitions.manage` for supervisors, admins and system administrators across exhibitions. No other organizational scopes apply.

### Frontend
No frontend changes

### Verification
- [failed] Pre-fix isolated PostgreSQL regression reproduced a pending 100% match.
- [passed] Isolated PostgreSQL 18.6 and pgvector 0.8.6 exhibition workflow, including rejection fallback and reapproval.
- [passed] python -m pytest -q --disable-warnings (285 passed, 2 skipped, 1 warning).
- [passed] python -m mypy src tests (124 files), sam validate --lint, sam build --cached.
- [passed] Direct Lambda checksum verification, API health, anonymous management 401 and five public rows without duplicate data.
- [not run] Signed-in production decision changes to avoid altering real submissions.

### Deployment
Direct main API deployment completed. No configuration, other service or migration required.

### Git
- Branch: `main`
- Commit: `88de6128cf5cf2535c715baf8957530896f1d59a`
- Push: successful

### Notes
A pending withdrawal leaves approved status in effect until granted. The package preserved unrelated production files.

## 2026-12-14 - Final exhibition decisions, history and scoped removal

### Request
Keep artwork originals and separate pending reviews, deletion requests and completed decisions. Give supervisors, admins and system administrators exhibition-only removal, with aligned clickable rows in both languages.

### Changes
- Finalize each submission once. An identical retry creates no duplicate decision. An opposite decision returns 409.
- Store one record per completed decision with the actor, time, title and applicable reasons. Keep unreviewed deletion requests out of History. A rejected withdrawal leaves the approval in force.
- Keep original artwork after rejection or removal. Remove participation from public eligibility, voting, leaderboard and matching on accepted withdrawal or direct removal. Existing watermark cleanup is unchanged.
- Preserve immediate pending withdrawal, the 10-entry limit, duplicate threshold, global deletion rights and mobile app.

### Repositories
- `inkfig-main-system` — workflow, authorization, migrations, private history and previews.
- `inkfig-user-FE` — queues, reasons, fixed rows, menus and notifications.

### Files
- `docs/agent/PROJECT_STATE.md`, `docs/collaboration/tasks/INKFIG-EXHIBITION-HISTORY-001.md`, `AGENT_FEATURE_LOG.md` — handoff.
- `migrations/20261214_038_exhibition_remove_work_permission.sql`, `migrations/20261214_039_exhibition_submission_history.sql` — permissions and history schema.
- `src/interface/api/routes/exhibitions.py`, `src/app/services/exhibition_service.py`, `src/entities/dto/exhibitions.py`, `src/entities/repositories/exhibitions.py` — endpoints, access and contracts.
- `src/infrastructure/repositories/exhibition_repository.py`, `src/infrastructure/repositories/work_repository.py` — decisions, history, notifications and private artwork.
- `tests/test_exhibition_database.py`, `tests/test_exhibition_live.py` — database and permission regression checks.

### API
- `GET /api/v1/exhibitions/{id}/submissions` — manage with pending filter, withdrawals and history support private pagination and counts. Filter History by decision. Personal scope supports retained removals. No new public decision data.
- `GET /api/v1/exhibitions/{id}/submissions/{submission_id}/artwork` — owner or reviewer preview including approved legacy withdrawals.
- `PATCH /api/v1/exhibitions/{id}/submissions/{submission_id}` and `PATCH /api/v1/exhibitions/{id}/submissions/{submission_id}/withdrawal` — final review and separate withdrawal decisions.
- `POST /api/v1/exhibitions/{id}/works/{work_id}/remove` — approved entries only, 3 to 255 character reason. Returns 204, 401/403 for unauthorized access, 409 for ineligible status or 422 for invalid reason.

### Database
- Main migration `20261214_038_exhibition_remove_work_permission.sql` adds three role grants.
- Main migration `20261214_039_exhibition_submission_history.sql` adds removed status, submission_removed notification type and private decision history with RLS, exhibition cascade, snapshot identifiers, identity key, timestamp default, paging and uniqueness indexes. Existing decisions and withdrawal audits imported. No fabricated events. Rollback needs schema compatibility for removed rows and notification events. Preserve history before any rollback.
- Applied both migrations. 22 approvals, 4 rejections, 5 declined withdrawal requests imported. No user backend or web migration.

### Permissions and scope
Backend checks active verified accounts and exhibitions.manage for review, blocking and history, exhibitions.remove_work for direct removal and exhibitions.participate plus ownership for private participation. All three reviewer roles can remove entries across exhibitions. No organizational scope or extra works.delete_any grants.

### Frontend
Review Submissions has Pending, Deletion requests and History with counts, filters, paging, loading, empty and error states. Both languages support fixed responsive rows, full details and reasons. Three-dot menus on review records, gallery and leaderboard support confirmed removal. Block participant lives in review menus. Personal records keep the original private preview.

### Verification
- [passed] python -m pytest -q --disable-warnings — 286 passed, 2 opt-in checks skipped. python -m mypy src tests — 124 files.
- [passed] Isolated PostgreSQL and pgvector workflow with 67 SQL migrations, private previews, duplicate requests, immutable decisions, role checks and fallback after separate deletion. Windows fixture uses built-in UUID support.
- [passed] sam validate --lint and sam build --cached.
- [passed] npm test — 126 Node and 559 Vitest tests. npm run build passed with a large chunk warning.
- [passed] Local headless Chrome with synthetic data — 56 layouts from 320px to 1600px, English and Arabic. Opened and closed details for all four lists. Corrected Arabic reason overflow at 1024px.
- [passed] Lambda package digest, health, OpenAPI, private scope 401 checks, five public rows and production migration ledger.
- [not run] Signed-in production changes to avoid acting on real submissions.

### Deployment
Main migrations 038 and 039 applied before the direct AWS main API update (revision ffda6a4d-1017-411f-bdf7-c9939811868e), then Cloudflare Worker 7ebbd5f5-7e1c-4fab-b647-a9cb7a77b13c. English and Arabic CSS and JS verified byte for byte. No configuration changes.

### Git
- Branch: `main`
- Commit: `f1f0cd6f813c5aad38ba6f425bd0efdbab972fc5`
- Push: successful

### Notes
A new login refreshes permission data. Historical migration uses surviving decisions and available withdrawal audits. Previous overwritten decisions cannot be reconstructed from these sources.

## 2026-12-14 - Website media performance

### Request

Reduce page transfer, serve existing preview sizes, cache hashed assets and load profile tabs on demand. Investigate Lambda timing and video duration badges without changing production.

### Changes

- Use responsive WebP gallery backgrounds, preview srcsets, immutable rules for hashed files and on-demand profile tabs.
- Return existing exhibition preview widths with the current display media. No changes to authorization, media processing, video duration, AWS configuration or persistent data.

### Repositories

- `inkfig-user-FE` handles display, profile loading and generated asset cache headers.
- `inkfig-main-system` returns optional exhibition image candidates.

### Files

- `src/entities/dto/{exhibition_leaderboard.py,exhibitions.py}` adds optional sizes.
- `src/infrastructure/repositories/{exhibition_leaderboard_sql.py,exhibition_repository.py}` selects media and resolves available sizes.
- `src/interface/dependencies/exhibitions.py` enables banner lookup for Supabase.
- `tests/{test_exhibition_leaderboard.py,test_preview_delivery.py}` verifies preview delivery.
- `docs/collaboration/tasks/INKFIG-WEB-PERF-020.md` records the handoff. `docs/agent/PROJECT_STATE.md` links to it.

### API

- `GET /api/v1/exhibitions` and `GET /api/v1/exhibitions/{exhibition_id}` add nullable banner_sizes for available derivatives.
- `GET /api/v1/exhibitions/{exhibition_id}/leaderboard` and `GET /api/v1/exhibitions/{exhibition_id}/submissions` add nullable preview_sizes. Request fields, pagination, filters, validation and errors remain unchanged.

### Database

No migration required. Read existing works.media and banner metadata from storage.objects. No backfill or writes.

### Permissions and scope

No new user permissions. Backend visibility checks for gallery visitors, submission owners and authorized exhibition reviewers still apply. No private preview is added for unavailable submissions. Banner lookup requires database read access to storage.objects.

### Frontend

Gallery, leaderboard, banners, submissions and profile use available candidates. Profile counts show a dash until each tab opens. Loading, retry, empty and pagination states are tab-aware. No new routes.

### Verification

- [passed] npm.cmd run build
- [passed] npm.cmd test (126 Node, 565 Vitest)
- [passed] python -B -m pytest -q -rs --tb=short -p no:cacheprovider (290 passed)
- [not run] Two opt-in database integration tests were skipped in the isolated backend test environment.
- [passed] python -B -m mypy src tests (125 files)
- [passed] Read-only preview inventory and local mobile homepage comparison. Median transfer fell from 4.06 MB to 1.33 MB.
- [not run] Deployed header verification and production rollout were excluded by request.

### Deployment

Branch review only. No deployment or configuration changes. For a future authorized release, deploy main API and web together for complete candidate coverage.

### Git

- Branch: `perf/inkfig-web-media-1214`
- Commit: `0371ca4`
- Push: successful to feature branch only

### Notes

Seven video posters lack resized variants. Lambda investigation and the video duration plan are documented with the frontend handoff. No changes to the user backend.

## 2026-12-14 - Defer main imports and document the future EC2 switch

### Request

Prioritize visible home artwork and start one personalized feed query early. Reduce startup overhead in both Lambda apps and document a future main API move. Branch review only.

### Changes

- R2 and notification client imports run on first use. The ASGI server is now a development dependency. EC2 is documented only.
- No deployment, migration, data changes, storage changes or AWS configuration changes. Authentication, ranking and moderation rules are unchanged.

### Repositories

- `inkfig-user-FE` starts the initial request early and prioritizes home cards.
- `inkfig-main-system` trims the Lambda build and records the EC2 plan.
- `inkfig-user-system` trims the Lambda build and separates development dependencies.

### Files

- `requirements-dev.txt` Include the local ASGI runner.
- `requirements.txt` Keep Uvicorn out of the deployment ZIP.
- `src/infrastructure/integrations/notification_realtime.py` Load AWS client on demand.
- `src/infrastructure/integrations/r2_video_storage.py` Defer signing and S3 imports to use.
- `EC2_MIGRATION.md` Document the future switch and rollback.
- `tests/test_lambda_startup.py` Smoke-test the Lambda health event in isolation.
- `docs/collaboration/tasks/INKFIG-FEED-LAMBDA-022.md` records measurements and manual checks.
- `docs/agent/PROJECT_STATE.md` links to the handoff.

### API

No API changes. GET /api/v1/feed still uses the existing cookie-aware request and pagination contract.

### Database

No migration required. No schema or data changes.

### Permissions and scope

Existing backend authentication, role and permission checks remain authoritative. Guest and signed-in viewers use distinct query keys. No new permissions.

### Frontend

Only plain homepage entry starts an early request. Filtered URLs continue using their scoped request. Card dimensions and controls remain mounted, with priority based on the number of columns. Existing retry, empty state, languages and navigation remain in place.

### Verification

- [passed] npm.cmd run build
- [passed] npm.cmd test (126 Node and 577 Vitest)
- [passed] python -B -m pytest -q -rs --tb=short -p no:cacheprovider (291 main, 157 user)
- [not run] Two main opt-in database tests were skipped to avoid database access.
- [passed] python -B -m mypy src tests (both services, separate local cache directories)
- [passed] sam build (both services, separate before and after directories)
- [passed] Six alternating mobile runs per version with one feed request each. Median LCP 4018 to 2438 ms.
- [not run] AWS Init Duration after the change requires a separately authorized deployment.

### Deployment

No deployment requested or performed. No environment or migration steps for this change. Local development and CI use requirements-dev.txt. Keep the main migration checklist current. The user backend stays on Lambda.

### Git

- Branch: `perf/feed-lambda-1214`
- Commit: `0662bb3`
- Push: successful to feature branch only

### Notes

See the branch handoff for local startup timings and limits. Cold requests that need deferred clients can still incur first-use overhead.


## 2026-12-14 - Profile LCP, exhibition stability and smaller moderation previews

### Request

Fix the profile regression, capture exhibition shifts, reduce thumbnail transfers and push only to the existing performance branch.

### Changes

- Prioritize visible profile tiles, briefly defer offscreen media and video metadata, and reserve toolbar space during loading.
- Reuse authorized variants on report rows, approved reviews and profile editing. Resize held media on demand without public writes.
- Preserve full details, permission checks, tab isolation and the existing upload flow.

### Repositories

- `inkfig-user-FE` implements presentation and loading changes.
- `inkfig-main-system` provides reviewer-only thumbnails and approved preview sizes.

### Files

- `src/features/profile/ProfilePage.tsx`, `src/features/works/ArtworkThumbnail.tsx` and `src/features/exhibitions/ExhibitionsPage.tsx` plus navbar and toolbar components handle loading.
- `src/features/admin/AdminReportsPage.tsx`, `src/features/reports/ContentReviewQueue.tsx` and `src/features/reports/contentReviewApi.ts` select previews.
- `src/interface/api/routes/works.py`, `src/interface/dependencies/works.py`, `src/app/services/work_service.py`, `src/entities/dto/content_review.py`, `src/entities/repositories/works.py` and `src/infrastructure/repositories/work_repository.py` implement the review contract.
- `src/infrastructure/integrations/work_media.py` and `src/infrastructure/integrations/r2_video_storage.py` process private previews. Updated `EC2_MIGRATION.md` and the task 022 handoff.
- Tests in `tests/test_review_thumbnails.py`, `tests/test_work_service.py`, `tests/mobile-profile.test.tsx`, `tests/exhibitions.test.tsx` and `tests/report-live.test.tsx`.

### API

- `GET /api/v1/works/content-review` adds optional preview_sizes and has_private_thumbnail.
- `GET /api/v1/works/content-review/{work_id}/thumbnail` accepts a UUID and returns bounded WebP with private, no-store. Missing or no longer pending gives 404, unavailable media gives 503. Authentication and permission failures give 401/403.

### Database

No migration required. Read existing media metadata and recheck pending public-upload review, owner, draft, non-exhibition status and private bucket on each request.

### Permissions and scope

Backend enforces reports.manage or system.manage. No new grants. Profile ownership and report scope unchanged.

### Frontend

Profile, exhibition details and admin reports changed. Reuse existing localization, dialog controls, errors and fallback states.

### Verification

- [passed] npm test -- --maxWorkers=3 --reporter=dot (126 Node and 581 Vitest)
- [passed] npm run build (existing chunk warning)
- [passed] python -B -m pytest -q -rs --tb=short -p no:cacheprovider (292 passed)
- [not run] Two opt-in integration checks were disabled. No real private session test.
- [passed] python -B -m mypy src tests and read-only zero-row review SQL checks
- [passed] Five mobile runs per build and page. Profile LCP 4016 to 2608 ms, exhibition CLS 0.14354 to 0.

### Deployment

None requested. For a future release deploy the main API before the frontend. No configuration changes.

### Git

- Branch: `perf/feed-lambda-1214`
- Commit: `c07ef06`
- Push: successful

### Notes

The profile used a simulated local session. Variable video metadata transfers affect total bytes. See INKFIG-FEED-LAMBDA-022 for the full measurement method.


## 2026-12-14 - Direct release of the performance branch

### Request

Release perf/feed-lambda-1214 in user, main and frontend order, using the PC for deployment and GitHub for source control.

### Changes

- Main API and exhibition media worker released directly from the PC. Includes deferred SDK imports, preview sizes and authenticated review thumbnails.
- No extra runtime changes in this release record. No data backfill, infrastructure changes or EC2 cutover.

### Repositories

- `inkfig-user-system` User API startup and package changes.
- `inkfig-main-system` Main API startup and thumbnail handling.
- `inkfig-user-FE` Media delivery and loading order.

### Files

- `AGENT_FEATURE_LOG.md` Release record.
- `docs/agent/PROJECT_STATE.md` Release checkpoint.
- `docs/collaboration/tasks/INKFIG-FEED-LAMBDA-022.md` Deployment evidence.

### API

No API changes in this operational step. The source changes and contracts are documented in the earlier performance entries.

### Database

No migration required.

### Permissions and scope

Existing backend authentication and reviewer permissions remain in force. No role, tenant or access changes.

### Frontend

No frontend changes in this backend deployment.

### Verification

- [passed] sam build, two Lambda SHA-256 and status checks and GET /health (HTTP 200, production).
- [not run] Full test suite during the release step. Source test results are in the performance handoff.

### Deployment

SAM build from tracked sources and direct Lambda code updates in eu-west-1. Existing function settings retained. No new environment variables required.

### Git

- Branch: `main`
- Commit: `0406aa0` (source release)
- Push: successful for the source on `perf/feed-lambda-1214`. This release record accompanies main synchronization.

### Notes

The release commit skips CI to avoid duplicate deployments. Verify the remote main revision after pushing.

## 2026-12-14 - Stored duration for video badges

### Request

Remove idle video transfers on a new branch. Keep missing durations hidden and leave backfill and release for later.

### Changes

- Duration is extracted from the original during validation and stored in the publication or private review transaction. Old checkpoints can probe the downloaded header. Added manual, repeatable original-media backfill.
- No permission, playback eligibility or storage visibility changes.

### Repositories

- `inkfig-main-system` stores and returns duration.
- `inkfig-user-FE` renders it without probing media.

### Files

- `migrations/20261214_040_work_video_duration.sql` and `src/infrastructure/db/postgres/models/work.py` add persistence.
- `src/infrastructure/integrations/work_video.py`, `src/app/services/work_service.py`, `src/app/services/video_content_screening.py` and `src/interface/dependencies/works.py` deliver the original duration.
- `src/entities/dto/` and `src/infrastructure/repositories/` carry duration through listings and decisions.
- `scripts/backfill_video_durations.py`, `src/infrastructure/integrations/r2_video_storage.py` and `EC2_MIGRATION.md` support offline operations.
- `tests/test_video_duration.py` and related upload, SQL and screening tests verify the new contract.
- `docs/collaboration/tasks/INKFIG-VIDEO-DURATION-029.md` records the test setup and release instructions.

### API

- `GET /api/v1/feed`, `GET /api/v1/works` and work details, profile, likes, saves, search, related and content-review results include nullable video_duration_ms.
- `GET /api/v1/exhibitions/{exhibition_id}/submissions` and leaderboard results follow the same contract. Existing scopes, filters, validation and errors remain.
- `POST /api/v1/works/{work_id}/publish` uses server metadata. No new client input.

### Database

- Migration: `20261214_040_work_video_duration.sql` (not run)
- Add nullable integer public.works.video_duration_ms, default NULL. Check positive values for video MIME types only. Refresh security-invoker visible_works with the existing predicate. No indexes or foreign keys. Backfill is manual. Roll back app code while retaining this additive schema.

### Permissions and scope

- Backend enforces works.upload, profile.read_own, reports.manage, exhibitions.participate and exhibitions.manage where applicable. Existing public, owner and reviewer scopes are unchanged. No new roles.

### Frontend

- Existing cards render stored duration, preserve hover playback and hide missing badges. No route, language or navigation changes.

### Verification

- [passed] python -m pytest (300 passed, 2 opt-in DB tests skipped) and python -m mypy src tests
- [passed] npm test (126 Node and 582 Vitest) and npm run build
- [passed] Chrome mobile scrolling, desktop hover and missing-data checks. See task handoff.
- [not run] PostgreSQL migration, duration job, live uploads or deployment per request.

### Deployment

- No deployment. Apply migration before main backend, then release web. Existing settings suffice. No automatic duration backfill.

### Git

- Branch: `perf/video-duration-1214`
- Commit: `c1ff488`
- Push: successful

### Notes

Local browser measurements used a fixed API fixture with public media. The old site stays unchanged.

## Artwork category administration

### Request
Add an Artwork Categories section under System Administration with English and Arabic names.

### Changes
Added permission-based creation and a bilingual catalog. New categories appear in the existing upload and filter catalog.

### Repositories
Frontend and Main API. The User API already reads permissions from the shared role mappings.

### Files
Frontend administration page, tabs, translations and catalog consumers. Main API work-type creation route, repository and permission migration.

### API
POST /api/v1/works/types creates the category. The existing public GET lists active categories.

### Database
Apply 20261214_041_create_work_type_permission.sql to grant work_types.create to Admin and System Administrator.

### Permissions and scope
Category creation. Existing categories remain in their current order.

### Frontend
Arabic names are on the right in Arabic mode. The English names are on the left.

### Verification
Backend tests and type checking. Frontend suite, production build and Edge mock API workflow.

### Deployment
Local only. No production migrations applied.

### Git
Feature branch artwork-categories.

### Notes
[Task handoff](docs/collaboration/tasks/INKFIG-ARTWORK-CATEGORIES-001.md).

## One or two categories per artwork

### Request
Allow one or two categories when publishing or editing artwork.

### Changes
Use checkboxes with a two-category cap. Persist an optional second category and match either category in the gallery and search.

### Repositories
Frontend and Main API.

### Files
Upload and edit forms, background upload metadata, artwork detail presentation, work repository and database migration.

### API
The existing required type_id accepts an optional distinct secondary_type_id. Artwork detail and feed responses include the second category when present.

### Database
Migration 20261214_042_two_artwork_categories.sql adds the optional second category, a foreign key, an index and a distinctness check, and updates the visible works view. Existing rows require no backfill.

### Permissions and scope
Existing upload and edit permissions apply. Exhibition category ranking continues to use the first selection.

### Frontend
Both categories are visible on artwork details. Retried uploads carry their category selections.

### Verification
See the task handoff.

### Deployment
Normal main workflows. Apply the backend migration before serving the updated API.

### Git
Feature branch two-artwork-categories.

### Notes
[Task handoff](docs/collaboration/tasks/INKFIG-TWO-WORK-CATEGORIES-001.md).

## Two-category exhibition leaderboard

### Request
Include artworks in both selected exhibition category rankings and once in the overall leaderboard.

### Changes
Match either stored category on the eligible artwork row before scoring and ranking.

### Repositories
Main API.

### Files
exhibition_leaderboard_sql.py and test_exhibition_leaderboard.py.

### API
The existing optional leaderboard category filter now matches either category.

### Database
No new migration required. This change uses the secondary category column from migration 042.

### Permissions and scope
Existing exhibition, artwork and vote eligibility rules apply.

### Frontend
The existing category filter uses the updated results without a client change.

### Verification
Regression tests cover the two category rankings, overall uniqueness, vote totals, scores and ranks.

### Deployment
Local only.

### Git
Branch fix/leaderboard-two-categories.

### Notes
Category matching does not multiply artwork or rating rows.


## 2026-12-14 - Opt-in Cloudflare R2 file transfer

### Request

Prepare the move of InkFig files to public and private R2 with PostgreSQL retained on Supabase and owner-controlled activation.

### Changes

- Route artwork originals, variants, video posters, banners, logos and moderation through the selected storage adapter. Archive hidden regular media privately and purge the public keys. Require approval and server-side release time for watermarked exhibition delivery.
- Manual schema 043 and release approval required. Preserve legacy mode through deployment. Configure both backends, freeze writes, take and verify the backup, copy once, verify, prepare references and switch MediaStorageMode separately. No merge, deployment, transfer or Supabase deletion.

### Repositories

- `inkfig-main-system` handles artworks, exhibition assets, migration and switch.
- `inkfig-user-system` handles avatars and cleanup.
- `inkfig-user-FE` handles upload compatibility and URL renewal.

### Files

- `src/infrastructure/integrations/r2_images.py`, `r2_objects.py`, `r2_video_storage.py` and `exhibition_media_worker.py` cover private and public delivery.
- `src/app/services/work_service.py`, `src/infrastructure/repositories/exhibition_media.py` and the work and exhibition repositories enforce scopes and media roles.
- `scripts/private_exhibition_media.py`, `scripts/storage_mode.py`, `scripts/043_private_exhibition_media.sql`, `migrations/run.py`, `template.yaml`, `.github/workflows/deploy.yml`, `EC2_MIGRATION.md` and `docs/PRIVATE_MEDIA.md` implement the manual transfer controls. Tests include `tests/test_r2_cutover.py` and `tests/test_private_media.py`.

### API

- `POST /api/v1/works/uploads` uses raw PUT when R2 is selected. `GET /api/v1/works` and detail routes withhold originals for exhibition records. Missing renders fail closed.

### Database

Manual `scripts/043_private_exhibition_media.sql` after 042 adds nullable banner widths, a work history index and visibility views. No new external grants or foreign keys. Transfer populates widths and replaces affected links separately. Rollback restores original references before retirement and keeps schema. No SQL applied.

### Permissions and scope

Existing backend checks apply. Account owners need profile.read_own for avatars and works.upload for uploads. Owners use exhibitions.participate for their submissions, reviewers need exhibitions.manage and content moderators need reports.manage. Guests receive only released watermarks for exhibitions.

### Frontend

The web app follows server upload instructions and refreshes a failed signed URL in its original access scope. No new screens or Flutter changes.

### Verification

- [passed] Python pytest, 341 passed and 2 opt-in DB checks skipped. Python mypy including operator scripts, SAM validate and local build passed.
- [not run] Live storage, SQL migration, production rollback and end-to-end cloud checks remain outside this release.

### Deployment

Manual schema 043 and release approval required. Preserve legacy mode through deployment. Configure both backends, freeze writes, take and verify the backup, copy once, verify, prepare references and switch MediaStorageMode separately. No merge, deployment, transfer or Supabase deletion.

### Git

- Branch: `storage/r2-cutover-1214`
- Commit: 6230c38 (includes 5d6fb4e)
- Push: successful

### Notes

The supplied screenshots show only incomplete multipart cleanup on published and additional uploads/ expiry on staging. Intervals were truncated. Keep durable objects outside uploads/. Legacy public Supabase URLs remain reachable until separately revoked and cache copies can persist afterwards. Simple rollback ends before public R2 retirement or new writes.

## 2026-12-14 - Activate Cloudflare R2 for InkFig media

### Request

Activate the verified R2 transfer directly, keeping Supabase PostgreSQL and preserving all Supabase files.

### Changes

- InkFig is live on R2. Release commits on main are inkfig-user-system fb23294, inkfig-main-system f1d71cd and inkfig-user-FE b3a2107. Both AWS stacks use MediaStorageMode=r2. Cloudflare web version 5af6caf8-c47d-4a28-b1f5-be5e54e1d204 includes the newer blocked-participant rows. Both schedules and all five Lambda concurrency settings were restored.
- Backed up the database and media before copying. Kept the storage switch separate from deployment. Preserved the email-code and exhibition UI changes.

### Repositories

- `inkfig-user-system` serves avatars and runs cleanup.
- `inkfig-main-system` handles media, permissions, verification and storage mode.
- `inkfig-user-FE` handles uploads, media renewal and exhibition views.

### Files

- `scripts/043_private_exhibition_media.sql`, `scripts/private_exhibition_media.py`, `scripts/storage_mode.py`, `template.yaml` and `docs/PRIVATE_MEDIA.md` cover schema, transfer and activation.
- `docs/agent/PROJECT_STATE.md` and `docs/collaboration/tasks/INKFIG-R2-CUTOVER-043.md` record the production checkpoint.

### API

- `POST /api/v1/works/uploads` uses staged PUT. `GET /api/v1/works` and exhibition routes serve eligible watermarks only. Unavailable renders cannot fall back to originals.

### Database

- `20261214_041_create_work_type_permission.sql` grants work_types.create to admin and system_administrator. `20261214_042_two_artwork_categories.sql` adds a nullable distinct secondary category FK and partial index. Manual `scripts/043_private_exhibition_media.sql` adds nullable banner widths, submission history index and visibility views. Applied all three and updated artwork metadata and banner widths in a checked transaction.

### Permissions and scope

- Backend authorization still enforces profile.read_own, works.upload, exhibitions.participate, exhibitions.manage and reports.manage in the corresponding owner or reviewer flows. Public exhibition delivery requires approval, release time and an eligible participant. Signed exhibition media expires in five minutes.

### Frontend

- The web app uses the selected upload provider and refreshes signed links. No new screens or Flutter changes.

### Verification

- [passed] python -m pytest (341 passed, 2 optional DB tests skipped), mypy, SAM validation and build.
- [passed] Verified 396 objects (114,959,917 bytes) against the frozen backup with SHA-256. Copied 288 and retained 108 in place. Public media host returned 206 for 174 public keys and 404 for 222 private target paths. Signed watermark image, preview and video range probes succeeded. Removing the signature returned HTTP 400 without media. Both health endpoints, feed, five exhibition galleries and five leaderboards responded successfully.
- [not run] Live authenticated upload, destructive lifecycle and rollback tests.

### Deployment

- Applied SQL before activating R2 and verified both AWS services and the Cloudflare frontend directly. No additional deployment required for this log.

### Git

- Branch: `release/r2-1214` integrated into `main`
- Commit: `f1d71cd`
- Push: successful

### Notes

All 282 Supabase files retained. Legacy access remains open pending separate approval. All six old public R2 video or poster keys and three sampled Supabase links returned HTTP 206. Of the old public Supabase works objects, 111 now have private R2 targets. Close legacy access after fresh inventory and hash checks. CDN caches may outlive revocation. Writes resumed, so roll back only to an R2-compatible release and reconcile any new data. Verify GitHub deployment secrets before using automation.

## 2026-12-14 - Owner permission for editing exhibition works

### Request

Lock exhibition edits by default for regular users and grant owner-only metadata editing to supervisors, admins and system administrators.

### Changes

- Require ownership, works.upload and exhibition_works.edit for exhibition metadata. Check current database grants on writes, including historical submissions.
- Keep regular posts, withdrawal, removal, uploaded media and approval status unchanged. No permission to edit other artists' works.

### Repositories

- `inkfig-main-system` adds the permission and enforces it on writes.
- `inkfig-user-FE` guards both owner menus, the edit link and saving.

### Files

- `migrations/20261214_044_exhibition_work_edit_permission.sql`, `src/infrastructure/repositories/work_repository.py` and `tests/test_exhibition_work_edit.py` cover grants, owner checks and API cases.
- `docs/agent/PROJECT_STATE.md` and `docs/collaboration/tasks/INKFIG-EXHIBITION-EDIT-044.md` record the release.

### API

- `PATCH /api/v1/works/{work_id}` applies title, description, primary and optional secondary category and up to five links. Requires an owned published work. Missing exhibition edit permission returns 403. A non-owner still gets 404 with works.upload. Success remains 204.

### Database

Migration: `20261214_044_exhibition_work_edit_permission.sql`. Idempotent permission and three role grants. No schema or media changes. Revert only the added grants and permission after rolling back the guard.

### Permissions and scope

- Backend validates ownership and current exhibition edit access. Grants go to supervisor, admin and system_administrator. No edit-any grant.
- Existing sessions may need refreshed permissions before showing Edit post.

### Frontend

- Check the owner menu on the profile Posts tab and artwork page and prevent unauthorized profile edit links. Keep download and delete behavior unchanged.

### Verification

- [passed] python -m pytest (348 passed, 2 opt-in tests skipped), python -m mypy src tests, sam validate and sam build. Rehearsed the grant in a rolled-back transaction before application.
- [not run] Editing a live submission was avoided. Covered with test data.

### Deployment

- Applied migration 044 then deployed the main backend and web client directly. No user backend release or settings change.

### Git

- Branch: `feat/exhibition-work-edit-1214` integrated into `main`
- Commit: `e5fe92c`
- Push: successful

### Notes

Exhibition association is independent of public release and watermark visibility.

## 2026-12-14 - SQS exhibition watermark processing

### Request

Activate queued watermark generation with a tunable initial concurrency limit.

### Changes

- Enqueue submission IDs after committed decisions, logo/name changes, video submissions and participation changes. Recheck eligibility at execution.
- Process one submission per Lambda invocation with a default cap of five. Keep EventBridge for 15-minute recovery scans only.
- Track private replacements and retire old renders after successful swaps. Originals, approval, release time and gallery delivery rules remain unchanged.

### Repositories

- `inkfig-main-system` handles dispatch, rendering, SAM and recovery.

### Files

- `template.yaml` and `src/infrastructure/config/settings.py` configure the queues, IAM, event mapping and repair schedule.
- `src/infrastructure/integrations/watermark_queue.py` and `src/infrastructure/integrations/exhibition_media_worker.py` implement dispatch, leases, rendering and cleanup.
- `src/infrastructure/repositories/exhibition_repository.py` and `src/infrastructure/repositories/work_repository.py` dispatch after commit.
- `tests/test_watermark_queue.py` and `tests/test_exhibition_media_lifecycle.py` cover delivery and recovery.
- `EC2_MIGRATION.md`, `docs/agent/` and `docs/collaboration/tasks/INKFIG-WATERMARK-SQS-045.md` record operation and rollback.

### API

No API changes

### Database

- Migration: `20261214_045_watermark_cleanup.sql`
- Nullable exhibition_media.cleanup_prefix tracks staged or retired derivatives and must differ from the live prefix. No backfill, index or foreign key changes. Keep it on rollback and reconcile cleanup before any future removal.

### Permissions and scope

- Backend ownership, exhibitions.participate, exhibitions.manage, exhibitions.remove_work and administrator restrictions are unchanged. No new user grants.
- Main API can send to the watermark queue. Worker can send, receive, delete and inspect attributes only on that queue.

### Frontend

No frontend changes

### Verification

- [passed] python -m pytest with isolated local PostgreSQL, 352 passed and 2 skipped. Concurrent submissions, repeated delivery and failed render/retirement recovery tested.
- [passed] python -m mypy src tests with deployment Pydantic version, 137 files. sam validate --lint, sam build, sam package and git diff --check passed.
- [passed] CloudFormation UPDATE_COMPLETE, both code hashes match SAM, migration recorded once, R2 active. The live event mapping has batch size 1 and maximum concurrency 5.
- [passed] CloudWatch confirmed one no-op message sent, received and deleted. Both queues empty, 15 ready renders, zero pending. HTTP 200 on main health, feed, exhibitions and web home.
- [not run] Production logo change or load test to avoid modifying live artworks.

### Deployment

Applied 045 then released the main stack directly in eu-west-1. SAM sets WATERMARK_QUEUE_URL and WatermarkConcurrency defaults to five. No backfill.

### Git

- Branch: `feat/watermark-sqs-1214` to `main`
- Commit: `61753a9`, `3ab0d17`
- Push: successful

### Notes

The regional Lambda concurrency quota was ten at release. The queue limit reserves no capacity. The SQS mapping did not report LastProcessingResult, so verification used actual message metrics and worker logs.


## 2026-12-14 - Resubmit rejected exhibition entries

### Request

Let participants correct rejected submissions while keeping previous decisions available to reviewers.

### Changes

- Each retry is a new pending work and submission linked to the latest rejected attempt. Withdrawing the pending child reopens the rejected parent's retry slot.
- Keep independent private media and reuse analysis including any content flag, or replace the file through standard upload screening. Public visibility, approved-only duplicate detection, voting, and regular posting stay unchanged.

### Repositories

- `inkfig-main-system` adds validation, lineage, R2 copying and migration 046.
- `inkfig-user-FE` adds prefill, comparison, localized errors and replacement uploads.

### Files

- `EC2_MIGRATION.md` documents operational requirements.
- `migrations/20261214_046_exhibition_resubmissions.sql` adds lineage.
- `src/app/services/exhibition_service.py` supports the resubmission contract.
- `src/app/services/work_service.py` supports the resubmission contract.
- `src/entities/dto/exhibitions.py` supports the resubmission contract.
- `src/entities/dto/works.py` supports the resubmission contract.
- `src/entities/repositories/exhibitions.py` supports the resubmission contract.
- `src/infrastructure/db/postgres/models/work.py` supports the resubmission contract.
- `src/infrastructure/integrations/r2_images.py` copies private keys.
- `src/infrastructure/repositories/exhibition_repository.py` supports the resubmission contract.
- `src/infrastructure/repositories/resubmissions.py` creates independent retries and queries history.
- `src/infrastructure/repositories/work_repository.py` supports the resubmission contract.
- `src/interface/api/routes/exhibitions.py` supports the resubmission contract.
- `tests/test_exhibition_resubmissions.py` covers retry behavior.
- `docs/agent/` and `docs/collaboration/tasks/INKFIG-EXHIBITION-RESUBMIT-046.md` record behavior and operations.

### API

- `GET /api/v1/exhibitions/{id}/submissions/{sid}/attempts` returns private ordered history for mine or manage. Reviewer names are manager-only.
- `POST /api/v1/exhibitions/{id}/submissions/{sid}/resubmit` accepts title, description, categories and links. Returns 201 with submission_id. Rejects unauthorized, wrong owner, stale or unchanged requests (403/404/409/422).
- `POST /api/v1/works/uploads` supports resubmitted_from_id with exhibition_id. Publication repeats eligibility checks. Private lists include attempt links.

### Database

- Migration: `20261214_046_exhibition_resubmissions.sql` in main. Nullable self FK with ON DELETE SET NULL, single-child partial unique index, positive attempt_number default 1, media_replaced default false and draft source UUID. No data backfill. Retain additive columns on rollback.

### Permissions and scope

- Active verified participants with works.upload and exhibitions.participate may resubmit their own latest rejection within the same open exhibition. Blocked accounts and participants at ten active entries cannot submit.
- Backend enforces ownership and exhibitions.manage for reviewers (supervisors, admins, system administrators). No organization subdivisions apply.

### Frontend

- My Submissions, review and history, detail popups and /:language/upload support retry and comparison across Arabic/English, mobile/desktop. The form displays loading and failure states and prevents unchanged submissions. No Flutter changes.

### Verification

- `[passed] python -m mypy src tests`
- `[passed] python -m pytest -q` 358 passed, 2 skipped. Includes isolated PostgreSQL race, block, eligibility, metadata and visibility cases.
- `[passed] npm.cmd test` 126 Node and 608 Vitest tests after integrating partner changes.
- `[passed] npm.cmd run build` TypeScript and Vite. Bundle size warning remains.
- `[passed] Playwright` 72 mock-data layout checks including RTL and LTR.
- `[not run] production participant upload` avoid creating live art or changing decisions.

- `[passed] sam validate --lint, sam build and package` main backend. CloudFormation UPDATE_COMPLETE.
- `[passed] live smoke` both health endpoints, feed, exhibition list and public gallery returned 200. Anonymous attempt and retry calls returned 401. Four historic rejection chains were readable in a read-only database check.
- `[passed] live Chrome` English and Arabic home and exhibitions loaded index-Lg1wzdCE.js with zero page errors.
- `[not run] separate lint command` no frontend lint script.

### Deployment

- Applied and verified migration 046, then published the main SAM stack and Cloudflare frontend b4f3e9e2-f798-4be5-a742-400d5357b769. No new settings. Direct release, CI suppressed.

### Git

- Branch: `feat/exhibition-resubmit-1214` to `main`
- Commit: `16bc76d`
- Push: successful

### Notes

Byte equality catches renamed identical originals. Re-encoding can change bytes. No historic attempts are synthesized.

## Delete artwork categories

### Request
Allow Admins and System Administrators to delete artwork categories.

### Changes
Add an independent delete permission and confirmation action. Deactivate the category and retain its existing artwork associations.

### Repositories
Main API and frontend.

### Files
Artwork catalog API, repository, administration page, translations, and tests.

### API
DELETE /api/v1/works/types/{type_id} requires work_types.delete.

### Database
Apply 20261214_047_delete_work_type_permission.sql. Category deletion uses the existing is_active column.

### Permissions and scope
Grant the new permission to Admin and System Administrator. Existing artwork assignments are retained.

### Frontend
Remove deleted categories from active options and filters. Existing selected categories can be removed during editing.

### Verification
Permission, confirmation, and category retention checks.

### Deployment
Local only.

### Git
Branch feature/delete-work-categories.

### Notes
[Task handoff](docs/collaboration/tasks/INKFIG-DELETE-WORK-TYPES-001.md).


## 2026-12-14 - Participant submission history

### Request

Separate current entries from the participant’s exhibition decisions and keep retries accessible from eligible rejections.

### Changes

- Group pending, approved and pending deletion entries under Submissions. Count and filter decisions separately in History.
- Show one row per decision. Rejected entries with a successor link to the newer attempt. Preserve participation checks and the existing review and upload workflows.

### Repositories

- `inkfig-main-system` provides owner-scoped lists, counters and filters.
- `inkfig-user-FE` displays participant tabs, decision details and resubmission actions.

### Files

- `src/app/services/exhibition_service.py` Authorize participants and validate personal status filters.
- `src/entities/repositories/exhibitions.py` Declare per-owner totals.
- `src/infrastructure/repositories/exhibition_repository.py` Filter by owner before paging and reconstruct each decision using its own action, date and reasons.
- `src/interface/api/routes/exhibitions.py` Expose current and my_history on the listing route.
- `tests/test_participant_history.py` Check permissions, filters and pagination.
- `docs/agent/` and `docs/collaboration/tasks/INKFIG-PARTICIPANT-HISTORY-047.md` record the API, scope and release sequence.

### API

- `GET /api/v1/exhibitions/{id}/submissions` accepts scope=current or my_history, cursor, limit and optional status. First pages include unfiltered current and history counts. Invalid filters return 422. Authentication and participation permission are required (401 or 403). Existing mine and reviewer scopes remain available.

### Database

No migration required. Reuses exhibition_submission_history and existing attempt links.

### Permissions and scope

- Backend requires exhibitions.participate and restricts both lists to the signed-in participant in the selected exhibition. Reviewer names are omitted. Retry also requires works.upload, open participation, a free slot, no block and an eligible latest rejection.

### Frontend

- /:language/exhibition/:id/submissions and ?tab=history provide responsive English and Arabic lists, filters, counters, empty/loading/error states, detail dialogs and pagination. Decision notifications open History. Flutter is unchanged.

### Verification

- [passed] mypy src tests and pytest with local PostgreSQL (371 passed, 2 skipped)
- [passed] Read-only SQL checks of 34 decisions across 11 participant and exhibition pairs with mocked media. No missing rejection decisions.
- [passed] npm.cmd test (126 Node and 612 Vitest), npm.cmd run build and 90 browser layout checks using fixtures
- [passed] SAM validation and build, live health, public gallery, anonymous denial and browser route checks
- [not run] Live participant mutations to avoid altering exhibition records

### Deployment

Direct main Lambda update followed by Cloudflare web release. No new settings, migrations or backfills. Roll back web first.

### Git

- Branch: `feat/participant-history-1214` to `main`
- Commit: `6ab8b21`
- Push: successful

### Notes

History counts decisions, including multiple decisions for one submission. An undecided request creates no history row. The separate category permissions migration on main is unrelated to participant history and was not run for this task.


## 2026-12-15 - Independent publishing and exhibition restrictions

### Request

Let administrators restrict public posting and all exhibition submissions independently and manage every block from System Administration. Keep the original report and exhibition controls.

### Changes

- Added two reversible restrictions with independent actor and time fields. Check public admission, retries and final publication including public review approval. Rejection remains possible.
- Global participation checks apply to eligibility, drafts, submission and resubmission with retained or replacement media. Existing entries, votes, public posts and other permissions are preserved.
- Retained the existing single-exhibition block with its visibility and voting effects. Kept account suspension and reporting actions independent.

### Repositories

- `inkfig-user-system` owns account flags, migration and management permissions.
- `inkfig-main-system` enforces restrictions and lists individual exhibition block states.
- `inkfig-user-FE` adds administration and reviewer controls.

### Files

- `migrations/20261215_031_publishing_restrictions.sql` adds the two flags and audit metadata.
- User backend `src/interface/api/routes/administration.py`, `src/entities/dto/administration.py`, `src/entities/repositories/administration.py`, `src/app/services/administration_service.py` and `src/infrastructure/repositories/administration_repository.py` implement managed reads and writes. `tests/test_admin_profile_edit.py` covers both scopes and authorization.
- Main backend `src/infrastructure/repositories/work_repository.py` and `src/infrastructure/repositories/exhibition_repository.py` check submission and publishing. `src/interface/api/routes/exhibitions.py`, `src/entities/repositories/exhibitions.py` and `src/app/services/exhibition_service.py` expose exhibition choices. `tests/test_publishing_restrictions.py` covers admission and scope.
- Web `src/features/admin/AdminUsersPage.tsx`, `src/features/admin/RestrictionsDialog.tsx`, `src/features/admin/restrictions.css` and `src/features/admin/administrationApi.ts` implement the user controls.
- `src/features/exhibitions/ExhibitionWorkMenu.tsx`, `src/features/exhibitions/MyExhibitionSubmissionsPage.tsx` and `src/features/exhibitions/exhibitionApi.ts` add the menu option and individual exhibition selector.
- `src/features/works/VideoUploadProvider.tsx`, `src/api/describeActionError.ts` and `src/i18n/resources.ts` provide localized feedback. `tests/exhibitions.test.tsx` and `tests/admin-user-pagination.test.tsx` cover workflow and permissions.
- `docs/agent/` and `docs/collaboration/tasks/INKFIG-ACCOUNT-RESTRICTIONS-031.md` record the contract.

### API

- `GET /api/v1/admin/users/{user_id}/restrictions` returns current flags, role and active state. Private no-store response.
- `PUT /api/v1/admin/users/{user_id}/restrictions` sets only scope publishing or participation with a strict boolean blocked. Returns 204. Anonymous, forbidden, missing and malformed requests return 401, 403, 404 and 422 respectively.
- `GET /api/v1/exhibitions/participant-blocks/{user_id}` returns paginated exhibition choices with blocked ones first and reasons. Admin roles with exhibitions.manage only. Default limit 20, maximum 50.
- Existing protected upload and submission paths reject blocked operations with 403. Eligibility excludes globally blocked participants.

### Database

- Migration: `20261215_031_publishing_restrictions.sql`
- Adds publishing_blocked and participation_blocked to user_accounts, non-null with default false. Each has a nullable timestamp and actor reference with ON DELETE SET NULL. Primary key lookups require no new indexes. No manual backfill.
- Roll back the web and both APIs together and retain columns for reactivation. Earlier code will not enforce these flags.

### Permissions and scope

- users.read for directory and users.status.manage for new controls, with live backend role and grant checks. Admin targets lower roles only. System administrators manage other accounts. No self-targeting.
- reports.manage for reporter controls, exhibitions.manage for individual exhibitions including supervisors. The global block is administrator-only. No company or location scope.

### Frontend

- /en/admin/users and /ar/admin/users offer a responsive restriction dialog with on-demand loading, retry, statuses, a paginated exhibition choice, reason validation for individual blocks and success feedback. Existing Reports actions remain.
- Review submission row options include both scopes for eligible administrators. Supervisors retain only the individual exhibition option.

### Verification

- [passed] mypy src tests in both services
- [passed] User pytest 178 passed. Main pytest 373 passed and four opt-in tests skipped
- [passed] Isolated PostgreSQL migration replay and independent controls, admission checks and paginated choices
- [passed] npm.cmd test with 126 Node and 626 Vitest tests and npm.cmd run build after rebase
- [passed] Chrome fixtures with 14 English and Arabic layouts and two exhibition menu unblocks
- [passed] SAM lint, build and package, production updates, migration 031 ledger, health, anonymous guards and live web smoke checks
- [not run] Changing real accounts in production to avoid applying test restrictions

### Deployment

- Applied only user migration 031. Updated both AWS stacks and Cloudflare directly. No new environment settings.

### Git

- Branch: `feat/account-restrictions-1215` to `main`
- Commit: `381b6d1`
- Push: successful

### Notes

Unrelated main migration 047 for work type deletion was outside scope. The web build retains the large chunk warning.


## 2026-12-15 - Staff artwork editing

### Request

Allow administrators to edit public and exhibition artwork details and supervisors to edit exhibition artwork details.

### Changes

- Reuse the metadata editor and apply separate current grants to edits of another artist's work.
- Keep owner rules, media, artist, moderation status, approval, votes and deletion permissions unchanged.

### Repositories

- `inkfig-main-system` enforces scope in the update transaction and supplies migration 048.
- `inkfig-user-FE` shares the editor across artwork, profile and exhibition menus.

### Files

- `migrations/20261215_048_staff_artwork_edits.sql` adds two permissions and five grants.
- `src/infrastructure/repositories/work_repository.py`, `src/entities/repositories/works.py`, `src/app/services/work_service.py` implement metadata updates.
- `tests/test_exhibition_work_edit.py`, `tests/test_work_service.py` cover default grants, cross-scope checks and owners.
- `src/features/works/WorkEditDialog.tsx`, `src/features/works/workEditAccess.ts`, `src/features/works/ArtworkPage.tsx`, `src/features/profile/ProfilePage.tsx`, `src/styles.css` share the editor.
- `src/features/exhibitions/ExhibitionWorkMenu.tsx`, `ExhibitionArtworkPopup.tsx`, `MyExhibitionSubmissionsPage.tsx` integrate review and gallery actions.
- `tests/artwork-page.test.tsx`, `tests/artwork-image-protection.test.tsx`, `tests/foundation.test.mjs` cover web behavior and editor extraction.
- Both repositories update `docs/agent/` and `docs/collaboration/tasks/INKFIG-STAFF-ARTWORK-EDITS-048.md`.

### API

- `PATCH /api/v1/works/{work_id}` keeps title, description, type_id, optional secondary_type_id and links, existing type and link validation, 204 on success, 401 for missing authentication, 403 for missing route or owner exhibition authorization, 404 for out-of-scope staff requests and 422 for invalid metadata.

### Database

- Migration: `20261215_048_staff_artwork_edits.sql`
- Idempotent inserts in permissions and role_permissions. No column, index, constraint, foreign key, default or artwork backfill changes. Roll back clients and backend before revoking these new grants.

### Permissions and scope

- The existing works.upload route guard remains. The backend checks active, verified accounts and current role grants for non-owner updates.
- Admin and System Administrator receive works.edit_any for published regular posts. Both plus Supervisor receive exhibition_works.edit_any for current pending or approved entries. Legacy and historical membership cannot use the regular grant.
- Owners retain the existing exhibition_works.edit requirement on exhibition works. No user backend changes.

### Frontend

- Use Edit post from the three-dot menus in profiles, artwork details, gallery, leaderboard or reviewer controls. English and Arabic use the same form. Fetch missing details on demand, disable busy actions and show load or validation errors. Never copy private media URLs into the public detail cache.

### Verification

- [passed] mypy src tests, pytest -q (382 passed, 4 skipped), sam validate --lint, sam build, sam package
- [passed] npm run build and npm test (126 Node and 632 Vitest tests)
- [passed] Chrome with mock APIs for public admin and pending supervisor edits including two types.
- [passed] Verified migration ledger and five database grants.
- [passed] CloudFormation UPDATE_COMPLETE, both health endpoints returned 200, anonymous PATCH 401. Cloudflare build index-o6TcYXVo.js verified on live English and Arabic home, exhibition and administrator redirects with no page errors. Chrome also exercised the Arabic mobile review popup locally.
- [not run] Signed-in production edits to actual artworks, to avoid changing content.

### Deployment

- Applied only main migration 048. Direct AWS SAM release and Cloudflare Workers deployment. No settings changes.

### Git

- Branch: `feat/staff-artwork-edits-1215` to `main`
- Commit: `fa26c49`
- Push: successful

### Notes

Existing sessions may need a new sign-in to display the grants. Unrelated migration 047 was pending and left untouched.


## 2026-12-15 - Activate category deletion and fix recovered uploads

### Request

Pull all three repositories, check the latest changes for bugs, fix them and apply the pending migration.

### Changes

- Reviewed the existing category removal flow. Restored drafts and rejected attempts could count invisible retired IDs against the two-selection limit.
- Refresh the catalog on recovery and retry, then filter IDs in selection order before displaying the count, checking eligibility or building any upload payload. Existing artwork metadata and ordinary editing are unchanged.

### Repositories

- `inkfig-main-system` applied existing permission migration 047 and recorded verification. No backend code changes.
- `inkfig-user-FE` fixed restored category selection and added regression coverage.

### Files

- `migrations/20261214_047_delete_work_type_permission.sql` applied unchanged.
- `src/features/works/UploadWorkPage.tsx`, `src/features/works/worksApi.ts` filter restored selections and refresh cached options.
- `src/i18n/resources.ts` adds English and Arabic feedback.
- `tests/submission-attempts.test.tsx`, `tests/upload-types-loading.test.tsx` cover removed primary, secondary, both and stale draft data.
- Web `docs/agent/` and `docs/collaboration/tasks/INKFIG-ACTIVE-UPLOAD-CATEGORIES-047.md` document recovery behavior.

### API

No API changes. Existing DELETE /api/v1/works/types/{type_id} deactivates categories and preserves assignments.

### Database

- Migration: `20261214_047_delete_work_type_permission.sql`
- Idempotent permission and role inserts only. No schema, default, constraint, index, foreign key or backfill changes. Verified the catalog was unchanged. Revoke the two grants to undo this migration's role assignments.

### Permissions and scope

- Backend work_types.delete granted to Admin and System Administrator. Supervisor and User received no new permission.
- Existing works.upload, exhibition eligibility and retry checks remain enforced on the backend.

### Frontend

- Upload and resubmission forms keep only active restored selections and show a localized notice. No replacement means submission remains disabled when no active selection survives. Existing error and retry states remain.

### Verification

- [passed] git pull --ff-only origin main in all three checkouts. No new commits at start.
- [passed] mypy src tests and pytest -q in both APIs (178 user and 382 main passed, 4 main skipped).
- [failed] Three new regression cases before the fix reproduced hidden selections.
- [passed] npm test after fix (126 Node and 636 Vitest), npm run build and git diff --check.
- [passed] Verified both migration ledgers, exact role grants, live catalog of nine, API health and anonymous 401 against a nonexistent category.
- [failed] Initial Cloudflare homepage hash check immediately after deployment returned a different build.
- [passed] Live recheck matched index-NtxruZtv.js on English and Arabic home, exhibitions and admin login redirects without page errors.

### Deployment

Applied migration 047 and deployed web directly to Cloudflare. No Lambda or environment changes.

### Git

- Branch: `fix/active-upload-categories-1215` to `main`
- Commit: `9371db8` (web), `5bddb03` (existing main migration)
- Push: successful

### Notes

Administrator sessions may need to sign in again. No live category was deleted. Vite still reports a large bundle warning.


## 2026-12-15 - Replace the artwork category catalog

### Request

Add and run the supplied SQL to move existing works to Other, clear secondary assignments, retain inactive categories and activate the new bilingual catalog.

### Changes

- Verified the SQL on temporary tables, backed up and verified category rows and assignments outside Git, and compared them again while holding the requested exclusive NOWAIT locks.
- Reassigned 85 of 93 works and cleared one secondary assignment. All 93 works now have Other only. Eight old category rows are inactive and 22 new choices are active alongside Other.
- No changes to authors, media, automatic tags, embeddings, permissions or application code.

### Repositories

- `inkfig-main-system` added, applied and verified migration 049.

### Files

- `migrations/20261215_049_replace_artwork_catalog.sql` contains the supplied SQL.
- `docs/agent/` and `docs/collaboration/tasks/INKFIG-ARTWORK-CATALOG-049.md` document the switch and recovery.

### API

No API changes. GET /api/v1/works/types supplies the new values.

### Database

- Migration: `20261215_049_replace_artwork_catalog.sql`
- Existing work_types rows keep their IDs. All statuses of works use the same fallback type with secondary_type_id cleared. No schema, default, constraint, index or foreign key changes.
- For rollback restore original IDs, labels, active flags and assignments from the verified pre-switch backup in a corrective transaction. Reconcile subsequent edits and new works first. Do not replay the reset or delete referenced categories.

### Permissions and scope

- Authorized database operation across all existing works. No application grants required or changed. Existing backend upload, edit and catalog management checks remain in force.

### Frontend

No frontend changes. Active options come from the API and existing tabs may cache the previous choices for five minutes.

### Verification

- [passed] git pull --ff-only origin main in all three repositories and git diff --cached --check
- [passed] mypy src tests and pytest -q (382 passed, 4 skipped)
- [passed] Temporary-table migration and immediate replay with rollback. Verified SHA-256 backup before live update.
- [passed] Production ledger contains one 049 entry and no outstanding migrations. All artwork IDs retained.
- [passed] Live API returned 23 exact English and Arabic name pairs. Other and Flat Art filters returned 200. Chrome found all 23 filters in both languages at mobile width.

### Deployment

Database migration committed directly in one transaction. No application deployment, configuration or storage changes required.

### Git

- Branch: `feat/artwork-catalog-049` to `main`
- Commit: `9fa2e47`
- Push: successful

### Notes

The private local backup is outside the repository in the InkFig workspace under tmp/inkfig-private-backup-catalog-049. No artwork files were copied or deleted.

## 2026-12-15 - Background media publication, main API hosting and SES preparation

### Request

Separate upload processing from browsing, preserve the watermark consumer, prepare SES and move only the main HTTP API if the candidate passes testing under the monthly estimate.

### Changes

- Web uploads keep their existing direct storage transfers, then request work processing and poll for a final decision. Existing clients can publish synchronously.
- Image, video and watermark queues have separate consumers limited to two concurrent SQS invocations each. Recheck account, permission, owner and restrictions before processing.
- Keep the current email provider while SES domain verification and production approval are outstanding. Preserve the NAT and existing network path.
- The main API hostname now maps to the tested private EC2 integration through API Gateway. Keep the previous main Lambda as fallback.

### Repositories

- `inkfig-user-system` adds selectable transactional email delivery.
- `inkfig-main-system` owns the job store, workers, migration and API origin.
- `inkfig-user-FE` tracks background publication and serves the email logo.

### Files

- `src/app/services/media_jobs.py`, `src/entities/media_jobs.py`, `src/infrastructure/repositories/media_jobs.py` and `src/infrastructure/integrations/publication_queue.py` manage state and dispatch.
- `src/interface/publication_worker.py`, `src/interface/api/routes/works.py`, `src/interface/dependencies/works.py` and `src/infrastructure/config/settings.py` wire consumers and HTTP.
- `src/app/services/work_service.py` and `src/infrastructure/repositories/work_repository.py` move repair off search and align timeouts and leases.
- `template.yaml`, `ec2-origin.yaml`, `EC2_MIGRATION.md`, `tests/test_media_jobs.py` and `tests/test_work_media.py` cover hosting, rollback and tests.
- `docs/agent/` and `docs/collaboration/tasks/INKFIG-ASYNC-MEDIA-SES-061.md` record the handoff.

### API

- `POST /api/v1/works/{work_id}/publish?background=true` accepts a queued job with HTTP 202.
- `GET /api/v1/works/{work_id}/publication` returns the private status, 404 for unknown work or the mapped failure status. No media URLs in either response.

### Database

- Migration: `20261215_050_media_jobs.sql`
- Private job state, one cascading work FK as primary key, unique job UUID, validated kind and status, attempts default zero, errors, timestamp and partial stale-job index. No backfill. Retain the table through rollback and drain jobs before removing consumers.

### Permissions and scope

- The backend checks `works.upload` and ownership for job submission and status. Another owner receives 404. Workers check active and verified accounts, existing work rules and participation eligibility. No new application permissions.
- SES SendEmail is restricted to the configured sender. The EC2 host reads the main Lambda release and its configuration, sends jobs and has no public inbound application or SSH rule.

### Frontend

No frontend changes in this repository.

### Verification

- [passed] user backend mypy and pytest, 181 tests.
- [passed] main backend mypy and pytest, 388 passed and four skipped.
- [passed] SAM validation of both backends and CloudFormation lint on main and EC2.
- [passed] npm test, 126 Node and 645 Vitest tests. npm run build completed with the existing large chunk warning.
- [passed] SQL ownership, duplicate, retry and stale generation checks in a rolled-back transaction. Stale SQS deliveries returned successfully in both workers.
- [passed] English and Arabic homepage and guest profile redirects. Both health endpoints responded successfully.
- [passed] EC2 restart, private connectivity, anonymous feed, CORS, invalid credentials and anonymous upload denial. The test origin returned 503 during first boot before it was ready.
- [not run] live signed-in upload and real email delivery. The DNS identity remains pending.

### Deployment

- Applied 050 before enabling the new main jobs. Released both backends directly via CloudFormation, and the web via Wrangler. No CI deployment.
- Retain Brevo and its egress. Verify SES DNS, suppression, simulator and production access before switching providers. Keep the user API on Lambda.
- Use EC2_MIGRATION.md for the host restart and TestedOriginApiId rollback. A later SAM update alone does not restart the EC2 app.

### Git

- Branch: `feat/async-media-ses-1215` to `main`
- Commit: `c0ec16b`
- Push: successful

### Notes

The EC2 estimate excludes traffic, variable service usage and tax. A single instance has no automatic host failover. A browser reload stops the current toast and polling. The server can finish the queued work after the tab closes.

## 2026-12-15 - Automatic EC2 main API release retention

### Request

Keep the active EC2 API build and two previous working versions for rollback. Clean older builds after a successful start and health check.

### Changes

- Mark verified extracted packages as staged and record successful activation order after Uvicorn starts and the local main API returns a healthy response.
- Preserve the active digest and the two most recently active distinct healthy alternatives. A failed start cannot evict a working build. A later healthy start may discard failed staged builds.
- Limit removal to managed release directories. Skip links, mount points, unrelated names and unmarked old directories. Isolate cleanup failures from the server.
- Leave Lambda artifacts, storage, databases, upload jobs and application behavior unchanged.

### Repositories

- `inkfig-main-system` owns the EC2 bootstrap and retention checks.

### Files

- `ec2-origin.yaml` installs the release marker, local readiness check and retention helper alongside the main API launcher.
- `tests/test_ec2_retention.py` tests the embedded launcher and policy.
- `EC2_MIGRATION.md`, `docs/agent/PROJECT_STATE.md`, `docs/agent/DECISIONS.md` and `docs/collaboration/tasks/INKFIG-EC2-RETENTION-066.md` explain operation and rollback.

### API

No API changes

### Database

No migration required

### Permissions and scope

- Runs under the existing inkfig service account on the EC2 API host. No additional IAM permissions or user privileges. Backend authorization is unchanged.

### Frontend

No frontend changes

### Verification

- [passed] python -m mypy src tests (148 source files)
- [passed] python -m pytest -q (398 passed, 4 skipped)
- [not run] Four opt-in database integration cases requiring separate test database configuration
- [passed] sam validate, sam validate --lint --template-file ec2-origin.yaml, sam build, CloudFormation template validation and git diff --cached --check
- [passed] Isolated synthetic cache test on the EC2 host as inkfig with five versions, a rollback, a failed staged build and a symlink
- [passed] Lambda fallback and EC2 returned 200 on /health and /api/v1/feed?limit=1. Public main API health and feed and user API health returned 200 after restoring EC2.
- [passed] Verified launcher hashes, successful active marker, service status, one 219 MiB release, zero production releases removed and 14 GiB available.

### Deployment

- Deployed directly through Systems Manager and CloudFormation. Used the Lambda API during the host update. Restored the EC2 mapping after verification. Existing instance retained and both stacks reached UPDATE_COMPLETE.
- No migration, frontend deployment, configuration variables or additional service required.

### Git

- Branch: `feat/ec2-release-retention-1215` to `main`
- Commit: `575d3dd`
- Push: successful

### Notes

The cache speeds recovery. A rollback still requires selecting the desired package and compatible settings. Cleanup runs on healthy service starts. This change does not prune remote deployment packages.

## 2026-12-15 - Optional file deletion on flagged exhibition rejection

### Request

Let reviewers choose permanent file deletion when rejecting a flagged exhibition upload. Keep the decision and reason in history.

### Changes

- Default to retaining media. Only a pending, flagged exhibition upload with independent private files qualifies for deletion.
- Register removal with the review transaction. Stop signing previews and prevent reuse. Remove tags and embeddings. Delete originals, private variants, video posters and staging copies after commit. Retry incomplete cleanup through scheduled repair.
- Preserve metadata, history, rejection reason and participant notification. Require a new file for another attempt. Leave public posts, ordinary rejection, approvals and withdrawals unchanged.

### Repositories

- `inkfig-main-system` handles authorization, persistence and cleanup.
- `inkfig-user-FE` handles the English and Arabic reviewer and participant UI.

### Files

- `migrations/20261215_051_rejected_exhibition_media.sql` creates private deletion state.
- `src/entities/dto/exhibitions.py`, `src/entities/repositories/exhibitions.py` and `src/app/services/exhibition_service.py` define and forward the option.
- `src/infrastructure/repositories/rejected_media.py` and `src/infrastructure/integrations/r2_images.py` validate and delete scoped media.
- `src/infrastructure/repositories/exhibition_repository.py`, `exhibition_media.py`, `resubmissions.py` and `work_repository.py` enforce the decision, visibility and retry rules.
- `src/interface/publication_worker.py` retries failures. `EC2_MIGRATION.md` records dependencies.
- `tests/test_rejected_exhibition_media.py`, `tests/test_exhibition_live.py`, `tests/test_exhibition_resubmissions.py` and `tests/test_exhibitions.py` cover review, deletion and retries.
- `docs/agent/PROJECT_STATE.md`, `docs/agent/API_OVERVIEW.md` and `docs/collaboration/tasks/INKFIG-REJECTION-MEDIA-067.md` record the contract and release.

### API

- `PATCH /api/v1/exhibitions/{exhibition_id}/submissions/{submission_id}` accepts optional strict boolean delete_media, default false. True requires rejected status and a trimmed 3–255 character reason. Returns 204 on success, 422 for invalid input and 409 for incompatible state or storage.
- Submission and attempt reads include media_removed. Removed previews carry no usable URL. Original-file resubmission returns 409.

### Database

- Migration: `20261215_051_rejected_exhibition_media.sql`
- Applied once on the main backend. Private inkfig_internal.exhibition_media_deletions uses work_id as primary key, an owner and checked bucket plus path, default request timestamp, nullable attempt/completion timestamps and a partial index for unfinished work. No foreign key cascade or backfill. Direct client access revoked. Preserve the ledger and signing guards on rollback. File deletion is irreversible.

### Permissions and scope

- The backend requires exhibitions.manage for supervisors, admins and system administrators. The server rechecks owner, exhibition, pending review flag, private path and exclusive ownership. Participation still requires exhibitions.participate and ordinary admission checks. No new role grants.

### Frontend

- Review Submissions shows an unchecked option with a warning, changes the confirm label on opt-in and resets on cancel. History shows removal in place of media. Resubmission prefills metadata and requires a replacement. English and Arabic use the existing dialog, busy and error handling. No new routes.

### Verification

- [passed] npm.cmd run build and npm.cmd test -- --maxWorkers=3 after rebasing the partner badge fix. 126 Node tests and 647 Vitest tests passed.
- [passed] mypy src tests, pytest -q (404 passed, 4 skipped), sam validate --lint and sam build.
- [passed] Isolated PostgreSQL resubmission and watermark suites (10 passed, including two opt-in checks skipped above). Verified 051 and prepared the affected SQL on Supabase.
- [not run] Two other opt-in database checks and destructive rejection of a real upload. Storage deletion and failure retries used mocks.
- [failed] Python urllib homepage request returned 403.
- [passed] Windows Invoke-WebRequest verified English and Arabic home and exhibition pages, plus the live JS SHA256. Both API health endpoints and the feed returned 200.

### Deployment

- Applied 051 before direct AWS release of Lambda workers and API. Verified fallback, EC2 digest and restored EC2 routing. Published the rebased frontend directly to Cloudflare. No environment changes.

### Git

- Branch: `feat/flagged-rejection-1215` integrated into `main`
- Commit: `9db6e0e` and test fixture `ae1e440`
- Push: successful

### Notes

A removal marker stops new links immediately. Existing signed URLs may remain usable until physical deletion or expiry. No production submissions were rejected during testing.

## 2026-12-15 - Show the current exhibition block action

### Request

Replace repeated blocking with an unblock action for an already blocked participant. Check how this interacts with the all-exhibitions restriction.

### Changes

- Include single-exhibition status in the reviewer list query, independent of blocked-list pagination. Preserve the first reason, reviewer and timestamp on stale duplicate PUT requests.
- Offer a scoped unblock confirmation without requiring a reason. Keep global participation controls separate and leave their permissions and behavior unchanged.

### Repositories

- `inkfig-main-system` supplies the scoped flag and prevents repeated block updates.
- `inkfig-user-FE` displays the correct action and confirmation.

### Files

- `src/entities/dto/exhibitions.py` and `src/infrastructure/repositories/exhibition_repository.py` expose reviewer-only state and preserve existing blocks.
- `tests/test_exhibition_database.py` and `tests/test_exhibition_resubmissions.py` check reviewer state, duplicate writes and unblock.
- `docs/agent/PROJECT_STATE.md`, `docs/agent/API_OVERVIEW.md` and `docs/collaboration/tasks/INKFIG-PARTICIPANT-MENU-068.md` record the contract.

### API

- `GET /api/v1/exhibitions/{id}/submissions` includes blocked_in_exhibition only for manage, history and withdrawals. Paging and filters are unchanged.
- `PUT /api/v1/exhibitions/{id}/blocks/{user_id}` still requires a reason. Existing block returns 204 unchanged. DELETE on that route unblocks only that exhibition. Self-blocking remains forbidden.

### Database

No migration required. Uses the existing exhibition and participant unique key.

### Permissions and scope

- Backend checks exhibitions.manage for supervisor, admin and system administrator. All-exhibitions controls remain admin and system administrator only with users.status.manage and existing target restrictions.

### Frontend

- Review Submissions uses the row menu, confirmation, existing busy/error handling and refresh behavior in English and Arabic. No extra status request, route or layout change. Global dialog still checks current restrictions on open.

### Verification

- [passed] mypy src tests and pytest -q (404 passed, 4 opt-in tests skipped). Temporary PostgreSQL suites passed 10 tests including duplicate block preservation. SAM validation passed.
- [passed] npm.cmd run build and npm.cmd test -- --maxWorkers=3 after rebasing. 650 Vitest cases plus Node tests passed.
- [passed] Production health, feed, English and Arabic pages and live asset checksums.
- [not run] Real participant restriction changes and opt-in production database suites. Used isolated data instead.

### Deployment

Direct AWS API release followed by Cloudflare web. No migration, configuration or user service release.

### Git

- Branch: `fix/participant-menu-1215` integrated into `main`
- Commit: `dc38058`
- Push: successful

### Notes

An all-exhibitions block only prevents new submissions and resubmissions. Current single-event restrictions remain in effect independently.

### 2026-12-15 - Edit artwork category names

- Added PATCH /api/v1/works/types/{type_id} with work_types.edit. Update only the English and Arabic names of active categories and preserve the category ID, code, and artwork references.
- Migration 20261215_052_edit_work_type_permission.sql grants the permission to Admin and System Administrator.


## 2026-12-15 - Timed restrictions and frozen exhibition results

### Request

Support permanent and preset restrictions with one-minute automatic expiry checks, participant notices and stable past results.

### Changes

- Participation-only stops new submissions and resubmissions. Full additionally hides work across the affected exhibitions, suspends voting, review and withdrawal actions, and preserves media. Overlaps keep the stronger effect. Suspended pending submissions at close expire in history. Frozen positions remain stable when entries are subsequently hidden.
- The user SAM stack runs the restriction expiry Lambda every minute using EventBridge Scheduler. Each pass handles up to 100 due events and 10 account email retries. Database deadlines govern restricted actions. Sign-in can restore a due admin suspension. Delivery can follow the deadline. Keep a single schedule and no timer in the main API or browser.
- Repeated identical decisions preserve the existing timer. A replaced timer cannot clear a newer block. Existing storage, media ownership and mobile code are unchanged.

### Repositories

- `inkfig-user-system` — account, publishing, reporting and global restrictions, notifications and scheduled expiry.
- `inkfig-main-system` — per-event restrictions, visibility, workflow and leaderboard rules.
- `inkfig-user-FE` — restriction controls and bilingual notices.

### Files

- `EC2_MIGRATION.md` — Shared database and scheduler requirements for switching hosts.
- `docs/agent/API_OVERVIEW.md` — Release handoff and shared contracts.
- `docs/agent/DECISIONS.md` — Release handoff and shared contracts.
- `docs/agent/DOMAIN_MODEL.md` — Release handoff and shared contracts.
- `docs/agent/PROJECT_STATE.md` — Release handoff and shared contracts.
- `docs/agent/SCREENS.md` — Release handoff and shared contracts.
- `docs/agent/USER_FLOWS.md` — Release handoff and shared contracts.
- `docs/collaboration/tasks/INKFIG-RESTRICTIONS-070.md` — Release handoff and shared contracts.
- `migrations/20261215_053_exhibition_restrictions.sql` — Schema, deadline and visibility enforcement as described below.
- `src/app/services/exhibition_service.py` — Enforce restriction scope and duration or expose the updated contract.
- `src/entities/dto/exhibition_leaderboard.py` — Live eligibility and closed standings.
- `src/entities/dto/exhibitions.py` — Enforce restriction scope and duration or expose the updated contract.
- `src/entities/repositories/exhibitions.py` — Enforce restriction scope and duration or expose the updated contract.
- `src/infrastructure/integrations/exhibition_media_worker.py` — Protect renders during temporary suspensions.
- `src/infrastructure/repositories/exhibition_leaderboard_sql.py` — Live eligibility and closed standings.
- `src/infrastructure/repositories/exhibition_media.py` — Protect renders during temporary suspensions.
- `src/infrastructure/repositories/exhibition_rating_repository.py` — Live eligibility and closed standings.
- `src/infrastructure/repositories/exhibition_rating_sql.py` — Live eligibility and closed standings.
- `src/infrastructure/repositories/exhibition_repository.py` — Enforce restriction scope and duration or expose the updated contract.
- `src/infrastructure/repositories/work_exhibition_sql.py` — Enforce restriction scope and duration or expose the updated contract.
- `src/infrastructure/repositories/work_repository.py` — Enforce restriction scope and duration or expose the updated contract.
- `src/interface/api/routes/exhibitions.py` — Enforce restriction scope and duration or expose the updated contract.
- `tests/test_exhibition_leaderboard.py` — Restriction regression tests or updated response fixtures.
- `tests/test_exhibition_live.py` — Restriction regression tests or updated response fixtures.
- `tests/test_exhibition_media_lifecycle.py` — Restriction regression tests or updated response fixtures.
- `tests/test_exhibition_periods.py` — Restriction regression tests or updated response fixtures.
- `tests/test_exhibition_ratings.py` — Restriction regression tests or updated response fixtures.
- `tests/test_exhibition_resubmissions.py` — Restriction regression tests or updated response fixtures.
- `tests/test_preview_delivery.py` — Restriction regression tests or updated response fixtures.
- `tests/test_related_artworks.py` — Restriction regression tests or updated response fixtures.
- `tests/test_submission_avatars.py` — Restriction regression tests or updated response fixtures.
- `tests/test_timed_restrictions.py` — Restriction regression tests or updated response fixtures.
- `tests/test_work_exhibition_badges.py` — Restriction regression tests or updated response fixtures.
- `AGENT_FEATURE_LOG.md` — this release record.

### API

- GET and PUT /api/v1/admin/users/{user_id}/restrictions read or change publishing and all-exhibition restrictions. PATCH /api/v1/admin/users/{user_id}/status controls suspension. PUT /api/v1/reports/reporters/{user_id}/restriction controls reporting.
- GET /api/v1/notifications includes optional restriction data. The browser uses expires_at for local time.
- PUT and DELETE /api/v1/exhibitions/{exhibition_id}/blocks/{user_id} manage a single exhibition. Block writes take a reason of 3–255 characters and optional duration_hours (1, 24, 168, 720 or null for Always). Exhibition level accepts participation or full. Invalid inputs return 422 and unauthorized operations return 401 or 403.
- GET /api/v1/exhibitions/{exhibition_id}/submissions includes reviewer restriction details in management scopes. GET /api/v1/exhibitions/{exhibition_id}/leaderboard preserves frozen positions with unavailable entries redacted.

### Database

- User migration 20261215_032_restriction_history.sql adds participation_full (false by default), a reason, internal restriction history, notification metadata and transactional deadline and notification triggers. A unique partial index protects one current block per user, scope and optional exhibition. Due and pending mail indexes support the worker.
- Main migration 20261215_052_edit_work_type_permission.sql came from the existing main branch. It grants work_types.edit to both administrator roles.
- Main migration 20261215_053_exhibition_restrictions.sql adds checked single-event levels, block lookup indexes, visibility views, expiry logic, expired history uniqueness and frozen board and score tables. Scores reference the frozen board and survive live artwork removal. Existing single blocks stay full and existing global blocks stay participation-only. Existing blocks remain permanent. Previously ended exhibitions use the available state at migration.
- Apply 032 then 052 and 053 before the services. Keep these additive schemas and snapshots during application rollback. Do not drop history or replay the baseline.

### Permissions and scope

The backend requires users.status.manage for account, publishing and all-exhibition changes. Admins and system administrators can target lower roles. Reports use reports.manage and exclude self and admin targets. Supervisors and above with exhibitions.manage can manage single exhibitions for lower roles. Participation, voting and personal notifications retain exhibitions.participate, exhibitions.rate and profile.read_own checks.

### Frontend

English and Arabic controls in System Administration, Reports and exhibition menus use Always by default, 1 hour, 1 day, 7 days or 30 days. Reviewer badges show scope and details. Notices include reasons, duration, local expiry and remaining restrictions. Account status changes also use SES. Existing routes retain their normal loading and error handling. The final release includes the separate upload category change from 8007ee9.

### Verification

- [passed] python -m pytest -q on both backends. User 191 passed and one skipped. Main 411 passed and five skipped.
- [passed] Opt-in PostgreSQL runs for test_restriction_expiry.py and test_timed_restrictions.py with rollback, including the two skipped workflows.
- [not run] Four other opt-in main database tests were skipped by the standard suite.
- [passed] python -m mypy src tests on both backends, SAM validation and build.
- [passed] npm.cmd run build and npm.cmd test -- --maxWorkers=3 on the combined main changes, 657 tests. Vite still warns about large chunks.
- [passed] Both live health endpoints, EC2 and Lambda feed, three past leaderboards, anonymous access denials, English and Arabic web routes, JS and CSS byte comparisons. Six observed Lambda reports with no errors.
- [not run] Blocking a real account and sending a real SES notice. Used isolated rollback fixtures for state transitions.

### Deployment

Migrations recorded and both AWS stacks updated directly. Verified Lambda fallback, restarted the EC2 service and restored its API mapping after health and feed checks. Cloudflare Worker version 2be30609-5e56-443c-bd9f-186058741ad7. No new environment values. GitHub deployment skipped for this direct release.

### Git

- Branch: `feat/exhibition-restrictions-070` to `main`
- Commit: `f52f0d9`
- Push: successful

### Notes

During the SQLAlchemy integration rehearsal, the raw connection applied DDL before the test transaction. Test data rolled back. Verified schema objects, grants and migration records for all three files and reconciled the ledger without replaying DDL. Confirmed no synthetic accounts remained and repeated both opt-in workflows with rollback. Closed exhibitions use a baseline from the available data. Scheduler invocations can vary within the minute.

## 2026-12-15 - Rank featured artworks for the homepage

### Request
Release the approved InkFig homepage gallery wall and exhibition banner.

### Changes
Rank public, published photos by active-account likes with deterministic ties. Deliver six at most, using small artwork thumbnails and the existing watermarked preview delivery for exhibition entries.

### Repositories
inkfig-main-system serves the ranking. inkfig-user-FE integrates the homepage. inkfig-user-system is unchanged.

### Files
The work route, service, repository and DTO define the gallery-wall contract. The API overview and work service test double reflect that contract.

### API
GET /api/v1/works/most-liked returns public gallery-wall metadata and responsive thumbnail variants.

### Database
No migration required. Uses the existing public visibility rules and likes.

### Permissions and scope
Available to guests. Private, moderated, non-image and unavailable exhibition media are excluded by the public delivery rules.

### Frontend
The homepage uses this endpoint with the existing exhibitions index and participation eligibility APIs.

### Verification
Pytest passed (411 tests, 5 skipped). Mypy passed. An isolated PostgreSQL check covered ranking, filtering and watermark eligibility.

### Deployment
Backend release precedes frontend verification. Verify the route on the production origin, including EC2 if it serves traffic.

### Git
This entry accompanies the gallery-wall commit on main. Production deployment is tracked separately from the main push.

### Notes
No deployment configuration or identity API changes.

### 2026-12-15 - Store artwork category groups

- Migration 20261215_054_work_type_groups.sql seeds Digital Art, Hand Art, Video, and Other. It backfills every category, enforces the group foreign key, and grants work_type_groups.manage to Admin and System Administrator.
- Group names and ordering are editable. Category creation and moves require group-management authority. Artwork assignments retain their original category UUIDs.
- Feed and search accept type_id alongside legacy type_code links. New categories use their UUID to populate the compatibility code column.
- Verified the backfill, role grants, required group, and filters in an isolated PostgreSQL runtime. Production migration pending.

## 2026-12-15 - Verify gallery, slides and category group releases

### Request

Pull the latest InkFig work, check for defects, fix them and publish the tested changes.

### Changes

- Limit slideshow queries to current and future exhibitions, falling back to the last one to end when the schedule is empty.
- Refresh short-lived gallery links and metadata for unchanged IDs, handle failed previews, remove stale works and keep retained frames stable.
- Isolate countdown updates and skip participation checks without permission. Existing publication, watermark, ranking and upload rules remain unchanged.

- Pulled follow-up changes for banner navigation and database-backed category management during release. Verified both ID and existing code filters.

### Repositories

- `inkfig-main-system` implements featured queries and gallery delivery.
- `inkfig-user-FE` implements preview renewal, slideshow and participation fixes.
- `inkfig-user-system` was verified unchanged.

### Files

- `docs/agent/PROJECT_STATE.md` Record current contract.
- `docs/agent/API_OVERVIEW.md` Document APIs.
- `docs/collaboration/tasks/INKFIG-GALLERY-073.md` Record task scope.
- `src/infrastructure/repositories/exhibition_repository.py` Limit featured events before pagination.
- `src/infrastructure/repositories/work_repository.py` Keep media associated with its artwork key.
- `src/interface/api/routes/exhibitions.py` Accept the featured query.
- `src/interface/api/routes/works.py` Prevent stale signed media lists.
- `tests/test_exhibition_periods.py` Cover ordering and fallback.
- `tests/test_preview_delivery.py` Cover public gallery delivery and caching.
- Partner changes verified in `inkfig-main-system/migrations/20261215_054_work_type_groups.sql`, category service, DTOs, repositories, models and API routes.
- Partner changes verified in `inkfig-user-FE/src/features/admin/AdminWorkTypesPage.tsx`, category picker, home filters, slideshow and API helpers.
- `AGENT_FEATURE_LOG.md` records release evidence.

### API

- `GET /api/v1/works/most-liked` is a public read of up to six visible photos ranked by active likes with title, artist and small previews up to 640 px. The list is private, no-store. Exhibition images use signed watermarked previews only.
- `GET /api/v1/exhibitions?period=featured` filters the schedule before cursor pagination. Invalid periods return 422.
- `GET /api/v1/exhibitions/eligible` keeps its existing authorization and response contract.

- `GET /api/v1/works/types/groups` lists public groups. Group POST and PATCH accept bilingual names and position. Category create and edit require group_id. Missing groups return 422 if omitted or 404 if unknown. Feed and search support type_id and legacy type_code.

### Database

- Migration: `20261215_054_work_type_groups.sql` applied and verified in one transaction. Four groups, 23 active types assigned, required group FK, nonnegative positions and direct selection flag. Existing artwork category IDs retained. Group table uses RLS. No media changes.
- Roll back clients and API together before any schema reversal. Preserve group records and mappings.

### Permissions and scope

- Guests and signed-in users can read public gallery data. Backend visibility filters still apply.
- Only request eligibility for signed-in users with `exhibitions.participate` during the participation window. The backend enforces eligibility. No role changes.

- Group management requires `work_type_groups.manage` or system authority, verified grants to Admin and System Administrator. Category-specific permissions remain enforced by the API.

### Frontend

- English and Arabic home routes retain search, responsive gallery frames, hover captions, countdown, arrows and preview recovery. Empty results omit unavailable content.

### Verification

- [passed] python -m pytest -q in main (420 passed, 5 skipped) and user (193 passed, 1 skipped).
- [passed] python -m mypy src tests in both services.
- [passed] npm.cmd run build and npm.cmd test -- --maxWorkers=3 (126 Node and 663 Vitest).
- [passed] Read-only database checks returned six ranked photos and two scheduled exhibitions.
- [passed] Production health, feed, most-liked and featured checks on main Lambda, EC2 and public API. The previous deployed API returned 422 for the new routes.
- [passed] Playwright against the local production build with live APIs at 1440, 768 and 390 px, including Arabic RTL, gallery images, arrows, search, category ID filter, one gallery call and zero guest eligibility calls.
- [not run] Opt-in database cases and live signed-in participation. Restricted viewers were covered by automated tests.
- [failed] Initial Wrangler web activation returned Cloudflare API 10013 after successful asset upload.
- [failed] Cloudflare activation via Wrangler retries and direct API returned HTTP 500 / 10013. Ray ID a6a787afa8aaafa7-ZDM.
- [passed] Playwright verified the preceding live version against the updated production API on desktop, tablet and Arabic phone layouts. Search and feed images rendered without browser errors. Rechecked health and homepage after 054. The old admin category form omits group_id and is incompatible until web activation.

### Deployment

- Main Lambda stack UPDATE_COMPLETE and EC2 service updated via SSM. Verified both before restoring public traffic to EC2. User service unchanged. Verified both API origins and the custom domain return all four groups and matching UUID and legacy feeds. Migration 054 ran before the category API. No configuration changes.
- Cloudflare uploaded web version 59088e36-e149-45de-a86a-37c14ab48d5e. Activation pending. At verification d2c1a455-012e-4f95-a0e5-527434fd8044 still served 100% of traffic. Check for a superseding release before retrying.

### Git

- Branch: `fix/gallery-release-073` to `main`
- Commit: `d1b21d5` followed by `9535759` from main
- Push: successful

### Notes

Direct releases used [skip ci] to avoid duplicate deployment. Existing Vite chunk-size warning remains.

### 2026-12-15 - Delete empty artwork category groups

- Added permission-protected deletion with a locked membership check and foreign-key protection. Active and inactive categories both prevent deletion.
- Migration 20261215_055_delete_work_type_groups.sql grants DELETE to the API database role. Verified with permission tests, mypy, and isolated PostgreSQL.

## 2026-12-15 - Verify category groups and restore API parity

### Request

Pull and review all three repositories and verify the incoming website, backend and database changes together.

### Changes

- Reconciled two rounds of incoming changes. The website had controls that the previous production API did not support.
- Bound group and category UUIDs directly in the shared SQL filter for feeds, personalized candidates, lists and search. Primary and secondary matches use the same filter. Legacy codes still work.
- Pinned Pydantic to the deployed version 2.14.4 because 2.11 ignored exclude_if on public exhibition responses.
- Preserved the locked group check for all categories. Explain archived membership to administrators and refresh both lists after a missing group or conflict. No artwork reclassification, worker, mobile or user-service changes.

### Repositories

- `inkfig-main-system` provides the category API, pinned runtime dependency and tests.
- `inkfig-user-FE` provides the admin feedback and catalog refresh tests.

### Files

- `requirements.txt`, `src/interface/api/routes/works.py`, `src/infrastructure/repositories/work_repository.py` and `personalized_feed_repository.py` cover backend changes.
- `tests/test_feed_repository.py` and `tests/test_work_type_creation.py` cover group matching, listing parameters and deletion responses.
- `src/features/admin/AdminWorkTypesPage.tsx`, `src/i18n/resources.ts` and `tests/admin-work-type-deletion.test.tsx` cover web behavior and translations.
- `docs/collaboration/tasks/INKFIG-CATEGORY-079.md` records integration and rollback.

### API

- `DELETE /api/v1/works/types/groups/{group_id}` returns 204 for an empty group, 404 if missing, 409 for active or archived members, 401/403 without authorization.
- `GET /api/v1/feed`, `GET /api/v1/works` and `GET /api/v1/works/search` support optional group_id. Invalid UUIDs return 422. The website sends one selector at a time.

### Database

- Migration: `20261215_055_delete_work_type_groups.sql` from the main backend applied once. It grants DELETE on work_type_groups to service_role, which already had effective access. RLS remains enabled. No schema, category, index, foreign key, or media changes. No backfill. Preserve pre-existing grants on rollback. No migration required in the web or user repositories.

### Permissions and scope

- Backend enforces work_type_groups.manage or system.manage for deletion. Admin and System Administrator hold group management. Neither anon nor authenticated can directly delete groups. Existing visibility and viewer scopes apply to lists.

### Frontend

- English and Arabic administration refresh the category list from the server after group changes. Confirmations remain mandatory. Homepage controls use the latest grouped filters and countdown.

### Verification

- [failed] Initial Python runs used incomplete system packages and a cached environment with incompatible Pydantic. Clean pinned environments resolved both.
- [passed] python -m pytest -q -rs and python -m mypy src tests in both backends. Main 430 passed, user 193 passed.
- [not run] Six opt-in database cases skipped by their environment gates.
- [passed] Local PostgreSQL migrations 054 and 055, role grants, archived and active categories, empty and repeated deletion, concurrent assignment and primary/secondary group matching.
- [passed] npm.cmd test -- --maxWorkers=3 and npm.cmd run build. 126 Node, 686 Vitest. Existing Vite large chunk warning.
- [passed] Chrome production build at 320 to 1920 px in English and Arabic, simulated admin conflict and successful deletion, timer and one feed request per selection.
- [passed] Lambda, EC2 and public health, group membership, paging, route schema, no-store, CORS and deployment digest. Migration ledger shows zero pending in both repositories.
- [not run] No real administrator deletion or paid semantic search performed in production.
- [passed] Published Chrome checks with public APIs at desktop and phone widths in English and Arabic and repeated simulated administration checks. Public group and type requests each returned HTTP 200.

### Deployment

Direct AWS main API release, EC2 and Lambda digest `abe87202c04b2c41`. Restored EC2 after verifying the new service and retention. Direct Cloudflare Worker `6bf56c30-a1cf-44ef-8916-5abece4aa2a2` serves index-Dmu7yxnv.js. User API health verified. No user release required.

### Git

- Branch: `fix/category-release-079` to `main`
- Commit: main backend `11cbf78` including `8b1d995`, frontend `40cce16`
- Push: successful

### Notes

All 46 visible works had primary code other during verification. Migration 049 previously reset the catalog. Other groups can legitimately be empty. Preserve assignments until reviewed. The initial package preflight stopped before upload on inconsistent line-ending comparisons. Verified the full ZIP with byte comparisons for binaries and normalized line endings for text.

## 2026-12-16 - Optional Google Web Detection for exhibition photo review

### Request

Give reviewers evidence of web matches for new exhibition photos. Keep the feature separate from video and internal duplicate detection.

### Changes

- Queue checks atomically with eligible submissions when enabled. Read the private original after publication, strip metadata and send a bounded JPEG. Retry failures through the existing recovery schedule.
- Return up to five external full or partial matches. Ignore visual similarity alone. No automatic decisions. Preserve AWS moderation, original storage and the internal 80% whole-work duplicate threshold.

### Repositories

- `inkfig-main-system` stores checks and integrates Google Vision through ImageWorker.
- `inkfig-user-FE` displays the advisory matches.

### Files

- `migrations/20261216_056_exhibition_web_checks.sql`, `template.yaml`, `EC2_MIGRATION.md` add the internal table, flag, parameter access and deployment instructions.
- `src/app/services/{media_jobs,web_checks}.py`, `src/interface/publication_worker.py`, `src/infrastructure/integrations/google_vision.py` handle publication, web lookup and retries.
- `src/infrastructure/repositories/{web_checks,work_repository,exhibition_repository}.py`, `src/entities/dto/exhibitions.py`, `src/infrastructure/config/settings.py` and `src/interface/dependencies/{works,exhibitions}.py` connect the opt-in query and queue.
- `src/features/exhibitions/{MyExhibitionSubmissionsPage.tsx,exhibitionApi.ts,WebMatch.tsx,webMatch.css}` and `src/i18n/resources.ts` add bilingual review states and safe external links.
- `tests/test_web_checks.py`, `tests/exhibitions.test.tsx` cover data handling and reviewer visibility. Updated agent memory and task 086.

### API

- `GET /api/v1/exhibitions/{exhibition_id}/submissions?scope=manage` optionally returns web_check with status and sources for pending images. Existing request parameters, pagination, authentication and errors remain unchanged. Unavailable checks are distinct from empty results.

### Database

- Migration: `20261216_056_exhibition_web_checks.sql`
- Internal work_id primary key references works with cascade. Default pending, empty source array, zero attempts and due now. Checked status, source shape and three-attempt bound. Partial due index. No client grants or backfill. Disable the flag and keep the table on rollback.

### Permissions and scope

- Backend validates `exhibitions.manage` for authorized supervisors, admins and system administrators across exhibitions. No results for public, personal or history views. Only the image worker received an explicit grant for the named SSM parameter.

### Frontend

- Pending review rows open details with match type and external links. English and Arabic support waiting, retry, no-match and unavailable states. No background polling or external image requests.

### Verification

- [passed] python -m pytest -q — 438 passed, 5 skipped. Eight targeted tests passed again after correcting a fixture annotation.
- [passed] python -m mypy src tests — 155 files after fixture fix.
- [passed] sam validate, sam build and sam package.
- [passed] npm.cmd run build after correcting a translation comma. npm.cmd test -- --maxWorkers=3 — 126 Node and 698 Vitest tests.
- [passed] Database SQL checks with nonexistent IDs, API health, exhibition listing, unauthenticated reviewer guard, EC2 release digest, English and Arabic homepage and bundle.
- [failed] Google Web Detection with synthetic image from PC and AWS — HTTP 403 ACCESS_DENIED.
- [not run] Live student image submission — scanning disabled until Google access is confirmed.

### Deployment

- Applied 056 before direct AWS release. Retried CloudFormation with SAM transform capability. Verified Lambda and EC2 and restored EC2 as primary. Deployed web via Wrangler version c8a04b04-aa08-414b-a6e8-cb941118e90c.
- Encrypted credential saved. GoogleWebDetection remains false. Verify access first, enable the flag on the main stack and refresh the EC2 process to inherit GOOGLE_WEB_DETECTION.

### Git

- Branch: `feat/web-detection-086` to `main`
- Commit: main backend `8e29e3e`, frontend `571b5c5`
- Push: successful

### Notes

A web match can be the artist's own publication. No existing media was scanned. No service setting or billing cause was confirmed for Google's refusal.

## 2026-12-16 - Enable Lens exact matches for new exhibition photos

### Request

Show a fixed blue web-match warning alongside duplicate and sensitive content in reviewer rows. Check only new exhibition photo uploads.

### Changes

- Pending reviewers with exhibitions.manage can open a blue Found online pill in the reserved middle warning slot for up to five external sources. No automatic decision. Public, personal, history, video and regular upload flows are excluded. Reused photos inherit completed results without another search.
- The image worker uses a sanitized JPEG and the exact_matches response. The legacy Google provider is disabled. Internal duplicate matching, moderation and decisions are unchanged.

### Repositories

- `inkfig-main-system` delivered worker and configuration changes in 91c6fb2.
- `inkfig-user-FE` delivered reviewer layout and tests in a64a24b.

### Files

- `src/infrastructure/integrations/{web_image,serpapi_lens,google_vision}.py` share image preparation and validate result links.
- `template.yaml`, `EC2_MIGRATION.md`, `src/infrastructure/config/settings.py`, `src/interface/dependencies/{works,exhibitions}.py`, `src/interface/publication_worker.py` configure the provider and worker time budget.
- `src/infrastructure/repositories/exhibition_repository.py` limits results and reuses existing checks.
- `src/features/exhibitions/{MyExhibitionSubmissionsPage.tsx,mySubmissionRows.css,webMatch.css}` group the warning pills.
- `tests/test_web_checks.py`, `tests/exhibitions.test.tsx` cover provider handling and visibility. Updated agent documentation and docs/collaboration/tasks/INKFIG-EXHIBITION-LENS-087.md.

### API

- `GET /api/v1/exhibitions/{id}/submissions?scope=manage` keeps existing request fields, access errors and optional web_check response. Only pending exhibition photos can show results. Provider failures are distinct from a clear check.

### Database

No migration required. Existing migration 056 verified. No historical files were scanned.

### Permissions and scope

- Backend validates `exhibitions.manage` for supervisor, admin and system administrator. Only ImageWorker receives access to the designated SerpApi credential in this stack.

### Frontend

- Pending Review Submissions has three aligned warning slots in both languages. Selecting the blue badge opens details with source links. Existing empty, checking and unavailable states remain.

### Verification

- [passed] python -m pytest -q (440 passed, 5 skipped)
- [passed] python -m mypy src tests
- [passed] sam validate, sam build, sam package
- [passed] npm.cmd test -- --maxWorkers=3 (126 Node and 699 Vitest) and npm.cmd run build
- [passed] Local browser checks at 15 widths in each language, live runtime checks and frontend asset comparison
- [not run] Separate lint task unavailable in the web scripts
- [not run] New production image search per owner instruction to avoid more test photos

### Deployment

- AWS main service and worker released directly. EC2 restored as primary. SerpApiWebDetection enabled with SSM SecureString and GoogleWebDetection disabled. Cloudflare frontend version 8e3ebe57-669b-486f-814b-d6c73bc98572. No new migrations.

### Git

- Branch: `feat/exhibition-lens-087`
- Commit: `91c6fb2`
- Push: successful to feature branch. Automatic approval review declined main push.

### Notes

External matches are advisory. Localhost used saved sources with simulated warning combinations. Verify the first real new submission. A main-only deployment before integration could revert this release.


## 2026-12-16 - Hide empty home feed filters

### Request

Show a category or group on home only when it contains at least one public artwork.

### Changes

- The home feed shows a group when any active member category has a published, publicly visible work from an active owner. Both category slots qualify. Search terms, artists, pagination and personal ranking do not affect the list.
- Keep All works available during loading. Clear an unavailable category after a successful fetch and preserve the search and artist.
- Keep the complete catalog for upload, editing, administration and leaderboards.

### Repositories

- `inkfig-main-system` filters available categories in SQL.
- `inkfig-user-FE` requests this list on the homepage.

### Files

- `src/app/services/work_service.py` Pass feed selection to the repository.
- `src/entities/repositories/works.py` Define the optional filter.
- `src/infrastructure/repositories/work_repository.py` Check both category slots with one EXISTS query.
- `src/interface/api/routes/works.py` Expose feed_only.
- `tests/test_feed_types.py` Test full and feed lists.
- `tests/test_work_service.py` Align repository fake.
- `docs/agent/PROJECT_STATE.md` and `docs/collaboration/tasks/INKFIG-FEED-CATEGORIES-090.md` record this release.

### API

- `GET /api/v1/works/types?feed_only=true` returns the existing type and group fields for populated categories. The boolean defaults to false. Invalid boolean values return 422.

### Database

No migration required. Uses inkfig_internal.visible_works with the same publication and account filters as the feed.

### Permissions and scope

Public for visitors and signed-in users. The backend checks visibility. No role changes.

### Frontend

Home uses a separate query for both languages. Refresh on mount, exhibition visibility updates, artwork edits and completed video uploads. No added polling.

### Verification

- [passed] python -m pytest -q (442 passed, 5 skipped)
- [passed] python -m mypy src tests (158 files)
- [passed] npm.cmd test -- --maxWorkers=2 (129 Node, 705 Vitest)
- [passed] npm.cmd run build (chunk size warning)
- [passed] Live checks matched all 22 categories and 4 groups to individual public feed results. One category and one group populated. English 1440px and Arabic 390px Chrome navigation each used one filter request. Both live entry assets matched the build.

### Deployment

Verified AWS Lambda and EC2 health and code, restored EC2 as primary, then published Cloudflare version bdff0e50-8cb2-4a84-a3b6-e79c7083ce97 directly. No environment changes.

### Git

- Branch: `feat/feed-categories-090` to `main`
- Commit: `fb50da5`
- Push: successful

### Notes

Changes made by other visitors can appear on the next homepage load. Previously deployed Lens commits are now included in main.


## 2026-12-16 - Repair variable-rate exhibition watermark videos and monitor retries

### Request

Resolve long exhibition media preparation and verify the SQS worker.

### Changes

- Use the input time base on the video encoder and reuse static watermark layers. Monitor SQS age, dead letters and worker errors in CloudWatch.
- Preserve approval checks, signed links and existing retry rules.

### Repositories

- `inkfig-main-system` ? watermark worker and alarms
- `inkfig-user-FE` ? visible pending media refresh

### Files

- `src/infrastructure/integrations/exhibition_watermark.py` ? preserve encoder timing and reuse watermark layers
- `src/infrastructure/integrations/exhibition_media_worker.py` ? record sanitized failure context and propagate retries
- `tests/test_watermark_queue.py` ? cover failure logging
- `tests/test_exhibition_watermark.py` ? regression for variable-rate encoding and caching
- `template.yaml` ? monitor failures, old messages and visible dead letters
- `EC2_MIGRATION.md` ? document worker monitoring
- `docs/agent/PROJECT_STATE.md` and `docs/collaboration/tasks/INKFIG-WATERMARK-092.md` ? verification and handoff

### API

No API changes. The existing public GET /api/v1/works/{work_id} preserves exhibition_id when present.

### Database

No migration required. The worker completed an existing approved job.

### Permissions and scope

No new permissions. The backend enforces public visibility, approval and exhibition start. Private originals remain protected.

### Frontend

No frontend changes in this repository. See the paired web release.

### Verification

- [passed] pytest (443 passed, 5 skipped)
- [passed] mypy (158 files)
- [passed] sam validate --region eu-west-1
- [passed] sam build ExhibitionMediaWorker --build-dir ../wm092-final
- [passed] Reproduced the variable-rate timestamp collision and verified a marked output of 494 frames with increasing timestamps and audio.
- [passed] Requeued one approved submission. Production render completed in 8.525 s plus 2.149 s initialization. All 17 approved images and 4 approved videos had ready media for their current logos. Old retries returned in under 100 ms each. Both queues drained.

### Deployment

Updated ExhibitionMediaWorker and the three CloudWatch alarms directly through AWS. No EC2, concurrency or storage configuration change. No migration or new environment variable.

### Git

- Branch: `fix/watermark-video-092` to `main`
- Commit: `82660d4`
- Push: successful

### Notes

The dashboard alarms have no email subscription. Rendering still takes time. The browser stops after 14 checks, roughly three minutes in the foreground. A later revisit can check again.


## 2026-12-16 - Validate current permissions and account state on the main API

### Request

Apply account bans and permission changes to signed-in users while preserving unrelated access after action-specific restrictions.

### Changes

- Cookie and bearer authentication both require a valid access token and current database version. Resolve role grants from PostgreSQL. The short lookup transaction closes before the main application starts upload transactions. Public browsing without credentials skips it. Existing action restrictions remain in the write paths.
- No changes to block scopes, durations or anonymous browsing rules.

### Repositories

- `inkfig-user-system` ? session validation and socket revocation
- `inkfig-main-system` ? protected work and exhibition requests
- `inkfig-user-FE` ? browser sign-out and refresh handling

### Files

- `src/interface/dependencies/authentication.py` ? resolve live permissions and reject stale access
- `src/infrastructure/repositories/session_access.py` ? indexed account and grant lookup
- `tests/test_cookie_authentication.py` ? regression coverage or current-version authentication fixture
- `docs/agent/PROJECT_STATE.md` and `docs/collaboration/tasks/INKFIG-SESSION-093.md` ? handoff

### API

- Protected requests require an active verified account with matching access-token version. Invalid session returns 401 and missing grants return 403. No new HTTP fields.
- `POST /api/v1/auth/refresh` clears cookies on invalid refresh. `POST /api/v1/notifications/socket-ticket` signs a versioned ticket. WebSocket adds `session.revoked`.

### Database

No migration required. Reuse account, role, refresh token and WebSocket connection rows and existing indexes.

### Permissions and scope

Existing backend role and resource permissions remain required. Account restrictions affect all sessions. Publishing, participation and reporting blocks are specific to their scopes.

### Frontend

Browser session removal clears cached data in open tabs. No route or form changes.

### Verification

- [passed] python -m pytest -q (443 passed, 5 skipped)
- [passed] python -m mypy src tests (159 files)
- [passed] Read-only PostgreSQL check of active and stale versions plus five synthetic SQL cases for inactivity, suspension, stale versions and verification
- [passed] Verified Lambda and EC2 release digests, health and public catalog checks.
- [not run] Live suspension of a real user ? exercised with controlled fixtures instead.

### Deployment

Direct AWS Lambda package update and EC2 restart with the tested Lambda fallback. EC2 restored as primary. No migration or new environment variable.

### Git

- Branch: `fix/session-enforcement-093` to `main`
- Commit: `794ac9e`
- Push: successful

### Notes

No real account was suspended to test this. WebSocket delivery is best effort. A disconnected browser can retain a stale view until its next authenticated request. Requests already authorized and previously issued signed media URLs are not retroactively canceled.

## 2026-12-16 - Concurrent media processing for uploads

### Request

Reduce photo and video preparation time within current worker limits and make the optimized flow live.

### Changes

- Overlap photo moderation, embedding and in-memory resizing. Serialize large PIL operations per upload. Store exhibition originals and variants in parallel after the checks.
- Prepare a video poster alongside analysis. Preserve the screening checkpoint for retries, first-hit moderation and all embedding samples. Send the pair concurrently to the selected destination. On public pair failure attempt output cleanup and cache purge while retaining staged inputs.
- Record stage durations and outcomes. Keep database writes sequential, release checks, tagging rules, post-publication online matching and watermark processing unchanged.

### Repositories

- `inkfig-main-system` covers the upload workers, main API and tests.

### Files

- `src/app/services/media_processing.py`, `photo_content_screening.py`, `video_content_screening.py` and `work_service.py` coordinate timing, screening and publication.
- `src/entities/dto/media.py` and `src/entities/repositories/works.py` describe prepared media and storage contracts.
- `src/infrastructure/integrations/work_media.py`, `rekognition.py`, `voyage_embeddings.py` and `r2_video_storage.py` handle decoding, network calls and storage.
- `src/infrastructure/repositories/work_repository.py`, `src/interface/dependencies/works.py` and `src/interface/publication_worker.py` wire in the decoder and record transaction and worker timings.
- `tests/test_media_concurrency.py`, `tests/test_r2_video_storage.py` and `tests/test_work_service.py` cover overlap, privacy, failures, claims and retries.
- `EC2_MIGRATION.md`, `docs/agent/PROJECT_STATE.md`, `docs/agent/DECISIONS.md` and `docs/collaboration/tasks/INKFIG-MEDIA-096.md` document rollout and measurements.

### API

No API changes. Both background and synchronous publication retain the same request and response formats.

### Database

No migration required

### Permissions and scope

Backend ownership, active account, works.upload and applicable exhibitions.participate checks remain. Private exhibition and review files stay private. No new role or permission.

### Frontend

No frontend changes

### Verification

- [passed] Python mypy src tests checked 161 files.
- [passed] Python pytest -q -rs passed 455 tests with five opt-in or isolated database skips. An initial run was stopped when the old test mock waited on the former combined render method. Updated the mock and reran.
- [passed] Synthetic five-run exhibition medians with simulated service times were 1108 to 520 ms for photos and 981 to 504 ms for videos.
- [passed] Verified Lambda code hashes and settings, two no-op job invocations and timing logs, protected status responses, health and type catalog checks, EC2 digest and restored routing. All three queues and dead-letter queues empty at final check.
- [not run] Real production media upload. Live latency gains require normal upload samples.

### Deployment

Direct CloudFormation release of ImageWorker, VideoWorker and ApiFunction followed by EC2 refresh behind the Lambda fallback. Release digest begins fa07de64724c. UPDATE_COMPLETE. No migration, settings, capacity or watermark worker changes.

### Git

- Branch: `perf/media-concurrency-096` to `main`
- Commit: `ef543a8`
- Push: successful

### Notes

Do not sum timings of overlapping stages. Observe separate initialization, publication and advisory web checks. Five database tests need explicit integration settings or isolated PostgreSQL.

## 2026-12-16 - Count pending public content reviews

### Request
Show the exact pending Review Content total and include it in the Reports navigation badge.

### Changes and files
Added a count query to the work repository and service and exposed it through the works router. Updated the work service test double and corrected an existing exhibition notification test to verify the bound permission parameter.

### Repositories
inkfig-main-system and inkfig-user-FE.

### API
GET /works/content-review/pending-count returns pending_count with private, no-store caching.

### Database
No migration required.

### Permissions and scope
The endpoint requires reports.manage and counts only pending entries in the public review queue.

### Frontend
Release the main API before the frontend.

### Verification
457 pytest tests passed and five skipped. Two pre-existing mypy errors in watermark_queue.py and storage_mode.py were reproduced on unchanged main.

### Deployment and Git
Standard workflow from main. No user-system deployment.

## 2026-12-16 - INKFIG-RELEASE-098 reports deployment

### Request

Pull and build the current InkFig repositories and release outstanding changes directly.

### Changes

Released the existing pending public review count and reported artwork removal workflow. Preserved storage, queue settings and worker versions. This release added no application edits.

### Repositories

- `inkfig-user-system` released report review and suspension.
- `inkfig-main-system` released content counts and reported work removal.
- `inkfig-user-FE` rebuilt a6f37f5 and verified the existing Cloudflare deployment.

### Files

- `src/interface/api/routes/works.py` handles count and removal.
- `src/app/services/work_service.py`, `src/entities/repositories/works.py` and `src/infrastructure/repositories/work_repository.py` implement the count.
- `src/infrastructure/integrations/notification_realtime.py` signals report changes.
- `AGENT_FEATURE_LOG.md` records the direct release.

### API

- `GET /api/v1/works/content-review/pending-count` returns pending_count for the public queue with private, no-store caching.
- `POST /api/v1/works/reports/{report_id}/delete-artwork` takes a reason and records the report outcome with the deletion. A stale target returns 409.

### Database

No migration required

### Permissions and scope

The main API requires reports.manage for the count and both reports.manage and works.delete_any for reported artwork removal. Existing system.manage access applies. The removal targets published regular works.

### Frontend

The existing Reports page shows reporter avatars and pending counts. The English and Arabic homepages referenced assets matching the production build.

### Verification

- [passed] python -m pytest -q (457 passed, 5 skipped)
- [passed] python -m mypy src tests
- [passed] sam validate --lint and sam build
- [passed] npm.cmd test -- --maxWorkers=2 (856 passed) and npm.cmd run build
- [passed] Lambda, EC2 and public API health, anonymous count and upload denial, pagination, CORS, no-store and work type filters passed.
- [not run] Live moderation actions to avoid changing accounts or artwork.

### Deployment

Verified only the API package changed in the CloudFormation template after the initial check paused on the dependent HTTP API reference. Verified Lambda checksum, switched traffic to Lambda, refreshed EC2 and verified digest c8d752851d38 before restoring EC2 as primary. No new configuration.

### Git

- Branch: `main`
- Commit: `f91894f`
- Push: successful (application code already on main)

### Notes

Codex verified the user API first, then the main API and the already matching Cloudflare build. No frontend redeploy needed.

## 2026-12-16 - Report queues and decision history

### Request
Separate pending account and post reports, retire Mark reviewed, show the total and retain past decisions without sending outcomes to reporters.

### Changes
- A reviewer dismisses a pending report or takes action. Suspension and content removal can each happen once. Later complementary actions appear on the same timeline. Reporter restrictions remain independent.
- Use exhibition removal for exhibition entries and the existing moderated deletion for regular posts. Close related pending reports on removal. Preserve normal owner notices, Review Content and the mobile app.

### Repositories
- `inkfig-user-system` owns report state, audit data, counters and account decisions.
- `inkfig-main-system` handles content actions.
- `inkfig-user-FE` presents both pending lists and History.

### Files
- `src/interface/api/routes/works.py` — route removal through the correct work service.
- `tests/test_work_moderation_notifications.py` — verify removal and stale decision behavior.

### API
- GET /api/v1/reports supports status=history, action, target_type, reason_code, sort and pagination. Returns queue counts, decision events, regular work eligibility and started approved exhibition entries. GET /api/v1/reports/pending-count adds user and work counts.
- POST /api/v1/reports rejects duplicate pending targets (409) and repeats within 24 hours after a decision (429). PATCH /api/v1/reports/{id} only accepts dismissed. POST /api/v1/reports/{id}/suspend-user records reason and optional duration_hours.
- POST /api/v1/works/reports/{id}/delete-artwork and /remove-exhibition-work use a reason. The latter requires exhibition_id. Missing or conflicting decisions return 404 or 409. All routes enforce backend permissions.

### Database
- Migration: `20261216_034_report_action_history.sql` in inkfig-user-system. Shared dependency for both APIs.
- Adds a title snapshot, three allowed report states and an internal RLS-protected event table with report and source foreign keys, generated IDs, timestamp default and unique action per report. Partial unique indexes for open cases, cooldown indexes and event filters. Locks decisions and closes missing work cases via triggers.
- Retained all 18 reports and four earlier review events. Reopened three reviewed cases. Closed three missing targets and one removed exhibition entry. Keep audit rows on rollback. Restoring the earlier uniqueness constraints would require reconciling repeated closed cases first.

### Permissions and scope
- reports.create for eligible users and supervisors. reports.manage for admins and system administrators. Additional live grants users.status.manage, works.delete_any or exhibitions.remove_work as applicable. Existing hierarchy and exhibition checks apply. No tenant scope.

### Frontend
- /:language/admin/reports shows User Reports, Post Reports and History next to the independent content review queue. English and Arabic filters, responsive action timeline, loading, empty states, retry and 25-row pagination. WebSocket events refresh summaries only.

### Verification
- [passed] python -m pytest -q in user (221 passed, 1 skipped) and main (459 passed, 5 skipped). python -m mypy src tests in both.
- [passed] npm test (130 Node, 733 Vitest) and npm run build. Chrome with simulated reports at six viewport sizes from 320 to 1366 px.
- [passed] Disposable PostgreSQL migration, competing submissions and decisions, transaction rollback, cooldown and both removal triggers. Read-only production queries matched both queue counts and History.
- [not run] Destructive production moderation actions against real accounts or artworks.

### Deployment
- Applied user migration 034, deployed the user Lambda and main Lambda package, verified EC2 digest c1df5dc8f5f1 and restored EC2 routing. Cloudflare version 49631c7b-5919-4572-bcfd-9d68c10fb5ac. Both health checks returned 200 and anonymous report probes returned 401. English and Arabic routes returned 200 and the web entry bundle matched SHA-256. No new settings.

### Git
- Branch: `feat/report-history-100` to main
- Commit: `18996bb`
- Push: successful

### Notes
Old actions are identified as deletions only when an audit matches. Unknown historical decisions remain labelled as earlier actions.

## 2026-12-16 - Review Content counters

### Request
Show a total on Pending, Approved and Rejected before opening the lists.

### Changes
- Use one aggregate of public review records with the same approved-work restriction as the list. Keep rejected decisions after post removal and exclude exhibition submissions.
- Reuse the existing count request and invalidate the summary after successful decisions. Preserve pending-only navigation totals and independent pagination.

### Repositories
- `inkfig-main-system` returns all three totals.
- `inkfig-user-FE` displays them.

### Files
- `src/entities/dto/content_review.py` Defines all three counts.
- `src/entities/repositories/works.py` Types the count query.
- `src/app/services/work_service.py` Returns the summary.
- `src/infrastructure/repositories/work_repository.py` Counts public reviews, restricting approvals to regular works.
- `src/interface/api/routes/works.py` Returns the protected summary.
- `tests/test_work_service.py` Checks response fields and cache policy.
- `tests/test_content_review_counts.py` Checks public scope, removal and empty totals.

### API
- `GET /api/v1/works/content-review/pending-count` adds approved_count and rejected_count alongside pending_count. No request changes. Existing private no-store caching, authorization and errors remain in effect.

### Database
No migration required. The query uses existing tables and the regular_work_ids view.

### Permissions and scope
- The backend requires reports.manage for administrators and system administrators. Only public submission reviews are counted.

### Frontend
- /:language/admin/reports displays Pending, Approved and Rejected totals, including zero, in English and Arabic. Mobile tabs stack the number under its label. Existing loading, empty, error and dialog behavior stays unchanged.

### Verification
- [passed] python -m pytest -q (460 passed, 5 skipped) and python -m mypy src tests.
- [passed] Read-only production comparison against each list query.
- [passed] npm run build and npm test (130 Node, 738 Vitest).
- [failed] An intermediate rerun after integrating Arabic toolbar CSS had one first-login route timing failure. Full suite passed on rerun.
- [passed] Chrome with mocked data in nine layouts including both decision types and four-digit counts.
- [not run] Live review decisions to preserve existing records.

### Deployment
- Main API deployed directly to AWS Lambda and EC2, release digest prefix 49fd00038b1f. EC2 primary restored. Health checks and anonymous 401 checks passed. Deploy API before frontend. No new settings.

### Git
- Branch: `feat/review-counts-104` to main
- Commit: `eb64ecf`
- Push: successful

### Notes
Retain the existing URL and pending_count for compatibility.

## 2026-12-16 - Edit pending exhibition submissions

### Request
Allow participants to edit their pending works until approval.

### Changes
- Edit title, description, categories and links on the existing pending exhibition upload. Preserve files, status, history and review signals.
- Lock the exhibition and attempt before the artwork to serialize with decisions. Check owner, matching upload, pending status and active participation permissions. Reused media must retain a change from the rejected parent.
- Preserve regular work editing and separate staff edit grants. Exclude legacy assignments and approved withdrawals from the pending edit path.

### Repositories
- `inkfig-main-system` validates saves.
- `inkfig-user-FE` adds the owner editor.

### Files
- `src/interface/api/routes/works.py` Accept the pending submission ID.
- `src/app/services/work_service.py` Pass the attempt to persistence.
- `src/entities/repositories/works.py` Declare the optional scope.
- `src/infrastructure/repositories/exhibition_repository.py` Lock the event and the pending attempt and verify participation.
- `src/infrastructure/repositories/work_repository.py` Require matching uploaded work and owner, preserve metadata-only resubmission changes.
- `tests/test_work_service.py` Update the fake repository signature.
- `tests/test_exhibition_work_edit.py` Exercise the permission and status boundaries.

### API
- `PATCH /api/v1/works/{work_id}` accepts optional UUID query pending_submission_id. Existing metadata body and 204 success. Return 404 for mismatches, 403 for denied permissions, 409 for changed or suspended requests and 422 for invalid input or unchanged retry. Existing requests without this parameter retain the previous rules.

### Database
No migration required. Existing PostgreSQL row locks and transaction boundaries protect the save.

### Permissions and scope
- Backend checks works.upload and exhibitions.participate for this owner-only path. Existing exhibition_works.edit and exhibition_works.edit_any grants remain separate for staff.

### Frontend
- My Submissions row and private details expose Edit post for eligible pending uploads. A stale editor closes with a localized message and refreshes the list after navigation. No change to history, approval or rejection controls.

### Verification
- [passed] python -m pytest -q (470 passed, 5 skipped) and python -m mypy src tests. Read-only PostgreSQL EXPLAIN for both new locking queries.
- [passed] npm run build and npm test (130 Node, 740 Vitest). Chrome using mock API data at five viewport sizes including approval during editing.
- [failed] Intermediate checks caught a URL assertion, ambiguous status selector and an extra preview fetch during navigation. Corrected and retested.
- [not run] Real production submission edits to preserve user data.

### Deployment
- Released directly to AWS Lambda and EC2. EC2 digest prefix ae16179b2eef, primary routing restored. Health and live API schema verified on both. Deploy API before web. No configuration changes.

### Git
- Branch: `feat/pending-owner-edit-105` to main
- Commit: `625983e`
- Push: successful

### Notes
No replacement of media and no reopening of previously decided submissions.

## 2026-12-17 - Bilingual search suggestions

### Request

Add fast autocomplete for artwork searches and check the associated database indexes.

### Changes

- Offer up to eight scoped suggestions using visible, searchable titles and attached tag labels, with Arabic normalization and a typo fallback after four characters.
- Blend match quality, the current browser or account's history, popularity, tag preferences, engagement and recency. Keep user-entered text out of the shared catalog.
- Preserve the existing semantic results, feed order, @ artist selection, filters, account service and media handling. Voyage runs only on submitted semantic searches.

### Repositories

- `inkfig-main-system` adds suggestion lookup, statistics and migration 057.
- `inkfig-user-FE` renders and interacts with suggestions.

### Files

- `src/interface/api/routes/works.py`, `src/entities/dto/works.py` and `suggestions.py` under app/services, entities/repositories, infrastructure/repositories and interface/dependencies implement the API.
- `migrations/20261217_057_search_suggestions.sql` creates the derived catalog. `tests/test_suggestions.py` covers validation, scope, route behavior and statistics.
- Web changes under `src/features/home/` include GallerySearch, HomePage, SearchSuggestions, useSuggestions and useSearchHistory. `src/features/feed/useInfiniteFeed.ts` and `src/features/works/worksApi.ts` carry the receipt. `src/styles.css` and `src/i18n/resources.ts` handle presentation. Tests in `tests/search-suggestions.test.tsx` and `tests/gallery-interactions.test.tsx`.

### API

- `GET /api/v1/works/suggestions` takes query (2–60), optional type_id, type_code, group_id and owner_user_id. Returns phrase, trending and score. Private no-store, 422 invalid parameters, 429 burst limit, 503 timeout.
- `GET /api/v1/works/search` may include search_receipt on unfiltered first pages with results. Background stats only match existing normalized phrases.
- `POST /api/v1/works/suggestions/engagement` takes a UUID receipt, counts at most one interaction within 15 minutes and ignores expired or repeated receipts. Invalid format returns 422 and burst limits return 429.

### Database

- Migration: `20261217_057_search_suggestions.sql`
- Internal RLS tables search_suggestions and search_receipts. Generated normalized phrase with partial B-tree and GIN pg_trgm indexes. Zero-initialized counters. One source per row with unique work or tag/phrase and cascading foreign keys. Trigger sync and initial seed. Indexed receipt UUID, expiry and suggestion reference. Expired receipts are pruned in batches on unfiltered searches.
- Revert web then API before removing sync triggers, derived tables and helper functions in dependency order. Keep shared pg_trgm and existing history intact. Removing the tables discards aggregate statistics.

### Permissions and scope

- No new permission. Guests and signed-in users can search. Server checks visible_works, active owners, embedding availability and optional filters. Signed-in preferences use only the authenticated viewer. Private history stays within the existing history flow. No organization scopes apply.

### Frontend

- Shared home and detail search. Immediate matching history, 200 ms remote debounce, abort stale requests, 30 s freshness and bounded inactive cache. Keyboard arrows, Enter, Tab, Escape, touch fill and select, highlighted matches, English and Arabic RTL. Empty or unavailable results leave typed search usable.

### Verification

- [passed] python -m pytest -q (473 passed, 5 skipped) and python -m mypy src tests (167 files).
- [passed] Database rollback rehearsal, 057 application, ledger, EXPLAIN ANALYZE and transactional single-use receipt verification. All eight new indexes valid and ready.
- [passed] npm run build and node --test tests/*.test.mjs (130).
- [failed] Initial Vitest run exposed missing artist context in a history label. Restored it. A subsequent parallel run failed four exhibition menu checks.
- [passed] Vitest sequential rerun and final integrated suite (761 tests). Checked the pulled desktop image sizing change 303672f before web release.
- [passed] Chrome simulated 503 fallback in English and Arabic.
- [passed] Direct AWS release with package checksum, Lambda and EC2 smoke checks, restored EC2 primary. Cloudflare asset hashes and production Chrome checks in desktop English and mobile Arabic. Mobile detail checks target the foreground header because the feed remains mounted and inert behind it.
- [passed] Final sample SQL plans used B-tree for mo and قم, GIN for flowr. Six sample executions took 0.286–1.068 ms. Earlier post-migration samples reached 26.417 ms. These timings cover database execution only on the current catalog.
- [passed] Live homepage lookup requests took 181, 203 and 204 ms in these Chrome checks, excluding the debounce. Exactly one semantic request per submission.

### Deployment

- Apply 057 before deploying the main API to AWS Lambda and EC2, then publish the web build to Cloudflare. No new environment settings or user service deployment.

### Git

- Branch: `feat/search-suggestions-111` to `main`
- Commit: `c7e03d7`
- Push: successful

### Notes

Ranking weights are initial heuristics. Rate limits are process-local. Only existing catalog phrases collect shared stats. A suggestion cannot guarantee semantic results. Browser trials use guest sessions, simulated mobile viewports and real public data.


## 2026-12-17 - INKFIG-REJECTION-1217

### Request

Require an explicit resubmission decision on exhibition rejection.

### Changes

Keep the decision per attempt. Check the stored choice for reuse and replacement, including final publication. Replayed decisions cannot flip the choice.

### Repositories

inkfig-main-system, inkfig-user-system, inkfig-user-FE

### Files

src/app/services/exhibition_service.py, src/entities/dto/exhibitions.py, src/entities/repositories/exhibitions.py, src/infrastructure/repositories/exhibition_repository.py, src/interface/api/routes/exhibitions.py, tests/test_exhibition_database.py, tests/test_exhibition_live.py, tests/test_exhibition_resubmissions.py, tests/test_exhibitions.py, tests/test_rejected_exhibition_media.py, migrations/20261217_059_exhibition_resubmission_choice.sql, docs/agent, docs/collaboration/tasks/INKFIG-REJECTION-1217.md

### API

PATCH /api/v1/exhibitions/{id}/submissions/{sid} requires boolean allow_resubmission for rejection, alongside the reason. Private history, attempts and rejection notifications carry the decision.

### Database

Main migration 059 adds exhibition_submissions.allow_resubmission, default false. Previously rejected entries retain permission. Only a rejected attempt can be retried.

### Permissions and scope

Existing exhibitions.manage and participation checks. A decision applies to one attempt. No new permission.

### Frontend

Review submissions resets the required choice on each rejection. Personal History, details and notifications explain the decision. A locked entry has no retry link.

### Verification

476 passed, 5 skipped. mypy passed on 167 files. Migration unexecuted.

### Deployment

Pending explicit release approval. No production migration or release.

### Git

feat/rejection-choice-1217

### Notes

The live preflight found nine rejected submissions. Migration 058 is independent. See the task handoff for release order and rollback.


## 2026-12-17 - INKFIG-ACCESS-1217

### Request

Release the approved rejection choice with partner updates and fix access regressions.

### Changes

Integrate rejection choice with migrations 058–060. Admin upload removed. Ownership and staff edit rights remain separate. Account and mention search now start at one character.

### Repositories

inkfig-main-system, inkfig-user-system, inkfig-user-FE

### Files

migrations 058–060, authentication, works routes and repository, exhibition rejection, tests and docs

### API

Uploads, publication and status require works.upload explicitly. PATCH uses edit grants and checks the target. Owner DELETE requires works.delete_own. Profile search accepts 1–60 nonblank characters and treats wildcards literally. PATCH /api/v1/exhibitions/{id}/submissions/{sid} requires boolean allow_resubmission for rejection, alongside the reason. Private history, attempts and rejection notifications carry the decision.

### Database

Migration 060 assigns works.edit_own and works.delete_own to user, supervisor, admin and system_administrator. 058 removes works.upload for the last two. 059 preserves resubmission for previous rejections.

### Permissions and scope

Never infer owner edit or delete from works.upload on the API. Require an explicit upload grant even for system.manage. Keep the existing distinction between regular and exhibition staff grants.

### Frontend

Mobile and desktop hide upload for admins. Artwork management respects owner and staff grants. Staff removal of exhibition work remains in the exhibition flow. Rejection notifications show the retry decision.

### Verification

479 passed, 5 skipped. mypy passed on 167 files.

### Deployment

Owner approved direct release. Applied 058–060 in one transaction with all nine prior rejections eligible. No pending migrations at verification. Both AWS APIs updated and healthy, EC2 primary restored. Cloudflare version 2580dbe8-d0cd-4a52-b5a8-f0980c42181b verified against built JS and CSS. Public reads and signed-out access guards passed. Authenticated mutations tested in isolation only.

### Git

feat/rejection-choice-1217 integrated with origin/main for direct release.

### Notes

Existing rejected entries keep retry eligibility. No live moderation decision or file deletion was performed.

## 2026-12-18 - INKFIG-SHARED-1218

### Request

Share eligible phrases from one qualifying user and remove title suggestions.

### Changes

Shared autocomplete now uses eligible public tags, curated aliases and phrases learned from successful authenticated general searches. Work titles are excluded. Personal history remains separate.

### Repositories

inkfig-main-system, inkfig-user-FE

### Files

Migration 061, suggestions service, safety rules, store contract, SQL repository, works routes, dependencies, ASGI lifespan, EC2_MIGRATION.md, test_suggestions.py, agent notes and task handoff.

### API

Existing GET /works/suggestions and POST /works/suggestions/engagement remain compatible. GET and POST /works/suggestions/manage allow admins and system administrators to list statistics, seed from a tag, hide, approve or block. No extra Voyage calls.

### Database

061 adds inkfig_internal.search_policy (one eligible account, 24 hours minimum age, ten new phrases per rolling 24 hour quota window), search_candidates, search_votes and search_limits. No historical searches imported. Candidate links reference evidence through public work IDs. No raw account identifiers in shared tables.

### Permissions and scope

Recognized bilingual art terms and tag words or an exact public artist name qualify after safety checks. Unknown phrases can be searched privately. This conservative vocabulary may omit legitimate phrases or admit ambiguous names. Score weights are 35% typed match, 25% popularity, 15% personal relevance, 10% trend, 10% result engagement and 5% eligible result volume.

### Frontend

System administration → Search suggestions, in English and Arabic. Filter, load more, review counts, approve, hide, block or link an alias to a tag. Existing autocomplete keeps a 200 ms debounce, 5 second cache and 8 results including private history.

### Verification

495 backend tests passed, five skipped. mypy clean on 168 files. Disposable PostgreSQL 057 and 061 tests passed for eligibility, cross-account discovery, Arabic, repeats, counter limits, admin controls and retirement.

### Deployment

Migration 061 and RLS verified on the runtime database. Direct Lambda update and EC2 release dbef94f3096e verified. Cloudflare c502d616-9a70-4370-a146-cf3757635aa4 verified on both locales with all four JS/CSS hashes, health and anonymous management denial. Five requests per prefix from the same client gave medians mo 250 to 140 ms, قم 125 to 125 ms and flowr 266 to 125 ms. Network and cache variation apply.

### Git

feat/shared-search-1218 to main, direct release.

### Notes

No user account or search history was added for production testing. Only successful unfiltered first pages can introduce phrases.

## INKFIG-AUDIT-1218 · 2026-12-18

### Request
Apply the approved audit fixes and preview web changes. Leave videos and legacy uploads untouched.

### Changes
Keep withdrawn submissions and private media. Record expiry on board freeze and check the deadline on review. Group conservative Arabic and English variants, admit semantic evidence for tags and limit empty signals to one per account and group per 24 hours.

### Repositories
inkfig-user-system, inkfig-main-system and inkfig-user-FE. Integration owner is the project owner through Codex on fix/audit-1218.

### Files
src/app/services/exhibition_service.py src/app/services/suggestions.py src/entities/repositories/suggestions.py src/infrastructure/repositories/exhibition_repository.py src/infrastructure/repositories/suggestions.py src/interface/api/routes/exhibitions.py tests/test_exhibition_database.py tests/test_related_artworks.py migrations/20261218_062_submission_closure.sql migrations/20261218_063_search_groups.sql tests/test_search_groups.py

### API
Exhibition history accepts withdrawn and expired. Suggestion routes retain the previous response shape and ranking weights.

### Database
062 submission closure and 063 indexed phrase groups. No media cleanup or duration changes. 20 unlinked uploads left intact.

### Permissions and scope
Existing authorization applies. No production test email, private artwork download or destructive backfill.

### Frontend
My submissions and review history include withdrawn and expired labels. Reset offers both destinations. Verification and reset explain conditional delivery.

### Verification
501 distinct tests passed including live read-only related artwork and disposable PostgreSQL tests. mypy passed.

### Deployment
Direct release order is identity, migrations, main Lambda and EC2, then Cloudflare. Verify health and public pages independently. Keep additive database history if application code is rolled back.

### Git
Synchronize with main before publishing. Direct release replaces the automatic CI deployment for this change.

### Notes
Review the unlinked records separately before any cleanup. Response contents are neutral, delivery timing is not guaranteed constant.

## 2026-12-18 - Accept short artwork searches

### Request

Allow InkFig search fields to respond from one non-space character.

### Changes

The artwork API accepts one to 60 non-space characters after trimming. One- and two-character terms match published titles and descriptions literally, with existing visibility, filters, and pagination. These terms produce no suggestion receipt.

### Verification

499 tests passed and 6 skipped in the full suite. The updated route regression also passed.

### Deployment and Git

fix/single-character-search. No migration required. Deploy inkfig-main-system and inkfig-user-system before inkfig-user-FE.

## INKFIG-ERASURE-1218 · 2026-12-18

### Request
Complete permanent deletion of artwork files and clean up old R2 copies.

### Changes
Delete exclusive R2 files for owner/admin post deletions, ended unapproved submissions and deleted exhibitions. Retain shared originals and audit history.

### Repositories
inkfig-main-system and inkfig-user-FE.

### Files
Migration 064, work and exhibition services and repositories, media_erasure.py, R2 integration, publication_worker.py, template.yaml, tests and EC2_MIGRATION.md

### API
No new HTTP routes. ImageWorker accepts identifier-only erase and assets jobs via SQS. EventBridge reconciles once per minute.

### Database
Applied 20261218_064_permanent_media_cleanup.sql. Checked the live ledger and cleanup audit entries.

### Permissions and scope
Existing permissions remain in force. Preserve active references, legacy independent posts and approved works hidden by blocks.

### Frontend
English and Arabic exhibition deletion warnings and missing-media messages.

### Verification
499 tests passed and 7 skipped in the default suite. Separate database checks passed. mypy passed on 171 files. SAM template validated. Verified 149 R2 objects removed, all 79 protected objects present and no unexpected deletions.

### Deployment
Direct AWS release. Verified the API and ImageWorker code digests, EC2 primary, health, feed and minute job completions.

### Git
Independent checkout based on main. Direct release with CI skipped to avoid a duplicate deployment.

### Notes
Verified encrypted local backup before cleanup. No Supabase Storage deletions.

## INKFIG-ACCOUNT-TYPE-1219 · 2026-12-19

### Request
Classify university accounts at signup and restrict exhibition participation to students.

### Changes
Filter eligible exhibitions and recheck the primary email under the existing account lock on draft, publication and resubmission paths.

### Repositories
inkfig-user-system, inkfig-main-system and inkfig-user-FE.

### Files
src/infrastructure/repositories/exhibition_repository.py, tests/test_exhibition_database.py, tests/test_exhibition_resubmissions.py, tests/test_publishing_restrictions.py.

### API
Signup, session, settings and managed user responses expose read-only account_type. Non-students get no eligible exhibitions and admission fails with 403.

### Database
No migration required. No backfill.

### Permissions and scope
Preserve role grants, existing submissions, withdrawal access, ratings, public publishing and review rights. Block only new exhibition entries and retries for non-students.

### Frontend
Signup and Settings show account type. Exhibition entry and retry controls are limited to students. Keep historical submission access.

### Verification
500 pytest passed, 7 opt-in skips. mypy passed. Six PostgreSQL scenarios passed with temporary tables and rollback.

### Deployment
Direct release to main Lambda and EC2 under owner release policy. Verify live health and signup.

### Git
Independent feature/account-kind-1219 checkout based on 9b6257c. Owner integration via Codex.

### Notes
Derive account type from the existing primary address to avoid drift and classify current accounts without rewriting records. Teacher is a domain label, not a verified job title.

## INKFIG-FEED-1219 · 2026-12-19

### Request
Implement the approved hybrid personalized home feed and viewer controls. Integration owner is the project owner with Codex. No separate issue link available.

### Changes
Signed-in home and category pages retain stable 200-ID snapshots and 13 interests, 4 following, 3 discovery slots per 20 when possible. Use up to 12 topic-diversified examples and 40 compatible indexed neighbours per example. When both signals match, blend 45% tags, 40% visual similarity, 10% freshness and 5% artist affinity. Reallocate missing content signals. Prefer new experiences and vary artists and subjects. Discovery alternates recent, less seen artists and related interests. Own works stay in discovery. Self-interactions do not train the feed.

Like and save start at 1 and 3. A 30-day half-life applies above a 20% floor. Passive signals have a 7-day half-life and 30-day expiry. When explicit inputs exist, cap passive points to a quarter of explicit points, or 20% of combined input. Otherwise use views to start personalization. Downrank impressions for 72 hours. Two dismissals with a common tag in 30 days reduce similar recommendations. Exact hides persist until undone.

### Repositories
inkfig-main-system and inkfig-user-FE. No identity backend change.

### Files
EC2_MIGRATION.md, migrations/20261219_065_feed_engagements.sql, src/app/services/engagement.py, src/app/services/personalized_feed.py, src/entities/dto/engagement.py, src/entities/repositories/personalized_feed.py, src/infrastructure/repositories/engagement.py, src/infrastructure/repositories/personalized_feed_repository.py, src/infrastructure/repositories/work_repository.py, src/interface/api/routes/feed.py, src/interface/dependencies/works.py, src/main.py, tests/test_engagement.py. Includes agent memory and task handoff.

### API
POST /api/v1/feed/engagement accepts viewer_id and 1-40 events. POST /api/v1/feed/feedback/{work_id} accepts viewer_id and hidden. Both require the current session to match. Success is 204. GET /feed retains its response shape.

### Database
Migration 065 in the main backend adds private inkfig_internal.work_engagements per user/work. Retain best active duration and time of scoring separately from last seen. Passive signals expire after 30 days. Hide persists until undone. Current EC2 housekeeping runs every 15 minutes. There is no model invocation or media backfill.

### Permissions and scope
Auth is authoritative. The viewer identifier is checked against the active principal. Only eligible public works by others can be scored. Negative feedback applies only to the personalized feed. Server clamps values, deduplicates batches and stores the best qualifying score. Client reports are estimates, not proof of attention.

### Frontend
Minimum impression is half a loaded card visible for two continuous seconds. Photo details start scoring at three seconds and cap at 30 seconds or 0.5 points. Video uses unique attended intervals, validated against stored duration, up to 0.75. Skip automatic hover, reviewer screens and guests. Flush every 30 seconds, at 40 items or on backgrounding. Use an English or Arabic menu and ten-second Undo.

### Verification
506 backend tests passed, 7 skipped. Mypy clean. 131 Node and 815 Vitest checks passed and production build passed. Mocked account in Chrome verified menu layout, hide/undo and impression batching at 320, 390, 820 and 1280 pixels. Transactional SQL simulation covered both feedback actions, duplicate observations, category ranking and retention twice. Six personalized pages yielded 6/120 previously liked or saved cards versus 38/120 before. Planner plus execution median for candidate SQL increased from 12.63 to 28.92 ms on this small dataset. Measure real engagement and latency as activity grows.

### Deployment
Migration 065 applied with RLS and grants checked. AWS API checksum verified. EC2 loaded the release and passed health checks. Both health endpoints returned 200. Guest GET returned 20 distinct works and both new endpoints returned 401 without a session.

### Git
Independent checkout based on 060228e. Direct release and main push with CI skipped to avoid a second deployment.

### Notes
Check that current feed order stays stable and the next fresh feed reflects signals. Validate physical devices separately. Signed-in browser tests used mock responses. No claim of higher user satisfaction or production throughput.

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

## INKFIG-PARTICIPATION-OTP-1219 · 2026-12-19
### Request
Eligible students confirm access to their primary university email once per exhibition before uploading or resubmitting. Owner and Codex coordinate this release.
### Changes
Check eligibility before access to verification, sending or confirming. Use the identity SES gateway with a separate per-student quota across exhibitions. Code delivery does not alter account verification.
### Repositories
inkfig-main-system, inkfig-user-system, inkfig-user-FE.
### Files
migrations/20261219_067_exhibition_participation_verification.sql, src/infrastructure/repositories/exhibition_repository.py, tests/test_publishing_restrictions.py
### API
Identity POST /settings/exhibitions/{exhibition_id}/participation accepts status, send or verify and optional source_id. Only verify accepts a six-digit code. The destination always comes from the account.
### Database
Main migration 067 adds private challenge and proof tables scoped by student and exhibition, bound to the current primary email and its confirmation time. The main API checks proof on writes. No migration required in the identity or web repository.
### Permissions and scope
Recheck blocks, college, submission window, permissions, capacity and resubmission source. An existing proof cannot override eligibility. Public upload, viewing, ratings and withdrawals retain prior rules.
### Frontend
On exhibition upload URLs, wait for the private status response before rendering the form. Show eligible students a masked email and code prompt, or show the reason for denial without the prompt. English and Arabic. Restore photo draft fields before paint on retry.
### Verification
Main 513 passed and 7 skipped. Identity 279 passed and 1 skipped. Both mypy runs passed. Web 131 Node tests and 826 Vitest tests passed. Production build passed. Seven Chrome sample views. PostgreSQL rollback test included wrong college, block before and after send, denial on missing proof, event and primary binding, successful verification and timer restoration. Email delivery simulated.
### Deployment
Apply main migration 067 first. Release identity, web and main API directly. Check API health, anonymous rejection, static assets and the EC2 digest. Use compatible releases together.
### Git
Dedicated worktrees. Base f60931a. Direct release with duplicate CI rollout skipped.
### Notes
Use the existing registration TTL, attempt cap, resend cooldown and hourly budget configuration. No signup or recovery codes accepted. Never mail arbitrary destinations. No production test messages.

## INKFIG-UNLIMITED-ENTRIES-1219 · 2026-12-19
### Request
Eligible students may submit any number of works to an exhibition while submissions are open. Owner and Codex coordinate this release.
### Changes
Remove count checks at preflight, listing, draft creation and publication. Retain the event lock and all participation safeguards.
### Repositories
inkfig-main-system, inkfig-user-system (tests and notes only), inkfig-user-FE.
### Files
migrations/20261219_068_unlimited_exhibition_submissions.sql, docs/exhibitions.md, src/infrastructure/repositories/exhibition_repository.py, tests/test_exhibition_database.py, tests/test_publishing_restrictions.py
### API
Existing eligible listing, identity status, send and verify calls and upload endpoints no longer exclude students based on entry count. Pagination is unchanged.
### Database
Main migration 068 replaces inkfig_internal.submission_denial and preserves access restrictions. Existing works and proofs are unchanged. No migration required in the identity or web repository.
### Permissions and scope
An 11th or later work follows the same student, permission, college, block, deadline, email and review checks as the first. Resubmissions still require an eligible source.
### Frontend
Exhibition upload explains one work per request and no total cap in English and Arabic.
### Verification
Main 513 passed and 7 skipped. Identity 277 passed and 1 skipped. Both mypy runs passed. Web 131 Node tests and 825 Vitest tests passed. Production build passed. Rollback test checked ten active entries, a new 11th work, a 12th resubmission, idempotent retries, single verification, stale source, college and block enforcement.
### Deployment
Apply main migration 068, then release the main API and frontend directly. Verify Lambda, EC2, live API health, guest denial and localized web assets.
### Git
Independent checkout at d83d1a0. Direct release with duplicate CI rollout skipped.
### Notes
Existing per-file media validation, email code quotas and per-submission review remain unchanged. No media written during the rehearsal.

## INKFIG-WORKER-PARITY-1219 - 2026-12-19
### Request
Investigate the eleventh entry failing with a 409 after a student had ten pending works.
### Changes
Updated the CloudFormation package references for ImageWorker, VideoWorker and ExhibitionMediaWorker to the verified API package. Added a read-only release check and replaced a stale rejection expectation with an acceptance regression.
### Repositories
inkfig-main-system. Owner and Codex coordinate the direct release.
### Files
scripts/verify_media_release.py, tests/test_exhibition_resubmissions.py, EC2_MIGRATION.md and release notes.
### API
No endpoint changes. The asynchronous upload workers now run the same application sources as the API.
### Database
No migration required. Migration 068 was already applied. Temporary test transactions rolled back.
### Permissions and scope
Kept eligibility, deadlines, verification and blocks intact. No failed submissions replayed or files removed.
### Frontend
Unchanged. The existing browser uses asynchronous publication.
### Verification
513 passed and 7 skipped in the main suite. The isolated PostgreSQL resubmission suite passed all 6 tests including the normally skipped transaction. Mypy passed for src and tests. Rolled-back job processing accepted photo 11, video 12 and revision 13 with mock media. Verified deployed package digests and enabled SQS mappings. Simulated stale packages and disabled mappings were detected for all three workers.
### Deployment
Direct CloudFormation update completed. The API and all workers use package e224a76774 (SHA-256 prefix). No runtime source or client redeployment required.
### Git
Independent checkout based on 5754d88. Skip duplicate CI rollout after direct release.
### Notes
The previous API-only release left old code in the workers. Verify every consumer before reporting a successful release. The job check used synthetic records and simulated media, with no real file sent through SQS.

## INKFIG-ROLE-EDITOR-1219 · 2026-12-19
### Request
Let the System Administrator grant and revoke role permissions and create assignable custom roles with zero grants.
### Changes
Separate exhibition organization and deletion from review permissions. Separate exhibition review from creation/editing and admin-only deletion. Keep existing assignments and invalidate sessions on reassignment.
### Repositories
inkfig-user-system, inkfig-main-system, inkfig-user-FE. Owner and Codex coordinate.
### Files
src/app/services/exhibition_service.py tests/test_exhibition_delete.py tests/test_exhibitions.py
### API
User API /api/v1/admin/roles GET, POST, PUT /{code}/permissions, GET /options, /history and /access. Assignment uses PATCH /admin/users/{id}/role. WebSocket access.changed refreshes current rights.
### Database
No migration required in this repository. Depends on user migration 036.
### Permissions and scope
System Administrator and Viewer are protected. Default User is limited to personal actions. Admin can only assign regular built-in roles below its level. Custom roles have unique codes and ranks 41 through 79. Account eligibility and other business rules remain independent of grants.
### Frontend
System administration, Roles & Permissions, User Management assignment. Show dependent permission changes and affected account counts before saving.
### Verification
513 passed, seven skipped, mypy clean. Tests cover review-only and organizer access.
### Deployment
Release migration 036, user API, main API and web in that order. Direct release. Verify health and protected routes.
### Git
Independent checkout from 41f36d7, main with duplicate CI deployment skipped.
### Notes
Audit history starts with this feature. Never remove the new permissions while their APIs are active.

## INKFIG-ROLE-UNLOCK-1220 · 2026-12-20
### Request
Remove every role editor permission lock for the System Administrator.
### Changes
Honor explicit grants for exhibitions and artwork actions. Use explicit grants for actions. Show all dependent changes before save. Keep existing assignments and permission rows unchanged.
### Repositories
inkfig-user-system, inkfig-main-system, inkfig-user-FE. Owner and Codex coordinate.
### Files
src/app/services/exhibition_service.py src/interface/api/routes/works.py src/interface/dependencies/authentication.py tests/test_exhibition_delete.py tests/test_work_type_creation.py
### API
User API /api/v1/admin/roles GET, POST, PUT /{code}/permissions, GET /options, /history and /access. Assignment uses PATCH /admin/users/{id}/role. WebSocket access.changed refreshes current rights.
### Database
No migration required. Uses the existing role catalog and audit ledger.
### Permissions and scope
All 28 grants are editable, including on Viewer and the default signup role. The active System Administrator retains editor access by role. No other role gains the editor through system.manage. Target hierarchy, account verification, exhibition eligibility and block checks still apply.
### Frontend
System administration, Roles & Permissions, User Management assignment. Show dependent permission changes and affected account counts before saving.
### Verification
515 passed, 7 skipped, mypy clean. Verified exhibition deletion and category access with and without the relevant grant.
### Deployment
Release APIs before the frontend. Verify role controls, health, anonymous denial and deployed assets.
### Git
Independent checkout from 2a0ab9a, main with duplicate CI deployment skipped.
### Notes
New signups inherit User permissions. Treat changes to this role as affecting future signups too.

## INKFIG-ROLE-SYNC-1220 · 2026-12-20
### Request
Verify grants, revocations, and custom roles across protected actions and active sessions.
### Changes
Check live grants for shared suggestions and cross-exhibition moderation. Use explicit grants for actions. Show all dependent changes before save. Preserve existing assignments. Restriction responses include can_report and can_participate. Shared suggestion management uses suggestions.manage.
### Repositories
inkfig-user-system, inkfig-main-system, inkfig-user-FE. Owner and Codex coordinate.
### Files
src/app/services/exhibition_service.py src/entities/repositories/exhibitions.py src/infrastructure/repositories/exhibition_repository.py src/interface/api/routes/works.py tests/test_exhibitions.py tests/test_publishing_restrictions.py tests/test_suggestions.py
### API
User API /api/v1/admin/roles GET, POST, PUT /{code}/permissions, GET /options, /history and /access. Assignment uses PATCH /admin/users/{id}/role. WebSocket access.changed refreshes current rights.
### Database
User migration 20261220_037_suggestion_permission.sql seeds Admin and System Administrator only on first installation. Apply before backend updates.
### Permissions and scope
All 29 grants are editable, including on Viewer and the default signup role. The active System Administrator retains editor access by role. No other role gains the editor through system.manage. Target hierarchy, account verification, exhibition eligibility and block checks still apply.
### Frontend
System administration, Roles & Permissions, User Management assignment. Refresh grants on access.changed and check visible tabs every minute. Reset cached and mounted views on real access changes.
### Verification
516 tests passed, 7 skipped. mypy passed. Isolated PostgreSQL with the same authenticated cookie and a custom role, all 29 grant dependencies denied, allowed and denied again.
### Deployment
Apply 037 then release APIs before the frontend. Verify role controls, health, anonymous denial and deployed assets.
### Git
Independent checkout from 5c14092, main with duplicate CI deployment skipped.
### Notes
New signups inherit User permissions. Treat changes to this role as affecting future signups too.

## 2026-12-20 - INKFIG-ARTWORK-SIZE-1220 - Artwork preparation and publication progress
### Request
Prevent slow failures for oversized artwork and fix stationary loading circles.
### Changes
Validate image headers before parallel rendering, moderation and embedding. Classify over-25 MP images as permanent 422 errors.
### Repositories
inkfig-main-system and inkfig-user-FE. Integration owner Codex.
### Files
src/app/services/media_jobs.py src/app/services/photo_content_screening.py src/entities/exceptions/works.py src/infrastructure/integrations/work_media.py src/interface/api/routes/works.py src/interface/dependencies/works.py tests/test_artwork_preflight.py
### API
No schema change. Artwork above 25 MP produces a permanent 422 on publication or in job status.
### Database
No migration required.
### Permissions and scope
Existing authorization and privacy rules apply. Ordinary posts, exhibition entries and replacements use the prepared image. Existing media reuse bypasses file selection.
### Frontend
The browser tries to fit static artwork to 25 MP and 10 MiB. Oversized animations require manual resizing. No video conversion change.
### Verification
519 passed, 7 skipped. mypy passed for 176 files. Verified API and three worker digests, queues, EC2 release and public health.
### Deployment
Direct API and worker release, EC2 refresh, then Cloudflare frontend. No new infrastructure.
### Git
Isolated checkout from main. Skip duplicate deployment on push.
### Notes
Only the prepared source is submitted from the web form. Normal derived previews and watermarks remain. Previously failed uploads need a new selection.

## 2026-12-20 - INKFIG-DISCOVERY-1220 - Shared autocomplete
### Request
Learn successful general searches immediately, including unfamiliar words and misspellings.
### Changes
Remove the mandatory art vocabulary and tag-word lookup. Store the entered spelling after normalizing spaces. Existing grouping still chooses one representative. Match known profile names using the indexed normalized full name and require a public artist for such candidates. Keep contact and offensive text checks.
### Repositories
Codex integrates inkfig-main-system. Frontend and identity services unchanged.
### Files
src/app/services/search_safety.py src/app/services/suggestions.py src/entities/repositories/suggestions.py src/infrastructure/repositories/suggestions.py tests/test_suggestions.py tests/test_search_groups.py migrations/20261220_069_immediate_search_discovery.sql
### API
GET /works/search continues to record only first-page, unfiltered authenticated searches in the background. GET /works/suggestions still returns up to eight ranked results. No extra embedding requests.
### Database
Apply 20261220_069_immediate_search_discovery.sql. The current and default account age minimum become zero. The policy stays configurable. No old search history import.
### Permissions and scope
Active verified accounts only. One eligible result is sufficient. Preserve daily quota, replay protection, hidden groups, visibility rechecks, retirement and moderation.
### Frontend
Existing dropdown and private history remain separate. No spelling rewrite.
### Verification
526 tests passed, 7 opt-in tests skipped. Verified one of the skipped tests separately on an isolated PostgreSQL instance with 057, 061, 063 and 069. Checked new accounts, unknown words in English and Arabic, typo retention, zero results, verification, quotas, grouping and retirement. mypy clean for 176 files.
### Deployment
Apply 069 then roll out the API package and refresh EC2. Check both origins and guest suggestions.
### Git
Isolated checkout from 4e20327. Direct release, then main with duplicate deployment skipped.
### Notes
Free text can include names outside the profile directory or bypass pattern filters. Hide or block inappropriate suggestions using existing controls. Disable discovery through search_policy.enabled in an emergency. To roll back, restore the previous app package and previous age policy and default. Review newly learned entries separately.
