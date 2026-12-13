# Content Review uploader profiles

- Owner and integration owner: mohammadqawas25. Agent: Codex.
- The Main System reports the existing uploader ID and avatar URL in the moderation queue. Web uses the shared profile avatar and the localized profile route in the table and details.
- Frontend tests exercise the link and avatar in both locations and navigation from the review dialog. Full frontend build and both backend suites passed. No migrations required. Release order is Main System then web.


## Published release

- Pushed Main System `6228058` and web `e358c7c` to their GitHub main branches. User System was synchronized and needed no change.
- The GitHub deployment jobs failed before any steps. Released the exact published code directly to AWS and to Cloudflare Worker version `156de5a6-44a8-4267-80ed-b796fd467028`.
- Verified eight review records in a read-only database check, verified the moderator API still requires authentication, and matched the live English and Arabic frontend bundle `/assets/index-7gp-TM3U.js` to the local build. Profile navigation was verified with a moderator test fixture.
