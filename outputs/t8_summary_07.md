# SafeStay Seattle — July Recommendations

## Overview

This report ranks Seattle attractions and neighborhoods
using OpenStreetMap location data, Task 4 hotel-rate
snapshots, and historical Seattle neighborhood incident
statistics from 2022–2024.

The selected month is **July**.
The example hotel budget is **$150.00 per night**.

## Top 10 attractions

| Rank | Attraction | Neighborhood | Score | Hotels within 1 km | Cheapest nearby rate | Average monthly incidents |
|---:|---|---|---:|---:|---:|---:|
| 1 | Occidental Square | PIONEER SQUARE | 80.05 | 12 | $93.00 | 81.33 |
| 2 | Washington Street Boat Landing | PIONEER SQUARE | 80.05 | 13 | $93.00 | 81.33 |
| 3 | Waterfall Garden | PIONEER SQUARE | 80.05 | 11 | $93.00 | 81.33 |
| 4 | Museum of History and Industry | SLU/CASCADE | 78.61 | 9 | $76.00 | 306.67 |
| 5 | Chihuly Garden and Glass | QUEEN ANNE | 77.71 | 16 | $76.00 | 352.00 |
| 6 | MoPOP: Museum of Pop Culture | QUEEN ANNE | 77.71 | 16 | $76.00 | 352.00 |
| 7 | Pacific Science Center | QUEEN ANNE | 77.71 | 15 | $76.00 | 352.00 |
| 8 | Seattle Children's Museum | QUEEN ANNE | 77.71 | 12 | $76.00 | 352.00 |
| 9 | Space Needle | QUEEN ANNE | 77.71 | 16 | $76.00 | 352.00 |
| 10 | Arthur Foss | SLU/CASCADE | 76.61 | 8 | $90.00 | 306.67 |

### AI-generated attraction explanation

The top three entries—Occidental Square, Washington Street Boat Landing, and Waterfall Garden—share the highest attraction score of 80.05. All three sit in the Pioneer Square neighborhood, each with roughly a dozen hotels within a one‑kilometre radius (12, 13 and 11 respectively) and a cached cheapest nightly rate of $93, which comfortably fits the $150 budget. Their strong scores stem from the scoring methodology's combination of historical incident counts, nearby hotel availability, affordability, and OpenStreetMap tags. The average monthly incident count for this neighborhood is 81.33, a figure that the system reports only as a historical average and does not equate to an objective safety rating.

The fourth‑ranked site, the Museum of History and Industry, scores slightly lower at 78.61 but still ranks highly because it offers solid visitor appeal (78.61) while being surrounded by nine hotels within 1 km and a cheapest rate of $76. Its location in the SLU/Cascade area brings a higher incident average of 306.67, illustrating the trade-off between a strong attraction score and a neighborhood with a larger historical incident count. The system therefore surfaces attractions that balance strong scores, budget‑friendly accommodation, and the incident data, leaving the final safety judgment to the traveler.

## Top 5 neighborhoods

| Rank | Neighborhood | Score | Attractions | Hotels within budget | Median hotel rate | Average monthly incidents |
|---:|---|---:|---:|---:|---:|---:|
| 1 | SLU/CASCADE | 74.12 | 24 | 13 | $127.00 | 306.67 |
| 2 | FREMONT | 59.31 | 9 | 2 | $96.00 | 118.00 |
| 3 | QUEEN ANNE | 57.69 | 36 | 4 | $131.00 | 352.00 |
| 4 | DOWNTOWN COMMERCIAL | 54.10 | 29 | 7 | $157.00 | 397.67 |
| 5 | UNIVERSITY | 53.43 | 22 | 2 | $127.00 | 282.00 |

### AI-generated neighborhood explanation

For July, the top‑ranked neighborhood is **SLU/CASCADE**. It earned the highest neighborhood score (74.12) thanks to a strong mix of factors: the most budget‑friendly hotels that fit the $150 nightly limit (13 hotels) and a median nightly rate of $127, well below the budget ceiling. Although its average monthly incident count (≈307) is higher than some lower‑ranked areas, the score reflects that the large number of affordable options and a solid attraction count (24) together outweigh the historical incident figure in the algorithm.

The second‑place **FREMONT** scores 59.31. It offers fewer budget hotels (2) and a lower median rate ($96), which is attractive for cost‑conscious travelers, but its attraction count is modest (9). Its average incident count is the lowest among the five (118), giving it a safety‑related boost in the scoring model, though the limited number of affordable stays keeps its overall rank below SLU/CASCADE.

**QUEEN ANNE**, **DOWNTOWN COMMERCIAL**, and **UNIVERSITY** round out the list. Queen Anne has the highest attraction count (36) and four budget‑price hotels at a median of $131, but its incident average (352) and a higher median rate reduce its score. Downtown Commercial provides seven budget hotels but exceeds the budget with a median rate of $157 and records the highest incident average (≈398). University balances 22 attractions with two budget hotels at $127 and an incident average of 282. Each of these neighborhoods illustrates the trade‑off the scoring system makes between affordable lodging, activity density, and historical safety data.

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
  live prices or verified quotes for July.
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
