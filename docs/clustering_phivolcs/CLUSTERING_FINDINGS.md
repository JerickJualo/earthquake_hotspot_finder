# Phase 5 Geographical Clustering Findings

This report describes K-Means groupings in PHIVOLCS M5+ catalogue. A cluster is a spatial grouping produced by the algorithm; it is not a confirmed earthquake hotspot, hazard ranking, recurrence estimate, or prediction.

## Configuration

- Records included in clustering: **557**
- Records excluded from clustering: **0**
- Selected number of clusters (K): **2**
- Silhouette score for selected K: **0.6565**
- Coordinate transformation: **WGS84 local azimuthal equidistant projection centered on the Philippines**
- Included assignment statuses: `assigned, offshore_or_unassigned`

Excluded assignment statuses remain in the cleaned and clustered output with null cluster labels: none.

## Candidate-K evaluation

The selected K maximizes the silhouette score among K=2 through K=8, with lower K preferred only when scores tie. Higher silhouette values indicate better separation under this metric; they do not prove geological or hazard significance.

| K | Inertia (m2) | Silhouette | Calinski-Harabasz | Davies-Bouldin |
|---:|---:|---:|---:|---:|
| 2 | 57311098584727.82 | 0.6565 | 1473.74 | 0.5206 |
| 3 | 33830770636086.91 | 0.5065 | 1438.30 | 0.6765 |
| 4 | 22191812733851.53 | 0.5008 | 1555.85 | 0.6633 |
| 5 | 16666678860538.84 | 0.4965 | 1596.61 | 0.6266 |
| 6 | 11890768691625.37 | 0.5029 | 1831.33 | 0.6613 |
| 7 | 9691269718951.58 | 0.5142 | 1889.88 | 0.6484 |
| 8 | 8463484494978.59 | 0.4915 | 1862.89 | 0.6947 |

## Cluster summaries

| Cluster | Records | Share | Centroid latitude | Centroid longitude | Mean magnitude | Mean depth (km) | Top assigned province |
|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | 146 | 26.21% | 16.2849 | 121.2716 | 5.332 | 39.041 | Abra |
| 1 | 411 | 73.79% | 6.7518 | 126.3013 | 5.432 | 48.876 | Davao del Sur |

## Interpretation limits

- K-Means uses projected longitude/latitude only. Magnitude, depth, and time are summarized after clustering and do not influence the labels.
- K-Means prefers roughly compact, distance-based groups and can be sensitive to the chosen K and study scope.
- Offshore records labelled as Philippine events are included by default; this is a configurable development choice, not a final research decision.
- Cluster labels are identifiers, not rankings. A larger cluster does not mean greater hazard.
- Results describe the supplied historical source coverage and must not be interpreted as current monitoring or earthquake prediction.

## Figures

- [Geographical clusters](figures/geographic_clusters.png)
- [Cluster sizes](figures/cluster_sizes.png)
