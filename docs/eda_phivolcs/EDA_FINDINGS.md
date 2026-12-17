# Phase 4 Exploratory Data Analysis

This analysis uses the cleaned PHIVOLCS M5+ catalogue. The results are provisional and descriptive; they are not earthquake predictions, hazard estimates, or final research conclusions.

## Dataset and scope

- Records analyzed: **557**
- Event coverage: **2020-01-05T18:58:50+00:00** to **2026-09-01T13:22:28+00:00** (UTC)
- Province-assigned records: **57**
- Philippine-labelled offshore/unassigned records: **500**
- Nearby-country candidates retained for review: **0**

## Descriptive findings

- Magnitude: mean **5.406**, median **5.300**, range **4.8–7.8**.
- Depth: mean **46.298 km**, median **22.000 km**, range **1.000–686.000 km**.
- The month with the most records was **2023-12** with **46** records.
- The ADM2 assignment covers **24** provinces in this dataset.

### Provinces with the most assigned records

| Province | Assigned records |
|---|---:|
| Davao del Sur | 6 |
| Compostela Valley | 5 |
| Davao Oriental | 4 |
| Abra | 4 |
| Agusan del Sur | 4 |

## Interpretation cautions

- Province counts describe only records whose coordinates intersected an ADM2 polygon. No nearest-province fallback was used.
- Offshore records are retained and visibly separated; excluding or including them in later research statistics requires an explicit study rule.
- The observed date range is historical and source-relative. It must not be described as current live activity.
- These descriptive results do not establish causation, recurrence probability, risk, or prediction.

## Visualizations

- [Magnitude Distribution](figures/magnitude_distribution.png)
- [Depth Distribution](figures/depth_distribution.png)
- [Monthly Activity](figures/monthly_activity.png)
- [Geographical Distribution](figures/geographical_distribution.png)
- [Province Activity](figures/province_activity.png)
- [Magnitude Vs Depth](figures/magnitude_vs_depth.png)
