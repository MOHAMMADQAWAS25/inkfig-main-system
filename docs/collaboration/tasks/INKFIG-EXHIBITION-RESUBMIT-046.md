# INKFIG-EXHIBITION-RESUBMIT-046

Owner is the InkFig project owner. Integration by Codex across inkfig-main-system and inkfig-user-FE. No user-service or mobile changes.

Owner or manager reads GET /exhibitions/{eid}/submissions/{sid}/attempts?scope=mine|manage. POST /exhibitions/{eid}/submissions/{sid}/resubmit accepts work metadata for retained private media. Replacement uploads send resubmitted_from_id to POST /works/uploads.

Independent private R2 objects keep rejection history readable and isolate cleanup. Retained bytes reuse analysis and reopen any exhibition content flag. Replacements use normal screening.

Migration 046 links each new pending attempt to its rejected predecessor. Only one immediate child can exist. Removing a pending child releases its slot.

My Submissions offers Resubmit for eligible latest rejections. The blue attempt badge opens private comparisons in submissions, review and history. It can coexist with duplicate and content warnings.

Open a rejected submission, correct metadata or replace media, then resubmit. The server checks participation, ownership, blocks, deadlines, permission and capacity again. Only the new pending entry receives a decision.

## Verification and operations

Apply migration 046 before the main API, then release the web app. No new permission or setting. Check both languages, a retained photo, replacement video, blocked and duplicate requests, and reviewer history. Roll back the web bundle before the API and keep additive columns and media. Do not drop attempt history.

See AGENT_FEATURE_LOG.md for test and publication evidence.
