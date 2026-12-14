# Private exhibition media release

Branch security/exhibition-media-1214 in inkfig-main-system and inkfig-user-FE. Operator procedure only. Do not run any phase without release approval. No new Worker, domain, publication table or timed release job.

## Release blockers

- The owner confirmed Supabase Free. Do **not** merge, migrate, or rely on regular hide/delete on this plan. [Supabase manual CDN invalidation](https://supabase.com/docs/guides/storage/cdn/purge-cdn-cache) requires Pro or higher. Confirm a supported plan, purge rights and propagation on a disposable public object first. Even on Pro, allow propagation and verify from more than one network. Already downloaded bytes cannot be recalled.
- Check that works-review is private, has no anonymous read policy and supports the same image types/sizes. Verify [signed URL caching](https://supabase.com/docs/guides/storage/cdn/smart-cdn) on a private test original and derivative. Use no-store or zero TTL. Confirm a copied link no longer returns bytes after expiry including from a warmed edge. Signed URLs are bearer credentials until expiry. Keep API responses out of shared caches.
- Verify inkfig-video-staging has no public/custom-domain access and no lifecycle deletion of exhibition-originals/, exhibition-media/ or retired/. Only uploads/ is temporary. Lifecycle access could not be confirmed with the available token. Verify read, list, copy, write and delete on the required R2 buckets and CORS for the frontend. Confirm every public hostname and cache key configuration. Stop for unaccounted aliases or transformations.
- Supply DATABASE_URL, SUPABASE_URL, SUPABASE_SECRET_KEY, WORKS_BUCKET, R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_MEDIA_BASE_URL and the normal app settings in the trusted backend environment. Set CLOUDFLARE_ZONE_ID and CF_MEDIA_PURGE_TOKEN (Cache Purge for the media zone only) in the operator process and backend Actions secrets. Never commit values, snapshots or signed URLs.
- Test this sequence on disposable staging data first. Review all pending migrations, the existing deployment credentials, deployment health and rollback artifacts. Freeze uploads, moderation, edits and removals. Drain in-flight processing and outstanding upload grants. Maintain a write freeze through verification. Public objects remain accessible at old URLs until revoked.

## Back up, copy and verify

From the approved backend branch root in a Python 3.12 environment with the backend requirements. Use a new protected folder outside Git under an existing owner-only directory. Keep the earlier snapshot. Save the printed hash separately, compare against the manifest and keep an encrypted second copy. The backup covers linked public exhibition sources and metadata, not a full database backup. Also retain a database restore point before DDL. Stop on any error.

```powershell
$dir = Join-Path 'D:\new\InkFig\tmp\inkfig-private-backup-1214' ('release-' + (Get-Date -Format yyyyMMdd-HHmmss))
python -m scripts.backup_exhibition_media $dir
if ($LASTEXITCODE -ne 0) { throw 'Backup failed' }
$sha = (Get-Content -Raw (Join-Path $dir 'manifest.sha256')).Trim()
if ((Get-FileHash (Join-Path $dir 'manifest.json') -Algorithm SHA256).Hash -ne $sha) { throw 'Manifest mismatch' }
python -m scripts.private_exhibition_media copy $dir --sha256 $sha --confirmed-purge-and-write-freeze
if ($LASTEXITCODE -ne 0) { throw 'Copy failed' }
python -m scripts.private_exhibition_media verify $dir --sha256 $sha --confirmed-purge-and-write-freeze
if ($LASTEXITCODE -ne 0) { throw 'Verification failed' }
```

The backup re-reads each local object and checks byte count and SHA-256. Copy checks purge availability on a source key per provider, verifies source inventory and stores originals and variants without overwriting conflicting objects. Verify independently reads both sides. Stop if inventory, paths, bytes, counts, permissions or hashes differ. Keep the same PowerShell session for subsequent commands.

## Release and switch

1. After approval, release the compatible frontend first. A main push triggers tests, production build, Cloudflare deploy and verification. Wait for success.
2. Release the main backend during the freeze. A main push triggers tests, type checks, SAM validation/build, configuration checks, **all pending migrations** via python -m migrations.run (including 042), SAM deploy, health verification and the existing regular artwork media backfill. The scheduled watermark worker generates marked derivatives including video poster sizes. It never authorizes release. Check 042 and /health before continuing. No user backend release. Neither workflow runs these private transfer commands. Owner previews may be unavailable until switch.
3. Reconfirm the same verified backup and unchanged inventory. Switch updates the bucket and media references in a single transaction. It does not delete public files.

```powershell
python -m scripts.private_exhibition_media switch $dir --sha256 $sha --confirmed-purge-and-write-freeze
if ($LASTEXITCODE -ne 0) { throw 'Switch failed' }
```

4. Check the access matrix below, including private originals and watermarked video playback. Keep writes frozen and retain the verified snapshot.
5. Only after verification and explicit approval for removal, run the destructive phase. It rechecks the private bytes and database pointers, checks each remaining public source hash, deletes the old keys, purges and waits 65 seconds before testing old direct URLs.

```powershell
python -m scripts.private_exhibition_media revoke $dir --sha256 $sha --confirmed-purge-and-write-freeze
if ($LASTEXITCODE -ne 0) { throw 'Revocation incomplete' }
```

6. Confirm denial of every previous URL and variant from fresh clients in multiple locations. Check public aliases and query-string variants too. Repeat the access matrix. Lift the freeze only after all checks pass. Keep backups protected.

## Acceptance checks

- Test guest, unrelated account, owner, reviewer and revoked reviewer on pending, rejected, blocked, withdrawn, approved future, started and ended exhibitions including legacy assignments. Check feed, search, related, profile, likes, saves, details, gallery, leaderboard, reports, submission list/history and original download. Only authorized owner/reviewer requests may obtain private previews. Owner downloads require ownership. Check expiry after 60 seconds.
- Upload a photo and video via participation. Verify no public original, poster or resize exists during or after upload. Before start, even approved media must be absent. After start and after end only approved, unblocked work gets signed watermarks. Check small srcset previews and MP4 range playback. Missing or stale renders must never return an original. After 300 seconds scroll to a stale card, enlarge it, seek video and verify renewal uses the same context. Revoked access must fail closed.
- Verify approved regular posts retain cached public URLs. Check owner and moderator removal plus operator hiding with python -m scripts.hide_regular_work WORK_UUID (dry run) followed only when authorized by the same command with --apply. Verify public originals, resizes, videos and posters are gone and purged, private archives match, and regular review rejection still deletes. Never hide with a direct status update. Test failed purges and retries.

## Recovery

Stop and retain the snapshot and freeze on any failure. Before switch, references are unchanged. A failed switch transaction rolls back. After switch do not restore old public paths, the previous visibility view or an old API that falls back to originals. Keep private reads, disable affected routes if needed, restore any missing private bytes from the verified snapshot and repair forward. After a partial revoke, reconcile the remaining keys and repeat revoke with the same verified snapshot after fixing purge access. A database restore must preserve the private pointers and release rules. Revert the web build only to a compatible client. Never re-publish private objects for rollback.
