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
- **Notes:**

### T4. Get access to a gpu station and move the data there.
- **Status:** [~]
- **Priority:** High
- **Notes:** - waiting for Mony's answer. waiting for 

### T10. Prepare for the meeting with Miri
- **Status:** [ ]
- **Priority:** High
- **Description:** Finish the questions in `docs/planning/questions.md` before meeting Miri, schedule an appointment with Amit, and speak again with Einbar (former student).
- **Subtasks:**
  - [ ] Get access to Einbar & Eliah's and Amit's lab computers.
  - [ ] Ask them what they're going to present (what their final product includes).
  - [ ] Prepare questions for Miri (in `docs/planning/questions.md`).
- **Notes:** The current reported data count is 12 Long QT recordings compared with 120 Brugada recordings, and the Brugada recordings appear to be Type 1 only. Validate the counts, labels, Brugada type, and patient-level independence before making a final project decision.

### T12. Add all previous projects to the repository
- **Status:** [ ]
- **Priority:** High
- **Description:** Add Amit's and Einbar & Eliah's projects (code, trained models, reports, presentations) to the repository, e.g. under `docs/refs/`, like Noam's project.
- **Notes:** Einbar & Eliah's lab documents (presentations etc.) are in Google Drive: https://drive.google.com/drive/folders/1M0PiNCct38L4ng0r_aggRQ4rRIHcGK0_. Their code and models depend on access to their lab computers (T10). Follow the data rules: no patient data in Git (keep it ignored, as with Noam's `data/` folder), and use Git LFS for large files such as model weights.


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
