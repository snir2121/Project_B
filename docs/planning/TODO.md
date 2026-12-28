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

### T4. Get access to a gpu station and move the data there.
- **Status:** [~]
- **Priority:** High
- **Notes:** - waiting for Mony's answer. waiting for 

### T12. Add all previous projects to the repository
- **Status:** [~]
- **Priority:** High
- **Description:** Add Amit's and Einbar & Eliah's projects (code, trained models, reports, presentations) to the repository, e.g. under `docs/refs/`, like Noam's project.
- **Notes:** Einbar & Eliah's lab documents (presentations etc.) are in Google Drive: https://drive.google.com/drive/folders/1M0PiNCct38L4ng0r_aggRQ4rRIHcGK0_. Their code and models depend on access to their lab computers. 2026-12-19: the previous teams offered to share their Git repos with our GitHub accounts (`yoavGT`, `snir2121`). Priority for us: Amit's QT tool and Noam's segmentation (Long QT starting points). Follow the data rules: no patient data in Git (keep it ignored, as with Noam's `data/` folder), and use Git LFS for large files such as model weights. 2026-12-28: we have access to Amit's Git repo: https://github.com/Amit-Lotan/AI-ECG-analyzer- (private). Amit agreed that we use his work. **Don't copy the whole repo into ours:** it contains recording and patient IDs, its README says it must stay private, and our repo is public. Clone it separately. Still missing: Einbar & Eliah's code and models (we have their Drive link, but no Git link).

### T14. Study the Long QT starting points
- **Status:** [ ]
- **Priority:** High
- **Owner:** Yoav & Snir
- **Description:** Go over Amit's QT tool and Noam & Itamar's wave segmentation and QT measurement (`docs/refs/Noam_project/`): what they detect (Q, R, S, T points), how accurate they are, and what's missing for our Long QT model (type classification, heart-rate rules). Test them on the Brugada and normal Holters, not on `LQT_TEST_N` (unverified, see T8).
- **Notes:** Added 2026-12-19. Amit's code is available since 2026-12-28 (T12). In his repo, start with `docs/PROJECT_HANDOVER.md`, `docs/MODEL_CARD_qt.md` and `docs/QT_MEASUREMENT_DECISION.md`; main points are in `project_plans.md`, "Previous projects". See ideas 16–21 in `feature_ideas.md`.

### T15. Build the signal pipeline (before the midterm)
- **Status:** [ ]
- **Priority:** High
- **Description:** Read the 24-hour ISHNE Holter files, filter the signal, detect R-peaks, compute heart rate and keep only stable windows.
- **Notes:** Added 2026-12-28. Phase 1: must be ready for the midterm on Jan 11 (the PDR timeline said Jan 20). Owner: Yoav & Snir (not split yet). Check first what we can reuse from Amit's repo: it already has an ISHNE reader, signal processing and stable-heart-rate selection.

### T16. Wave-point detection and QTc (first version before the midterm)
- **Status:** [ ]
- **Priority:** High
- **Description:** Wavelet-based detection of QRS onset, Q, R, S and T-wave end; then QT and QTc per beat, median per stable window, and a summary per recording.
- **Notes:** Added 2026-12-28. PDR timeline: Jan 4 – Feb 1, with a working end-to-end version for the midterm. Needs T14 and T15. Check that QTc of the normal patients falls in the normal range. Owner: Yoav & Snir (not split yet). Compare with Amit's QT rule (tangent T-end, longest agreeing lead) as the baseline.

### T17. Decide how to measure the wave-point error
- **Status:** [ ]
- **Priority:** Medium
- **Description:** The Rambam data has no marked wave points. Test on public annotated data (allowed for testing only, 2026-12-28), and also mark a small set of Rambam beats ourselves and ask Miri to spot-check them.
- **Notes:** Added 2026-12-28. See `project_plans.md`, "Evaluation requirements". The 12 QTc values stored with the two `LQT_TEST_N` recordings are unverified, so don't use them as a reference.

### T18. Design the type classifier (before the midterm)
- **Status:** [ ]
- **Priority:** Medium
- **Description:** Design the 1D CNN on median beats and the feature-based baseline, so they are ready to train when the labeled data arrives.
- **Notes:** Added 2026-12-28. Needs an answer from Miri on where the type labels come from (`questions.md`). Owner not set.

### T19. Midterm presentation
- **Status:** [ ]
- **Priority:** High
- **Description:** Present the end-to-end pipeline and the type classifier design.
- **Notes:** Added 2026-12-28. **Date: 2027-01-11** (from Yoav, 2026-12-28). This replaces the Jan 20 date in the PDR.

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
- **Notes:** The project priority is currently Brugada, but this determines whether a Long QT classifier is feasible. Done 2026-12-12: there are 2 classified data samples with Long QT, stored locally on Snir's PC. **Correction 2026-12-28:** these two files (`LQT_TEST_N`) are unverified. Miri said she had not given any Long QT data before, so we don't know where they come from. Amit's documentation says they are not labeled Long QT and that their QTc values are normal. Treat it as having no Long QT data until Miri's arrives.

### T10. Prepare for the meeting with Miri
- **Status:** [x]
- **Priority:** High
- **Description:** Finish the questions in `docs/planning/questions.md` before meeting Miri, schedule an appointment with Amit, and speak again with Einbar (former student).
- **Subtasks:**
  - [ ] Get access to Einbar & Eliah's and Amit's lab computers.
  - [ ] Ask them what they're going to present (what their final product includes).
  - [x] Prepare questions for Miri (in `docs/planning/questions.md`).
- **Notes:** Done 2026-12-17: the meeting with Miri, Boaz, Einbar & Eliah and Amit took place at Rambam (see `meeting_notes_2026-12-17_rambam.md`). Access to the previous teams' work moved to T12.

### T3. PDR presentation on 2026-12-21
- **Status:** [x]
- **Priority:** High
- **Notes:** 2026-12-19: present the new goal: our part is the Long QT model (wave points, QT/QTc, Long QT yes/no, type 1/2/3/other), inside one plugin for Miri's Spacelabs software that also holds Einbar & Eliah's Brugada model. Requirements and data plan are in `project_plans.md` ("Decisions", 2026-12-17). Use the PDR template in `docs/lab_docs/presentations tampltes/`. Done 2026-12-21: presented, it went well.

### T13. Send Miri a shared Drive link for the Long QT data
- **Status:** [x]
- **Priority:** High
- **Owner:** Yoav
- **Description:** Create a shared Google Drive folder and send Miri the link, so she can upload her Long QT PDF reports and the matching Holter recordings (anonymized). The old shared Drive was Noam's, and he has graduated.
- **Notes:** Agreed at the Rambam meeting, 2026-12-17. Miri's target for the data is end of January 2027, maybe the first ~5 earlier. Keep the folder private (only us and Miri), since it will hold patient data. Don't sync it into the Git repo. Done (confirmed 2026-12-28): Yoav sent Miri the link. Waiting for the data.
