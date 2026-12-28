# Third version of our QT measurement: what changed and what it gave

**Date:** 2026-12-28. **For:** Yoav and Snir. Follows [results_v2.md](results_v2.md). **Replaced by [version 4](results_v4.md)**, which uses this method as one of three.
Goal: fix the groups where version 2 was worse than version 1, and make the confidence check better.
Code: `vote_on_flanks` in `src/longqt/t_end.py`; the full version 3 file is on the external drive (`projectB_data/method_versions`). Test: `tests/benchmark_public.py`. Public data was used for testing only.

## Main points

1. **With one or two leads, version 3 is better than version 2** on two databases that no version was scored on before (PTB and ISP): 3 to 7 ms less error on average.
2. **With 12 leads it is about the same as version 2.** On PTB, version 1 is still better than version 3 by 2.0 ms.
3. **The goal was not fully reached.** None of the six groups where version 1 won is now better than version 1. Three came closer and three got worse.
4. **The confidence check is stricter.** Fewer ECGs pass and those that pass have fewer large errors. With few leads it also picks better than version 2. With 12 leads most of the gain comes only from rejecting more.
5. **Flat, notched and long QT ECGs in the drug studies got worse than in version 2.** With 12 leads the loss is small (flat 10.8 to 11.5 and 18.1 to 20.1 ms, notched 13.5 to 16.0 ms, QT of 460 ms or more 13.5 to 14.4 ms). With one or two leads it is larger (notched, II+V5: 11.7 to 22.8 ms).

## The groups where version 1 was better

Average error in ms on the test halves.

| Group | ECGs / people | V1 | V2 | V3 | V3 gives high confidence to |
|---|---|---|---|---|---|
| LUDB, QT ≥ 460 ms, 12 leads | 3 / 3 | **31.0** | 38.9 | 56.3 | 0 of 3 (V2: 2) |
| LUDB, QT ≥ 460 ms, II+V5 | 3 / 3 | **58.6** | 79.0 | 94.7 | 0 of 3 (V2: 1) |
| QTDB, QT ≥ 460 ms, 2 leads | 11 / 11 | **13.0** | 16.9 | 17.9 | 5 of 11 |
| QTDB, QT ≥ 460 ms, lead II | 11 / 11 | **20.6** (10 measured) | 26.1 | 24.4 | 6 of 11 |
| ECGRDVQ, flat T, lead II | 176 / 2 | **16.2** (175 measured) | 17.7 (174 measured) | 17.3 | 66 of 176 |
| ECGDMMLD, normal T, II+V5 | 297 / 11 | **8.8** | 9.3 | 8.9 | 291 of 297 |
| LUDB, 12 leads, high confidence only | 83 / 83 | 7.2 (73 ECGs) | 8.3 (76) | **6.8** (63) | |

- The three LUDB ECGs are still measured wrong, but they are now all marked low confidence, so they no longer enter the summary.
- The last row is lower mainly because 10 fewer ECGs pass. For the same number of ECGs as version 1 (73), version 3 gives 7.1 ms, and errors above 20 ms are 5.5% against 4.1%.

## Is the difference real?

Average change in error in ms, with the range that holds in 95% of random redraws of the people. A negative number means version 3 is better. **Bold**: the range does not include 0.

| Data | Leads | V3 against V1 | V3 against V2 |
|---|---|---|---|
| PTB (not scored before) | 12 | **+2.0 (+0.3 to +3.7)** | +0.7 (-0.2 to +1.8) |
| PTB | II+V5 | -3.4 (-8.5 to +1.1) | -2.7 (-5.7 to 0.0) |
| PTB | II | **-5.4 (-11.6 to -0.2)** | **-5.5 (-8.3 to -3.0)** |
| ISP (not scored before) | 12 | -2.2 (-5.1 to +0.1) | **-1.0 (-1.8 to -0.2)** |
| ISP | II+V5 | **-3.4 (-6.2 to -0.7)** | **-4.8 (-7.7 to -2.1)** |
| ISP | II | -2.8 (-7.3 to +1.3) | **-6.8 (-12.0 to -2.3)** |
| LUDB | 12 | -2.0 (-7.7 to +1.8) | +0.2 (-0.8 to +1.6) |
| LUDB | II | **-10.7 (-21.4 to -1.9)** | -3.9 (-10.2 to +1.7) |
| QTDB | 2 | **-14.4 (-31.3 to -0.2)** | -1.4 (-9.0 to +5.3) |
| ECGRDVQ | 12 | **-1.0 (-1.7 to -0.2)** | 0.0 (-0.1 to +0.2) |
| ECGDMMLD | 12 | **-1.9 (-3.4 to -0.2)** | +0.1 (-1.1 to +0.9) |

This uses only the ECGs that both versions could measure.

## The confidence check at equal coverage

A stricter check always looks better, so here version 3 accepts as many ECGs as the older version did. Share of accepted ECGs with an error above 30 ms:

| Data | Leads | V1 | V3, same share as V1 | V2 | V3, same share as V2 |
|---|---|---|---|---|---|
| PTB | 12 | **6.4%** | 7.9% | **6.6%** | 8.2% |
| PTB | II+V5 | **8.6%** | 9.8% | 12.1% | **5.7%** |
| PTB | II | none | | 15.9% | **11.5%** |
| ISP | 12 | 2.3% | 2.3% | 3.8% | **3.3%** |
| ISP | II+V5 | 5.7% | **2.5%** | 7.5% | **2.5%** |
| ISP | II | none | | 6.2% | **3.4%** |
| LUDB | 12 | **2.7%** | 4.1% | 5.3% | **3.9%** |

## On our Holters

500 stable minutes of 17 people, even beats against odd beats (repeatability, not accuracy):

| Leads | V2, high confidence: error / above 20 ms | V3, high confidence |
|---|---|---|
| 12 | 2.2 ms / 0.4% | 1.9 ms / 0.0% |
| II+V5 | 4.1 ms / 0.5% | 4.0 ms / 0.8% |
| II | 5.9 ms / 3.9% | 5.4 ms / 2.5% |

- QT values stay the same: the median change is 0 ms, and 2% of the minutes change by more than 20 ms.
- High-confidence minutes go from 94% to 88%. Most of the loss is one person with leads that disagree and a low T wave (97% to 23%).
- One full Holter takes about 2.5 minutes, with the same median QTc (396.7 and 396.6 ms).

## What changed in the method

- **Choosing the T end:** every flank that returns to the baseline is now a candidate, not only those after a clear peak. High flanks that end near the baseline at a plausible time get more weight.
- **T waves that cross the baseline** are followed to the end of the whole wave.
- **50/60 Hz hum** is removed, only in leads where it is clearly there. Noisy leads get a smaller vote.
- **Bumps and shoulders:** when the T wave has one, the end is placed with a lower reference level.
- **Confidence:** eight signs of trouble give points by size, and the points are added up. Signs: odd and even beats differ, a second possible end, leads disagree, sensitive to smoothing, methods disagree, low T wave, very short QT, many leads dropped.

## Limits

- **All our test halves are now used.** The design halves showed a gain with 12 leads that did not hold on PTB. The next change needs a new, unseen test set.
- **Very few long QT and notched ECGs** (24 notched, all of one person), and no confirmed Long QT patients.
- **PTB** has many heart-attack patients, and its reference is lead II, where up to 15 people's marks differ by 13-32 ms. On all PTB test ECGs, the root-mean-square error of version 3 is 24.0 ms with 12 leads and 35.0 ms with lead II.
- **ISP** doctors mark the T end about 27 ms later than the other databases (seen on the design half), so 27 ms was subtracted. Some of its ECGs share a record number, so the number of people is a minimum.

## Full table

Average error in ms on the test halves. In brackets: how many ECGs were measured, if not all, or how many got high confidence.
▲ = version 3 is worse than version 1. △ = version 3 is worse than version 2.

| Data | T wave / QT | Leads | ECGs / people | Amit | V1 | V2 | V3 | V1 high | V2 high | V3 high |
|---|---|---|---|---|---|---|---|---|---|---|
| PTB | all | 12 | 245 / 130 | 20.7 (241) | 13.3 | 14.6 | 15.3 ▲ △ | 9.8 (202) | 10.8 (196) | 8.4 (153) |
| PTB | all | II+V5 | 245 / 130 | 26.5 (188) | 20.9 | 20.2 | 17.6 | 12.7 (163) | 14.5 (141) | 9.5 (108) |
| PTB | all | II | 245 / 130 | 23.7 (101) | 25.9 (233) | 26.7 (242) | 21.8 | none | 18.3 (157) | 11.2 (102) |
| PTB | QT ≥ 460 ms | 12 | 6 / 6 | 26.3 | 16.4 | 29.0 | 28.8 ▲ | 14.2 (4) | 15.1 (3) | 13.8 (3) |
| PTB | QT ≥ 460 ms | II+V5 | 6 / 6 | 31.4 | 30.4 | 22.9 | 16.1 | 35.3 (3) | 16.8 (2) | 16.3 (1) |
| PTB | QT ≥ 460 ms | II | 6 / 6 | 41.3 (3) | 46.1 | 62.1 | 58.7 ▲ | none | 44.9 (3) | none |
| ISP | all | 12 | 202 / 173+ | 19.7 (199) | 13.3 | 12.1 | 11.1 | 9.9 (175) | 11.0 (184) | 10.2 (171) |
| ISP | all | II+V5 | 202 / 173+ | 19.4 (162) | 16.7 | 18.1 | 13.4 | 11.7 (157) | 13.2 (160) | 10.1 (150) |
| ISP | all | II | 202 / 173+ | 16.6 (121) | 17.8 (199) | 21.6 (199) | 14.8 (201) | none | 13.2 (146) | 11.1 (130) |
| LUDB | all | 12 | 83 / 83 | 20.7 | 11.9 | 9.7 | 9.9 △ | 7.2 (73) | 8.3 (76) | 6.8 (63) |
| LUDB | all | II+V5 | 83 / 83 | 23.6 (77) | 21.5 | 16.7 | 15.6 | 15.2 (66) | 10.6 (64) | 9.5 (49) |
| LUDB | all | II | 83 / 83 | 19.7 (63) | 28.2 (81) | 22.0 (82) | 18.2 (82) | none | 12.5 (60) | 8.7 (42) |
| LUDB | QT ≥ 460 ms | 12 | 3 / 3 | 15.7 | 31.0 | 38.9 | 56.3 ▲ △ | 12.1 (1) | 40.8 (2) | none |
| LUDB | QT ≥ 460 ms | II+V5 | 3 / 3 | 36.7 (2) | 58.6 | 79.0 | 94.7 ▲ △ | none | 71.7 (1) | none |
| LUDB | QT ≥ 460 ms | II | 3 / 3 | 42.0 (1) | 83.9 | 60.7 | 46.8 | none | 68.4 (1) | none |
| QTDB | all | 2 | 39 / 39 | 21.0 (30) | 35.5 (38) | 22.3 (37) | 21.0 (38) | 22.2 (25) | 9.5 (20) | 9.2 (22) |
| QTDB | all | II | 39 / 39 | 21.9 (24) | 36.3 (38) | 30.2 | 26.4 | none | 13.5 (28) | 10.3 (26) |
| QTDB | QT ≥ 460 ms | 2 | 11 / 11 | 23.4 (8) | 13.0 | 16.9 | 17.9 ▲ △ | 9.7 (7) | 11.4 (5) | 11.4 (5) |
| QTDB | QT ≥ 460 ms | II | 11 / 11 | 27.9 (6) | 20.6 (10) | 26.1 | 24.4 ▲ | none | 16.5 (6) | 16.5 (6) |
| ECGRDVQ | normal | 12 | 2340 / 11 | 9.9 | 6.7 | 6.1 | 6.1 | 6.7 (2324) | 6.1 (2322) | 6.1 (2308) |
| ECGRDVQ | normal | II+V5 | 2340 / 11 | 13.8 (2255) | 6.2 | 5.5 | 5.5 | 6.2 (2281) | 5.4 (2295) | 5.4 (2286) |
| ECGRDVQ | normal | II | 2340 / 11 | 10.2 (1841) | 8.3 | 7.9 | 7.8 | none | 7.6 (2268) | 7.6 (2226) |
| ECGRDVQ | flat | 12 | 176 / 2 | 33.7 | 16.1 | 10.8 | 11.5 △ | 12.3 (141) | 8.2 (150) | 5.6 (112) |
| ECGRDVQ | flat | II+V5 | 176 / 2 | 23.8 (122) | 11.8 | 6.8 (172) | 8.5 △ | 9.6 (124) | 5.5 (122) | 5.9 (89) |
| ECGRDVQ | flat | II | 176 / 2 | 32.6 (21) | 16.2 (175) | 17.7 (174) | 17.3 ▲ | none | 9.7 (62) | 6.5 (67) |
| ECGRDVQ | notched | 12 | 24 / 1 | 32.4 | 25.9 | 13.5 | 16.0 △ | 20.2 (14) | 10.5 (15) | 10.0 (12) |
| ECGRDVQ | notched | II+V5 | 24 / 1 | 6.6 (1) | 40.1 | 11.7 | 22.8 △ | 20.3 (12) | 10.4 (13) | 9.4 (7) |
| ECGRDVQ | notched | II | 24 / 1 | none | 47.6 | 16.3 | 45.0 △ | none | 10.1 (6) | 8.8 (6) |
| ECGRDVQ | QT ≥ 460 ms | 12 | 123 / 6 | 32.1 | 19.9 | 13.5 | 14.4 △ | 14.2 (94) | 9.9 (90) | 6.5 (70) |
| ECGRDVQ | QT ≥ 460 ms | II+V5 | 123 / 6 | 20.4 (78) | 19.2 | 9.3 (120) | 11.3 △ | 13.6 (71) | 8.4 (68) | 6.2 (57) |
| ECGRDVQ | QT ≥ 460 ms | II | 123 / 6 | 15.6 (51) | 27.0 (122) | 19.4 (121) | 26.7 △ | none | 11.6 (63) | 9.4 (51) |
| ECGDMMLD | normal | 12 | 297 / 11 | 20.6 (296) | 5.7 | 5.0 | 4.6 | 5.7 (296) | 4.5 (296) | 4.6 (297) |
| ECGDMMLD | normal | II+V5 | 297 / 11 | 20.7 (289) | 8.8 | 9.3 | 8.9 ▲ | 8.4 (295) | 9.3 (296) | 8.9 (292) |
| ECGDMMLD | normal | II | 297 / 11 | 18.1 (254) | 9.5 | 8.8 | 8.5 | none | 8.8 (295) | 7.8 (287) |
| ECGDMMLD | flat | 12 | 78 / 3 | 37.0 | 24.9 | 18.1 | 20.1 △ | 22.0 (73) | 15.8 (73) | 15.4 (60) |
| ECGDMMLD | flat | II+V5 | 78 / 3 | 26.7 (54) | 28.0 | 20.5 | 23.4 △ | 24.1 (68) | 17.9 (66) | 23.5 (35) |
| ECGDMMLD | flat | II | 78 / 3 | 14.6 (24) | 26.4 (77) | 18.0 (77) | 21.4 △ | none | 14.6 (61) | 18.4 (32) |
| ECGDMMLD | QT ≥ 460 ms | 12 | 5 / 1 | 56.2 | 43.5 | 42.0 | 43.7 ▲ △ | 39.8 (2) | 37.6 (3) | none |
| ECGDMMLD | QT ≥ 460 ms | II+V5 | 5 / 1 | 17.2 (3) | 37.6 | 22.9 | 26.8 △ | none | 37.1 (1) | none |
| ECGDMMLD | QT ≥ 460 ms | II | 5 / 1 | 18.3 (1) | 50.0 | 35.4 | 38.9 △ | none | 37.9 (1) | none |
