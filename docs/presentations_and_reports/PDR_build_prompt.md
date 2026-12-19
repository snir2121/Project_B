# Prompt: build our PDR presentation

> Copy everything below the line into the agent session, and attach the lab template `PDR_presentation.pptx`.
> Before sending, fill in the two student last names (search for `[LAST NAME]`), and review the **proposed targets** on slide 4: they are our suggestions, not numbers anyone has agreed to.

---

You are building a PowerPoint presentation: the **PDR (Preliminary Design Review / specification) presentation** for a Technion Project B. I'm attaching the lab's template, `PDR_presentation.pptx`. Build the deck from that template and follow every requirement below. You have no other context about the project, so everything you need is in this prompt. Don't add facts that aren't here.

## 1. The project in short

- **Course:** Technion Project B, High-Speed Digital Systems Lab (HSDSL), ECE faculty. Semester: Winter 5787 (2026–2027).
- **Project number:** 11085 (part of general project 10699, "AI analyzer for Holter ECG signals").
- **Students:** Yoav [LAST NAME], Snir [LAST NAME]. **Supervisor:** Boaz Mizrachi.
- **Clinical partner:** a cardiologist at Rambam Hospital (Haifa) who specializes in inherited arrhythmias. In the slides, call her "the Rambam cardiologist" or "our clinical partner". Don't give her name.
- **Presentation date:** 2026-12-21. Audience: the supervisor and lab staff. Language: **English**.

**What the product is.** One software **plugin** for the Holter software the cardiologist already uses (Spacelabs "Sentinel"; the 12-lead Spacelabs Holter records 24 hours of ECG). The plugin reads the raw Holter recording and writes its findings back into her normal viewer as markings, so she doesn't need a separate app. It holds two AI models:
- **Brugada model:** built by another student team (Einbar & Eliah), who also build the plugin itself. **Not our part.**
- **Long QT model: our part, and the subject of this presentation.**

**What our Long QT model must do:**
1. **Find the wave points of each beat:** QRS onset, Q, R, S, and the T-wave end.
2. **Measure QT and compute QTc** (QT corrected for heart rate), only where the heart rate is **between about 50 and 120 bpm and stable** (no more than a 10 bpm change within a minute). Measure as many beats as possible over the 24 hours.
3. **Decide whether there is Long QT.** Normal QTc is up to **440 ms for men** and **460 ms for women** after puberty. When sex is unknown, use the stricter limit (440 ms).
4. **Identify the Long QT type:** **LQT1** (broad T wave), **LQT2** (notched or bifid T wave), **LQT3** (long flat ST segment, then the T wave), or **other**.

## 2. Facts you may use (and only these)

**Long QT syndrome (from our clinical partner):**
- It's an inherited (genetic) disease of the heart's ion channels. It prolongs ventricular repolarization, which shows as a long QT interval on the ECG, and it raises the risk of dangerous arrhythmias and sudden cardiac death.
- QT runs from the start of the QRS complex (ventricular depolarization) to the end of the T wave (end of repolarization). QTc corrects QT for heart rate. The standard formula is Bazett, QTc = QT / √RR (which formula our partner uses is still to confirm).
- About 38 genetic types are known. **Types 1, 2 and 3 cover about 95% of cases**, and each has a typical T-wave shape. LQT1 and LQT2 involve potassium channels; LQT3 involves a sodium channel.
- Because it's genetic, the abnormal shape is present in **every beat**, though more or less visible depending on heart rate. That's unlike Brugada, which comes and goes.
- Finding the **end of the T wave** is the hard part, especially with notched T waves (LQT2) and in treated patients.

**The clinical problem (motivation):**
- The cardiologist reads about **50 Holters a week (~10 a day)**, about **15–20 minutes each, so roughly 2.5–3 hours a day**.
- For QT she measures by hand with calipers on printed strips and enters the values into a spreadsheet: **about 10 measurements per Holter at most**, out of roughly 100,000 beats in 24 hours.
- She said **more measurements give a more reliable estimate of the patient's risk**, and that existing automatic QT tools are not accurate enough, mainly because of the T-wave end.
- Supervisor's success metric for the product: **she actually uses it, and it saves her time** (down from ~15 min per Holter, not adding time).

**Existing work we build on:**
- **Noam & Itamar (earlier project):** deep-learning wave segmentation (P wave / QRS / T wave / background) trained on public annotated ECG databases (e.g. LUDB), plus QT measurement on the Holters. Findings: a systematic QTc offset of about **30 ms** in clinical validation, and timing precision limited by the **128 Hz sampling rate (7.8 ms per sample)**.
- **Amit (earlier project):** a QT tool that measures QT/QTc automatically in windows and picks the strictest lead. It **does not identify the Long QT type**. Our partner's feedback: looks fine overall, maybe slight QT overestimation.
- **Einbar & Eliah (earlier project, now our partner team):** a Brugada model, 96.2% per-beat accuracy and AUROC 0.99 on their test set, with a review interface. They now build the plugin and keep improving the Brugada model.
- **Manual practice:** calipers + spreadsheet, ~10 measurements per Holter.

**Data:**
- **Holter recordings:** ISHNE `.ecg` format, **12 leads, 128 Hz, about 24 hours**. The sampling rate can't be increased at export.
- **Long QT data from our partner (expected end of January 2027, maybe the first ~5 recordings earlier):** her PDF reports from about 15 years of Holters, plus the matching Holter recordings, anonymized. Each PDF page shows one measured QTc and a heart-rate label (e.g. "HR 75"), with a time stamp pointing into the Holter. **Agreed assumption:** every beat on that page has about that QTc, with small variance. That gives us weak labels: one QTc value per page, matched to a known stretch of the recording. The data includes patients **without** Long QT, because she measures QTc in every Holter.
- **Available now:** 2 Long QT example recordings, plus public annotated ECG databases for wave-point training and testing.
- **Privacy:** all data leaving the hospital is anonymized and coded, under an approved ethics (Helsinki) protocol.

**Development environment:**
- Software: Python (NumPy, SciPy, pandas, PyTorch, scikit-learn, matplotlib), Git + GitHub (with Git LFS for large files), VS Code.
- Hardware: **no custom hardware design.** Platforms: the lab's GPU workstation for training (access being arranged), the Spacelabs 12-lead Holter as the data source, and the hospital PC running the Holter software as the deployment target, through the plugin.

**Dates:**
- PDR: 2026-12-21.
- **Midterm presentation: 2027-01-20** (from the course submission requirements; the lab handbook shows an earlier date, so note "to confirm" in the speaker notes).
- Final presentation and report: 2027-05-23.

## 3. Slide-by-slide plan

The lab requires these topics, in this order:
1. title
2. background and motivation
3. **measurable** goals
4. development environment
5. hardware and software block diagram
6. an explanation of every block
7. the midterm milestone
8. a **week-by-week Gantt chart up to the midterm**

The template has 8 slides: title, Project Overview, Objectives & Requirements, Existing Solutions, Proposed Solution, Implementation, Project Timeline (Gantt Chart), Thank you. Keep the template's design, and split or add slides as below. Aim for about 13–15 slides.

1. **Title.** Suggested title: "Long QT Detection and Typing in 24-Hour Holter ECG". Subtitle: "AI Analyzer for Holter ECG Signals, Project 11085". Students, supervisor, "Lab: HSDSL, ECE Technion", "Semester: Winter 2026–2027", and **"Specification (PDR) presentation"**. The template says "characterization presentation"; replace it.
2. **Background: Long QT syndrome.** A simple ECG beat diagram (drawn with shapes) marking Q, R, S, T and the QT interval. Key facts: inherited, risk of sudden cardiac death, QTc limits 440/460 ms, three main types ≈ 95%.
3. **Problem and motivation.** Manual measurement (~10 per Holter out of ~100,000 beats), 15–20 min per Holter, ~10 Holters a day, T-wave end hard, automatic tools not accurate enough. One line on why it matters: more measurements → better risk estimate.
4. **Project goals (measurable).** Three numbered cards, left to right, with arrows between them. Each card has two targets marked "*". Footnote: "* Proposed targets, to confirm with the supervisor and clinical partner."
   - **1 · Measure QT:** find Q, R, S, T; compute QTc. Targets: QTc error ≤ 20 ms, bias ≤ 10 ms (Noam's earlier offset was ~30 ms); Long QT sensitivity ≥ 90%, specificity ≥ 85%.
   - **2 · Classify the type:** LQT1 / LQT2 / LQT3 / other. Targets: per-patient accuracy ≥ 75%, checked against the cardiologist's labels.
   - **3 · Deliver in the plugin** (with the Brugada team). Targets: results shown in the Holter viewer; a 24 h Holter analyzed in ≤ 10 min.
   - Timeline strip: "Midterm (Jan 20): goal 1 working · Goals 2–3: after labeled data (end of Jan)". The wave-point target (≤ 20 ms, on public data at 128 Hz) goes in the speaker notes only. (Revised 2026-12-19; see `PDR_fix_goals_slide_prompt.md`.)
5. **Assumptions and constraints.**
   - 128 Hz sampling (7.8 ms per sample) limits timing precision.
   - Labeled Long QT data arrives only around end of January, after the midterm.
   - Labels are weak: one QTc per PDF page, and every beat on the page is assumed to have about that value.
   - Few patients per type, possibly.
   - Anonymization is slow, because only the cardiologist can do it.
   - The plugin interface depends on the Holter software's distributor (Ardon) and on the partner team.
   - Decision support only: the cardiologist makes the diagnosis.
6. **Existing solutions and their limits.** A small table: Manual / Noam & Itamar / Amit / commercial Holter QT tools. Columns: what it does, and its limitation (no typing, 30 ms offset, overestimation, few measurements, T-end inaccurate). Don't invent literature citations. If you think a literature line is needed, add `[ref]` placeholders for us to fill.
7. **The product: one plugin, two models.** A simple diagram: Holter software ↔ plugin, which holds the Brugada model (partner team) and the **Long QT model (us, highlighted)**. One line on who builds what.
8. **Block diagram (hardware + software, top level).** Draw it with editable PowerPoint shapes and arrows, not an image, in two rows:
   - **Inference path:**
     - 12-lead Holter → Holter software (Sentinel) → plugin input (raw ECG, ISHNE, 128 Hz) → [1] preprocessing and noise rejection → [2] beat detection and heart rate → [3] stable-heart-rate window selection (50–120 bpm, ≤ 10 bpm/min) → [4] wave-point detection (QRS onset, Q, R, S, T end) → [5] QT/QTc per beat and lead → [6] recording summary (median QTc, QTc by heart-rate band) → [7a] Long QT decision (440/460 ms) and [7b] type classifier (LQT1/2/3/other) → plugin output (markings + QTc values) → cardiologist's viewer.
     - Label each block with its number.
   - **Training path (dashed box):** public annotated ECG databases → train/test [4]. Cardiologist's PDF reports + matching Holters → [8] label extraction (time stamp, QTc, heart rate) and alignment to the recording → train and calibrate [4]–[7].
   - Use one color for **our** blocks and another for the **partner team's** (plugin input/output, Holter software). Keep to 4 colors or fewer.
9. **Block explanations (1–2 slides).** One short line per block, [1]–[8]. For example:
   - [1] removes baseline wander, powerline noise and artifacts.
   - [3] measures only where the heart rate is in range and stable.
   - [4] starts from Noam & Itamar's segmentation and Amit's tool, then improves on them.
   - [7b] works per beat and combines over the recording into one answer per patient.
   - [8] turns each PDF page into a weak label.
10. **Implementation: development environment.** Split the template's "Hardware Design" heading into "Hardware platforms" (no custom hardware; the platforms from section 2) and "Software tools" (the list in section 2). The software design is a Python package with modules matching the blocks, inside a Git repository.
11. **Data and evaluation plan.** The three data sources (public databases now, 2 example recordings now, partner's PDFs + Holters end of January). Evaluation: split by patient (family members on the same side). Metrics as in the goals slide. Wave points: error in ms. QTc: error and bias against her values. Long QT: sensitivity and specificity. Type: accuracy and a confusion matrix.
12. **Midterm milestone (2027-01-20): proof of feasibility.** An end-to-end pipeline that takes a 24-hour ISHNE Holter and outputs the wave points and QTc for every valid stable-heart-rate window, a recording-level QTc summary, and a Long QT yes/no. Wave-point error is measured on public annotated data at 128 Hz and compared with the earlier projects. The type classifier is designed, but trained after the labeled data arrives.
13. **Gantt chart, week by week, up to the midterm.** Build it as an editable PowerPoint table or shapes, with weeks as columns:
    - **W1** Dec 21–27
    - **W2** Dec 28–Jan 3
    - **W3** Jan 4–10
    - **W4** Jan 11–17
    - **W5** Jan 18–20 (midterm)

    | Task | Weeks | Owner |
    |---|---|---|
    | Set up environment, repo and GPU station | W1 | Both |
    | Set up shared data folder for the partner's data | W1 | Yoav |
    | Study Amit's and Noam & Itamar's code and results | W1–W2 | Both |
    | Holter reader and preprocessing [1] | W1–W2 | Snir |
    | Beat detection, heart rate, stable windows [2]–[3] | W2 | Yoav |
    | Wave-point detection: baseline, evaluate at 128 Hz [4] | W2–W4 | Both |
    | QT/QTc and Long QT decision [5]–[7a] | W3–W4 | Yoav |
    | Agree output format with the plugin team | W2–W3 | Both |
    | PDF label extraction design [8] | W3–W4 | Snir |
    | Type classifier design [7b] | W4 | Both |
    | Midterm presentation | W5 | Both |

    The owners are a suggestion; keep them editable. Mark a milestone diamond at W5. Below the chart, add one line for after the midterm: "Feb–May: labeled data → training and validation against the cardiologist's values, type classifier, integration into the plugin, final presentation and report (2027-05-23)."
14. **Summary.** Three or four lines: the goal, the approach, the midterm milestone.
15. **Thank you / questions.** Keep the template's slide.

## 4. Rules to follow

**Lab design rules (required):**
- Font at least **24 pt** for body text.
- At most **5–7 words per line** and **10 lines per slide**.
- Line spacing at least twice the font size.
- About **1 cm margins**.
- **At most 4 colors per slide.**
- Prefer diagrams to text, and make every label readable.

**Template rules:**
- Use the template's master, layouts and fonts.
- **Delete all placeholder text**. The template repeats "Goals: What are the intended outcomes?" and "Main Idea" on several slides; remove every leftover.
- No empty placeholders.

**Detail goes in the speaker notes:**
- Keep the slides short.
- Write the full explanation for each slide (2–5 sentences) in its notes, so we can present from them.

**Diagrams:**
- Draw the block diagram, the ECG beat sketch, the plugin diagram and the Gantt chart with native, editable PowerPoint shapes or tables.
- No raster images we can't edit.

**Content limits:**
- No patient data, patient stories, real patient numbers or the cardiologist's name or email.
- No medical claims beyond section 2.
- No invented citations or results. We have no Long QT results yet, so don't show any numbers other than the earlier projects' figures given above.

**Output:**
- Save as **`PDR_11085_LongQT.pptx`**. Don't overwrite the template.
- Render every slide to an image, if you can, and check for overflowing text, overlaps and leftover placeholders before you finish.

## 5. When you're done, report

- The slide list (number + title).
- Every placeholder you left for us to fill (e.g. last names, `[ref]`).
- Any place where you had to choose something not specified here.
- Any lab design rule you couldn't fully meet, and on which slide.
