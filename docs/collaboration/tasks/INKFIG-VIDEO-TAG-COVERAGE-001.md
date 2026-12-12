# Video tag coverage

- Owner and integration owner: mohammadqawas25. Agent: Codex.
- Main backend commit `897b22c` is live via direct AWS Lambda deployment. No migration or web deployment.
- New video tagging uses the top two tags per sampled frame at 0.30 or higher, with a minimum coverage of 40%. Final ranking uses the maximum score and breaks ties by frame count and key. Up to five tags use the existing preference shares.
- Backend tests and read-only production checks passed. No backfill or authenticated upload was performed. The release history remains in the isolated checkout.
