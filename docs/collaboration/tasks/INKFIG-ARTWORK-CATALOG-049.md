# INKFIG-ARTWORK-CATALOG-049

Codex integrates the owner-supplied migration in inkfig-main-system.

Migration 049 switches to 22 English/Arabic categories plus Other. Existing artworks start in Other with no secondary type.

GET /api/v1/works/types returns the new active catalog. Feed and leaderboard filters retain the existing API contract.

Lock both tables in exclusive mode with NOWAIT inside the migration transaction. Retain old type rows and IDs. Never replay this reset after new assignments.

Migration 049 resets both category fields across all works, including unpublished entries. It does not change automatic tags or embeddings.

Active categories come from the API. Cached choices can persist for up to five minutes. No web bundle change.

Existing artwork can be recategorized through the metadata editor. New uploads still require one or two active choices.

Verify the exact active codes and names, retained legacy IDs, unchanged artwork IDs and cleared secondary assignments before commit. For rollback, use the verified pre-switch category backup in a corrective migration. Reconcile later edits and new works separately. Do not delete catalog rows still in use.
