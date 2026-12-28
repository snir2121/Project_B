# Feature ideas

<!--
AGENT NOTES: Candidate features for the product, for discussion with Boaz and Miri.
Nothing here is decided. Decisions go in project_plans.md ("Decisions"); tasks go in TODO.md.
When an idea is dropped or chosen, note it here with the date rather than deleting it.
History: started 2026-11-30 as pivot_ideas.md. Renamed and rewritten 2026-12-12, after the decision not to pivot:
the pivots were removed and only features of the product remain. Ideas 5 and 6 added 2026-12-12 (later ideas renumbered).
Ideas 16–21 (Long QT, our part) added 2026-12-17, after the work split with Einbar & Eliah.
-->

## Context

> **Update 2026-12-17:** our part is now the **Long QT model**. Einbar & Eliah build the Spacelabs plugin and keep improving the Brugada model, and the final product is one plugin with both models (see "Decisions", 2026-12-17, in `project_plans.md`). Our own ideas are in the new section **"Long QT model (our part)"** (ideas 16–21). Ideas 1–15 were written for a Brugada product. The Brugada-specific ones (3, 7–10, 12, 14, 15) now belong to Einbar & Eliah, and we can suggest them to them. Ideas 4–6, 11 and 13 also apply to Long QT and are noted there.

On 2026-12-12 we decided with Boaz **not to pivot** (see "Decisions" in `project_plans.md`). We will build on the previous projects, improve what's needed, add features, and deliver a complete product that the doctor (Miri) will use.

So every idea below is judged mainly by: **does it make the product more useful to Miri, and can we build it on top of what the previous teams delivered?**

What we're building on (details to confirm once we have access to their work, see T10 and T12 in `TODO.md`):

- **Amit's project:** trained models to identify Brugada and Long QT.
- **Einbar & Eliah's project:** trained models to identify Brugada.
- **Noam & Itamar's project** (`docs/refs/Noam_project/`): wave segmentation (P / QRS / T), QT measurement, Brugada window extraction.
- **The doctor's requirements** (`docs/research/rambam_doctor/Meeting_Summary.html`): a 24-hour analysis that reports presence, burden (percentage of the recording with the pattern) and a 1–3 score, not just "sick / healthy."

Each idea lists what it is, why it helps, how, and how much R&D it needs.

---

## Building on the previous projects

### 1. Compare the previous teams' models on one test set

**What:** Run Amit's and Einbar & Eliah's Brugada models (and Amit's Long QT model) on the same patient-split test set, with the same metrics.

**Why:** we need to decide what to reuse. Their reported results were measured on different data and splits, so they can't be compared directly. This is the basis for choosing the product's model.

**How:** collect their code and trained models (T12), define one shared test set split by patient, and report the metrics in `project_plans.md` ("Evaluation requirements"): sensitivity, specificity, AUROC, AUPRC, false positives per hour.

**R&D:** low. **Product value:** high (it decides the core of the product).

### 2. Combine the best parts into one pipeline

**What:** One pipeline from a raw ISHNE `.ecg` file to the doctor's report, using the best model per task: Brugada from one team, Long QT from Amit, segmentation from Noam, possibly an ensemble if it measurably helps.

**Why:** the previous projects are separate research prototypes. The product needs one tool that does it all.

**R&D:** low to medium (mostly engineering). **Product value:** high.

---

## Product and client features

### 3. Doctor review tool with active learning

**What:** A viewer that shows each recording's 24-hour timeline, jumps to the model's top candidate Brugada windows, and lets Miri confirm or reject each with one click. Every answer becomes a window-level label (which our data lacks), and the model retrains on them, asking next about the windows it is least sure of.

**Why:** turns the doctor's limited time into clean labels, and shows her exactly why the system flagged a recording. Already part of stage 5 of the initial plan.

**R&D:** medium (active learning). **Product value:** high.

### 4. 24-hour report with burden and score

**What:** An automatic report per recording, matching the doctor's requirements: presence (yes / no), burden (percentage of valid recording time with the pattern), a 1–3 score, the leads involved, and example strips of the strongest windows.

**Why:** this is the output Miri actually asked for.

**R&D:** low. **Product value:** high. Needs Miri to define the thresholds between scores 1, 2 and 3.

### 5. Export results as PDF and as a file the product can load back

**What:** Export each analysis in two formats:
- **PDF**, for people: the report from idea 4, with results, recommendations and example ECG strips, ready for the patient file or to send to a colleague.
- **A structured file** (e.g. JSON, with CSV tables) for the product: the recording reference, detections with timestamps and confidence, burden, score, the doctor's review decisions and comments. It can be **uploaded back into the product** to reopen a case without re-running the analysis, compare a patient's recordings over time, or share a reviewed case between users.

**Why:** a PDF alone is a dead end: the product can't read it back. The structured file keeps the work (including the doctor's review from idea 3) reusable. This also depends on Miri's answer to how she wants the output (question 8 in `questions.md`).

**How:** define one versioned export format early, and make the PDF a rendering of the same data, so the two never disagree.

**R&D:** low. **Product value:** high.

### 6. Classify detections by confidence: high, medium, low

**What:** Group the product's identifications (each detected window, and each recording's overall result) into **high, medium and low probability**, instead of showing raw model scores. The review tool (idea 3) can then show high-confidence findings first, and treat low-confidence ones as "please check."

**Why:** a doctor can act on "high / medium / low" more easily than on "0.73," and it tells her where to spend her review time. Note that this is different from the doctor's 1–3 score (idea 4): the score is about **how much** of the recording shows the pattern, while these categories are about **how sure** the model is.

**How:** calibrate the model's probabilities on the validation set (so that "80%" really means right about 80% of the time), then choose the category thresholds together with Miri, based on the false-positive and false-negative trade-off she accepts (question 4 in `questions.md`). Report how accurate each category is on the test set.

**R&D:** low to medium (calibration). **Product value:** high.

### 7. Noise and artifact detector

**What:** The cardiologists marked hundreds to thousands of `Artefact` segments per recording. Train a model to detect noisy segments, and exclude them from the burden calculation and the review queue.

**Why:** noise caused much of Noam's trouble, and the burden is only meaningful over "valid" recording time, as the doctor's requirements say.

**R&D:** low to medium. **Product value:** medium to high.

---

## Model improvements (some R&D)

### 8. Learn where in the 24 hours the Brugada is (multiple-instance learning)

**What:** Our labels are per recording ("this patient has Brugada"), but the Type 1 pattern may appear in only a few minutes of 24 hours. Multiple-instance learning (MIL) treats each recording as a "bag" of about 8,600 ten-second windows, scores every window, and trains only on the recording label, so the model learns which windows carry the evidence.

**Why:** gives a better recording-level classifier than copying the recording label onto every window, and a timeline of where the pattern appears. That timeline feeds the burden (idea 4), the confidence categories (idea 6) and the review tool (idea 3). The doctor's sparse marks can then test whether the model points to the right moments.

**R&D:** medium to high. **Product value:** high.

### 9. Is the model really detecting Brugada? Doctor's rule vs. ML, and shortcut checks

**What:** Implement the doctor's explicit rule (J-point above 0.2 mV plus a coved, downward-sloping ST segment on V1–V3, and V5–V6 in high-lead recordings) and compare it with the models. Check that models don't rely on shortcuts that differ between the groups but aren't Brugada: recording length, recording year, file batch (e.g. the recovered control files), age, sex, noise level.

**Why:** a doctor will trust the product only if it's right for the right reasons. Saliency maps also make the review tool more convincing.

**R&D:** medium. **Product value:** medium to high.

### 10. Which leads matter

**What:** Measure accuracy when the model sees only some leads: all 12, V1–V3, one lead, standard leads only, high leads only. Each recording probably has standard and high leads at the same time, so the comparison can be made within the same recordings.

**Why:** tests the doctor's lead guidance with data, and tells the product which leads to show and analyze.

**R&D:** low to medium. **Product value:** medium.

### 11. Beat the 128 Hz limit for wave timing

**What:** Noam concluded that timing precision is capped by 128 Hz sampling (7.8 ms steps). Compare classical interpolation and learned super-resolution (trained on public 500 Hz data, downsampled), and measure whether QT and J-point / ST measurements improve.

**Why:** relevant to Amit's Long QT model and to the J-point measurement in the doctor's Brugada rule.

**R&D:** medium. **Product value:** medium (higher if Long QT is part of the product).

### 12. Check that it works outside Rambam (external validation)

**What:** Test the chosen model on an outside Brugada dataset, for example a public Brugada ECG dataset on PhysioNet if one is available and its license allows.

**Why:** shows whether the product generalizes beyond the recordings it was trained on.

**R&D:** low to medium. **Product value:** medium.

---

## Retrospective studies (use the data we have, little or no new modeling)

### 13. How much monitoring is needed

**What:** Using the chosen model, measure how detection accuracy depends on how much recording it sees: 24 hours vs. 12, 6, 1 hour, 10 minutes, a single 10-second ECG; night only vs. day only. Use only full-length recordings, since some are as short as about 1.5 hours.

**Why:** a clinical question Miri may care about: could monitoring be shorter, or focused on certain hours?

**R&D:** low (once a model exists). **Product value:** medium.

### 14. Short vs. long review windows

**What:** On the same recordings, compare fixed short review windows against longer review windows, and report how often each strategy captures at least one confirmed Type 1 segment.

**Why:** shows how a doctor should review a recording (or how the product should present it) to avoid missing Type 1 segments. It uses the cardiologist's confirmed Type 1 marks, so it needs no trained model and can run early.

**Note:** decide what counts as "confirmed": the marks include uncertain ones (`Type 1 Brugada SL?`) and borderline ones (`bor Type 2`).

**R&D:** low. **Product value:** medium.

### 15. When does Brugada appear

**What:** Brugada ECG changes are known to fluctuate and are often reported to be more pronounced at rest and at night. Measure when Type 1 events occur across all Brugada recordings: time of day, heart rate, heart-rate variability.

**Why:** could tell the product which hours to prioritize in the review queue, and gives Miri findings about her own patients.

**R&D:** low (from the doctor's marks) to medium (from idea 8's timelines). **Product value:** medium.

---

## Long QT model (our part, added 2026-12-17)

Requirements come from Miri at the 2026-12-17 meeting (see `meeting_notes_2026-12-17_rambam.md`, section 5). Ideas 11 (beat the 128 Hz limit) and 13 (how much monitoring is needed) apply here too.

### 16. Wave-point detection per beat (the base of everything else)

**What:** For every beat, find QRS onset, the Q, R and S points, and the T-wave end. Start from Noam & Itamar's segmentation and Amit's QT tool, and compare them on the same data.

**Why:** QT, QTc and the type all depend on it. Miri says the T-wave end is the hard part, especially in LQT2 (notched T) and in patients on medication.

**R&D:** medium. **Product value:** high (required).

### 17. Many QTc measurements over 24 hours, not 10 by hand

**What:** Measure QTc on every valid beat or window: heart rate between ~50 and 120 bpm, stable (≤10 bpm change within a minute), not noisy. Report the distribution: median QTc, QTc per heart-rate band, and the share of time above the limit. Show it as a QTc-vs-heart-rate plot.

**Why:** Miri does about 10 measurements by hand. She said many more measurements give a better risk estimate, which is the tool's main value for Long QT.

**R&D:** low to medium. **Product value:** high.

### 18. Learn from Miri's PDF reports (weak labels)

**What:** Use her 15 years of PDF reports as labels. Each page gives one QTc at a known time in the Holter, and we may assume every beat on the page has about that QTc. Train or calibrate the QT measurement so that its average on the page matches her number.

**Why:** it's a large labeled dataset that costs Miri almost no new work, because the measurements already exist.

**R&D:** medium. **Product value:** high. Needs reading the time stamp and QTc value from each PDF page, and lining the strip up with the Holter.

### 19. Long QT type classification (LQT1 / LQT2 / LQT3 / other)

**What:** Classify the T-wave morphology: broad T (LQT1), notched or bifid T (LQT2), long flat ST then T (LQT3), else "other". Since the type is a property of the patient and shows in every beat, classify per beat and combine over the recording for one answer per patient, with a confidence.

**Why:** Miri asked for it. Amit's tool doesn't do it.

**R&D:** medium to high. Depends on how many labeled patients of each type we get. **Product value:** high.

### 20. Show the measurement points in Miri's viewer

**What:** Through the plugin, mark where the model measured: QRS onset and T-wave end, with the QTc value. Miri can confirm a measurement or drag the point, and her corrections become training labels. Boaz suggested this at the meeting [1:09].

**Why:** she can check the tool in seconds, and it builds trust. It needs the output format agreed with Einbar & Eliah (the plugin team).

**R&D:** low (for us). **Product value:** high.

### 21. Choose the QT correction formula with Miri

**What:** Implement the formula Miri uses in her Excel sheet (Bazett, according to Amit's documentation), and maybe show Fridericia as well, since Bazett is known to over-correct at high heart rates.

**Why:** our QTc must match her numbers to be comparable with her reports.

**R&D:** low. **Product value:** medium.

---

## Summary

| # | Feature | Group | R&D | Product value |
|---|---|---|---|---|
| 1 | Compare previous models on one test set | Building on previous projects | Low | High |
| 2 | Combine into one pipeline | Building on previous projects | Low–Med | High |
| 3 | Doctor review tool with active learning | Product | Medium | High |
| 4 | 24-hour report with burden and score | Product | Low | High |
| 5 | Export as PDF and as a loadable file | Product | Low | High |
| 6 | Confidence categories: high / medium / low | Product | Low–Med | High |
| 7 | Noise and artifact detector | Product | Low–Med | Med–High |
| 8 | Where in 24 hours (MIL) | Model | Med–High | High |
| 9 | Rule vs. ML, shortcut checks | Model | Medium | Med–High |
| 10 | Which leads matter | Model | Low–Med | Medium |
| 11 | Beat the 128 Hz limit | Model | Medium | Medium |
| 12 | External validation | Model | Low–Med | Medium |
| 13 | How much monitoring is needed | Study | Low | Medium |
| 14 | Short vs. long review windows | Study | Low | Medium |
| 15 | When does Brugada appear | Study | Low–Med | Medium |
| 16 | Wave-point detection per beat | Long QT (ours) | Medium | High |
| 17 | Many QTc measurements over 24 h | Long QT (ours) | Low–Med | High |
| 18 | Learn from Miri's PDF reports | Long QT (ours) | Medium | High |
| 19 | Long QT type classification | Long QT (ours) | Med–High | High |
| 20 | Show measurement points in Miri's viewer | Long QT (ours) | Low | High |
| 21 | Choose the QT correction formula | Long QT (ours) | Low | Medium |

Order for our part: 16 → 21 → 17 → 18 → 19, with 20 once the plugin's output format is agreed. Ideas 1–15 (Brugada product) were ordered 1 → 2 → 4 + 5 → 6 → 3; they are now Einbar & Eliah's to decide.

## Questions to settle

- What exactly did each previous team deliver (models, code, GUI, results)? (T12)
- ~~Is Long QT part of the product?~~ Yes, answered 2026-12-17: it's our part.
- ~~Which QT correction formula does Miri use?~~ Bazett, on all 12 leads (from Amit's documentation, 2026-12-28).
- How many patients of each Long QT type will we have, and where do the type labels come from? (Idea 19)
- What format does the plugin accept for our markings? (Idea 20, with Einbar & Eliah)
- For Einbar & Eliah, if they take ideas 4 and 6: what thresholds define scores 1, 2 and 3, and the high / medium / low confidence categories?
