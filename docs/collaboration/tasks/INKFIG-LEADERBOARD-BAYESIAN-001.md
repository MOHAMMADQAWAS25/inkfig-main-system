# INKFIG-LEADERBOARD-BAYESIAN-001

The InkFig project owner is the integration owner. The main backend owns the ranking query.

An artwork's leaderboard score is `(sum of eligible stars + 17.5) / (eligible vote count + 5)`. The fixed baseline is five votes at 3.5 stars. Scores are calculated within the existing eligible exhibition and category scope before pagination. Equal scores share a rank. Submission time and work ID break ordering ties for pagination.

The API still returns the real average and vote count. Unrated artwork remains out of the leaderboard. No frontend release, environment change, or migration is required for this ranking change.

Presentation wording: InkFig's exhibition leaderboard uses a Bayesian average to account for the number of ratings. The starter baseline can be reevaluated using past exhibition voting data. Confirm the production release before describing the feature as live.

The approved score pill consumes the numeric `leaderboard_score` from each entry. PostgreSQL supplies the same score used for ranking. The frontend rounds for display only. Release the main API before the score pill ships on the web. No migration is required.
