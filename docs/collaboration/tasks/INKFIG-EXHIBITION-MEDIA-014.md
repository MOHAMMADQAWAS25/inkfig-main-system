# Exhibition media watermarks

- Branch in both changed repositories: feature/exhibition-media-watermarks.
- Backend dependency: migration 20261201_023 followed by the scheduled media worker and API in the same SAM stack. Production requires access to both published and private R2 buckets.
- New video submissions, from direct uploads or existing works, become worker candidates while pending. Images become candidates at approval. The worker renders the original logo and current banner into separate media and removes derivatives that are no longer eligible.
- Verify pending video and poster exist privately, approval exposes only the marked media, and rejection, block, or withdrawal makes the derivative ineligible and queues cleanup. Verify gallery context with a work approved in two exhibitions.
- The frontend is compatible with the previous backend. Verify no duplicate watermark once the new backend is live.
- Rollback can revert the API and UI releases without dropping the derivative table or touching originals. Stop the worker before any manual derivative cleanup.


## Watermark timing

The worker may pre-render a copy. The API selects that exhibition's watermark only at or after the database event start, including for preapproved works. Past exhibition copies remain eligible for delivery.
