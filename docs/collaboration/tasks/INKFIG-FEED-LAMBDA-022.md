# Homepage and Lambda startup review · 14 December 2026

Branch `perf/feed-lambda-1214` only. Web d981696 and main 0662bb3 start at the earlier performance branch. User 4ff30db starts at its prior local performance base b2b57d6, identical to origin/main at checkout. No production changes. Recheck the main API's EC2_MIGRATION.md when release or execution requirements change. The user API stays on Lambda.

## Browser checks

Local Chrome 158 mobile, 390 x 844 CSS pixels, DPR 3, CPU throttled 4x, 4 Mbps down and 1.2 Mbps up with 100 ms latency. Six alternating runs per local production build, cache disabled. Replayed the same guest 20-work and exhibition responses with a 500 ms delay. Actual public media, 13 seconds of observation after DOMContentLoaded. These results exclude live API latency changes.

| Metric | Before | After |
|---|---|---|
| LCP samples (ms) | 4224, 3916, 4056, 3944, 4060, 3980 | 2504, 2560, 2436, 2440, 2436, 2436 |
| Median LCP | 4018 ms | 2438 ms |
| Median feed request start | 1352 ms | 1058 ms |
| Median time loading LCP resource | 1802 ms | 525 ms |
| CLS | 0 | 0 |
| Total requests / initial feed calls | 29 / 1 | 29 / 1 |

The same second artwork was LCP each time. Each run included a cancelled HTTP 206 media probe from existing video behavior. The prioritization changes scheduling, not image resolution. A one-second fail-safe and user scroll can release other downloads before every first-row image completes.

An immediate 440 px scroll on widths 390, 820 and 1536 showed 2, 3 and 5 high-priority cards. All 20 initial positions had reserved height. Later images were released on scroll, CLS was zero, and no visible feed image was missing at the end. The wider layouts fetched the next page by cursor. The first scroll harness had only a first-page fixture, so it was rerun with cursor support. This is not proof that every device will finish every download before scrolling.

Manual review should cover cold homepage entry, deep links, reload with an expired session, switching accounts, guest vs personalized results, category and artist searches, pagination, scroll and Back, rotation, RTL, image failures, and a slow network. The first row gets a head start. Other card geometry and the dominant background color remain visible, with images released on row completion, failure, scroll or a one second maximum wait.

## Backend evidence

Windows Python 3.12.4. Seven alternating fresh processes per version per API after discarding a warm-up pair. Measured the import of src.lambda_handler with the same local dependencies, then exercised a simulated gateway health event. No remote services were used by the handlers. The SDK was absent at health on both new builds, and HTTPX was absent on user. Local SAM builds used the same template settings for Linux x86_64 Python 3.12. Sizes are the contents of ApiFunction compressed in memory with ZIP deflate level 6 before the documentation-only handoff.

| API | Before / after local import | Before / after local ZIP bytes |
|---|---|---|
| Main | 1082.58 / 960.68 ms | 77,904,598 / 75,615,886 |
| User | 1057.76 / 854.19 ms | 45,521,717 / 26,044,924 |

FastAPI and SQLAlchemy were among the largest startup costs and remain necessary. AWS client imports now occur only where needed, including R2 signing and connection pushes. First calls using those features can still pay their import cost. Lambda Init Duration after the change is unknown. For a later authorized release compare cold REPORT records by version and measure first and warm calls to signed previews, avatar storage, Brevo and notifications. Keep CloudWatch and X-Ray settings unchanged for this review.

Backend tests passed for 291 main and 157 user tests, with two opt-in database checks skipped on main. Mypy passed in both repos. Both SAM builds passed. Frontend type checks and build passed with an existing Vite chunk-size warning. All 126 Node and 577 Vitest checks passed.


## 2026-12-14 - Profile, exhibition and thumbnail follow-up

Web 37a2a8c and main c07ef06 on perf/feed-lambda-1214. No merge or deployment. The user API is unchanged. The earlier failed user deployment is separate.

Five cold runs per page per production build on local Chrome 158. Mobile 390 x 844, DPR 3, CPU 4x slowdown, 4 Mbps down, 100 ms latency. API responses replayed with 500 ms delay, identical public work IDs/order and actual media. Observed for 13 seconds after DOMContentLoaded. Profile is a local test session with a 20-work public feed, no private login and no live WebSocket. Gallery has 11 public works, 10 with sizes. Medians follow.

| Page | LCP ms before / after | CLS before / after | Transfer bytes before / after |
| --- | --- | --- | --- |
| Profile | 4016 / 2608 | 0 / 0 | 7237872 / 3764333 |
| Exhibition details | 2944 / 2916 | 0.14354 / 0 | 575772 / 575171 |

Profile LCP was the same second tile. Median-run TTFB / delay / transfer / render (ms) changed from 105 / 1940 / 1944 / 27 to 106 / 1834 / 640 / 28. Chrome assigned low priority to the second-row LCP candidate. Overlapping image downloads fell from 19 to 5 after viewport prioritization. Video metadata traffic varies greatly. Median bytes excluding video remained 1205507 / 1206144. The exhibition loading container shifted from y=34 to y=170 when the toolbar mounted. It now uses the real, inert toolbar geometry until details arrive.

Pending review thumbnails are authenticated WebP responses, regenerated per load with no storage writes. Verify reviewer cookies, real pending image and video previews and cost under concurrent review traffic in an authorized environment. Check profile scrolling and switching tabs on physical devices. Existing API responses without the new fields use the previous image fallback. No schema or deployment configuration changes. Await owner release instructions.

2026-12-14 direct release of 0406aa0 from perf/feed-lambda-1214. Main API and exhibition media worker released directly from the PC. Includes deferred SDK imports, preview sizes and authenticated review thumbnails. sam build, two Lambda SHA-256 and status checks and GET /health (HTTP 200, production).
