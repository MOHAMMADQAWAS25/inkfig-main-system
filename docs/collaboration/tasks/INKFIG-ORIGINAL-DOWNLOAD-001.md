# INKFIG-ORIGINAL-DOWNLOAD-001

- Owner and integration owner: MOHAMMADQAWAS25.
- Agent: Codex /root.
- Scope: Owner-only download from the profile Posts menu, using the original stored image or published video.
- Affected modules: Main works API, repository and storage adapters. Frontend profile menu and works API client.
- Acceptance: Owners receive the saved source including for exhibition works. Signed links expire. Anonymous callers receive 401 and other users receive 404.
- Dependencies: Existing Supabase and R2 storage. No migration required.
- Publication: Use the existing main workflows. Deploy main backend before frontend and verify the live button and downloads.
- GitHub issue: No authenticated issue-writing access established.
- Checkpoint: Implementation and automated verification. See the feature log for results and the handoff for remaining deployment checks.

## Production backend

The owner approved direct deployment after the GitHub run failed before its job steps. The existing API Lambda in eu-west-1 now serves the six updated runtime files from `82e8e51` over the verified prior package. The prior package checksum matched AWS and the new package hash is `Fr7bgbNlZgAWpJ5DoKSr1CGJ9hy0EtlMXYvOwKITu4I=`. Production health passed and anonymous requests to the new route return 401. Signed-in downloads from production storage still need verification.
