# INKFIG-MODERATED-ARTWORK-NOTIFICATION-001

- Human owner and integration owner: a7mad.ishaq
- Agent session: fix/moderated-artwork-notification
- Scope: notify artwork owners after moderation deletion, with the deleted title and reviewer reason.
- Contract: work_deleted event plus title snapshot and existing reason field. WebSocket sends the existing recipient-only invalidation.
- Files: work moderation repository, user notifications migration and API, notification panel and toast.
- Rollout dependency: user-system migration and reader, then frontend renderer, then main-system writer.
- Status: implementing in independent checkouts.

- Verification: Pytest 224 passed and 2 skipped. Mypy passed for 114 files. Regression verifies recipient and WebSocket invalidation after commit.
- Next step: publish in rollout order after explicit approval for the production migration.
