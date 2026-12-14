# INKFIG-PARTICIPANT-HISTORY-047

InkFig owner requested participant tabs. Codex integrated inkfig-main-system and inkfig-user-FE. User backend and mobile are unchanged.

GET /api/v1/exhibitions/{id}/submissions accepts current and my_history scopes with cursor and status. First pages include unfiltered current and history counts. Both require exhibitions.participate and filter by authenticated owner.

Reuse the decision log with a participant filter. Keep mine and manager scopes compatible. Participant history excludes reviewer identities.

Count history by decision ID. The same submission can have multiple decisions. A pending withdrawal stays in current until decided.

My Submissions has separate current and history tabs with counts, filters and pagination. Private details and attempt comparisons continue using mine.

Current covers pending and approved entries including open deletion requests. Decision notifications open ?tab=history. A rejected attempt links to its successor or offers Resubmit when eligible.

Use submission_approved, submission_rejected, withdrawal_approved, withdrawal_rejected and work_removed as history filters. Use pending, approved and withdrawal_pending for current. The approved filter excludes pending deletion requests.

The prior resubmission permission, opening dates, block and slot rules still apply. Withdrawing a pending replacement releases the parent for another eligible attempt.

Deploy main API before web. To roll back, restore web before API. No schema, storage or configuration changes. Tests cover owner authorization, pagination, separate decisions, resubmission eligibility and notifications.
