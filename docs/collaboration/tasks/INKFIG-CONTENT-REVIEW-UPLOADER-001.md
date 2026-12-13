# Content Review uploader profiles

- Owner and integration owner: mohammadqawas25. Agent: Codex.
- The Main System reports the existing uploader ID and avatar URL in the moderation queue. Web uses the shared profile avatar and the localized profile route in the table and details.
- Frontend tests exercise the link and avatar in both locations and navigation from the review dialog. Full frontend build and both backend suites passed. No migrations required. Release order is Main System then web.
