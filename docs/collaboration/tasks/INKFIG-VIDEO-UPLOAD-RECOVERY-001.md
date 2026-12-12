## Video upload recovery

Owner and integration owner: a7mad.ishaq. Agent: Codex video upload recovery.

Scope: video draft and object reconciliation, publication claim, AI checkpoint and client validation. Depends on the existing background queue and R2/Supabase storage contracts. Local branch feat/video-upload-recovery. No deployment authorized.

Owner-scoped deterministic draft ID reuses the existing PostgreSQL primary key. Recovery checks each object and signs only missing objects. An expiring database claim prevents parallel publication work; the embedding checkpoint is bound to the exact bytes and model. Videos still require validated media, embedding and classification to publish. Verified with SQLite-free local media tests, mocked R2/Voyage recovery, and isolated PostgreSQL claim SQL. Historical handoff records a one-day uploads/ rule. Live dashboard access was unavailable. Lifecycle untouched.

Changes remain on local feat/video-upload-recovery. Release requires the prior pending Main System migrations and migration 035, followed by the backend and the matching frontend. Browser-reopen recovery and storage cleanup are deferred.
