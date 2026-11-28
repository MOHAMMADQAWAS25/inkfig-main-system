# InkFig artwork tag evaluation

Run on 2026-11-28. The evaluation covered all 104 candidate prompts and 31 existing tag prototypes on 34 published, visible artworks with stored embeddings for `voyage-multimodal-3.5`. The database was read in a read-only transaction. Candidate prompts used the English label followed by its visual definition. The run embedded only candidate text and used existing image and starter tag vectors.

## Results

Both catalogs were evaluated using cosine similarity, a 0.30 minimum, a maximum gap of 0.12 from the highest score, and a five-tag limit. Scores were ranked descending with the stable key as the tie-breaker.

| Measure | Starter prototypes | Starter plus all candidates |
| --- | ---: | ---: |
| Works receiving any tag | 21 of 34 | 26 of 34 |
| Works receiving a new tag | — | 24 of 34 |
| New tag assignments | — | 56 |
| Distinct new tags assigned | — | 36 |
| Works that lost an existing tag | — | 5 |
| Existing tag assignments displaced | — | 8 |

Specific tags added useful detail for full moons, sports cars, fog and close-up portraits. Other additions were misleading. The classifier tagged two road sports cars as race cars, a tabby as both a white cat and a black cat, and the university logo and a sunset skyline as Hebron Old City. A stylized flower image received several competing species tags. These examples show why higher coverage alone is an insufficient measure of quality.

## Threshold comparison

A single visual review recorded clear positives and ambiguous examples for 23 selected candidates across the 34 works. The table counts individual artwork–tag decisions for that subset. Ambiguous assignments were excluded from the correct and incorrect counts. The sample also includes tags without confirmed positives, which can expose false matches but do not establish how well those tags detect their intended subject.

| Minimum cosine | Maximum gap from best | Correct assignments | Incorrect assignments | Missed positives | Ambiguous assignments |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.25 | 0.12 | 8 | 12 | 9 | 4 |
| 0.30 | 0.08 | 7 | 6 | 10 | 3 |
| 0.30 | 0.12 | 8 | 10 | 9 | 4 |
| 0.30 | 0.16 | 9 | 11 | 8 | 5 |
| 0.35 | 0.12 | 8 | 7 | 9 | 4 |
| 0.40 | 0.12 | 7 | 1 | 10 | 2 |

No cutoff in this run established a reliable rule for all 104 candidates. Raising the minimum to 0.40 reduced wrong assignments in the reviewed subset but also discarded true matches, including a confirmed full moon scored at 0.397. Several blue-dominant works fell below 0.30. The results describe this sample and English prompt wording. They do not measure Arabic text retrieval or performance on future uploads.

## Pilot shortlist

| Candidate | Clear positives | Lowest positive cosine | Highest clear negative cosine |
| --- | ---: | ---: | ---: |
| Full moon | 2 | 0.397 | 0.288 |
| Sports car | 2 | 0.425 | 0.201 |
| Fog | 1 | 0.470 | 0.270 |

A replay adding only these three candidates with the 0.30 minimum and 0.12 gap used in this evaluation produced five visually confirmed new assignments across five artworks. It preserved coverage at 21 of 34 and displaced the broad `cars` label on one work with `sports_car`. Tabby cat needs more examples or better separation. In a replay with the three pilot tags plus tabby cat, it classified a distant cat silhouette as tabby at 0.333. Close-up portrait correctly matched two works and overmatched a portrait with a wider composition.

Validate the three shortlisted tags on a separate labeled batch with visual look-alikes before live activation. For Palestinian heritage and Hebron tags, include confirmed local subjects and similar subjects from other places. The evaluated catalog and threshold alternatives were used only in replay.
