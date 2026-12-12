# Video search ranking

- Owner and integration owner: mohammadqawas25. Agent: Codex.
- Backend commit `cd3cb96` is live on AWS Lambda. No migration or web deployment.
- Frame-indexed videos use a minimum of 0.20 for each of the clip and best frame, then rank by their mean in mixed media results. Older videos retain clip-only search. Photo scoring continues at the configured threshold.
- Full backend tests, production read-only PostgreSQL search, and live ranked API results passed. See the feature log for the release record. Release history remains local.
