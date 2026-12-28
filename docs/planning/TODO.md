# To do list

<!--
AGENT NOTES: This file only tracks tasks. All project context, requirements, ideas and decisions
live in project_plans.md (same folder); read that first. Don't add context or general notes here.
Tasks are numbered (T1, T2, ...) so they can be referenced. Each task has a status, a priority and a Notes line for comments.
Statuses: [ ] not started | [~] in progress | [x] done
Priorities: High | Medium | Low
When adding a task, append the next free number and give it a priority.
When updating a task, edit its Status and add to Notes (include a date).
When a task is done, set its Status to [x], add the completion date to Notes, and move the whole task to the Done section.
-->

## Tasks

### T3. PDR presentation on 2026-12-21
- **Status:** [ ]
- **Priority:** High
- **Notes:** 2026-12-19: present the new goal: our part is the Long QT model (wave points, QT/QTc, Long QT yes/no, type 1/2/3/other), inside one plugin for Miri's Spacelabs software that also holds Einbar & Eliah's Brugada model. Requirements and data plan are in `project_plans.md` ("Decisions", 2026-12-17). Use the PDR template in `docs/lab_docs/presentations tampltes/`.

### T4. Get access to a gpu station and move the data there.
- **Status:** [~]
- **Priority:** High
- **Notes:** - waiting for Mony's answer. waiting for 

### T12. Add all previous projects to the repository
- **Status:** [ ]
- **Priority:** High
- **Description:** Add Amit's and Einbar & Eliah's projects (code, trained models, reports, presentations) to the repository, e.g. under `docs/refs/`, like Noam's project.
- **Notes:** Einbar & Eliah's lab documents (presentations etc.) are in Google Drive: https://drive.google.com/drive/folders/1M0PiNCct38L4ng0r_aggRQ4rRIHcGK0_. Their code and models depend on access to their lab computers. 2026-12-19: the previous teams offered to share their Git repos with our GitHub accounts (`yoavGT`, `snir2121`). Priority for us: Amit's QT tool and Noam's segmentation (Long QT starting points). Follow the data rules: no patient data in Git (keep it ignored, as with Noam's `data/` folder), and use Git LFS for large files such as model weights.

### T13. Send Miri a shared Drive link for the Long QT data
- **Status:** [ ]
- **Priority:** High
- **Owner:** Yoav
- **Description:** Create a shared Google Drive folder and send Miri the link, so she can upload her Long QT PDF reports and the matching Holter recordings (anonymized). The old shared Drive was Noam's, and he has graduated.
- **Notes:** Agreed at the Rambam meeting, 2026-12-17. Miri's target for the data is end of January 2027, maybe the first ~5 earlier. Keep the folder private (only us and Miri), since it will hold patient data. Don't sync it into the Git repo.

### T14. Study the Long QT starting points
- **Status:** [ ]
- **Priority:** High
- **Owner:** Yoav & Snir
- **Description:** Go over Amit's QT tool and Noam & Itamar's wave segmentation and QT measurement (`docs/refs/Noam_project/`): what they detect (Q, R, S, T points), how accurate they are, and what's missing for our Long QT model (type classification, heart-rate rules). Run them on the two Long QT example files.
- **Notes:** Added 2026-12-19. Needs Amit's code (T12). See ideas 16–21 in `feature_ideas.md`.

### T15. Build the signal pipeline (before the midterm)
- **Status:** [ ]
- **Priority:** High
- **Description:** Read the 24-hour ISHNE Holter files, filter the signal, detect R-peaks, compute heart rate and keep only stable windows.
- **Notes:** Added 2026-12-28. Phase 1 in the PDR timeline: Dec 21 – Jan 20. Owner not set.

### T16. Wave-point detection and QTc (first version before the midterm)
- **Status:** [ ]
- **Priority:** High
- **Description:** Wavelet-based detection of QRS onset, Q, R, S and T-wave end; then QT and QTc per beat, median per stable window, and a summary per recording.
- **Notes:** Added 2026-12-28. PDR timeline: Jan 4 – Feb 1, with a working end-to-end version for the midterm. Needs T14 and T15. Check that QTc of the normal patients falls in the normal range. Owner not set.

### T17. Decide how to measure the wave-point error
- **Status:** [ ]
- **Priority:** Medium
- **Description:** The Rambam data has no marked wave points. Test on public annotated data (allowed for testing only, 2026-12-28), and also mark a small set of Rambam beats ourselves and ask Miri to spot-check them.
- **Notes:** Added 2026-12-28. See `project_plans.md`, "Evaluation requirements".

### T18. Design the type classifier (before the midterm)
- **Status:** [ ]
- **Priority:** Medium
- **Description:** Design the 1D CNN on median beats and the feature-based baseline, so they are ready to train when the labeled data arrives.
- **Notes:** Added 2026-12-28. Needs an answer from Miri on where the type labels come from (`questions.md`). Owner not set.

### T19. Midterm presentation
- **Status:** [ ]
- **Priority:** High
- **Description:** Present the end-to-end pipeline and the type classifier design.
- **Notes:** Added 2026-12-28. By 2027-01-20 (submission requirements). The lab handbook gives an earlier date, 2027-01-05, so confirm with Boaz or the lab.

## Done

<!-- Finished tasks are moved here, keeping their number and Notes. -->

### T1. Register with Moni
- **Status:** [x]
- **Priority:** High
- **Notes:**

### T5. Find out the frequency resolution from the monitor manufacturer
- **Status:** [x]
- **Priority:** Low
- **Notes:** The freq can not be changes according to Elia

### T2. Research the heart
- **Status:** [x]
- **Priority:** Medium
- **Topics:** Long QT, Brugada, maybe Yoav's lab pages
- **Notes:** Done 2026-12-12.

### T8. Confirm whether classified Long QT data exists
- **Status:** [x]
- **Priority:** High
- **Description:** Ask the doctor whether classified Long QT samples are available; Boaz indicated that they may not be.
- **Notes:** The project priority is currently Brugada, but this determines whether a Long QT classifier is feasible. Done 2026-12-12: there are 2 classified data samples with Long QT, stored locally on Snir's PC.

### T10. Prepare for the meeting with Miri
- **Status:** [x]
- **Priority:** High
- **Description:** Finish the questions in `docs/planning/questions.md` before meeting Miri, schedule an appointment with Amit, and speak again with Einbar (former student).
- **Subtasks:**
  - [ ] Get access to Einbar & Eliah's and Amit's lab computers.
  - [ ] Ask them what they're going to present (what their final product includes).
  - [x] Prepare questions for Miri (in `docs/planning/questions.md`).
- **Notes:** Done 2026-12-17: the meeting with Miri, Boaz, Einbar & Eliah and Amit took place at Rambam (see `meeting_notes_2026-12-17_rambam.md`). Access to the previous teams' work moved to T12.
