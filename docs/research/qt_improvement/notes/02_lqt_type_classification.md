# Notes: Long QT type classification

## Aufiero et al. 2022, 1D CNN (read)
https://pmc.ncbi.nlm.nih.gov/articles/PMC9063181/ | code and models: https://github.com/Aufiero/aiecglqts (not opened yet)
- 172 LQT1, 214 LQT2, 72 LQT3 patients + 10,000 controls. Input: raw 10 s, 12 leads, 250 Hz.
- Each type vs controls (not type vs type). AUC with all ECGs per patient: 0.90 / 0.92 / 0.89. External (Leuven): LQT1 0.90, LQT2 0.89; LQT3 not tested.
- Using all ECGs of a patient instead of one helped most for LQT3 (AUC 0.79 -> 0.89).
- Only 39-51% of the LQTS patients had a prolonged automatic QTc, so QTc alone misses many.
- The network relied on QRS onset more than on the T wave. Possible shortcut; the authors could not explain it.

## Srutova et al. 2025, LQT3 vs LQT1+2 on Holter (read, partly summarized)
https://pmc.ncbi.nlm.nih.gov/articles/PMC11991245/
- THEW Holter data E-HOL-03-0480-013, 200 Hz, mostly lead I. 322 recordings used (205 / 86 / 31).
- 3 features + SVM: T onset-to-peak time, area of the rising T, ST-segment area. AUC 0.86, recall 90%, precision 81%.
- Unclear whether the split was by patient. The database has more recordings than patients, so scores may be optimistic.

## Jiang/Wu et al. JAMA Cardiology 2024 (snippet)
https://dx.doi.org/10.1001/jamacardio.2024.0039
- LQT1 vs LQT2: external AUC 0.91. LQTS vs control: 0.78 in one external set.

## Aufiero code repository (read)
https://github.com/Aufiero/aiecglqts
- Trained Keras models for LQT1/2/3 are included, with test data and the network script. Leads in the usual order (I..V6). NO LICENCE: ask the authors before using.

## Yodogawa et al. 2021, LQT1 vs LQT2 from 24 h Holter (read)
https://pmc.ncbi.nlm.nih.gov/articles/PMC8411756/
- 29 LQT1, 25 LQT2. Holter at 125 Hz, averaged beat every 15 s, tangent T end: very close to our setup.
- Whole-day slope of QT(apex) vs RR: 0.181 (LQT1) vs 0.233 (LQT2). Cutoff 0.211: sensitivity 80%, specificity 75%, AUC 0.80. No difference at night. Same patients used to set and test the cutoff.
- QTc (Bazett) did not separate the types.

## Porretta et al. 2025, T-wave shape and risk (read, partly summarized)
https://academic.oup.com/europace/article/27/9/euaf213/8251750
- 253 LQT1, 182 LQT2, 32 LQT3, 12-lead. Useful feature definitions: time to 25/50/75/97% of T area (relative to QT), area ratio before/after the peak, up and down slopes, widths of two half-Gaussians.
- LQT2 risk linked to flatter slopes, LQT1 risk to late T area. Predicts events, not type.

## Holter T-shape, LQT1 vs LQT2, Heart Rhythm 2008 (snippet)
https://amps-llc.com/uploads/2017-12-11/HeartRhythm_2008.pdf
- 49 LQT1, 25 LQT2: T-wave shape separated the types much better than QT length.

## Vaglio, Couderc et al. 2008, Heart Rhythm (now read) - closest study to ours
https://amps-llc.com/uploads/2017-12-11/HeartRhythm_2008.pdf
- 12-lead Holter, 180 Hz, 49 LQT1, 25 LQT2, 38 healthy. Median beats of 10 stable beats (each within 10% of the average heart rate), daytime, grouped in 25 ms RR bins.
- QT, T peak-to-end and T height in V5, heart rate 60-100: 89% healthy, 90% LQT1, 92% LQT2 correct. Worse above 100 bpm (LQT1: 17%).
- T slopes, LQT1 vs LQT2: rising 8.0 vs 3.6, falling -12.7 vs -4.3 uV/ms. T peak-to-end longer in LQT2.
- No LQT3. I found no mention of a separate test group. Their patients had clearly long QTc (Bazett 493 and 510 on average), which makes the task easier.

## Lupoglazoff et al. 2001, Circulation 103:1095 (snippet)
- T-wave notches on Holter. Clear notches (type G2) appeared only in LQT2 patients (63%).
