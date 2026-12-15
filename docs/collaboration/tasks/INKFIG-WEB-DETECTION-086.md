# INKFIG-WEB-DETECTION-086

Codex integrated inkfig-main-system 8e29e3e and inkfig-user-FE 571b5c5 on feat/web-detection-086. 056 applied. API and image worker support GOOGLE_WEB_DETECTION, disabled at release after Google returned 403. Verify Vision with synthetic data before enabling GoogleWebDetection on the stack and refreshing EC2.

GET /api/v1/exhibitions/{id}/submissions?scope=manage can include web_check on pending exhibition photos under exhibitions.manage. Other scopes omit it. Status is pending, retrying, clear, matched or unavailable. Sources contain kind, url and optional image_url. No web results change review decisions.

Only pending Review Submissions shows Found online. Open details for up to five full or partial external matches. No fetching previews, automatic decisions or polling. Reopen the queue to see completed checks.

Only new R2 exhibition images, including resubmissions, are eligible with the flag enabled. No backfill, video frames or ordinary posts. The image worker reads the original privately, sends a metadata-free JPEG, retains external source links and ignores visually similar results. The check runs after publication finishes. A 15-minute schedule handles missed runs and synchronous uploads. At most three attempts. Restrict the Google credential to Vision. Never log it. AWS stores it in a SecureString at /inkfig/main/google-vision-api-key.

The user service is unchanged. Direct AWS and Cloudflare releases passed health checks. Both the local and AWS synthetic probes returned ACCESS_DENIED. Resolve access in the key's Google Cloud project before activation. Recheck reviewer results, author privacy and unavailable states. Roll back by disabling GoogleWebDetection, refreshing EC2 and retaining the additive table.
