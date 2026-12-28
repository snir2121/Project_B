# How to improve our Long QT model: research summary

**Date:** 2026-12-28. **For:** Yoav and Snir. Steps 1-4 were done the same day: see [results_v2.md](results_v2.md). Two more versions followed: [results_v3.md](results_v3.md) and the current one, [results_v4.md](results_v4.md).
Details and links are in [notes/](notes/). There, "read" means the paper's text was read, and "snippet" means only a search summary was seen.

## Main conclusions

1. **Our basic design is sound.** Measuring the T end in every lead and taking the median is what a published method validated on Long QT patients does (Hermans 2017). It agreed with doctors about as well as they agree with each other.
2. **Our weak spots have clear causes in our own code**, and most fixes are small (next section).
3. **We need a better test before changing the method.** Free 12-lead data with notched T waves exists (ECGRDVQ, ECGDMMLD).
4. **For the type classifier, start with a few T-wave measurements, not a neural network.** On 12-lead Holter, 3 measurements separated LQT1, LQT2 and healthy people about 90% correctly (2008, 112 people).
5. **QTc alone may not reach our 90% sensitivity goal.** In one study only 39-51% of genetically confirmed patients had a long automatic QTc. It depends on how Miri defines "Long QT".

## Critical review of our current work

| Problem | Why it matters | Source |
|---|---|---|
| A notch counts only if 3 leads show it | With 2 leads we can **never** accept a notch | our code |
| Outlier leads are re-measured only with 4 or more leads | With 2 leads, one bad lead passes through | our code |
| Two leads "agree" even when 60 ms apart (each within 30 ms of the middle) | False high confidence with 2 leads: 5% of errors were above 115 ms | our code, our test |
| We accept T waves as small as 30 uV | The published method ignores leads under 50 uV | Hermans 2017 |
| A second bump counts from 35% of the main peak, and there is no U-wave rule | Clinical advice is to include notches but leave out U waves; one review uses 50% | CredibleMeds, review |
| Each 10 s window is measured alone | We ignore thousands of similar beats that could cancel noise | Holter bin method |
| Only one T-end definition | Tangent and threshold differ by about 10 ms, and we don't know which Miri uses | Neumann 2023 |
| Our LUDB test half has been used more than once | It is no longer a fully blind test | our work |
| No Long QT patients in any test | In a study of 1,263 people, errors were largest in these patients | Neumann 2023 |

**Our numbers in context.** Experts' T-end marks differ by up to about 30 ms, and trained readers' QT by up to 15 ms. The better automatic method in the largest study we read had 95% of QT errors within about 31 ms. So an average error of 20 ms or less is realistic, but "every measurement within 20 ms" is not.

## Recommended improvements, in order

### Step 1. A better test (first)
- Add ECGRDVQ and ECGDMMLD: 12 leads, about 9,400 ECGs from two studies of 22 people each. Notched T waves appeared in 14 of 22 people on dofetilide and 18 of 21 on quinidine.
- Limits: healthy volunteers on drugs, not patients. T end was marked on one combined signal, not per lead.
- Split by person, and keep half untouched until the end. Report notched, flat and normal T waves separately, with 12, 3, 2 and 1 leads.
- Look by eye at the worst QTDB records. A few extreme ones cause most of our error, and some marks may be unreliable.

### Step 2. Few leads
- Fix the three 2-lead rules from the table.
- Accept a notch in 1-2 leads if it repeats across beats and across nearby windows.
- Add combined signals (RMS of the leads, main PCA direction) as extra "leads".
- Use time instead of leads: average beats with the same heart rate over several minutes. For poor windows, clean the beat using its 19 most similar beats. In a published test with strong noise, that cut the error from 29 to 18 ms.

### Step 3. T-wave end
- Ignore leads with a T wave under 50 uV when enough others remain.
- Add an explicit rule for notch vs U wave.
- Report both tangent and threshold T ends. When Miri's data arrives, choose the one closest to hers.
- Test a third lead rule: the latest T end that 3 other leads support within 12 ms. It sits between Amit's "longest" and our median.

### Step 4. A second opinion for the confidence score
- Run an existing network next to our method and lower the confidence when they disagree. Candidates: **openecg** (Apache licence, easy to install) and **QTNet** (MIT licence, lead I only, weights but no code).
- openecg was trained on LUDB and QTDB, so test it only on other data.

### Step 5. Holter-level results
- Group beats by heart rate and report QTc per group, as in Miri's PDFs.
- Show Fridericia next to Bazett. Keep Bazett as the main value, since Miri's limits are based on it.
- Don't report beat-to-beat QT variability: 128 Hz is too low for it.

### Step 6. Type classifier (T18)
- **First version:** T peak time, T peak-to-end time, rising and falling slopes, T height, notch, ST length, and the QT/RR slope over the day. Simple model, split by patient.
- Expected signs: LQT2 has flat slopes and notches; LQT3 has a long flat ST and a late T; LQT1 has a broad T.
- **LQT3 will be the hard one.** The studies we read had only 11 to 72 LQT3 patients, or none.
- **Neural network second**, only if it beats the simple model. Published models exist (Aufiero 2022), but without a licence, so ask the authors first.
- Measure at 60-100 bpm where possible. In the 2008 study, results were much worse above 100 bpm.

## Decisions and questions

**For us**
- Do we allow a network that others trained on public data inside the product, or only for comparison? Our rule covers only models we train ourselves.
- THEW (University of Rochester) has 480 genotyped Long QT Holters, with 2-3 leads. Older pages say it is free for non-profit groups after signing an agreement. Ask Boaz whether the lab can request it, for testing only.

**For Miri**
1. Does she mark the T end by tangent, or where the wave returns to the baseline?
2. With a notched T, does she measure to the end of the second bump? How does she tell it from a U wave?
3. Is "Long QT" in her data based on genetics, on QTc, or on her overall judgment? This decides whether 90% sensitivity from QTc is possible.
4. Her limits are 440/460 ms. European guidelines (2022) use 480 ms for diagnosis. Should we show both?

## What we could not check

- Two papers were blocked: Vink 2018 (tangent and threshold limits for Long QT) and the 2023 review of T-wave shape. Technion library access should open them.
- The MATLAB QT tool for Long QT patients (2025) was also unavailable. Its search summary reports a much larger error in LQT2 (-20.6 +- 35.2 ms) than in LQT1 (-5.5 +- 25.6 ms).
- The THEW website did not respond, so access terms are unconfirmed.
- No study tested QT accuracy at exactly 128 Hz on Long QT patients. The closest used 125 Hz and 180 Hz Holters.
