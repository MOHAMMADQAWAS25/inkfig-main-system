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
