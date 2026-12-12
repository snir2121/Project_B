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
- **The doctor:** A heart-disease specialist at Rambam Hospital. The project supports her work by helping classify heart diseases; it is not a substitute for clinical diagnosis.
- Noam is a former student who worked on this project. His report and reference materials are in `docs/refs/Noam_project/`.
- Noam used the public LUDB and ISP ECG databases for annotated wave-segmentation work. Their four target classes are P-wave, QRS complex, T-wave, and background. His report also describes a separate clinically annotated Brugada dataset from ISHNE/Rambam recordings.
- The report confirms an approximately 30 ms QT/QTc measurement offset during clinical validation. Do not repeat the remembered 20 µs figure as fact without verifying it.
- Boaz indicated that classified Long QT data may not exist. Confirm this with the doctor before assuming it is available. Brugada is currently the more important clinical priority, although Long QT may be technically easier.
- **Previous projects:** two earlier projects on this same problem are finished: **Amit** (trained models to identify Brugada and Long QT) and **Einbar & Eliah** (trained models to identify Brugada). Their work is to be added to the repository (see `docs/planning/TODO.md`, T12).
- **Project direction (decided with Boaz on 2026-12-12):** no pivot. Build on the previous projects, improve what's needed, add features, and deliver a complete product that the doctor (Miri) will use. The emphasis is on the product and client side, with less heavy R&D. Details are in `docs/planning/project_plans.md` ("Decisions"); candidate features are in `docs/planning/feature_ideas.md`.

## Intended system

The project will deliver a complete product, built on the previous projects' models, to help a cardiac specialist assess whether a patient may be predisposed to a specific heart disease. The system is intended to support clinical specialists; it is not a replacement for medical diagnosis.

## Confirmed dataset labels (2026-11-23)

- `data/raw/Brugada_N_HL/` contains normal/control recordings and is the negative class for the Brugada task.
- `data/raw/BS_HL/` contains Brugada syndrome recordings and is the positive class for the Brugada task.
- The two Long QT files are stored outside the repository in `C:\\Users\\snirc\\OneDrive - Technion\\Noam Gouldman's files - final - with database\\Data\\raw_data\\LQT_TEST_N`. This dataset is too small for training a Long QT classifier and must remain separate from the Brugada normal and disease classes.

The primary task is binary Brugada classification. Long QT data is exploratory only unless additional clinically labeled recordings become available.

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
