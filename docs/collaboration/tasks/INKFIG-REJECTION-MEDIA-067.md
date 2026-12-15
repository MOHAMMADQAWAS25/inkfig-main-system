# INKFIG-REJECTION-MEDIA-067

Codex integrates inkfig-main-system and inkfig-user-FE for the owner. No user API or Flutter changes.

PATCH /api/v1/exhibitions/{exhibition_id}/submissions/{submission_id} accepts an optional strict boolean delete_media, default false. Only exhibitions.manage reviewers rejecting a pending, flagged, individually owned exhibition upload can opt in. Keep the rejection reason, audit history and notification. Never delete shared or public objects.

Apply 051 before deploying API and workers, then release the web client. A private durable record disables preview links and reuse at commit. Delete private R2 objects after commit and retry incomplete jobs on the existing scheduled repair. media_removed means access is revoked, not proof of physical erasure. Inspect media_deleted_at for completion. Keep this table on rollback. Never roll back the signing guard after real decisions. Files cannot be restored by a code rollback.

Verify checkbox reset, required reason, permission and ownership checks, failed deletion retry, original thumbnail suppression and replacement-only resubmission. Use simulated storage for destructive cases.
