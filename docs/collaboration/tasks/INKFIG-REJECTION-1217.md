# INKFIG-REJECTION-1217

Codex integrates inkfig-main-system, inkfig-user-system and inkfig-user-FE on feat/rejection-choice-1217. Owner requested an explicit decision on each exhibition rejection. GitHub CLI unavailable.

PATCH /api/v1/exhibitions/{id}/submissions/{sid} requires boolean allow_resubmission for rejection, alongside the reason. Private history, attempts and rejection notifications carry the decision.

A reviewer must choose Yes or No. An eligible artist can retry the latest allowed rejection. Deleted files require a replacement. Withdrawal decisions do not ask this question.

476 passed, 5 skipped. mypy passed on 167 files. Migration unexecuted.

Automatic approval review blocked production migration and deployment. Do not trigger CI on main without release approval. Migration 058 changes staff permissions separately and was pending at preflight. Apply 059 before releasing main Lambda and EC2, notifications Lambda, then web. Verify retained decisions, Yes and No, direct retries, replacement files and withdrawal rejection. Roll back web and both APIs together, retaining the additive column and decisions.
