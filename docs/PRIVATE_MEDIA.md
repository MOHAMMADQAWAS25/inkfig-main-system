# InkFig file transfer to R2

Operator procedure for storage/r2-cutover-1214. Supabase PostgreSQL stays in place. No command in this runbook is a merge instruction. Wait for release and migration approvals. Never run the old exhibition-only transfer or point the public domain at staging.

## What changes on a release

Feature pushes do not deploy. A later push to main can run deployment workflows and ordinary SQL migrations. The main release checks the presence of manual schema 043 and stops before deploying if it is absent. The old destructive orphan cleanup is guarded if it was not already recorded. No workflow applies 043, copies media, updates file references, retires objects, backfills or enables R2. Compatible releases preserve the existing CloudFormation MediaStorageMode parameter. Its initial value is legacy, including the existing mixed Supabase/R2 video setup. Pass the current setting on any manual deploy as well. Do not set it to r2 merely because credentials are present.

## Cloudflare setup before the freeze

1. Open Storage & databases > R2 Object Storage. Confirm both existing buckets in the same account. Under each bucket's Settings > Object Lifecycle Rules inspect the full action and prefix. Both screenshots on 2026-12-14 show Default Multipart Abort Rule for incomplete uploads. Only inkfig-video-staging has expire-staged-video-uploads, limited to uploads/. The screenshots truncate the times. Check that interval exceeds the maximum in-flight upload and retry time. Never configure broad expiration or expire permanent prefixes. No bucket locks were shown.
2. On inkfig-video-published confirm the custom domain media.inkfig-hu.com is active and HTTPS works. If absent, choose Settings > Custom Domains > Add, enter the hostname, confirm DNS and wait for active. Disable the public development URL. On inkfig-video-staging disable public development URL and ensure no custom domain, public Worker or other public access. Never expose credentials to the web build.
3. Set CORS under Settings > CORS Policy. Preserve other approved production origins if needed. Use this policy on staging. On published remove PUT. Purge existing cached public responses if changing CORS.

```json
[
  {
    "AllowedOrigins": ["https://inkfig-hu.com"],
    "AllowedMethods": ["GET", "HEAD", "PUT"],
    "AllowedHeaders": ["Content-Type", "Range"],
    "ExposeHeaders": ["ETag", "Content-Length", "Accept-Ranges", "Content-Range"],
    "MaxAgeSeconds": 3600
  }
]
```

4. In the inkfig-hu.com zone, Caching > Cache Rules, scope caching to the public hostname. Respect origin cache headers. Avoid custom cache keys, negative caching and rules that keep old objects after single-file purges. Bypass requests with a query string if using a separate query cache key. New public image objects request 60 seconds browser caching and 30 days shared caching. Existing public video metadata can differ. Private delivery uses the S3 endpoint with signed GETs. Verify CORS, range reads and cache purge with an approved disposable fixture before go-live.
5. R2 > Manage API Tokens > Create Account API Token > Object Read & Write > apply to both buckets only. Obtain the S3 access key ID and secret access key. Prefer separate credentials per backend. In Cloudflare API Tokens create a separate token with Cache Purge permission scoped to the inkfig-hu.com zone. Use the zone ID from the zone overview and account ID from R2. Keep all secrets in backend settings.
6. Both backend deploy environments need variables R2_ACCOUNT_ID and R2_MEDIA_BASE_URL (https://media.inkfig-hu.com without trailing slash) and secrets R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, CLOUDFLARE_ZONE_ID and CF_MEDIA_PURGE_TOKEN. Check the corresponding SAM parameters R2AccountId, R2MediaBaseUrl, R2AccessKeyId, R2SecretAccessKey, CloudflareZoneId, MediaPurgeToken. Retain existing database, authentication and legacy credentials. Do not use NoEcho output to verify secrets. Test permissions instead.

References: [Lifecycle](https://developers.cloudflare.com/r2/buckets/object-lifecycles/), [public domains](https://developers.cloudflare.com/r2/buckets/public-buckets/), [CORS](https://developers.cloudflare.com/r2/buckets/cors/), [R2 tokens](https://developers.cloudflare.com/r2/api/tokens/), [purge by URL](https://developers.cloudflare.com/cache/how-to/purge-cache/purge-by-single-file/).

## Access and key layout

- Private staging uploads expire under uploads/ only. Completed moderation files use private/images/ and content-review/. Exhibition source photos and variants use private/images/, video sources and posters use exhibition-originals/, and watermarked copies use exhibition-media/. Archive destinations use retired/. Retain durable objects indefinitely unless explicitly removed by application policy.
- Original previews require server-authorized owner or review access and expire after 60 seconds. Visitors get server-authorized watermarked images, thumbnails and videos for approved, released, unblocked submissions only, including past exhibitions. The server checks eligibility when issuing a URL. Bearer links remain usable through their short lifetime (up to 300 seconds for watermarks). A missing render must not fall back to the original.
- Public regular images use artworks/, existing regular videos retain their R2 keys, avatars use avatars/ and exhibition branding uses exhibitions/. The approved regular post hide/delete path archives the original and its variants privately and purges public URLs. For a manual hide use scripts.hide_regular_work in r2 mode, never direct status SQL. Normal public avatar and branding replacements remove their old R2 files and purge. Rejected regular moderation files follow the existing deletion policy. These lifecycle actions are separate from migration.
- No Supabase Storage deletion or write is part of this transfer. Legacy mode still supports normal legacy app operations. Keep writes and cleanup paused during transfer. Supabase public links remain accessible while their buckets are public. After verification request separate owner approval to revoke public access to the legacy buckets while retaining the objects. Old browser and CDN copies may remain available even after revocation. No claim of instant revocation. Never delete Supabase files without explicit approval.

## Manual release and transfer

Run from the released main backend root in PowerShell with Python 3.12, requirements.txt installed and the intended AWS profile. Supply DATABASE_URL, SUPABASE_URL, SUPABASE_SECRET_KEY, WORKS_BUCKET (works), and the six storage and purge variables above through secure environment configuration. Use direct or session PostgreSQL access. Verify AWS identity separately. Set up a new, encrypted, operator-only backup directory parent outside Git with enough disk space for every object. Verify the database restore point separately before any SQL. Use a disposable staging environment first.

1. Arrange maintenance on both APIs. Drain requests, stop all writes, schedulers, cleanup and worker jobs, prevent concurrent deployments, and wait for existing upload grants to expire. Keep reads off during reference changes. The --freeze flag only confirms the external freeze. It does not enforce it. Stop at any failure. Inspect migration history before the normal runner, especially historical reset migrations. Never replay them. Check that 042 is the two-category migration. If an older privacy draft was applied, reconcile first.

```powershell
function Invoke-InkFigStep {
    & python -m @args
    if ($LASTEXITCODE -ne 0) { throw "Step failed. Keep maintenance active." }
}
$account = (aws sts get-caller-identity --query Account --output text)
if ($LASTEXITCODE -ne 0 -or $account -notmatch '^\d{12}$') { throw "Check AWS account" }
$env:MEDIA_STORAGE_MODE = 'legacy'
Invoke-InkFigStep migrations.run
Invoke-InkFigStep scripts.private_exhibition_media schema --freeze
Invoke-InkFigStep scripts.private_exhibition_media check-schema
```

2. Release the compatible user backend, main backend and frontend in legacy mode only when separately approved. Verify both stacks, the worker and the cleanup function are on those templates. Keep maintenance active. Schema 043 adds an optional array of banner widths, a history index and visibility views. It does not move files. If both stacks already run the compatible release, skip redeploying.

3. Back up all four legacy Supabase buckets and both R2 buckets plus the relevant database references. The script refuses an existing destination. Use the issued digest as a trusted external record, store a second protected backup and check its digest before copying.

```powershell
$parent = 'D:\new\InkFig\tmp\inkfig-private-backup-1214'
$dir = Join-Path $parent ('r2-' + (Get-Date -Format yyyyMMdd-HHmmss))
Invoke-InkFigStep scripts.private_exhibition_media backup $dir --freeze
$sha = (Get-Content -Raw (Join-Path $dir 'manifest.sha256')).Trim()
Invoke-InkFigStep scripts.private_exhibition_media check-backup $dir --sha256 $sha --freeze
```

4. Compare the printed count, size and digest with the independent inventory and offline record. Inspect the mapping locally. Unreferenced legacy objects go to private retired storage. Existing correctly placed R2 files are verified in place. No public object is overwritten. Copy can resume with the same snapshot if the source is unchanged. If an upload expires or a checksum differs, stop and reconcile. Do not bypass the checks.

```powershell
Invoke-InkFigStep scripts.private_exhibition_media copy $dir --sha256 $sha --freeze
Invoke-InkFigStep scripts.private_exhibition_media verify $dir --sha256 $sha --freeze
```

5. Only after verification, update metadata in a checked transaction. Then explicitly switch both stacks. This is the separate opt-in. Keep maintenance active throughout. No application data writes until the rollback decision.

```powershell
Invoke-InkFigStep scripts.private_exhibition_media prepare $dir --sha256 $sha --freeze
Invoke-InkFigStep scripts.private_exhibition_media check-active $dir --sha256 $sha --freeze
Invoke-InkFigStep scripts.storage_mode r2 $dir --sha256 $sha --freeze --account $account
$env:MEDIA_STORAGE_MODE = 'r2'
```

6. Verify both stacks and inspect health endpoints. Check guest, owner, reviewer and unrelated user views for pending, rejected, blocked, withdrawn, approved future, running and past exhibitions. Check feed, search, details, related, saved, profiles, galleries, leaderboard, history, moderation, reports, avatars, logos and banners. Check source URLs never appear to guests, variants work, private paths fail anonymously, a missing render fails closed, video seeks work and expired links refresh in context. Verify original and preview hashes from the snapshot. Exercise upload, approval, rejection, hiding, purge and deletion on a separate test copy before accepting this release. No new writes on the frozen system.

## Rollback before retirement and before resuming writes

If prepare never committed, leave both stacks in legacy and keep the snapshot and copied objects for reconciliation. After prepare, restore both stacks first under maintenance, then restore the captured references. Keep the safer visibility schema in place. Use the same account, folder and independently pinned SHA-256. Never discard a backup to retry.

```powershell
Invoke-InkFigStep scripts.storage_mode legacy $dir --sha256 $sha --freeze --account $account
$env:MEDIA_STORAGE_MODE = 'legacy'
Invoke-InkFigStep scripts.private_exhibition_media rollback $dir --sha256 $sha --freeze
```

Check legacy reads, preserve the private copy and review any public duplicates before resuming. If references or originals differ, remain frozen and reconcile. The commands deliberately refuse a stale snapshot. After any retirement, revocation or resumed writes, do not run this rollback. Keep R2 authoritative, revert only to an R2-compatible build and reconcile any deltas with the protected backup. Never republish an exhibition source to recover service.

## Final retirement of old public R2 keys only

This ends the simple rollback window. Obtain explicit operational approval after verification. Keep writes frozen. The command checks both stacks, private copies and hashes, removes only old public R2 video keys mapped to private storage, purges and checks anonymous responses. If interrupted repeat this retirement command only after inspecting the failure. It never deletes Supabase objects.

```powershell
Invoke-InkFigStep scripts.private_exhibition_media retire-public-r2 $dir --sha256 $sha --freeze --account $account --confirm-retire-public-r2
```

Complete separately approved legacy access revocation, retain the Supabase files, verify old and new URLs again, then restore workers, cleanup and writes. Refresh outstanding browser tabs and check new uploads, DB references, moderation queues and error rates. Keep backup, digest and the decision record offline.
