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
- **Summary:** For revolutionary research in Rambam hospital, we are developing an AI tool to analyze signals taken from a heart monitoring device, in order to identify early signs of heart disease.
- **Data source:** A Holter device attached to the patient over a 24H period. The system collects signals from 12 probes mounted on different areas of the body. (The project description in the source image was cut off after "...in the", so the rest is unknown.)

## Goals and requirements

- **Direction (decided with Boaz, 2026-12-12):** build on top of the previous projects (see "Previous projects" below), improve what's needed, add new features, and deliver a **complete product that the doctor (Miri) will use**.
- The emphasis is on the **product and client side**, with less heavy R&D. Features that need some R&D (model improvements, new analyses) are still possible.
- Boaz wants a ready-made product with a GUI. We need to define (characterize) what it does.
- We need to decide what, and how much, of the previous projects to reuse.
- Candidate features are in `feature_ideas.md` (same folder).

## Previous projects

Two previous projects worked on this same problem, and both are finished. Each did what our original plan was: trained models to identify Brugada.

- **Amit:** trained models to identify Brugada and Long QT.
- **Einbar & Eliah:** trained models to identify Brugada. Their lab documents (presentations etc.) are in this Google Drive folder: https://drive.google.com/drive/folders/1M0PiNCct38L4ng0r_aggRQ4rRIHcGK0_
- **Noam & Itamar** (`docs/refs/Noam_project/`): wave segmentation (P / QRS / T), QT measurement, and Brugada window extraction, without a Brugada classifier. Their relation to the two projects above is not yet clear.

Still to find out: what each team's final product includes (models, code, GUI, results, data used), and where their code and models are. Their lab computers hold the work (T10). All previous projects should be added to the repository (T12).

## Facts and constraints

- There are 12 independent channels.

## Dataset definitions

The current clinical dataset interpretation, confirmed by the project team on 2026-11-23, is:

- `data/raw/Brugada_N_HL/`: normal/control Holter recordings without Brugada syndrome; use as the negative class.
- `data/raw/BS_HL/`: Holter recordings from patients with Brugada syndrome; use as the positive class.
- `C:\\Users\\snirc\\OneDrive - Technion\\Noam Gouldman's files - final - with database\\Data\\raw_data\\LQT_TEST_N`: local folder containing the two Long QT files that were found. This is not part of the Brugada classification dataset.

The primary classification task is therefore binary Brugada classification: normal/control versus Brugada syndrome. The two Long QT files are insufficient for training a Long QT classifier and should be treated as exploratory data for format inspection, pipeline testing, or QT-measurement demonstrations only. They must not be silently included in either Brugada class.

All recordings must be split by patient, not by individual windows or files. The dataset manifest should include an explicit disease label and classification label rather than relying only on folder names.

## Research topics

- Heart conditions: Long QT, Brugada. Possibly Yoav's lab pages.
- Signal processing for ECG.

## Initial project plan

This is the initial working plan and should be revised after confirming the data and clinical requirements with Boaz and Miri.

> **Note (2026-12-12):** This plan was written before the decision to build on the previous projects. Stages 2–4 (training our own models) may be replaced, fully or partly, by reusing and comparing the previous teams' models. Stage 5 (the clinician-facing prototype) is now the center of the project.

### Recommended direction

- Prioritize **Brugada classification**, because the current reported dataset contains about 120 Brugada recordings versus about 12 Long QT recordings, and Brugada is the more important clinical priority.
- Validate whether the available Brugada recordings are Type 1 only and ensure that the target labels match the doctor's requirements.
- Use ECG-wave segmentation as a supporting foundation rather than making it the final clinical objective.
- Do not make Long QT the main direction until the availability and quality of classified Long QT data are confirmed.

### Development stages

1. Inspect the raw files, sampling rates, channels, annotations, patient identifiers, labels, and recording counts.
2. Establish a simple baseline using engineered ECG features with Logistic Regression or Random Forest. Use it as a sanity check and comparison point, not necessarily as the final model.
3. Train a 1D U-Net or similar temporal model for P-wave, QRS, T-wave, and background segmentation using the available annotated data where appropriate.
4. Train and compare 1D CNN and 1D ResNet models for Brugada classification. Consider CNN-BiLSTM or an ensemble only if they improve validation performance.
5. Build a clinician-facing prototype that displays suspicious Holter windows, predictions, confidence, and relevant ECG features.

### Evaluation requirements

- Split data at the patient level so recordings or windows from the same patient do not appear in both training and testing.
- Do not optimize for accuracy alone, especially if Brugada cases are less common than normal recordings.
- Report sensitivity, specificity, precision, recall, AUROC, AUPRC, and false positives per recording or per hour.
- Measure segmentation timing error in milliseconds and confirm with Miri what accuracy is clinically useful.
- Keep a separate untouched test set for the final evaluation.
- Treat the system as clinical decision support, not an autonomous diagnosis tool.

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
