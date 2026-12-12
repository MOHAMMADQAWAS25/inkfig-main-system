# INKFIG-WEBSOCKET-COUNTERS-001

- Owner and integration decision-maker ? Mohammad Qawasmi. Codex implemented and tested locally.
- Scope ? InkFig web frontend and both backends.
- GitHub issue ? no issue link. This handoff identifies the work.
- Code commit in `inkfig-main-system` ? `80fa909` on `fix/websocket-counters-only`.
- Push ? blocked by automatic approval review on private-source publication to the existing GitHub remote.
- State ? production rollout pending.

## Request contract

| WebSocket message | Web requests |
| --- | --- |
| `exhibitions.changed` | `GET /exhibitions/pending-counts` |
| `reports.changed` | `GET /reports/pending-count` |
| `notifications.unread-changed` | `GET /notifications/unread-count` |
| `notifications.changed` | `GET /notifications/unread-count` and `GET /notifications?limit=5` |

The local Chrome production-build trace used mocked HTTP and a mocked socket. The exhibition page made one initial public submissions request and zero after the exhibition badge signal. The trace also verified the exact request paths above. Suites are recorded in the feature log.

After production approval, deploy the web frontend before the User backend. Deploy the Main backend in the same release. No migration belongs to this ticket.

## Production release completed

Activated `inkfig-main-system-api` from `adb2f65` using the existing live dependency package and a revision-checked update.

Cloudflare served `index-Cbg2FKS0.js` on the public domain. Both API health checks and the public feed returned 200. Anonymous requests for the three protected counters returned 401. Both migration ledgers have zero pending files (User 27/27, Main 33/33). The live Chrome trace observed one initial artwork-list request and zero after a simulated exhibition signal. Signed-in production WebSocket delivery was not exercised.
