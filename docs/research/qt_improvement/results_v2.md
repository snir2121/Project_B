# Second version of our QT measurement: what changed and what it gave

**Date:** 2026-12-28. **For:** Yoav and Snir. This covers steps 1-4 of the [research plan](README.md).
Code: `src/longqt/`. Test: `tests/benchmark_public.py`. Public data was used for testing only.

## Main points

1. **Clear gain on flat and notched T waves and on long QT**, which were our weak spots. Small gain on normal ones.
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
- **Not better everywhere.** On LUDB with 12 leads, the high-confidence error went from 7.2 to 8.3 ms. On ECGDMMLD normal T with II+V5 it went from 8.8 to 9.3 ms.
- **Worst group:** 5 ECGs of one person with a flat T and QT of 460 ms or more, measured about 42 ms too short.
- LUDB and QTDB were already scored with version 1, so they are not fully blind.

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
