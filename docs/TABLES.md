# CPU study · generated measurements

[Design, caveats and reproduction](STUDY.md) · [Interpretation](RESULTS-02.md)

## Frozen English test panel

1,000 recordings, 73 speakers, 19,365 words, 1.998 hours. Peak sampled worker RSS with both models resident was 1884 MiB. No GPU or API calls. Lower WER, CER and RTF are better.

| Policy | Edits | WER % | CER % | Passes | CPU s | Wall s | RTF | CPU % | p50 s | p95 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tiny | 4168 | 21.52 | 11.41 | 1000 | 1565.5 | 2903.8 | 0.404 | 53.9 | 2.24 | 6.98 |
| Minimum | 3975 | 20.53 | 10.85 | 1000 | 1493.3 | 2761.6 | 0.384 | 54.1 | 2.13 | 6.78 |
| Direct 25 | 2662 | 13.75 | 7.14 | 1000 | 1717.9 | 3104.6 | 0.432 | 55.3 | 2.43 | 7.70 |
| Direct 50 | 1986 | 10.26 | 5.16 | 1000 | 1988.6 | 3519.6 | 0.489 | 56.5 | 2.76 | 9.02 |
| Direct 75 | 1649 | 8.52 | 4.31 | 1000 | 2265.7 | 3978.2 | 0.553 | 57.0 | 3.08 | 10.70 |
| Parakeet | 1355 | 7.00 | 3.55 | 1000 | 2561.2 | 4505.1 | 0.626 | 56.9 | 3.39 | 11.84 |
| Duration 50 | 2210 | 11.41 | 5.93 | 1000 | 1973.2 | 3530.8 | 0.491 | 55.9 | 2.81 | 8.91 |
| Reserve half | 2023 | 10.45 | 5.22 | 1076 | 2027.8 | 3624.1 | 0.504 | 56.0 | 2.66 | 10.09 |
| Reserve all | 2470 | 12.75 | 6.41 | 1245 | 2120.5 | 3866.4 | 0.537 | 54.8 | 2.64 | 11.01 |
| Legacy trigger | 1587 | 8.20 | 4.14 | 1780 | 3675.2 | 6565.7 | 0.913 | 56.0 | 5.00 | 16.51 |
| Always pair | 1534 | 7.92 | 4.01 | 2000 | 4126.6 | 7408.9 | 1.030 | 55.7 | 6.02 | 18.19 |

CPU and wall seconds sum measured warm decodes. Latency quantiles use seconds per recording. CPU % is relative to one logical core. Workers ran concurrently under a four-core quota. Replay excludes installation, segmentation, feature extraction, reconciliation and queue time. See the full-pipeline lecture trial separately.

## Paired changes

WER in percentage points and relative CPU time in percent. Negative means lower. Brackets give paired 95% speaker bootstrap intervals conditional on the realized allocation. Only Direct 75 was designated as the primary operating point. Secondary comparisons are exploratory.

| Comparison | Δ WER (pp) | Δ CPU (%) |
|---|---:|---:|
| Direct 75 − Parakeet | +1.52 [+0.94, +2.19] | -11.54 [-15.34, -8.14] |
| Direct 75 − Tiny | -13.01 [-14.59, -11.49] | +44.73 [+37.47, +52.14] |
| Direct 75 − Always pair | +0.59 [-0.09, +1.34] | -45.10 [-46.82, -43.46] |
| Direct 75 − Legacy trigger | +0.32 [-0.36, +1.06] | -38.35 [-40.59, -36.25] |
| Direct 50 − Duration 50 | -1.16 [-2.10, -0.25] | +0.78 [-2.75, +4.50] |
| Direct 50 − Reserve all | -2.50 [-3.22, -1.83] | -6.22 [-9.38, -2.95] |
| Direct 50 − Reserve half | -0.19 [-0.77, +0.39] | -1.93 [-5.27, +1.44] |
| Direct 50 − Parakeet | +3.26 [+2.50, +4.06] | -22.36 [-26.48, -18.39] |
| Always pair − Parakeet | +0.92 [+0.65, +1.23] | +61.12 [+57.14, +65.33] |
| Legacy trigger − Parakeet | +1.20 [+0.92, +1.50] | +43.50 [+39.07, +48.04] |
| Minimum − Tiny | -1.00 [-1.29, -0.73] | -4.61 [-6.04, -3.27] |

## Routing and budgets

| Policy | Expert passes | Retries | Quoted CPU s | CPU s/audio h | Edits saved vs Tiny | Edits saved/100 extra CPU s |
|---|---:|---:|---:|---:|---:|---:|
| Tiny | 0 | 0 | 798.3 | 783 | 0 | — |
| Minimum | 186 | 0 | 777.0 | 747 | 193 | — |
| Direct 25 | 621 | 0 | 968.0 | 860 | 1506 | 988.2 |
| Direct 50 | 775 | 0 | 1159.1 | 995 | 2182 | 515.8 |
| Direct 75 | 906 | 0 | 1350.0 | 1134 | 2519 | 359.8 |
| Parakeet | 1000 | 0 | 1541.2 | 1282 | 2813 | 282.5 |
| Duration 50 | 844 | 0 | 1158.3 | 987 | 1958 | 480.2 |
| Reserve half | 697 | 76 | 1159.0 | 1015 | 2145 | 464.0 |
| Reserve all | 431 | 245 | 1158.9 | 1061 | 1698 | 305.9 |
| Legacy trigger | 780 | 780 | 2082.4 | 1839 | 2581 | 122.3 |
| Always pair | 1000 | 1000 | 2339.6 | 2065 | 2634 | 102.8 |

For indivisible windows a small job can leave most upgrades unaffordable. Below, Direct 75 allocates within successive blocks of the frozen manifest. No recording is split.

| Policy | Edits | WER % | CER % | Passes | CPU s | Wall s | RTF | CPU % | p50 s | p95 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 window(s) | 3975 | 20.53 | 10.85 | 1000 | 1493.3 | 2761.6 | 0.384 | 54.1 | 2.13 | 6.78 |
| 8 window(s) | 1881 | 9.71 | 4.99 | 1000 | 2157.3 | 3795.1 | 0.528 | 56.8 | 2.91 | 10.14 |
| 32 window(s) | 1655 | 8.55 | 4.29 | 1000 | 2235.6 | 3943.5 | 0.548 | 56.7 | 3.06 | 10.52 |
| Full cohort | 1649 | 8.52 | 4.31 | 1000 | 2265.7 | 3978.2 | 0.553 | 57.0 | 3.08 | 10.70 |

## Acoustic conditions

| Source · added noise | n | Words | Tiny WER | Parakeet WER | Direct 50 WER | Direct 75 WER | Pair WER |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full | 1000 | 19365 | 21.52% | 7.00% | 10.26% | 8.52% | 7.92% |
| test-clean · natural | 240 | 5052 | 7.62% | 2.43% | 5.76% | 3.98% | 2.77% |
| test-clean · 15 dB | 80 | 1570 | 10.45% | 3.69% | 4.20% | 3.69% | 3.95% |
| test-clean · 5 dB | 80 | 1812 | 30.24% | 6.62% | 6.62% | 6.62% | 7.89% |
| test-other · natural | 360 | 6495 | 17.83% | 4.88% | 11.18% | 8.21% | 5.70% |
| test-other · 15 dB | 120 | 2164 | 28.23% | 7.35% | 9.47% | 7.35% | 8.73% |
| test-other · 5 dB | 120 | 2272 | 57.31% | 25.44% | 25.44% | 25.44% | 27.73% |

## Error detection and calibration

Scores predict **error**, with a flag at 0.20. ECE uses ten equal-width bins. Lower ECE and Brier are better. The last column counts the share of errors among the highest-risk tenth of outputs. No deletion label can be attached to an absent word. These flags differ from the combined warning marks in the editor.

| Model · unit · score | Errors / n | Flagged | ECE % | Brier | Precision % | Recall % | Top 10% recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| tiny · word · raw | 3825 / 19664 | 6549 | 1.33 | 0.0979 | 48.5 | 83.1 | 39.2% |
| tiny · word · fitted | 3825 / 19664 | 8245 | 6.70 | 0.0923 | 43.0 | 92.7 | 41.8% |
| tiny · segment · raw | 780 / 1000 | 992 | 11.06 | 0.1211 | 78.6 | 100.0 | 12.8% |
| tiny · segment · fitted | 780 / 1000 | 963 | 3.25 | 0.1006 | 80.9 | 99.9 | 12.8% |
| parakeet · word · raw | 1135 / 19233 | 1938 | 1.28 | 0.0369 | 40.2 | 68.7 | 68.5% |
| parakeet · word · fitted | 1135 / 19233 | 1699 | 0.48 | 0.0363 | 44.2 | 66.2 | 70.2% |
| parakeet · segment · raw | 493 / 1000 | 813 | 6.87 | 0.1677 | 57.1 | 94.1 | 19.9% |
| parakeet · segment · fitted | 493 / 1000 | 876 | 5.03 | 0.1657 | 54.6 | 97.0 | 19.7% |
| route75 · word · raw | 1399 / 19250 | 2480 | 1.30 | 0.0449 | 40.5 | 71.8 | 64.0% |
| route75 · word · fitted | 1399 / 19250 | 2489 | 1.31 | 0.0442 | 40.9 | 72.7 | 66.0% |
| route75 · segment · raw | 521 / 1000 | 819 | 6.72 | 0.1648 | 60.2 | 94.6 | 18.0% |
| route75 · segment · fitted | 521 / 1000 | 882 | 4.69 | 0.1606 | 57.4 | 97.1 | 18.6% |

## Listening simulation

Spend at most 10% of test audio duration. Each clip is a single indivisible listening item. A uniform random sample of clips would cover about 10% of edits in expectation at 10% expected time. Oracle uses the true edit count for greedy allocation and is unavailable in production. These are opportunities to find errors, not observed human corrections. The editor ranks shorter cues and keeps separate warning marks.

| Model | Ranking | Clips | Audio s | All edit recall | Emitted error recall |
|---|---:|---:|---:|---:|---:|
| Tiny | raw | 124 | 718.8 | 33.5% | 34.2% |
| Tiny | fitted | 122 | 719.4 | 33.7% | 34.3% |
| Tiny | any error | 230 | 718.7 | 19.5% | 19.4% |
| Tiny | oracle | 129 | 719.3 | 35.2% | 35.4% |
| Parakeet | raw | 130 | 719.1 | 43.8% | 43.6% |
| Parakeet | fitted | 129 | 719.3 | 43.3% | 43.0% |
| Parakeet | any error | 205 | 719.3 | 27.5% | 26.3% |
| Parakeet | oracle | 131 | 718.3 | 52.3% | 47.8% |
| Direct 75 | raw | 99 | 718.7 | 39.2% | 39.4% |
| Direct 75 | fitted | 86 | 718.6 | 38.9% | 39.0% |
| Direct 75 | any error | 205 | 719.4 | 22.5% | 21.3% |
| Direct 75 | oracle | 111 | 718.9 | 46.4% | 42.6% |

## Turbo subset

18 recordings, 339 words. Three clips per source/noise condition. Routing uses decisions from the full panel. A separate Turbo worker peaked at 2099 MiB. Sample size and host contention preclude a general ranking.

| Policy | Edits | WER % | CER % | Passes | CPU s | Wall s | RTF | CPU % | p50 s | p95 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tiny | 66 | 19.47 | 9.45 | 18 | 26.8 | 34.9 | 0.268 | 76.9 | 1.91 | 2.99 |
| Parakeet | 15 | 4.42 | 2.14 | 18 | 44.4 | 57.2 | 0.440 | 77.5 | 2.85 | 5.88 |
| Direct 75 | 15 | 4.42 | 2.14 | 18 | 44.4 | 57.2 | 0.440 | 77.5 | 2.85 | 5.88 |
| Always pair | 17 | 5.01 | 2.42 | 36 | 71.2 | 92.1 | 0.708 | 77.3 | 4.85 | 7.93 |
| Large v3 Turbo | 17 | 5.01 | 2.14 | 18 | 871.5 | 1517.8 | 11.667 | 57.4 | 86.24 | 110.41 |

## Calibration

160 clips · 3532 words · 1273.7 seconds.

| Policy | Edits | WER % | CER % | Passes | CPU s | Wall s | RTF | CPU % | p50 s | p95 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tiny | 952 | 26.95 | 15.57 | 160 | 169.7 | 190.1 | 0.149 | 89.3 | 1.13 | 2.04 |
| Minimum | 696 | 19.71 | 10.40 | 160 | 166.0 | 185.8 | 0.146 | 89.3 | 1.11 | 2.01 |
| Direct 25 | 481 | 13.62 | 6.91 | 160 | 201.6 | 224.3 | 0.176 | 89.8 | 1.23 | 3.11 |
| Direct 50 | 337 | 9.54 | 4.48 | 160 | 246.1 | 272.0 | 0.214 | 90.5 | 1.42 | 4.12 |
| Direct 75 | 238 | 6.74 | 3.15 | 160 | 288.6 | 318.6 | 0.250 | 90.6 | 1.65 | 4.53 |
| Parakeet | 207 | 5.86 | 2.76 | 160 | 329.2 | 364.5 | 0.286 | 90.3 | 1.82 | 5.30 |
| Duration 50 | 409 | 11.58 | 6.04 | 160 | 252.2 | 278.9 | 0.219 | 90.4 | 1.53 | 3.54 |
| Reserve half | 331 | 9.37 | 4.38 | 175 | 245.8 | 270.7 | 0.213 | 90.8 | 1.31 | 4.13 |
| Reserve all | 400 | 11.33 | 5.32 | 201 | 256.1 | 285.6 | 0.224 | 89.7 | 1.26 | 5.27 |
| Legacy trigger | 259 | 7.33 | 3.58 | 290 | 449.5 | 500.2 | 0.393 | 89.9 | 2.62 | 6.94 |
| Always pair | 249 | 7.05 | 3.47 | 320 | 498.9 | 554.6 | 0.435 | 90.0 | 3.03 | 6.94 |

| Model · unit · score | Errors / n | Flagged | ECE % | Brier | Precision % | Recall % | Top 10% recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| tiny · word · raw | 906 / 3814 | 1178 | 6.39 | 0.1397 | 50.1 | 65.1 | 31.8% |
| tiny · word · fitted | 906 / 3814 | 1480 | 4.22 | 0.1277 | 43.9 | 71.7 | 34.4% |
| tiny · segment · raw | 132 / 160 | 160 | 8.18 | 0.0937 | 82.5 | 100.0 | 12.1% |
| tiny · segment · fitted | 132 / 160 | 153 | 5.00 | 0.0889 | 85.0 | 98.5 | 12.1% |
| parakeet · word · raw | 185 / 3526 | 308 | 1.37 | 0.0341 | 39.3 | 65.4 | 68.6% |
| parakeet · word · fitted | 185 / 3526 | 266 | 0.51 | 0.0334 | 44.0 | 63.2 | 73.0% |
| parakeet · segment · raw | 82 / 160 | 135 | 9.76 | 0.1825 | 60.0 | 98.8 | 19.5% |
| parakeet · segment · fitted | 82 / 160 | 146 | 8.19 | 0.1894 | 55.5 | 98.8 | 19.5% |
| route75 · word · raw | 213 / 3527 | 408 | 1.39 | 0.0407 | 36.3 | 69.5 | 66.2% |
| route75 · word · fitted | 213 / 3527 | 406 | 1.63 | 0.0402 | 36.5 | 69.5 | 62.9% |
| route75 · segment · raw | 86 / 160 | 136 | 9.25 | 0.1726 | 62.5 | 98.8 | 18.6% |
| route75 · segment · fitted | 86 / 160 | 148 | 10.66 | 0.1823 | 58.1 | 100.0 | 18.6% |

## AMI

22 clips · 291 words · 91.2 seconds.

| Policy | Edits | WER % | CER % | Passes | CPU s | Wall s | RTF | CPU % | p50 s | p95 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tiny | 173 | 59.45 | 42.31 | 22 | 40.7 | 80.8 | 0.886 | 50.4 | 3.15 | 5.88 |
| Minimum | 151 | 51.89 | 38.61 | 22 | 32.9 | 62.0 | 0.680 | 53.1 | 2.24 | 5.49 |
| Direct 25 | 131 | 45.02 | 33.58 | 22 | 35.6 | 84.0 | 0.921 | 42.4 | 2.36 | 5.23 |
| Direct 50 | 127 | 43.64 | 32.40 | 22 | 38.3 | 89.1 | 0.977 | 43.0 | 2.80 | 7.73 |
| Direct 75 | 116 | 39.86 | 29.51 | 22 | 44.0 | 101.9 | 1.117 | 43.2 | 2.80 | 16.71 |
| Parakeet | 94 | 32.30 | 23.67 | 22 | 46.4 | 106.3 | 1.165 | 43.6 | 3.31 | 16.71 |
| Duration 50 | 118 | 40.55 | 29.96 | 22 | 37.8 | 87.1 | 0.955 | 43.4 | 2.36 | 7.73 |
| Reserve half | 122 | 41.92 | 31.14 | 23 | 38.2 | 88.9 | 0.974 | 42.9 | 2.36 | 9.12 |
| Reserve all | 132 | 45.36 | 32.91 | 24 | 36.9 | 70.9 | 0.777 | 52.0 | 2.27 | 5.87 |
| Legacy trigger | 98 | 33.68 | 24.70 | 44 | 87.1 | 187.1 | 2.051 | 46.6 | 6.11 | 21.61 |
| Always pair | 98 | 33.68 | 24.70 | 44 | 87.1 | 187.1 | 2.051 | 46.6 | 6.11 | 21.61 |

| Model · unit · score | Errors / n | Flagged | ECE % | Brier | Precision % | Recall % | Top 10% recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| tiny · word · raw | 118 / 256 | 165 | 7.76 | 0.1822 | 63.0 | 88.1 | 18.6% |
| tiny · word · fitted | 118 / 256 | 206 | 6.97 | 0.1648 | 56.3 | 98.3 | 19.5% |
| tiny · segment · raw | 22 / 22 | 21 | 5.19 | 0.0456 | 100.0 | 95.5 | 13.6% |
| tiny · segment · fitted | 22 / 22 | 22 | 2.32 | 0.0011 | 100.0 | 100.0 | 13.6% |
| parakeet · word · raw | 55 / 260 | 79 | 6.52 | 0.1251 | 48.1 | 69.1 | 27.3% |
| parakeet · word · fitted | 55 / 260 | 77 | 5.61 | 0.1219 | 50.6 | 70.9 | 32.7% |
| parakeet · segment · raw | 22 / 22 | 21 | 15.55 | 0.0676 | 100.0 | 95.5 | 13.6% |
| parakeet · segment · fitted | 22 / 22 | 22 | 22.04 | 0.0644 | 100.0 | 100.0 | 13.6% |
| route75 · word · raw | 68 / 255 | 97 | 7.37 | 0.1279 | 55.7 | 79.4 | 30.9% |
| route75 · word · fitted | 68 / 255 | 98 | 6.33 | 0.1270 | 57.1 | 82.4 | 30.9% |
| route75 · segment · raw | 22 / 22 | 21 | 15.42 | 0.0676 | 100.0 | 95.5 | 13.6% |
| route75 · segment · fitted | 22 / 22 | 22 | 21.23 | 0.0636 | 100.0 | 100.0 | 13.6% |

## Earnings-22

24 clips · 644 words · 264.5 seconds.

| Policy | Edits | WER % | CER % | Passes | CPU s | Wall s | RTF | CPU % | p50 s | p95 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tiny | 131 | 20.34 | 12.46 | 24 | 51.9 | 92.4 | 0.349 | 56.2 | 3.64 | 7.62 |
| Minimum | 131 | 20.34 | 12.46 | 24 | 51.9 | 92.4 | 0.349 | 56.2 | 3.64 | 7.62 |
| Direct 25 | 121 | 18.79 | 12.00 | 24 | 73.4 | 133.5 | 0.505 | 55.0 | 5.17 | 10.76 |
| Direct 50 | 113 | 17.55 | 11.48 | 24 | 88.5 | 158.4 | 0.599 | 55.9 | 6.50 | 12.33 |
| Direct 75 | 98 | 15.22 | 9.82 | 24 | 102.1 | 178.1 | 0.673 | 57.3 | 7.19 | 12.57 |
| Parakeet | 90 | 13.98 | 9.11 | 24 | 117.5 | 202.2 | 0.765 | 58.1 | 7.82 | 14.45 |
| Duration 50 | 103 | 15.99 | 10.05 | 24 | 86.0 | 151.6 | 0.573 | 56.7 | 5.98 | 12.26 |
| Reserve half | 112 | 17.39 | 11.20 | 27 | 86.8 | 150.7 | 0.570 | 57.6 | 6.50 | 10.76 |
| Reserve all | 114 | 17.70 | 11.54 | 32 | 85.0 | 143.1 | 0.541 | 59.4 | 5.70 | 11.09 |
| Legacy trigger | 83 | 12.89 | 8.76 | 43 | 144.2 | 251.3 | 0.950 | 57.4 | 9.61 | 20.17 |
| Always pair | 90 | 13.98 | 9.25 | 48 | 169.4 | 294.6 | 1.114 | 57.5 | 11.44 | 20.17 |

| Model · unit · score | Errors / n | Flagged | ECE % | Brier | Precision % | Recall % | Top 10% recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| tiny · word · raw | 53 / 573 | 156 | 6.15 | 0.0739 | 27.6 | 81.1 | 54.7% |
| tiny · word · fitted | 53 / 573 | 192 | 10.96 | 0.0781 | 23.4 | 84.9 | 54.7% |
| tiny · segment · raw | 23 / 24 | 24 | 7.08 | 0.0440 | 95.8 | 100.0 | 13.0% |
| tiny · segment · fitted | 23 / 24 | 24 | 9.59 | 0.0611 | 95.8 | 100.0 | 13.0% |
| parakeet · word · raw | 67 / 649 | 82 | 4.55 | 0.0755 | 41.5 | 50.7 | 43.3% |
| parakeet · word · fitted | 67 / 649 | 61 | 4.14 | 0.0750 | 44.3 | 40.3 | 44.8% |
| parakeet · segment · raw | 22 / 24 | 23 | 10.23 | 0.0490 | 95.7 | 100.0 | 13.6% |
| parakeet · segment · fitted | 22 / 24 | 23 | 28.07 | 0.1220 | 95.7 | 100.0 | 13.6% |
| route75 · word · raw | 71 / 647 | 93 | 3.85 | 0.0759 | 43.0 | 56.3 | 46.5% |
| route75 · word · fitted | 71 / 647 | 77 | 3.30 | 0.0744 | 45.5 | 49.3 | 45.1% |
| route75 · segment · raw | 22 / 24 | 23 | 8.46 | 0.0427 | 95.7 | 100.0 | 13.6% |
| route75 · segment · fitted | 22 / 24 | 23 | 24.96 | 0.1099 | 95.7 | 100.0 | 13.6% |

## FLEURS · fr

30 previously unused test recordings. The English router is disabled. Language supplied to Whisper.

| Policy | Edits | WER % | CER % | Passes | CPU s | Wall s | RTF | CPU % | p50 s | p95 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tiny | 423 | 56.32 | 25.33 | 30 | 52.1 | 89.6 | 0.314 | 58.1 | 2.49 | 5.15 |
| Parakeet | 68 | 9.05 | 3.57 | 30 | 123.9 | 222.3 | 0.778 | 55.8 | 6.85 | 13.38 |
| Always pair | 71 | 9.45 | 3.79 | 60 | 176.0 | 311.9 | 1.092 | 56.4 | 9.53 | 18.47 |

## FLEURS · es

30 previously unused test recordings. The English router is disabled. Language supplied to Whisper.

| Policy | Edits | WER % | CER % | Passes | CPU s | Wall s | RTF | CPU % | p50 s | p95 s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tiny | 147 | 18.15 | 6.10 | 30 | 53.6 | 82.1 | 0.224 | 65.2 | 2.04 | 4.88 |
| Parakeet | 28 | 3.46 | 1.54 | 30 | 113.7 | 166.1 | 0.453 | 68.5 | 3.67 | 12.17 |
| Always pair | 35 | 4.32 | 1.75 | 60 | 167.3 | 248.2 | 0.677 | 67.4 | 6.52 | 16.80 |
