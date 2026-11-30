# INKFIG-PERSONALIZED-HOME-FEED-001

Owner and integration decision-maker: InkFig project owner. Agent: Codex.
Scope: main backend ranking and migration; frontend recovery for expired cursors.
Home groups are 10 interest, 4 following, and 6 discovery, interleaved per the owner.
Likes and saves contribute 1 and 3 points. The existing actions are the source of truth.
Migration 021 persists work tag scores and shares and creates private feed snapshots.
The main backend reads the user backend's existing user_follows table.
The release order is migration, main backend, then frontend. No new role or environment
variables are required. Branch publication does not deploy. Production rollout is pending.
Issue URL unavailable in this checkout.
