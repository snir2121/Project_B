# General Project Information

## Project context

- **Project number (ours):** 11085
- **General project number:** 10699 — AI analyzer for Holter ECG signals
- **Institution:** Technion — Israel Institute of Technology
- **Laboratory:** High-Speed Digital Systems Laboratory (HSDSL)
- **Project type:** General
- **Supervisor:** Boaz Mizrachi — boazm@ee.technion.ac.il
- **Summary:** The project develops an AI tool for analyzing signals collected from a heart-monitoring device, with the goal of identifying early signs of heart disease and supporting revolutionary research at Rambam Hospital.
- **Data source:** A Holter device worn by a patient for approximately 24 hours. The system collects signals from 12 probes attached to different areas of the body. The source project description was cut off after “...in the”, so the remaining text is unknown.

## Project-specific context for agents

- **Mony:** Laboratory administrator.
- **Boaz Mizrachi:** Project instructor/mentor and a friend of the doctor; supervisor contact is listed above.
- **The doctor (Miri):** A heart-disease specialist at Rambam Hospital. The project supports her work by helping classify heart diseases; it is not a substitute for clinical diagnosis. She reviews about 10 Holters a day in the Spacelabs Holter software ("Sentinel"), sold in Israel by Ardon (owner: Alon).
- Noam is a former student who worked on this project. His report and reference materials are in `docs/refs/Noam_project/`.
- Noam used the public LUDB and ISP ECG databases for annotated wave-segmentation work. Their four target classes are P-wave, QRS complex, T-wave, and background. His report also describes a separate clinically annotated Brugada dataset from ISHNE/Rambam recordings.
- The report confirms an approximately 30 ms QT/QTc measurement offset during clinical validation. Do not repeat the remembered 20 µs figure as fact without verifying it.
- **Long QT data (updated 2026-12-17):** Miri will supply labeled Long QT data: her PDF reports with QTc measurements from 15 years of Holters, plus the matching Holter recordings, anonymized. Target: end of January 2027.
- **Previous projects:** two earlier projects on this same problem are finished: **Amit** (trained models to identify Brugada and a QT/QTc measurement tool) and **Einbar & Eliah** (trained models to identify Brugada). Their work is to be added to the repository (see `docs/planning/TODO.md`, T12). Exception: Amit's repo contains patient IDs and must stay private, so never copy its files into this repository.
- **Project direction (decided with Boaz on 2026-12-12):** no pivot. Build on the previous projects, improve what's needed, add features, and deliver a complete product that the doctor (Miri) will use.
- **Our part: the Long QT model (agreed 2026-12-17).** Yoav & Snir build the Long QT model. Einbar & Eliah build the plugin for the Spacelabs software and keep improving the Brugada model. The final product is **one plugin** that includes both models. Details and requirements are in `docs/planning/project_plans.md` ("Decisions", 2026-12-17) and `docs/planning/meeting_notes_2026-12-17_rambam.md`.
- **Data and schedule (updated 2026-12-28):** we train on Rambam data only. Public ECG databases are allowed for testing only. Our goal is to finish by the end of March 2027 (official deadline: 2027-05-23). Method, targets and timeline are in `docs/planning/project_plans.md` ("Project plan").

## Intended system

One plugin for Miri's existing Holter software (Spacelabs). It reads the raw Holter data and writes markings back, so they show in her normal viewer. It contains two models:

- **Brugada model** (Einbar & Eliah): detects Brugada beats and reports the burden.
- **Long QT model (ours):** finds the Q, R, S and T points of each beat, measures QT and QTc at a stable heart rate (about 50–120 bpm), decides whether there is Long QT, and identifies the type (LQT1, LQT2, LQT3 or other).

The system supports clinical specialists; it is not a replacement for medical diagnosis.

## Confirmed dataset labels (2026-11-23)

- `data/raw/Brugada_N_HL/` contains normal/control recordings and is the negative class for the Brugada task.
- `data/raw/BS_HL/` contains Brugada syndrome recordings and is the positive class for the Brugada task.
- The two `LQT_TEST_N` files (once described as Long QT, but their source is unverified: Miri said she had not given Long QT data before) are stored outside the repository in `C:\\Users\\snirc\\OneDrive - Technion\\Noam Gouldman's files - final - with database\\Data\\raw_data\\LQT_TEST_N`. This dataset is too small for training a Long QT classifier and must remain separate from the Brugada normal and disease classes.

These Brugada folders serve the Brugada model (Einbar & Eliah's part). Our Long QT model will use the new Long QT data from Miri (see above); the two `LQT_TEST_N` files are only for checking that code runs, never for training or accuracy.

## Repository organization

- `docs/lab_docs/`: Administrative documents from the Technion laboratory, including rules, assignments, submission requirements, and dates. Some dates may refer to 2025 and may not apply to the current academic year.
- `docs/refs/`: Documentation, papers, and work from other projects that may serve as references.
- `docs/presentations_and_reports/`: Presentations and reports prepared for submission during the course.
- `docs/research/`: Research notes, literature reviews, experiments, and other research documents for this project.
- `docs/planning/`: Plans, milestones, task tracking, and project-management documents.
- `organizations/`: Information about relevant organizations and institutions, such as the Technion, HSDSL, and Rambam Hospital.
- `skills/`: Project-specific instructions and skills for coding agents. Add each reusable agent skill as a separate Markdown file.
- `data/`: Dataset-related files. Keep raw and processed data separated; do not commit private patient data or other sensitive clinical information.
- Data folders are Git-ignored by default, including raw and processed datasets. The exception is `data/example_data/`, which is the repository-approved example dataset for development and experimentation; its `.ecg` recordings use Git LFS. Do not change the ignore rules or add other data without explicit approval.

### Recovered Brugada raw data

- The recovered dataset is under `data/raw/Brugada_N_HL_recovered/Brugada_N_HL/` and currently contains **77 `.ecg` recordings and 77 `.arrexp.xml` annotation/export files**.
- The `.ecg` files are large binary Holter recordings; observed sizes range from about 18 MB to 284 MB. They are not text files and should not be edited or committed without following the data and Git LFS rules.
- The XML filenames and ECG filenames use different formats. In this fictional example, the ECG is `EXAMPLE_7.1.2020_N_HL.ecg` and the XML is `EXAMPLE_2020-01-07_0844_N_HL.arrexp.xml`. The patient ID and recording date link the two files.
- The current file counts are equal, but a complete automated patient/date pairing check is still required before preprocessing. Do not assume equal counts alone prove every pair is correct.
- The XML root is `ArrhythmiaExport`. It includes `PatientInformation` (including patient ID), `RecordingInformation` (recording start time, duration, total analyzed time, channel count, and beat count), daily summaries, and timestamped arrhythmia/event annotations.
- The recovered XML sample reports **12 channels** and includes event labels such as `Artefact`. The XML is an analysis/export annotation format, not a simple single disease-label file; determine the usable Brugada label from the complete annotation content and clinical metadata.
- `src/`: Source code.
- `models/`: Model definitions, checkpoints, and model-related documentation.
- `tests/`: Automated tests and validation code.

## Collaborators and Git workflow

- **Snir:** `snir2121`
- **Yoav:** `yoavGT`

Snir and Yoav work independently from separate computers using Git and the shared GitHub repository. Before starting work, run `git pull`. After making a coherent change, run `git add`, `git commit`, and `git push`. Use descriptive commit messages and pull again before pushing if the remote has changed. Do not commit credentials, private patient data, or unverified medical claims.
