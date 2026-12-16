# INKFIG-MEDIA-096

Codex integrates the owner-approved upload changes on the main backend. No GitHub issue link available.

Photo moderation, embedding and WebP preparation can overlap, with a shared per-upload decoder lock. Save a private exhibition original and its variants concurrently after screening. Public images retain their moderation gate.

Prepare the R2 poster while screening the video. Save screening results even if poster preparation fails. Store the pair concurrently only after selecting the correct private or public destination. On a partial public pair failure attempt to remove both public keys and purge their cache. Staged inputs remain available for retry.

Keep existing queue limits, SQS recovery, roles and status polling. Database operations stay sequential. The online check remains advisory and follows publication. Inspect media_stage timings per CloudWatch request. See EC2_MIGRATION.md for release and rollback.

Local median over five runs per path after warmup at 711d4c5 and the new version used a synthetic 1600 x 1200 JPEG, mock storage, database and AI. Photo moderation and embedding delays were 200 and 400 ms, video screening 400 ms, storage delays 100 ms. Exhibition photos went from 1108 to 520 ms and exhibition videos from 981 to 504 ms. These figures test overlap only. Production end-to-end latency needs real upload samples.

Backend tests and mypy cover routing, retries, cancellation, bounded decoding and overlapping operations. See AGENT_FEATURE_LOG.md for release verification.
