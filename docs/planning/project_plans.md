# Project plans

<!--
AGENT NOTES: This file holds all project context, background info, requirements, ideas and decisions.
Ongoing tasks live in TODO.md (same folder), not here. Read this file first for context.
When adding an entry to "Ideas", "Decisions" or "General notes", include the date.
-->

## Project context

- **Project number (ours):** 11085
- **General project number:** 10699. AI analyzer for Holter ECG signals
- **Lab:** High-Speed Digital Systems Lab (HSDSL)
- **Type:** General
- **Contact (supervisor):** Boaz Mizrachi - boazm@ee.technion.ac.il
- **Communication with Miri.** Use email.
- **Summary:** For revolutionary research in Rambam hospital, we are developing an AI tool to analyze signals taken from a heart monitoring device, in order to identify early signs of heart disease.
- **Data source:** A Holter device attached to the patient over a 24H period. The system collects signals from 12 probes mounted on different areas of the body. (The project description in the source image was cut off after "...in the", so the rest is unknown.)

## Goals and requirements

- **Our goal (agreed 2026-12-17): the Long QT model.** It finds the Q, R, S and T points of each beat, measures QT and QTc at a stable heart rate, decides whether there is Long QT, and identifies the type (LQT1, LQT2, LQT3 or other). Full requirements are under "Decisions", 2026-12-17.
- **The product:** one plugin for Miri's existing Holter software (Spacelabs), with both the Brugada model and our Long QT model. Einbar & Eliah build the plugin and keep improving the Brugada model. The plugin reads the raw Holter data and writes the markings back into Miri's viewer.
- **Success metric (Boaz):** Miri actually uses it, and it cuts her ~15 min per Holter instead of adding time.
- **Intended user.** Miri is the sole intended user.
- **Direction (decided with Boaz, 2026-12-12):** build on top of the previous projects (see "Previous projects" below), improve what's needed, and deliver a **complete product that the doctor (Miri) will use**. For Long QT, the starting points are Amit's QT tool and Noam & Itamar's wave segmentation.
- Candidate features are in `feature_ideas.md` (same folder).

## Previous projects

Two previous projects worked on this same problem, and both are finished. Each did what our original plan was: trained models to identify Brugada.

- **Amit:** trained models to identify Brugada, and built a QT tool: it measures QT/QTc automatically in windows, picks the strictest lead, and uses the stricter threshold when sex is unknown. It does not identify the Long QT type. Miri (2026-12-17): looks fine, maybe slight QT overestimation. **This is a main starting point for our Long QT model.**
  - **From his repo (read 2026-12-28; https://github.com/Amit-Lotan/AI-ECG-analyzer-, private, don't copy into ours):** the QT rule takes the median beat per 10 s, a tangent T-wave end, the longest agreeing lead, and Bazett. He reports a mean QTc error of 17.4 ms, but only against 10 values from the two unverified `LQT_TEST_N` recordings, so his real accuracy is unknown. He also has a QT neural network, which misses high QTc values, so he uses it only as a cross-check. Nothing was tested on real Long QT patients.
- **Einbar & Eliah:** trained models to identify Brugada (96.2% per-beat accuracy, AUROC 0.99 on the test set, as presented 2026-12-17). From 2026-12-17 they build the Spacelabs plugin and keep improving the Brugada model. [Brugada Holter GitHub repository](https://github.com/einbar-sparrow/HSDSL-Prj10740-brugada-holter-final) · [Google Drive lab documents and presentations](https://drive.google.com/drive/folders/1M0PiNCct38L4ng0r_aggRQ4rRIHcGK0_)
- **Noam & Itamar** (`docs/refs/Noam_project/`): wave segmentation (P / QRS / T), QT measurement, and Brugada window extraction, without a Brugada classifier. **Also a starting point for our Long QT model.** Their relation to the two projects above is not yet clear.

Still to find out: what each team's final product includes (models, code, GUI, results, data used), and where their code and models are. Their lab computers hold the work (T10). All previous projects should be added to the repository (T12).

## Facts and constraints

- There are 12 independent channels.
- Project end: **our goal is the end of March 2027**. The official deadline for the final presentation and report is 2027-05-23 (`docs/lab_docs/project_b_submissions_2027_english.md`).

## Dataset definitions

The current clinical dataset interpretation, confirmed by the project team on 2026-11-23, is:

- `data/raw/Brugada_N_HL/`: normal/control Holter recordings without Brugada syndrome; use as the negative class.
- `data/raw/BS_HL/`: Holter recordings from patients with Brugada syndrome; use as the positive class.
- `C:\\Users\\snirc\\OneDrive - Technion\\Noam Gouldman's files - final - with database\\Data\\raw_data\\LQT_TEST_N`: local folder with two recordings that we first took for Long QT cases. **Unverified (2026-12-28):** Miri said she had not given any Long QT data before, so their source is unknown. Don't use them, or the QTc values stored with them, to train or measure accuracy. Not part of the Brugada classification dataset.

The Brugada task is binary classification: normal/control versus Brugada syndrome. Since 2026-12-17 that task belongs to Einbar & Eliah. The two `LQT_TEST_N` files are unverified and may be used only to check that code runs. They must not be silently included in either Brugada class.

**Long QT data (coming, 2026-12-17):** Miri will send her PDF reports plus the matching Holter recordings, anonymized, through a shared Drive (T13). Target: end of January 2027, maybe the first ~5 earlier.
- Each PDF is linked to its Holter by patient code and recording date. Each measured strip has a time stamp into the Holter.
- Each PDF page shows one QTc value, labeled by heart rate (e.g. "HR 75"). Agreed assumption: every beat on that page has about that QTc, with small variance.
- The Long QT type is a property of the patient and shows in every beat, so a patient's type label applies to all their beats. Where the type labels come from (the reports, or a separate list from Miri) is still to confirm.
- The data includes patients without Long QT, since Miri measures QTc in every Holter she reads.

All recordings must be split by patient, not by individual windows or files. The dataset manifest should include an explicit disease label and classification label rather than relying only on folder names.

## Research topics

- Heart conditions: Long QT, Brugada. Possibly Yoav's lab pages.
- Signal processing for ECG.

## Project plan

Updated 2026-12-28 to match the PDR (`docs/presentations_and_reports/PDR_11085_LongQT.pptx`). It replaces the initial Brugada-first plan, which is in the Git history.

### Method

1. **Clean and analyze the signal:** band-pass filter, baseline removal, R-peak detection and wavelet transform. Keep only windows with a stable heart rate (55–120 bpm, ≤10 bpm change per minute).
2. **Find the wave points:** wavelet-based detection of QRS onset, Q, R, S and T-wave end on every beat. Builds on the previous projects' segmentation, with the focus on a more precise T-wave end.
3. **Measure QT and QTc:** QRS onset to T-wave end on every beat, median per stable window, compared with the 440/460 ms limits. Formula: Bazett (Miri's rule, according to Amit's documentation).
4. **Classify the type:** 1D CNN on median beats from all leads, combined into one answer per patient (LQT1, LQT2, LQT3 or other). Baseline for comparison: T-wave features with gradient boosting.

### Targets (as presented in the PDR deck)

- QTc error: ≤ 20 ms.
- Long QT yes/no: sensitivity ≥ 90%, specificity ≥ 90%.
- Type: accuracy per patient ≥ 90%.
- Results shown in the Holter viewer, through the plugin.

These are our own targets. Boaz and Miri have not confirmed them, as far as this file records.

### Timeline

| Phase | Dates |
|---|---|
| Setup and signal pipeline | Dec 21 – Jan 11 (the PDR deck says Jan 20) |
| Wave-point detection | Jan 4 – Feb 1 |
| **Midterm presentation** | **Jan 11, 2027** (the PDR deck says Jan 20) |
| Calibrate on Rambam data | Feb 1 – Mar 1 |
| Type classifier (CNN and feature baseline) | Feb 15 – Mar 15 |
| Plugin integration (with the Brugada team) | Mar 1 – end of March |
| **Final presentation and report (our goal)** | **End of March 2027** |

Calibration and the type classifier depend on Miri's labeled data (expected end of January 2027).

**Midterm milestone:** an end-to-end pipeline (24-hour Holter in, wave points and QTc summary out), and a type classifier that is designed and ready for the labeled data.

### Long QT review viewer

Build a small local viewer for the first Long QT pipeline in `src/longqt/`. Use Amit’s recording browser and median-beat inspector as a layout reference. The current pipeline measures one median beat per 10-second window, with per-lead landmarks. The eventual clinical display is in Spacelabs.

1. **Export what the pipeline measured.** Add the exact median waveform, its beat-relative time axis and lead names to the local analysis outputs. Join it to `windows.csv` and `wave_points.csv` by window start time. Use this export to make the annotated midterm figure.
2. **Show the recording and the measured beat together.** Build a clickable timeline that distinguishes high-confidence, low-confidence and skipped windows, with coverage over the whole recording. For the selected window, show the raw 10-second strip and the skip or confidence reason. For a measured window, show the median beat with a lead selector and mark QRS onset, Q, R, S, QRS end and T end where available. Plot the beat-relative landmarks on the median waveform.
3. **Make disagreements easy to review.** Show median and longest-agreeing-lead QTc side by side. After the basic viewer works, add filters for skip reason, notched T waves and windows where lead selection materially changes QTc.

For the January 11 midterm, prioritize the export, one annotated median-beat figure and the basic clickable timeline. Start development with synthetic input or approved test strips. Keep recording data and generated exports in the local ignored data area. Ask Yoav to confirm whether his branch has upcoming export changes and, if available, point to an approved strip for the demo. The export and viewer prototype can start from the current code. Miri’s lead-selection decision can follow after she reviews both QTc values.

### Evaluation requirements

- Split data at the patient level so recordings or windows from the same patient do not appear in both training and testing.
- Do not optimize for accuracy alone, especially if Brugada cases are less common than normal recordings.
- Report sensitivity, specificity, precision, recall, AUROC, AUPRC, and false positives per recording or per hour.
- Measure segmentation timing error in milliseconds and confirm with Miri what accuracy is clinically useful.
- Keep a separate untouched test set for the final evaluation.
- Treat the system as clinical decision support, not an autonomous diagnosis tool.

**For our Long QT model (added 2026-12-17):**
- Wave points: timing error in ms for QRS onset and T-wave end, first on public annotated data at 128 Hz (testing only; see Decisions, 2026-12-28). The Rambam data has no marked wave points, so for our own Holters we still need a reference, e.g. a small set of beats we mark ourselves and Miri spot-checks.
- QTc: error in ms against Miri's measured values in her PDF reports, per page and per patient. Check for a systematic offset (Noam found about 30 ms) and for overestimation (Miri's comment on Amit's tool). Run Amit's QT rule on the same data as the baseline; his published error is not a reliable number (see "Previous projects").
- Long QT yes/no: sensitivity and specificity per patient, using the 440 ms (men) and 460 ms (women) limits.
- Prioritize reducing missed Long QT detections while keeping the false-alarm rate manageable.
- Type (LQT1 / LQT2 / LQT3 / other): accuracy per patient, with a confusion matrix.
- Split by patient, as above. Members of the same family may need to stay on the same side of the split.

## Ideas

<!-- Ideas for what to build or try. Add the date to each entry. -->

- 2026-12-12: Candidate product features are collected in `feature_ideas.md` (same folder).

## Decisions

<!-- Decisions we've made and why. Add the date to each entry. -->

### 2026-12-12 — No pivot; build a product on top of the previous projects

- **Decision:** after speaking with Boaz, we will not pivot. We will build on the previous projects (Amit's, and Einbar & Eliah's), improve what's needed, add new features, and deliver a complete product that Miri will use.
- **Emphasis:** product and client side, with less heavy R&D. Features that need some R&D, such as model improvements, are still possible.
- **Why:** two previous teams already trained Brugada models (and Amit also Long QT), so repeating that work would add little. Turning the results into a product the doctor uses is where we can contribute.
- **Next:** decide what, and how much, of the previous projects to reuse (T3), after seeing what they deliver (T10, T12).
- Pivot options considered before this decision were removed; the file `pivot_ideas.md` became `feature_ideas.md`.

### 2026-12-17 — Our part is the Long QT model; one plugin for both models

- **Context:** meeting at Rambam with Miri, Boaz, Elia & Einbar and Amit (`meeting_notes_2026-12-17_rambam.md`, transcript in `transcript_2026-12-17_rambam.md`). Boaz proposed building a plugin for Miri's existing Holter software (Spacelabs) instead of a separate app, and splitting the work between the two teams.
- **Decision (agreed between the teams after the meeting):**
  - **Yoav & Snir: the Long QT model.**
  - **Elia & Einbar: the Spacelabs plugin** (reads the raw Holter data, writes our markings back so they show in Miri's viewer), and they **keep improving the Brugada model**.
  - **Final product: one plugin** that includes both the Brugada model and the Long QT model.
- **What our Long QT model must do (from Miri's requirements):**
  1. Find the wave points of each beat: Q, R, S, T (at least QRS onset and T-wave end). The end of T is the hard part, especially in LQT2.
  2. Measure QT, compute QTc (heart-rate corrected) and decide whether there is Long QT. Normal QTc is up to 440 ms for men and 460 ms for women after puberty; when sex is unknown, use the stricter limit.
  3. Measure only at a stable heart rate between 55 and 120 bpm (≤10 bpm change within a minute; Miri confirmed 55 as the lower bound in writing). Take as many measurements as possible: more measurements give a better risk estimate.
  4. Identify the morphology type: **LQT1** (broad T), **LQT2** (notched/bifid T), **LQT3** (long flat ST, then T), or **other**. These three cover ~95% of cases. The type is a property of the patient and shows in every beat.
- **Data:** Miri will send her PDF reports with QTc measurements from 15 years of Holters, plus the matching Holter recordings, anonymized. Each PDF page has one QTc value and a time stamp into the Holter, and we may assume every beat on the page has about that QTc. Target: end of January 2027, maybe the first ~5 earlier.
- **Starting points:** Amit's QT tool (measures QT/QTc in windows, picks the strictest lead, no type detection) and Noam & Itamar's wave segmentation and QT measurement (`docs/refs/Noam_project/`).
- **Still to do:** confirm the split with Boaz. Yoav sends Miri the shared Drive link for the Long QT data (TODO T13).

### 2026-12-20 — Use Rambam data only, no public databases

- **Decision:** we will not use public ECG databases (e.g. LUDB, QT Database) for training or evaluation. We use the Rambam Holters we already have (Brugada and normal) and Miri's Long QT data, expected at the end of January 2027.
- **Consequence:** until Miri's data arrives we have no reference values for wave points or QTc. Before then we can only run sanity checks, e.g. that QTc of the normal patients falls in the normal range.
- **Open:** how to measure the wave-point error in ms (see Evaluation requirements).
- **Changed 2026-12-28:** public databases are allowed **for testing only**, not for training our models (see the next decision).

### 2026-12-28 — Aim to finish by the end of March 2027

- **Decision:** our goal for the final presentation and report is the end of March 2027, as in the PDR timeline. The official deadline is 2027-05-23, which leaves about 8 weeks of margin.
- **Main risk:** calibration and the type classifier depend on Miri's data, so a delay past the end of January directly affects this goal.

### 2026-12-28 — Public data is allowed for testing only

- **Decision (Yoav and Snir):** we may use public databases with marked wave points (e.g. LUDB, QT Database) to **test** our wave-point detection. We don't train our own models on them.
- **Why:** they are the only trusted marked T-wave ends we can get before Miri's data arrives.
- **Limits:** results on public data don't replace testing on Rambam Holters against Miri's values. Downsample them to 128 Hz to match the Holters.
- Noam's network was trained on public data. We may test it, but it must not be tested on records it was trained on.

### 2026-12-28 — Miri's measurement rules

- **Context:** written answers from Miri; the full list is in `questions.md`.
- **Rules we follow:** heart rate of 55 bpm or more; T-wave end is the return to baseline; prefer clear leads with a T wave that is not negative; a second bump counts as part of the T wave unless the signal returned to the baseline before it (then it is a U wave).
- **Effect on the product:** a normal QTc does not rule out Long QT. Check the T-wave shape in every patient, not only when QTc is long, and report the two results separately (e.g. "QTc normal, T-wave shape abnormal, please review").
- **Effect on the data:** patients on medication can have a normal QTc. We need the medication and how the diagnosis was made, so these cases are not counted as measurement errors.

## General notes

<!-- Free-form comments, meeting summaries, links. Add the date to each entry. -->

### 2026-11-19 — Prior work and data context

- Noam is a former student who worked on this project. His project references and report are stored under `docs/refs/Noam_project/`.
- The report documents work on the public LUDB and ISP databases. These provide ECG-wave annotations for four segmentation classes: P-wave, QRS complex, T-wave, and background. The report describes Long QT analysis using these online datasets.
- The report separately documents a clinical Brugada dataset derived from ISHNE Holter recordings annotated by cardiologists at Rambam, with Brugada Type 1 windows extracted for classification. The report says this dataset contained 273 patient windows. Confirm that this is the same classified Brugada data currently available to us.
- The report documents an approximately **30 ms** systematic QT/QTc measurement offset during clinical validation, not a 20 µs classification error. Treat the remembered 20 µs figure as unconfirmed until the report or source code establishes it.
- Boaz said that classified Long QT data may not be available. The clinical priority is Brugada, while Long QT is considered the easier project. Confirm the Long QT data situation with the doctor before planning around it.
- Miri is the doctor and clinical specialist for the project. Prepare the questions in `docs/planning/questions.md` before meeting with her and record her answers in the planning documents.
- The current reported data count is 12 Long QT recordings versus 120 Brugada recordings. Confirm the counts, labels, and patient-level independence before choosing the primary task.
- The available Brugada recordings appear to be Type 1 only. This must be validated with Miri and against the actual annotations before defining the classification target.
- Further coordination is needed with Amit and with Inbar, a former student.
