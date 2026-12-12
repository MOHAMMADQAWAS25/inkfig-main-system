# Video screening parity with photos

- Owner and integration owner: mohammadqawas25. Agent: Codex.
- Main backend commit `fc2674e` deployed directly. No migration or frontend changes.
- A match on any of the nine shared captions at 0.42 or higher flags the video. The highest qualifying score identifies the stored timestamp and audit caption. Publication retries use policy-versioned checkpoints.
- The supplied sample flagged at 0:06 with 46.57% for suggestive intimacy in a dry run. The live Lambda and permissions smoke tests passed. No production fixture or backfill was created.
