# Exhibition artwork public visibility

Approved by the InkFig owner on 2026-12-09. The feature includes the upload-only prerequisite and the latest personal submission history code. Works with an upload exhibition appear in public artwork reads only with an approved submission for that same event at or after its scheduled start. Pending deletion keeps an approved work visible. Approved deletion hides the artwork and preserves only its private history metadata. Pending and rejected artwork remains accessible to its owner and exhibition reviewers through a scoped preview.

The shared PostgreSQL view covers feeds, cached feed ID hydration, profiles, search, recommendations, public gallery/rating reads, and artwork actions. The user API applies it to profile likes, report targets, and ordinary like notifications. The web app refreshes public artwork queries at the known next exhibition start, on visibility events, and when returning to a tab. Older uploads without the origin marker keep their existing behavior. Storage URLs are outside the application visibility rule.

Apply main migrations 029 and 030 before changing either backend. Deploy both backends before the web frontend. The production rollout is pending. Roll back dependent application versions before removing the view.
