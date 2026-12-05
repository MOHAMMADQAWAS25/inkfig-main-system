# INKFIG-ACCOUNT-REVERT-20261205

The owner explicitly requested reverting all changes pushed under MOHAMMADQAWAS25
on December 5, 2026 in Asia/Hebron, including the responsive layout. GitHub shows
five pushes on frontend main, three on main backend main, and zero on user backend.
The activity matched eight frontend commits and four main backend commits under that
account. Runtime changes were reverted with new commits. Historical feature-log
and deployment entries provide the audit record. They were retained per the owner’s
append-only workflow.

## inkfig-main-system

- Reverted the responsive watermarked thumbnail changes from 0af74db while retaining the independent exhibition-logo implementation in Git.

## Verification and release

- [passed] `python -m pytest -q --tb=short` (212 passed, two opt-in skips on the integrated source)
- [passed] `python -m mypy src tests`
- [passed] Production AWS code hash and 13 watermarked feed items without derived sizes

Implementation `62dc08a`. The prior AWS rollback remains active. The independent exhibition-logo schema migration and backend release remain separate.

## Publication result

The rollback checkpoint 31c6b31 was pushed to main with GitHub CI skipped. The AWS API and worker already held the verified prior code, and 13 live watermarked items had no derived thumbnail sizes. The teammate’s separate exhibition-logo backend change was preserved in Git.
