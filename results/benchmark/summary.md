# Guided-partitioning Naive-Bayes ensemble: results

Median species-level Bray-Curtis distance to truth (lower is better).

|   depth |   V1-V2 |   V1-V2_hard |   V3-V4 |   V3-V4_hard |   average |   ensemble |   ensemble_equal |   guided |
|--------:|--------:|-------------:|--------:|-------------:|----------:|-----------:|-----------------:|---------:|
|     200 |  0.0659 |       0.066  |  0.0679 |       0.0679 |    0.0659 |     0.0659 |           0.0831 |   0.0657 |
|    1000 |  0.03   |       0.03   |  0.0337 |       0.0337 |    0.0321 |     0.0321 |           0.0458 |   0.0299 |
|    5000 |  0.0133 |       0.0133 |  0.0134 |       0.0134 |    0.0134 |     0.0134 |           0.0195 |   0.0133 |

## Paired changes (guided minus baseline)

| baseline   |   median |     mean |
|:-----------|---------:|---------:|
| V1-V2      |       -0 | -0.00416 |
| V1-V2_hard |        0 | -0.01328 |
| V3-V4      |       -0 | -0.01171 |
| V3-V4_hard |       -0 | -0.03913 |
| average    |       -0 | -0.00602 |
| ensemble   |       -0 | -0.00602 |

Negative values mean the guided ensemble is closer to the truth. The median is 0 where the two methods agree on most communities; the mean reflects the communities where the guided ensemble fixes a region's failure.

