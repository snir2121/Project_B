# Second version of our QT measurement: what changed and what it gave

**Date:** 2026-12-28. **For:** Yoav and Snir. This covers steps 1-4 of the [research plan](README.md).
Code: `src/longqt/`. Test: `tests/benchmark_public.py`. Public data was used for testing only.

## Main points

1. **Clear gain on flat and notched T waves**, our weak spots, and a small gain on normal ones. On long QT it is **mixed**: better in the largest group (123 ECGs of 6 people), worse in the few LUDB and QTDB cases (14 people).
2. **Fewer leads work better**, and one or two leads can now get high confidence.
3. **Averaging the whole stable minute** makes Holter results more repeatable.
4. **The existing network did not help.** It measures long QT too short, so we left it out.
5. **Still weak:** very long QT is measured about 10 ms too short on average, and we have no real Long QT patients in any test.

## Results on the test halves

Average QT error in ms, 10-second ECGs at 128 Hz. "Version 1" is our previous code.
The method was fixed before these numbers were computed.

| Data (ECGs / people) | Leads | Amit | Version 1 | Version 2 | Version 2, high confidence |
|---|---|---|---|---|---|
| ECGRDVQ, normal T (2340 / 11) | 12 | 9.9 | 6.7 | **6.1** | 6.1 |
| ECGRDVQ, flat T (176 / 2) | 12 | 33.7 | 16.1 | **10.8** | 8.2 |
| ECGRDVQ, notched T (24 / 1) | 12 | 32.4 | 25.9 | **13.5** | 10.5 |
| ECGRDVQ, QT 460 ms or more (123 / 6) | 12 | 32.1 | 19.9 | **13.5** | 9.9 |
| ECGRDVQ, QT 460 ms or more (123 / 6) | II+V5 | 20.4 (78 measured) | 19.2 | **9.3** | 8.4 |
| ECGDMMLD, normal T (297 / 11) | 12 | 20.6 | 5.7 | **5.0** | 4.5 |
| ECGDMMLD, flat T (78 / 3) | 12 | 37.0 | 24.9 | **18.1** | 15.8 |
| LUDB (83 / 83) | 12 | 20.7 | 11.9 | **9.7** | 8.3 |
| LUDB (83 / 83) | II+V5 | 23.6 (77 measured) | 21.5 | **16.7** | 10.6 |
| LUDB (83 / 83) | II | 19.7 (63 measured) | 28.2 | 22.0 | 12.5 |
| QTDB (39 / 39) | 2 | 21.0 (30 measured) | 35.5 | 22.3 (37 measured) | 9.5 (20 ECGs) |

**Read these with care**
- **Few people.** The notched ECGs come from 3 people in total and the flat ones from 11 (design and test halves together). Many ECGs of one person are not independent tests.
- **Healthy volunteers on drugs**, not Long QT patients.
- **Not better everywhere.** QT of 460 ms or more got worse in LUDB (3 people, 31.0 to 38.9 ms) and QTDB (11 people, 13.0 to 16.9 ms). All groups that got worse are marked in the full table below.
- **High confidence on LUDB went from 7.2 to 8.3 ms.** On the 72 ECGs that both versions trust, it is 7.2 and 7.4 ms. Most of the rise comes from 4 ECGs that became high confidence, with an average error of 25 ms (one is 56 ms). Version 1 doubted them because odd and even beats gave different answers. Now the answers agree, but agreeing is not the same as being right. The doctors' own leads differ by 72-100 ms in these 4.
- **Worst group:** 5 ECGs of one person with a flat T and QT of 460 ms or more, measured about 42 ms too short.
- LUDB and QTDB were already scored with version 1, so they are not fully blind. We have now also looked at single LUDB test ECGs, so a next version needs a new test set.

## Full table

Average error in ms. V1 and V2 are our two versions. In brackets: how many ECGs were measured, if not all, or how many got high confidence. ▲ = V2 is worse than V1 over all ECGs.

| Data | T wave | Leads | ECGs / people | Amit | V1 all | V1 high | V2 all | V2 high | V2 all, within 20 ms |
|---|---|---|---|---|---|---|---|---|---|
| LUDB | all | 12 | 83 / 83 | 20.7 | 11.9 | 7.2 (73) | 9.7 | 8.3 (76) | 87% |
| LUDB | all | II+V5 | 83 / 83 | 23.6 (77) | 21.5 | 15.2 (66) | 16.7 | 10.6 (64) | 73% |
| LUDB | all | II | 83 / 83 | 19.7 (63) | 28.2 (81) | none | 22.0 (82) | 12.5 (60) | 72% |
| LUDB | QT ≥ 460 ms | 12 | 3 / 3 | 15.7 | 31.0 | 12.1 (1) | 38.9 ▲ | 40.8 (2) | 0% |
| LUDB | QT ≥ 460 ms | II+V5 | 3 / 3 | 36.7 (2) | 58.6 | none | 79.0 ▲ | 71.7 (1) | 0% |
| LUDB | QT ≥ 460 ms | II | 3 / 3 | 42.0 (1) | 83.9 | none | 60.7 | 68.4 (1) | 0% |
| QTDB | all | 2 | 39 / 39 | 21.0 (30) | 35.5 (38) | 22.2 (25) | 22.3 (37) | 9.5 (20) | 76% |
| QTDB | all | 1 | 39 / 39 | 21.9 (24) | 36.3 (38) | none | 30.2 | 13.5 (28) | 64% |
| QTDB | QT ≥ 460 ms | 2 | 11 / 11 | 23.4 (8) | 13.0 | 9.7 (7) | 16.9 ▲ | 11.4 (5) | 64% |
| QTDB | QT ≥ 460 ms | 1 | 11 / 11 | 27.9 (6) | 20.6 (10) | none | 26.1 ▲ | 16.5 (6) | 64% |
| ECGRDVQ | normal | 12 | 2340 / 11 | 9.9 | 6.7 | 6.7 (2324) | 6.1 | 6.1 (2322) | 100% |
| ECGRDVQ | normal | II+V5 | 2340 / 11 | 13.8 (2255) | 6.2 | 6.2 (2281) | 5.5 | 5.4 (2295) | 100% |
| ECGRDVQ | normal | II | 2340 / 11 | 10.2 (1841) | 8.3 | none | 7.9 | 7.6 (2268) | 98% |
| ECGRDVQ | flat | 12 | 176 / 2 | 33.7 | 16.1 | 12.3 (141) | 10.8 | 8.2 (150) | 81% |
| ECGRDVQ | flat | II+V5 | 176 / 2 | 23.8 (122) | 11.8 | 9.6 (124) | 6.8 (172) | 5.5 (122) | 92% |
| ECGRDVQ | flat | II | 176 / 2 | 32.6 (21) | 16.2 (175) | none | 17.7 (174) ▲ | 9.7 (62) | 76% |
| ECGRDVQ | notched | 12 | 24 / 1 | 32.4 | 25.9 | 20.2 (14) | 13.5 | 10.5 (15) | 79% |
| ECGRDVQ | notched | II+V5 | 24 / 1 | 6.6 (1) | 40.1 | 20.3 (12) | 11.7 | 10.4 (13) | 92% |
| ECGRDVQ | notched | II | 24 / 1 | none | 47.6 | none | 16.3 | 10.1 (6) | 88% |
| ECGRDVQ | QT ≥ 460 ms | 12 | 123 / 6 | 32.1 | 19.9 | 14.2 (94) | 13.5 | 9.9 (90) | 74% |
| ECGRDVQ | QT ≥ 460 ms | II+V5 | 123 / 6 | 20.4 (78) | 19.2 | 13.6 (71) | 9.3 (120) | 8.4 (68) | 88% |
| ECGRDVQ | QT ≥ 460 ms | II | 123 / 6 | 15.6 (51) | 27.0 (122) | none | 19.4 (121) | 11.6 (63) | 73% |
| ECGDMMLD | normal | 12 | 297 / 11 | 20.6 (296) | 5.7 | 5.7 (296) | 5.0 | 4.5 (296) | 99% |
| ECGDMMLD | normal | II+V5 | 297 / 11 | 20.7 (289) | 8.8 | 8.4 (295) | 9.3 ▲ | 9.3 (296) | 94% |
| ECGDMMLD | normal | II | 297 / 11 | 18.1 (254) | 9.5 | none | 8.8 | 8.8 (295) | 95% |
| ECGDMMLD | flat | 12 | 78 / 3 | 37.0 | 24.9 | 22.0 (73) | 18.1 | 15.8 (73) | 76% |
| ECGDMMLD | flat | II+V5 | 78 / 3 | 26.7 (54) | 28.0 | 24.1 (68) | 20.5 | 17.9 (66) | 56% |
| ECGDMMLD | flat | II | 78 / 3 | 14.6 (24) | 26.4 (77) | none | 18.0 (77) | 14.6 (61) | 69% |
| ECGDMMLD | QT ≥ 460 ms | 12 | 5 / 1 | 56.2 | 43.5 | 39.8 (2) | 42.0 | 37.6 (3) | 0% |
| ECGDMMLD | QT ≥ 460 ms | II+V5 | 5 / 1 | 17.2 (3) | 37.6 | none | 22.9 | 37.1 (1) | 40% |
| ECGDMMLD | QT ≥ 460 ms | II | 5 / 1 | 18.3 (1) | 50.0 | none | 35.4 | 37.9 (1) | 20% |

## What we changed

| Change | Why |
|---|---|
| T end uses the tangent plus 30% of the wave's width, averaged with the old rule | The old rule ended wide, flat and notched T waves too early |
| Each lead can offer several T ends, and the leads vote. Bigger T waves count more | One lead's mistake no longer decides, also with 1-3 leads |
| The leads' main combined signal votes too | Helps when single leads are noisy |
| Search stops before the next P wave, and an end at that limit counts less | The P wave was sometimes taken as the T wave |
| A separate later bump (U wave) is only an alternative | It was sometimes taken as the T end |
| T waves under 50 uV are ignored when 3 bigger ones exist | Published rule (Hermans 2017) |
| Low confidence when two T ends are almost equally likely | Catches doubtful cases |
| New notch detector: a second bump of 2% or more, in both odd and even beats | Version 1 found none of the 17 real notched ECGs in the design half. Now 76%, with 0% of normal and 35% of flat ones flagged |
| Beats are aligned to about 1 ms before averaging | The 128 Hz samples are 8 ms apart |
| All normal beats of the stable minute are averaged | See the next table |

## Averaging the whole minute (Rambam Holters)

464 stable minutes from 17 people, not Long QT. Half the beats with 12 leads served as the reference, and the other half was the test.
This shows how **repeatable** the result is, not whether it is medically right.

| Leads | Errors over 20 ms, about 10 beats | Errors over 20 ms, about 35 beats |
|---|---|---|
| 12 | 2.2% | 0.6% |
| II, V2, V5 | 4.1% | 2.2% |
| II, V5 | 5.2% | 3.4% |
| II | 7.8% | 5.6% |

- QTc did not shift compared with version 1 (middle difference -0.3 ms).
- Each 10-second window now reports the minute that ends with it, so neighboring windows share beats.
- Six full Holters took 3-8 minutes each on our PC. The goal is 10.

## What we tried and left out

- **openecg network as a second opinion.** On the design half it measured flat, notched and long QT 23-37 ms too short. Requiring agreement within 20 ms would have removed 124 of 158 good long-QT results. On single-lead Holter it removed few real errors.
- **QTNet** was not tested: only its weights are public, without code.
- **"Last T end supported by 3 other leads"** and **longest lead**: both had larger errors than the median of the leads in every group.
- **Cleaning with similar beats (SVD)**: not tested, since averaging the minute already gives the gain.
- **Threshold T end**: a simple version was unusable, because the baseline after the T wave is often not flat. The plain tangent QT is saved for comparison.

## Next

1. Ask Miri which T end she uses (tangent or threshold) and compare on her recordings.
2. Mark Rambam beats by hand and let Miri check them. Real Long QT patients are the test that matters.
3. Compare each window's QTc with other windows at a similar heart rate, to catch rare large errors.
4. Type classifier (T18). The notch flag, T height and T width are now available as inputs.
