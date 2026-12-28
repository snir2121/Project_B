# Version 4 of our QT measurement: the best parts of versions 1-3, with Miri's rules

**Date:** 2026-12-28. **For:** Yoav and Snir. Follows [results_v3.md](results_v3.md).
Code: `src/longqt/delineation.py` and `src/longqt/t_end.py`. Test: `tests/benchmark_public.py`.

**These are development results, not a final score.** All public ECGs had already been used, and the combination was chosen by looking at both halves. The accuracy to report must come from new data.

## Main points

1. **Use version 4 with 12 leads.** Its average error is lower than version 2's in all five databases, by 0.1 to 1.3 ms. For three of them this may be chance.
2. **With one or two leads, version 3 is often better.** Our Holters have 12 leads, so this matters only when most leads are bad.
3. **Long QT detection is not at our target yet.** With QTc above 460 ms as the limit, version 4 finds 80% of the long-QT ECGs and is right on 97% of the others. The target is 90% for both. See "Detecting long QT".
4. **High confidence is not a neutral filter.** It accepts 89% of the ECGs with a normal QTc and only 58% of those with a long QTc. The Holter summary now shows both medians and warns when they differ.
5. **Seven bugs were fixed** in this version. See "Bugs fixed".

## How it works

- **One prepared beat, three ways to find the T end** (`t_end.py`). They are the methods of versions 1, 2 and 3.
- **Version 2's answer is used**, because it places the end best on flat and notched T waves. If it is more than 30 ms from the middle one of the three answers, that middle answer is used instead: version 2 probably followed the wrong wave. Limits of 20 and 40 ms gave almost the same results.
- **Miri: avoid leads with a negative T wave.** They are left out of the QT when enough other leads remain (3 of 12, or 1 of 2). The viewer shows them as "Excluded". Before the bug fixes, this alone lowered version 2's error on PTB from 15.0 and 14.6 ms to 14.7 and 13.8 ms (halves A and B, 12 leads).
- **Miri: a wave that starts after the return to baseline is a U wave.** Version 2 already worked this way, and there is now a test for it. Two stricter versions of the rule did not help, so they were not used. A later wave of similar size can still be counted by mistake, so the window then gets low confidence (`large_second_wave`).
- **Miri: measure from 55 bpm.** This was 50.
- **Pacemaker spike:** a bump under 17 ms wide in all leads, followed by a QRS of 100 ms or more. QT now starts after it. A bump of 17-30 ms may be a spike or part of the QRS, so QT is not changed. Both cases get low confidence, because a paced QRS is wide and the 440/460 ms limits do not apply.
- **Not checked yet:** whether our T end is as late as Miri's return to baseline. This needs beats marked by her.

## Bugs fixed

The first was found while looking at large errors, the others in a review of the code. Each has an automatic test, except the ISP IDs, which are checked when the data is loaded.

| Bug | Effect | Now |
|---|---|---|
| QT started at the pacemaker spike | Errors of +40 to +70 ms in paced ECGs | QT starts after the spike, low confidence |
| The 55-120 bpm limit was checked on 10 s, but QTc uses the RR of the whole minute | 16 of 2,938 measured windows in one Holter were outside the limit | Both are checked |
| The baseline was drawn to where the next beat *should* be, not to where it was | Up to a few ms when the heart rate varies | The real next beat is used |
| At 100 bpm or more, the end of a long T wave was cut off by the next P wave | On synthetic beats, QT up to 17 ms too short with high confidence | Mostly fixed: up to 7 ms in most cases, 11 ms in the worst |
| At 100 bpm or more, a late T wave was taken for the next P wave | A long QT gave no result at all | It is measured, with low confidence (`t_wave_meets_p_wave`) |
| Exactly 120 bpm was missing from the heart-rate table, and 56 ISP ECGs shared an ID with another person | Small | Fixed |

**What changed after the pacemaker fix.** The other fixes together are a correction, not a clear gain in accuracy:

- **Our Holters, 12 leads:** the difference between odd and even beats fell from 2.1 to 1.8 ms, at high confidence.
- **Long QT ECGs (QTc of 460 ms or more), 12 leads:** the average error fell from 14.8 to 13.7 ms.
- **Worse:** with lead II only, the error rose from 23.8 to 26.5 ms on PTB and from 21.1 to 23.6 ms on LUDB. Most of it comes from using the real next beat. We do not know why, and kept the change because it helps on our Holters.
- **Worse:** high-confidence errors above 30 ms went from 23 to 30, of about 2,850 ECGs with 12 leads.

## Detecting long QT

Doctors' QTc above 460 ms against our QTc above 460 ms, 12 leads, 464 long-QT ECGs of 2,847. The sex is not used here.

| | Found (sensitivity) | Right on the others (specificity) |
|---|---|---|
| V1 | 69% | 97% |
| V2 | 78% | 97% |
| V3 | 77% | 97% |
| **V4** | **80%** (69 to 88%) | **97%** (96 to 97%) |
| V4 without the borderline ECGs (doctors' QTc 450-470) | 87% | 98% |
| Target | 90% | 90% |

- **Most misses are close:** 60 of the 92 missed ECGs are less than 10 ms under the limit. The cause is that we measure long QT about 8 ms too short on average, mostly when the T wave is small.
- **By database:** ECGRDVQ 91%, LUDB and PTB 75%, ISP 69%, ECGDMMLD 56%. The last one has mostly flat T waves.
- **Lowering the limit is not a fix we can claim.** In the review, a limit of 450 ms gave about 93% for both, but it was picked after seeing the same data.
- **These are single ECGs of 10-15 s from people not known to have Long QT syndrome.** A Holter has hundreds of windows per person, so the result per patient may be different. Only labelled patients can show it.
- **Example of the filter problem:** one volunteer has a median QTc of 478 ms by the doctors. Version 4 gives 468 ms on all ECGs, but 436 ms on the high-confidence ones.

## Independent review

A separate AI agent got the results of the four versions without their names or our opinions.

- **It chose version 4 for 12 leads, provisionally:** clearly over version 1, probably over version 2, and only slightly over version 3. For one or two leads it preferred version 3.
- **Closest to our Holters:** PTB for the signal, QTDB for the recording type, and ECGRDVQ for long QT. None is a real substitute.
- **LUDB heights cannot be trusted:** every lead is scaled to 1 mV, so our small-T rules do not work normally there.
- The review was done before the last bug fixes.

## Which version is best in the table?

Number of lines in the full table below where each version has the lowest error.

| Leads | Lines | V1 | V2 | V3 | V4 | Ties |
|---|---|---|---|---|---|---|
| 12 | 22 | 2 | 1 | 4 | **12** | 3 |
| II+V5 (or 2) | 26 | 4 | 5 | **9** | 6 | 2 |
| II | 26 | 6 | 3 | **8** | 7 | 2 |

Many lines have few people, so this is only a rough picture.

## Is the difference real?

12 leads, average change in error in ms, both halves together. A negative number means version 4 is better. In brackets: the range that holds in 95% of random redraws of the people. **Bold**: the range does not include 0. The ranges are too optimistic, because the same ECGs were used to choose the combination. Versions 1-3 are as they were, without the bug fixes.

| Data | Against V1 | Against V2 | Against V3 |
|---|---|---|---|
| PTB | -0.7 (-2.3 to +0.7) | **-1.1 (-2.1 to -0.2)** | **-1.3 (-2.3 to -0.4)** |
| ISP | -1.3 (-3.5 to +0.6) | -0.2 (-1.3 to +0.8) | **+1.2 (+0.4 to +2.0)** |
| LUDB | -1.5 (-4.9 to +1.2) | -1.3 (-3.2 to +0.5) | -0.3 (-1.9 to +1.1) |
| ECGRDVQ | **-2.4 (-3.6 to -1.0)** | -0.1 (-0.7 to +0.4) | -0.2 (-0.8 to +0.4) |
| ECGDMMLD | **-1.8 (-3.3 to -0.6)** | **-0.8 (-1.3 to -0.2)** | -0.9 (-1.6 to 0.0) |

## High confidence, 12 leads

Share of ECGs accepted / average error in ms / share of accepted ECGs with an error above 30 ms. Both halves together.

| Data | V1 | V2 | V3 | V4 |
|---|---|---|---|---|
| PTB | 83% / 10.2 / 6.6% | 82% / 11.2 / 6.7% | 68% / 9.3 / 3.0% | 63% / 9.0 / 2.3% |
| ISP | 89% / 10.6 / 3.9% | 91% / 10.8 / 3.5% | 88% / 9.8 / 2.2% | 85% / 10.5 / 3.5% |
| LUDB | 87% / 8.1 / 4.8% | 89% / 8.8 / 5.3% | 76% / 7.5 / 3.9% | 75% / 7.1 / 4.0% |
| ECGRDVQ | 93% / 8.4 / 2.7% | 92% / 6.3 / 0.7% | 85% / 5.5 / 0.0% | 86% / 5.9 / 0.1% |
| ECGDMMLD | 99% / 7.8 / 2.7% | 99% / 6.7 / 1.2% | 96% / 6.4 / 0.8% | 95% / 5.4 / 0.6% |

Part of the lower error comes from accepting fewer ECGs.

## On our Holters

500 stable minutes of 17 people, even beats against odd beats, high confidence only (repeatability, not accuracy):

| Leads | V2: error / above 20 ms | V4 |
|---|---|---|
| 12 | 2.2 ms / 0.4% | 1.8 ms / 0.2% |
| II+V5 | 4.1 ms / 0.5% | 3.7 ms / 0.0% |
| II | 5.9 ms / 3.9% | 6.2 ms / 2.8% |

- High-confidence minutes go from 94% to 85%. Most of the loss is in four people, whose leads disagree or whose T wave is low.
- The median QT change is +1.4 ms, but in one person QTc goes from 449 to 471 ms, mostly because the leads with a positive T wave are longer. Only 23% of this person's minutes have high confidence. **A good case to show Miri.**
- The pacemaker rule flagged 1 of the 500 minutes. We did not check whether that person has a pacemaker.
- The two new low-confidence signs, `large_second_wave` and `t_wave_meets_p_wave`, did not appear in these 500 minutes.
- A full Holter takes about 4 minutes (2.1 with version 2). In the one we ran, the median QTc is 399.5 ms and there were no warnings.

## Where the large errors come from

Before the pacemaker fix, 69 of 2,845 ECGs (2.4%) had an error above 30 ms in all four versions with 12 leads.

| Group | ECGs | What is in the data |
|---|---|---|
| Drug studies, flat T | 26 | 7 people, almost all ECGs on QT-prolonging drugs, mostly dofetilide. The T wave fades out slowly, and we usually stop too early. |
| PTB | 22 | 17 are heart-attack patients. None of the 78 ECGs of healthy people were missed. |
| LUDB | 10 | 4 have a pacemaker (now fixed or marked low confidence). |
| ISP | 10 | Mixed. In at least one, the doctors' T end is at the top of the T wave. |
| Drug studies, normal T | 1 | |

- **A small T wave is the common factor:** 9% of ECGs with a T wave under 0.1 mV are missed, and 1% of those above 0.3 mV.
- **The flat T waves matter most for us**, because Long QT patients can have them too, and there we measure QT too short.
- **Effect of the pacemaker fix**, 12 leads, error before and after: LUDB 8 (+48 to +6 ms), 34 (+68 to +14), 104 (+42 to -12), PTB s0256 (+38 to -13), s0257 (+52 to 0), s0341 (+53 to -21). ISP 347 got worse (+12 to -31), and so did QTDB sel104 with 2 leads (+21 to -51); there the reference seems to start at the spike. LUDB 111 is unchanged (+52) but now has low confidence. No ECG without the spike sign changed.
- **Version 4, all ECGs, 12 leads:** the pacemaker fix lowered the errors above 30 ms from 114 to 109, and those with high confidence from 28 to 23. After all the bug fixes they are 109 and 30.

## Full table

Average error in ms. A and B are the two halves of the people (A was the design half and B the test half for versions 1-3).
In brackets: how many ECGs were measured, if not all. ECGRDVQ normal: a random 500 ECGs, plus those with QT of 460 ms or more.
▲ = version 4 is worse than version 1. △ = version 4 is worse than version 2.

| Data | T wave / QT | Leads | Half | ECGs / people | V1 | V2 | V3 | V4 |
|---|---|---|---|---|---|---|---|---|
| PTB | all | 12 | A | 249 / 131 | 14.6 (247) | 13.9 (247) | 13.6 (247) | 13.1 (247) |
| PTB | all | 12 | B | 245 / 130 | 13.3 | 14.6 | 15.3 | 13.3 |
| ISP | all | 12 | A | 205 / 205 | 13.0 | 12.1 (204) | 10.3 (204) | 11.5 |
| ISP | all | 12 | B | 202 / 202 | 13.3 | 12.1 | 11.1 | 12.2 △ |
| LUDB | all | 12 | A | 86 / 86 | 10.7 (85) | 12.8 | 10.7 | 11.2 ▲ |
| LUDB | all | 12 | B | 83 / 83 | 11.9 | 9.7 | 9.9 | 8.7 |
| ECGRDVQ | normal | 12 | A | 345 / 11 | 7.3 | 5.6 | 5.5 | 5.9 △ |
| ECGRDVQ | normal | 12 | B | 311 / 11 | 6.3 | 5.8 | 5.8 | 6.3 △ |
| ECGRDVQ | flat | 12 | A | 86 / 4 | 13.7 | 12.0 | 11.6 | 9.0 |
| ECGRDVQ | flat | 12 | B | 176 / 2 | 16.1 | 10.8 | 11.5 | 10.2 |
| ECGRDVQ | notched | 12 | A | 17 / 2 | 14.6 | 7.9 | 8.1 | 7.8 |
| ECGRDVQ | notched | 12 | B | 24 / 1 | 25.9 | 13.5 | 16.0 | 12.8 |
| ECGDMMLD | normal | 12 | A | 294 / 11 | 4.2 | 3.4 | 3.4 | 3.3 |
| ECGDMMLD | normal | 12 | B | 297 / 11 | 5.7 | 5.0 | 4.6 | 4.3 |
| ECGDMMLD | flat | 12 | A | 151 / 2 | 12.5 | 13.8 | 14.0 | 11.9 |
| ECGDMMLD | flat | 12 | B | 78 / 3 | 24.9 | 18.1 | 20.1 | 16.2 |
| PTB | QT ≥ 460 ms | 12 | A | 11 / 8 | 28.8 | 16.8 | 18.1 | 20.2 △ |
| PTB | QT ≥ 460 ms | 12 | B | 6 / 6 | 16.4 | 29.0 | 28.8 | 21.8 ▲ |
| LUDB | QT ≥ 460 ms | 12 | A | 4 / 4 | 12.2 | 28.9 | 9.7 | 16.4 ▲ |
| LUDB | QT ≥ 460 ms | 12 | B | 3 / 3 | 31.0 | 38.9 | 56.3 | 39.2 ▲ △ |
| ECGRDVQ | QT ≥ 460 ms | 12 | A | 182 / 8 | 11.8 | 9.2 | 9.1 | 8.0 |
| ECGRDVQ | QT ≥ 460 ms | 12 | B | 123 / 6 | 19.9 | 13.5 | 14.4 | 13.1 |
| PTB | all | II+V5 | A | 249 / 131 | 25.3 (246) | 21.0 (246) | 20.8 (247) | 21.1 (246) △ |
| PTB | all | II+V5 | B | 245 / 130 | 20.9 | 20.2 | 17.6 | 19.4 |
| ISP | all | II+V5 | A | 205 / 205 | 15.7 | 13.9 (204) | 12.5 (204) | 13.9 |
| ISP | all | II+V5 | B | 202 / 202 | 16.7 | 18.1 | 13.4 | 15.3 |
| LUDB | all | II+V5 | A | 86 / 86 | 16.0 (84) | 15.9 (85) | 13.0 | 15.4 |
| LUDB | all | II+V5 | B | 83 / 83 | 21.5 | 16.7 | 15.6 | 13.9 |
| QTDB | all | 2 | A | 43 / 43 | 31.3 | 18.8 | 21.2 | 21.7 △ |
| QTDB | all | 2 | B | 39 / 39 | 35.5 (38) | 22.3 (37) | 21.0 (38) | 25.0 △ |
| ECGRDVQ | normal | II+V5 | A | 345 / 11 | 7.2 | 5.2 | 5.2 | 5.3 △ |
| ECGRDVQ | normal | II+V5 | B | 311 / 11 | 6.2 | 5.3 | 5.2 | 5.8 △ |
| ECGRDVQ | flat | II+V5 | A | 86 / 4 | 11.6 | 9.6 | 9.4 | 9.1 |
| ECGRDVQ | flat | II+V5 | B | 176 / 2 | 11.8 | 6.8 (172) | 8.5 | 7.6 △ |
| ECGRDVQ | notched | II+V5 | A | 17 / 2 | 18.2 | 9.0 | 12.4 | 8.0 |
| ECGRDVQ | notched | II+V5 | B | 24 / 1 | 40.1 | 11.7 | 22.8 | 18.4 △ |
| ECGDMMLD | normal | II+V5 | A | 294 / 11 | 6.8 | 5.8 | 5.8 | 5.3 |
| ECGDMMLD | normal | II+V5 | B | 297 / 11 | 8.8 | 9.3 | 8.9 | 8.9 ▲ |
| ECGDMMLD | flat | II+V5 | A | 151 / 2 | 20.8 | 21.0 | 21.1 | 19.8 |
| ECGDMMLD | flat | II+V5 | B | 78 / 3 | 28.0 | 20.5 | 23.4 | 18.4 |
| PTB | QT ≥ 460 ms | II+V5 | A | 11 / 8 | 18.0 | 33.9 | 40.6 | 35.3 ▲ △ |
| PTB | QT ≥ 460 ms | II+V5 | B | 6 / 6 | 30.4 | 22.9 | 16.1 | 23.1 △ |
| LUDB | QT ≥ 460 ms | II+V5 | A | 4 / 4 | 31.8 | 11.8 | 9.8 | 13.3 △ |
| LUDB | QT ≥ 460 ms | II+V5 | B | 3 / 3 | 58.6 | 79.0 | 94.7 | 78.0 ▲ |
| QTDB | QT ≥ 460 ms | 2 | A | 3 / 3 | 46.1 | 9.7 | 56.4 | 51.9 ▲ △ |
| QTDB | QT ≥ 460 ms | 2 | B | 11 / 11 | 13.0 | 16.9 | 17.9 | 19.8 ▲ △ |
| ECGRDVQ | QT ≥ 460 ms | II+V5 | A | 182 / 8 | 11.0 | 7.9 | 8.1 | 7.9 |
| ECGRDVQ | QT ≥ 460 ms | II+V5 | B | 123 / 6 | 19.2 | 9.3 (120) | 11.3 | 11.1 △ |
| PTB | all | II | A | 249 / 131 | 28.7 (240) | 27.8 (245) | 19.8 (247) | 27.9 (247) △ |
| PTB | all | II | B | 245 / 130 | 25.9 (233) | 26.7 (242) | 21.8 | 25.1 |
| ISP | all | II | A | 205 / 205 | 19.1 (202) | 21.6 (203) | 13.6 (204) | 16.0 |
| ISP | all | II | B | 202 / 202 | 17.8 (199) | 21.6 (199) | 14.8 (201) | 17.4 |
| LUDB | all | II | A | 86 / 86 | 21.3 (82) | 27.5 | 18.2 | 24.5 ▲ |
| LUDB | all | II | B | 83 / 83 | 28.2 (81) | 22.0 (82) | 18.2 (82) | 22.7 (82) △ |
| QTDB | all | II | A | 43 / 43 | 30.1 (41) | 20.9 (42) | 22.6 | 22.2 △ |
| QTDB | all | II | B | 39 / 39 | 36.3 (38) | 30.2 | 26.4 | 25.5 |
| ECGRDVQ | normal | II | A | 345 / 11 | 7.6 | 5.9 | 5.9 | 6.2 △ |
| ECGRDVQ | normal | II | B | 311 / 11 | 8.4 | 8.2 | 8.2 | 9.1 ▲ △ |
| ECGRDVQ | flat | II | A | 86 / 4 | 16.2 | 13.2 | 13.2 | 11.8 |
| ECGRDVQ | flat | II | B | 176 / 2 | 16.2 (175) | 17.7 (174) | 17.3 | 19.9 ▲ △ |
| ECGRDVQ | notched | II | A | 17 / 2 | 19.8 | 15.5 | 16.0 | 15.3 |
| ECGRDVQ | notched | II | B | 24 / 1 | 47.6 | 16.3 | 45.0 | 34.9 △ |
| ECGDMMLD | normal | II | A | 294 / 11 | 7.7 | 6.3 | 6.3 | 5.9 |
| ECGDMMLD | normal | II | B | 297 / 11 | 9.5 | 8.8 | 8.5 | 8.6 |
| ECGDMMLD | flat | II | A | 151 / 2 | 21.5 | 24.6 | 23.7 | 22.2 ▲ |
| ECGDMMLD | flat | II | B | 78 / 3 | 26.4 (77) | 18.0 (77) | 21.4 | 17.7 |
| PTB | QT ≥ 460 ms | II | A | 11 / 8 | 39.4 | 37.6 | 32.8 | 41.4 ▲ △ |
| PTB | QT ≥ 460 ms | II | B | 6 / 6 | 46.1 | 62.1 | 58.7 | 62.4 ▲ △ |
| LUDB | QT ≥ 460 ms | II | A | 4 / 4 | 11.8 | 32.3 | 30.1 | 32.3 ▲ |
| LUDB | QT ≥ 460 ms | II | B | 3 / 3 | 83.9 | 60.7 | 46.8 | 25.1 |
| QTDB | QT ≥ 460 ms | II | A | 3 / 3 | 3.3 (2) | 9.7 | 11.0 | 12.4 ▲ △ |
| QTDB | QT ≥ 460 ms | II | B | 11 / 11 | 20.6 (10) | 26.1 | 24.4 | 31.9 ▲ △ |
| ECGRDVQ | QT ≥ 460 ms | II | A | 182 / 8 | 13.0 | 9.8 | 9.8 | 9.2 |
| ECGRDVQ | QT ≥ 460 ms | II | B | 123 / 6 | 27.0 (122) | 19.4 (121) | 26.7 | 26.7 △ |
