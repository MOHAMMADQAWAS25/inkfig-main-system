# INKFIG-HOME-FEED-MIX-002

Integration owner is the InkFig project owner. This main-backend change adjusts
the 20-work personalized home feed to 13 interest matches, 4 followed works,
and 3 recent discovery works. The viewer's published artwork participates in
Discovery and is excluded from Interests and Following. Existing interaction
weights, fallback behavior, ordering within groups, and feed cursor contracts apply.

No data migration or frontend release is required. Existing snapshots expire
after 30 minutes. Fresh feed sessions use the new ordering.
