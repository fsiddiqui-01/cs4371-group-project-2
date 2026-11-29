# SafeStay Seattle — December Recommendations

## Overview

This report ranks Seattle attractions and neighborhoods
using OpenStreetMap location data, Task 4 hotel-rate
snapshots, and historical Seattle neighborhood incident
statistics from 2022–2024.

The selected month is **December**.
The example hotel budget is **$150.00 per night**.

## Top 10 attractions

| Rank | Attraction | Neighborhood | Score | Hotels within 1 km | Cheapest nearby rate | Average monthly incidents |
|---:|---|---|---:|---:|---:|---:|
| 1 | Occidental Square | PIONEER SQUARE | 78.81 | 12 | $93.00 | 78.00 |
| 2 | Washington Street Boat Landing | PIONEER SQUARE | 78.81 | 13 | $93.00 | 78.00 |
| 3 | Waterfall Garden | PIONEER SQUARE | 78.81 | 11 | $93.00 | 78.00 |
| 4 | Museum of History and Industry | SLU/CASCADE | 76.61 | 9 | $76.00 | 264.67 |
| 5 | Pike Place Market | DOWNTOWN COMMERCIAL | 74.91 | 30 | $82.00 | 310.00 |
| 6 | Pioneer Square Pergola | DOWNTOWN COMMERCIAL | 74.91 | 14 | $93.00 | 310.00 |
| 7 | Seattle Art Museum | DOWNTOWN COMMERCIAL | 74.91 | 34 | $82.00 | 310.00 |
| 8 | Seattle Great Wheel | DOWNTOWN COMMERCIAL | 74.91 | 26 | $82.00 | 310.00 |
| 9 | The Seattle Public Library - Central Library | DOWNTOWN COMMERCIAL | 74.91 | 29 | $93.00 | 310.00 |
| 10 | Bell Street Park | BELLTOWN | 74.76 | 29 | $76.00 | 127.67 |

### AI-generated attraction explanation

The three highest‑ranked attractions are all parks in Pioneer Square—Occidental Square, Washington Street Boat Landing, and Waterfall Garden. Each earned an attraction score of 78.81, the top value in the list, and they are all within a kilometre of 11 to 13 hotels (12, 13, and 11 respectively). The cheapest nearby hotel rate for these sites is $93 per night, which sits comfortably under the $150 budget. Their average monthly incident count is 78, a relatively low figure compared with the downtown locations that follow, but the ranking score reflects visitor appeal and hotel proximity, not a direct safety rating.

The next tier includes the Museum of History and Industry (rank 4) with a score of 76.61, nine hotels within 1 km and a cheapest rate of $76. Although its average monthly incidents rise to 264.67, the museum still scores well because of its cultural draw and affordable lodging options. Further down, Pike Place Market (rank 5) and several downtown attractions share a score of 74.91. They benefit from a large hotel supply (30 hotels for the market, up to 34 for the Seattle Art Museum) and rates around $82‑$93, but their incident averages are higher (≈310). The trade‑off for these popular sites is that their neighborhoods have higher historical incident counts in the dataset, even though the scoring methodology rewards their overall attractiveness and accessibility rather than safety.

## Top 5 neighborhoods

| Rank | Neighborhood | Score | Attractions | Hotels within budget | Median hotel rate | Average monthly incidents |
|---:|---|---:|---:|---:|---:|---:|
| 1 | SLU/CASCADE | 72.45 | 24 | 13 | $127.00 | 264.67 |
| 2 | FREMONT | 56.91 | 9 | 2 | $96.00 | 127.00 |
| 3 | DOWNTOWN COMMERCIAL | 54.21 | 29 | 7 | $157.00 | 310.00 |
| 4 | QUEEN ANNE | 52.51 | 36 | 4 | $131.00 | 352.00 |
| 5 | UNIVERSITY | 52.09 | 22 | 2 | $127.00 | 240.33 |

### AI-generated neighborhood explanation

The top‑ranked neighborhood, **SLU/CASCADE**, earned the highest neighborhood score (72.45) because it combines a strong attraction count (24) with the most budget‑friendly options within the $150 nightly limit (13 hotels). Its median nightly rate of $127 stays comfortably below the budget, while the relatively high average monthly incidents (264.67) are offset in the scoring model by the abundance of attractions and affordable lodging.

**Fremont** (rank 2) scores lower (56.91) due to fewer attractions (9) and only two budget‑compatible hotels, even though its median rate ($96) is the cheapest of the list and its incident average (127) is the lowest. The trade‑off here is that the scoring model favors Fremont's lower historical incident count and median hotel rate but with limited sightseeing options and limited budget accommodation.

The remaining neighborhoods illustrate the same balancing act: **Downtown Commercial**, **Queen Anne**, and **University** each have higher attraction counts (29, 36, 22) but either exceed the $150 budget (Downtown’s median $157) or offer fewer budget hotels (4‑7). Their incident averages (310, 352, 240.33) are higher than Fremont’s, which pulls their scores down despite the richer activity offerings. The rankings therefore reflect how the system weights attractions, affordable lodging, and historical incident levels together.

## Methodology

**Attraction scoring:** Wikipedia/Wikidata tag (20 points),
lower historical incident count (30 points),
hotel proximity (20 points),
affordable nearby hotel (15 points), and
non-park attraction bonus (15 points).

**Neighborhood scoring:** Attraction count (30 points),
lower historical incident count (25 points),
number of budget hotels (25 points), and
median hotel rate (20 points).

Both scores are relative to the dataset being ranked,
not absolute quality or safety ratings.

## Data limitations

- Incident values are historical neighborhood-level
  monthly averages from 2022, 2023, and 2024.
- Incident counts are not adjusted for neighborhood
  population, visitors, or geographic area.
- Hotel prices are cached Task 4 snapshots, not
  live prices or verified quotes for December.
- Hotel rates may exclude taxes and fees.
- The source hotel API does not verify rates for
  a specified number of guests.
- Attractions without a matching Seattle
  neighborhood were excluded from ranking.
- Duplicate OSM attractions were filtered using
  normalized names and geographic proximity.
- The LLM's numerical claims are checked against
  supplied ranking data, but descriptive claims
  still require human review.

## Data sources

- OpenStreetMap Seattle extract (BBBike)
- SafeStay Task 4 hotel dataset (Xotelo)
- SafeStay Task 1 neighborhood incident dataset
- SafeStay Task 8 deterministic scoring calculations
- Groq openai/gpt-oss-120b for generated explanations
