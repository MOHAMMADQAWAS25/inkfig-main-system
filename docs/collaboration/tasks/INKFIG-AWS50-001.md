# AWS default screening for works

- Integration owner Mohammad Qawasmi. Agent Codex. No open GitHub issue found.
- Scope covers main API photo and sampled video moderation, composition, IAM and tests.
- Apply the standalone AWS category set at inclusive 50 percent. Preserve existing queues, permissions, indexing, and original files. No migration or retroactive rescan.
- Checkpoint from 1b8e852. Owner requested production release for both formats.

- Complete. Main ec0de5f verified on GitHub. Direct Lambda release b88bbf46-6497-4431-bdb9-3c07655116f5 applied only six moderation files on the 10c8888 live baseline. No unrelated changes.
- Verified reviewer authorization, production health, package checksum, IAM simulation, category parity on 257 cases, live AWS synthetic calls, SAM validation/build, 281 tests passing (2 skipped) and mypy. No production posts created.
- Future SAM deployments include the grant. The direct regional inline grant can be retired after checking equivalent managed permissions.
