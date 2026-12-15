# INKFIG-ASYNC-MEDIA-SES-061

Codex integrates the two APIs and inkfig-user-FE for the owner. No Flutter changes.

Migration 050 adds private job state. Photo, video and watermark work use separate Lambda consumers. The main HTTP API supports a separate EC2 origin.

POST /works/{work_id}/publish?background=true submits an owner-scoped job. GET /works/{work_id}/publication returns private status or a mapped validation error. Both require works.upload. The default remains synchronous for existing clients.

Each queue permits two concurrent invocations. Publication has a 90 second timeout, 540 second visibility and DLQ after five deliveries. A 15 minute scheduled repair requeues stale jobs and repairs missing embeddings outside interactive searches.

inkfig_internal.media_jobs has one row per work. A new job UUID fences failed retries. Authorization and work restrictions are rechecked on consumption. Queue messages contain UUIDs only.

The browser keeps showing upload progress and awaits a final decision. A queued response does not imply public visibility.

Apply migration 050 before the main SAM release. Check both worker mappings, DLQs, owner-only status, approval and upload privacy. See EC2_MIGRATION.md before any HTTP origin switch.

Release the user backend, main backend and web directly. Keep the Lambda origin for rollback and verify the email provider before removing any egress.
