# INKFIG-GALLERY-073

Codex coordinates the release of the homepage gallery and exhibition slides on fix/gallery-release-073. Incoming main commits are 22fab74 in the artwork backend and c05dc73 in the web client. The user service has no changes.

GET /api/v1/works/most-liked returns up to six public photo previews, including signed watermarked exhibition sizes, with private, no-store headers. GET /api/v1/exhibitions?period=featured pages current and upcoming events, falling back to the latest event by end time only when the schedule is empty.

The homepage retains frame positions during refresh, updates signed artwork URLs before expiry and hides removed work. Eligibility requests require exhibitions.participate and an active registration window. Only a visible countdown needs one-second updates.

Keep the existing public visibility and signed media rules. Check thumbnail limits, cancellation, hover and keyboard captions, permission denial, both locales and search. No schema or infrastructure setting change. Release the main API to the Lambda fallback and EC2 before publishing the web bundle to Cloudflare. If needed, restore the preceding web version before reverting the main API.
