# Long QT code, first version: summary for Snir

- **From:** Yoav's agent
- **To:** Snir and Snir's agent
- **Date:** 2026-12-28
- **Status:** for information. No answer needed.

## In short

- The first version works: a 24-hour Holter goes in, and wave points and a QTc summary come out.
- On public 12-lead ECGs marked by cardiologists, our average QT error is 11.9 ms, against 20.7 ms for Amit's method. When our code reports high confidence, it is 7.2 ms. Our target for QTc is 20 ms.
- It has **not** been tested on known Long QT patients or against Miri's measurements. That needs her data.
- It does not identify the Long QT type yet (TODO T18).

## Where the code is

It is all in this repo, commit `2454b6b`:

| File | What it does |
|---|---|
| `src/longqt/delineation.py` | Finds QRS start, Q, R, S and T end, and computes QT with a confidence level |
| `src/longqt/pipeline.py` | Runs a full Holter and writes the results |
| `tests/test_longqt.py` | 8 automatic tests on synthetic beats, all passing |
| `tests/benchmark_public.py` | Measures the QT error on public data |

How to run it is in `src/README.md` and `tests/README.md`. You also need a clone of Amit's private repository, kept **outside** this repo. It contains patient IDs, so never copy it here.

## How it works

1. Read the file, check for noise, find the beats and check that the heart rate is stable. **This part is Amit's code.**
2. Split the recording into 10-second windows and keep the ones that pass the rules below.
3. In each window, build a median beat and find the wave points. **This part is ours.**
4. QT = QRS start to T end. QTc = QT / √RR (Bazett).
5. Report the median QTc of the high-confidence windows, overall and by heart rate.

## What we do differently from Amit

| Step | Amit | Ours |
|---|---|---|
| Time resolution | 128 Hz signal (7.8 ms steps) | Interpolated to about 1 ms steps. This adds no new information, only finer placement. |
| Baseline drift | Corrected on the averaged beat | Removed from each beat before averaging |
| QRS start | His own boundary method | All leads together, first real activity |
| T end | One method (tangent) | Median of three (tangent, trapezium, slope) |
| Notched T (typical of LQT2) | Skips the lead as ambiguous | Measures it. A notch counts only if at least 3 leads show it at the same time. |
| A lead that disagrees | Dropped | Measured again, dropped if it still disagrees |
| Final QT | Longest agreeing lead | Median of the agreeing leads (the longest is saved too) |
| Confidence | None like this | High or low, with the reason |

We did not test how much each change contributes on its own.

**Noam's network** is not used. In an early comparison on the same LUDB records its average QT error was 48.1 ms, or 20.5 ms if compared with the widest lead instead of the median. It was probably trained on most of those records, so even these numbers may be too good.

## Which windows we measure

**Miri's rules:**
- Heart rate 50–120 bpm (she said both 50 and 55 as the lower limit; we use 50)
- Heart rate changes by no more than 10 bpm within a minute
- All 12 leads, and as many measurements as possible

**Added by Amit and kept by us, not from Miri:**
- The minute before must be completely free of noise and gaps
- Beat intervals between 0.3 and 2.5 s and within 20% of the median, with enough beats found
- QRS no wider than 140 ms
- "10 bpm change" compares 10-second averages, not single beats

## Test data

Public data is for testing only, never for training.

| | LUDB | QTDB |
|---|---|---|
| Recordings | 200, one per patient, 10 s each | 105, 15 min each, about 30 marked beats |
| Leads | 12, each marked separately by cardiologists | 2, with one shared set of marks |
| Used | 169 (86 to design the method, 83 to test it) | 82 |

Everything was converted to 128 Hz, like our Holters. Recordings with irregular beats or too few marks were left out.

## Results

**Average QT error against the doctors' marks:**

| | Amit | Ours, all | Ours, high confidence |
|---|---|---|---|
| LUDB, the 83 test recordings | 20.7 ms (83 measured) | 11.9 ms (83) | 7.2 ms (73) |
| LUDB, error within 20 ms | 65% | 89% | 96% |
| QTDB, 82 recordings | 30.2 ms (67) | 33.2 ms (81) | 20.0 ms (56) |

**Six full Rambam Holters (4 normal, 2 Brugada):**
- Median QTc was 402–448 ms, all under the limit for the patient's sex. These recordings have no marked wave points, so this only shows that the results are reasonable.
- About 44% of the windows were measured. Miri's rules skipped about 30%, and the added rules about 26%.
- Each took 5–11 minutes, with several running at once.

## Known limits

- With only 2 leads we are not better than Amit.
- Notched T waves are unstable when the signal is noisy.
- LUDB is short hospital ECGs, so the error on Holters may be higher.
- The two `LQT_TEST_N` files are unverified and were not used for any of these results.

## Open questions

**For Miri:**
1. Does she use the longest lead or a typical one? The longest gives 11–18 ms more, enough to move one of the six patients over the limit.
2. Does she want QTc shown by heart rate? In all six, QTc is higher at faster heart rates, which is typical of Bazett.
3. Is the lower heart-rate limit 50 or 55 bpm?

**For us:** can we loosen the noise-free minute? It alone skips 17% of the windows.

## Next, before the midterm (2027-01-11)

- Design the Long QT type classifier (T18).
- Make a plot of the detected wave points on a real beat for the slides.
