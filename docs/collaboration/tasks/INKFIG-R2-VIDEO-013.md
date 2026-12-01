# R2 video delivery rollout

Integration owner a7mad.ishaq. Agent /root. Task INKFIG-R2-VIDEO-013.

- Cloudflare R2 staging is private. The existing staging CORS rule permits PUT
  from https://inkfig-hu.com with Content-Type. The existing uploads/ one-day
  lifecycle expires staged files, including after a successful publish.
- Attach media.inkfig-hu.com to inkfig-video-published as its R2 custom domain
  only after approval for public delivery of validated media. Leave r2.dev off.
  Direct media URLs follow the same public delivery model as legacy Supabase artwork.
- In GitHub main-system Settings > Environments > production, set
  R2_ACCOUNT_ID and R2_MEDIA_BASE_URL (https://media.inkfig-hu.com) as variables.
  Keep R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY as the existing environment
  secrets. Lambda receives them via NoEcho SAM parameters. Never copy values
  to source or CI output.
- Publish the compatible frontend, confirm the custom domain is active, then
  deploy the backend with both variables and existing secrets. Leaving the
  media base URL blank leaves the current Supabase upload path active. Keep
  the media base URL set once R2 works are published.
- Confirm a signed raw PUT for each staged object, validate and publish one
  authorized test clip, and verify poster and MP4/WebM URLs use the delivery
  domain. Check HTTP range, muted preview, explicit Play, semantic search,
  tag assignment, legacy Supabase video playback, image upload, and deletion.
- Current verification uses mocked R2 and frontend transport. Live R2, SAM
  build/deploy and device checks remain pending.

## 2026-12-01 activation checkpoint

The owner approved public delivery and the deployment. Cloudflare shows the
published bucket domain Active, and HTTPS reaches it. Both R2 production
variables are set in GitHub, and the existing credential secret names are
present. Live InkFig serves index-Com7G_Rk.js with the raw upload contract.

Backend workflow 46522882221 stopped before any job steps because GitHub
reports an account billing lock. No authenticated local AWS deploy session
was available. Restore the runner, rerun the backend release, and execute
the live acceptance checks above. Production still uses the existing
Supabase upload path until the backend is deployed.


## Credential write check

The direct AWS deployment completed. R2 list access and staging CORS worked, but the supplied credentials returned AccessDenied for writes in both buckets. The temporary draft was removed and the prior Supabase upload configuration restored. The fallback passed a live upload, playback, Voyage search and cleanup check. Verify PUT and DELETE in both buckets before the next activation.


## Production R2 activated

The replacement token passed write and delete probes in both buckets. AWS deployed the R2-only configuration from 399a714. Live browser verification confirmed the temporary video and poster came from media.inkfig-hu.com and the database referenced inkfig-video-published. Playback, HTTP Range, Voyage search, tag assignment, and deletion passed. The legacy Supabase video still loaded.
