# Meeting notes: Rambam, 2026-12-17

**Source:** automatic transcript (Hebrew Whisper model, ivrit.ai) of a 1 h 50 min phone recording. There is no speaker separation, so names are inferred from context. Timestamps [h:mm] point to the transcript so you can check anything that matters.
**Present (as far as the recording shows):** Miri, Boaz, Elia (and probably Einbar), Amit, Yoav, Snir.
**Conventions:** **[unclear]** = audio or speaker uncertain. **(interpretation)** = my reading, not something that was said.

---

## 1. Decisions and direction

- **POC is done; now the goal is a real product.** (Boaz, [0:56]) The results show the idea is feasible. The next stage is solving Miri's real problem: the time she spends on each Holter. Boaz was explicit that this should be a real product that gets used, not a typical Technion project.
- **Integrate with Miri's existing Holter software instead of building a separate app.** Miri said it would be more convenient if the tool connected to her current system [0:37]. Boaz turned this into the plan [0:46–0:51]: a **plugin** for the Spacelabs software, working in both directions:
  - **Inbound:** read the raw Holter data from their files. No need for their annotations.
  - **Outbound:** write our Brugada beat markings back into their file format, so they show up in Miri's normal viewer in a separate color ("pink for Brugada").
  - The plugin is installed on the same computer as the Spacelabs software. Retraining from Miri's labels runs in the background.
- **Success metric** (Boaz, [0:50]): Miri actually uses it, and it cuts her ~15 min per Holter down to about 6–10 min instead of adding time.
- **Two tracks** (Boaz, [0:47]):
  - *Commercial:* Rambam invested money, and the Technion holds IP. A green light is needed before integrating with the company. Boaz floated selling the technology to the company, and the students possibly becoming founders [0:46, 0:54]. He also said the agreement with Rambam may need to be reorganized [1:44].
  - *Technical:* the product definition plus the API/file interface.
- **Long QT is in scope alongside Brugada** [0:01, 1:00]. Boaz's position: LQT reuses about 97–99% of the Brugada pipeline (beat detection and wave segmentation), and the QTc calculation itself is a simple formula [1:01–1:05].
- **Division of work (agreed between the teams after the meeting):** Yoav & Snir build the **Long QT model**; Elia & Einbar build the **Spacelabs plugin**. The final product is **one plugin** that includes both the Brugada model and the Long QT model. See section 4.

## 2. Miri's answers to our planned questions

| # | Question | Answer |
|---|---|---|
| 1 | Brugada and Long QT, or one? | **Both.** Miri will supply labeled LQT data [0:01, 1:00]. |
| 2 | Brugada Type 1 only, or other patterns? | **Not asked directly.** Related: she gave only clear-cut cases on purpose, no borderline ones [0:09]. In real Holters the pattern appears gradually (normal → borderline → diagnostic), not all at once [0:22]. |
| 3 | Clinically useful timing accuracy (ms)? | **No number given.** For QT she said "accuracy there is really very important" [1:01]. Within one PDF page the QTc should be nearly constant across beats [1:21]. |
| 4 | Detection performance; worse to have FP or FN? | **Not answered for Brugada.** For LQT the answer was that it's a measurement (regression), not a classification. LQT is genetic and visible in every beat, unlike Brugada, which comes and goes [1:21–1:22]. |
| 5 | Her vision / features? | End goal: open a recording, see "Brugada / not Brugada" plus a percentage, and trust it. In her words, "my goal is not to do labeling at all" [0:17–0:18]. She wants it inside her existing system [0:37]. She was interested in **burden** as a possible risk marker, since it's hard to judge by eye [0:10–0:11]. She also wants **day vs night** separation, because the pattern shows more at rest and at night [0:11–0:13]. She does **not** want to type in diary times by hand; detecting sleep from heart rate is fine with her. |
| 6 | How she reviews a Holter today | **Spacelabs software** ("Sentinel"). A nurse unloads the device (memory card on older units, USB cable on newer ones). Miri first cleans the noise by marking artifacts, because the software flags a lot of noise as ventricular arrhythmias. Then she picks the leads, plays the recording at speed, stops on findings, labels them with preset names and adds strips to the report [0:38–0:45]. **About 15–20 min per Holter. About 50 patients/week, nearly all with Holters (~200/month), so roughly 10/day, or about 2.5–3 h/day** [0:31–0:33]. She checks every Holter for Brugada, to rule it out [0:31]. Screening vs second opinion was not asked as such, but her end goal implies the model runs first and she confirms. |
| 7 | Who will use it? | **Not discussed.** Only Miri was mentioned as a user; the nurse unloads the devices. |
| 8 | Output format | Her report today is a **PDF** with selected strips plus standard items such as min/max heart rate [0:45]. Our output, per the plan: markings inside Spacelabs plus the burden %. |
| 9 | Did she mark every Type 1 segment? | **No. She labels samples**, because labeling everything "would take a whole day" [0:28]. Many sick patients show the pattern across almost the whole Holter, and she knows which ones. Taking ±10 beats around her marks is safe [0:28]. Patients she marked as **healthy have no Brugada at all**, so every beat from them can be used as healthy [0:27–0:28]. Some sick patients have no healthy beats at all [0:15]. |
| 10 | More data coming? | **Yes, mainly LQT.** She has 15 years of QT measurements in PDF reports, from every Holter she read, including patients without LQT ("a ton of data"), plus the matching Holters [1:11, 1:16]. Target: **end of January**, maybe the first ~5 earlier [1:48–1:49]. She can also identify patients who had significant arrhythmic events, so burden can be checked against outcomes [0:13]. |
| 11 | Communication / sync | **Not discussed.** |

**Boaz's plan for the two systems:** see sections 1 and 4. At the start [0:00] he said the two groups work separately on the same data and requirements, and may cooperate if they want. Later he proposed splitting the work by function [0:59–1:05].

## 3. Reactions to the systems

**Elia & Einbar's system (presented first, [0:01–0:31])**
- Numbers presented: **96.2% per-beat accuracy** on the test set and **AUROC 0.99**. The unit is per beat and per lead: each lead is treated as a separate potential patient. Test set: about **8,190 beats** (sick and healthy) from **17 patients** **[unclear: "12" was also said]**. They had 100k+ beats in total but used only clearly labeled ones, and downsampled healthy beats to balance the classes. Sensitivity on sick beats is about 96% [0:26].
- Per-patient chart: one sick patient had only ~79% of sick beats detected, and one healthy patient had false positives. **Miri asked for the patient numbers so she can check who they are** [0:09].
- UI demo: two modes (Miri labels first / model labels first), noise filtering (baseline wander, powerline), burden %, jumping between sick segments, a **beat inspector** showing J-point and slope, keyboard shortcuts, confirm/reject, and "sick only" / "non-sick only" filters. Only beats Miri reviewed are saved for training [0:14–0:27].
- **Miri's reactions:**
  - Asked several times what the percentages are computed over (beats, Holters or patients).
  - Was surprised the demo showed an abrupt change, since real Holters change gradually.
  - Said she does not go through every beat.
  - Prefers integration over a separate app.
- **Boaz's compromise on labeling** [0:15–0:16]: training needs exact ground truth for both healthy and sick. So Miri labels, for example, ~100 healthy + ~100 sick beats per recording. Tens to a few hundred per patient should be enough, and the UI should make that a minute or two of clicking.

**Amit's system (presented [1:29–1:38])**
- QT tool: windows with automatic QT/QTc. It picks the strictest lead. When sex is unknown it uses the stricter threshold. It does **not** identify LQT types.
- Brugada view: confidence % per decision, which lead shows it most strongly (e.g. V6), and the option to add Type 1 labels.
- **Miri:** looks fine overall, maybe slight QT overestimation; the interface looks fine. Normal QTc is up to 440 ms for men and 460 ms for women after puberty.

## 4. Division of work: who does what

**Agreed split (per Yoav, after the meeting):**
- **Yoav & Snir: Long QT model.** It must:
  1. Find the wave points of each beat (Q, R, S, T; at least QRS onset and T-wave end).
  2. Measure QT, compute QTc, and decide whether there is Long QT. Measure only at a stable heart rate of about 50–120 bpm, and take as many measurements as possible (see section 5).
  3. Identify the morphology type: LQT1, LQT2, LQT3, or "other".
- **Elia & Einbar: the Spacelabs plugin** (reading Holter files in, writing markings back out), working with Ardon, **and they keep improving the Brugada model**.
- **Final product: one plugin** that includes both the Brugada model and the Long QT model.
- Still to do: confirm the split with Boaz, as he asked [1:49].

**What the recording says:** the transcript is contradictory [1:05]. Boaz first says "you" do the interface and "they" improve Brugada and do QT, then repeats it the other way around. He said explicitly that it was **not final**: the teams should agree between themselves, then close it with him [0:59–1:00, 1:49]. The interpretation in the first version of this summary (Yoav & Snir on integration) was wrong.

## 5. Requirements and feature requests

**Long QT (from Miri, [1:01–1:25])**
- QT is measured from the start of the QRS to the end of the T wave. QTc is heart-rate corrected; she uses an Excel sheet with the standard formula.
- **Measure only when HR is between ~50 and 120 bpm and stable** (≤10 bpm change within a minute). The lower bound was said once as **55** [1:02] and once as **50** [1:25]. Confirmed later in writing: **55**.
- **As many measurements as possible.** She does about 10 by hand; the tool's value is doing many more, which means a better risk estimate.
- **Classify morphology:** LQT1 (broad T), LQT2 (notched/bifid T), LQT3 (long flat ST, then T), else "other". These three cover ~95% of cases; 38 genetic types are known. LQT morphology is present in every beat.
- The end of the T wave is the hard part, especially for LQT2. She showed difficult real examples.

**Brugada / product**
- Burden: % of beats with the pattern, counted per beat, not per lead.
- Day/night split, with night detected from heart rate; Boaz suggested splitting by HR levels.
- Burden vs patients with known arrhythmic events (Miri to identify them).
- Markings shown inside Spacelabs.

## 6. Data

- **LQT data format agreed** [1:16–1:24]: her PDF reports, plus the matching raw Holters. They are linked by patient code and Holter date. Each measured strip in a PDF has a time stamp into the Holter, so the segment can be found and lined up with the PDF. Each PDF page shows one QTc value, labeled by heart rate (e.g. "HR 75"). **Assumption agreed:** every beat on that page has about that QTc, with small variance [1:21].
- Boaz's idea of OCR-ing ECG images from the PDFs was discussed; the team thought it heavy and inaccurate because of the resolution [1:12–1:13].
- **Transfer:** a shared Drive. The old one was Noam's, and he has graduated, so a new link is needed [1:47–1:48].
- **Privacy:** data leaving Rambam (including to the Technion) must be coded/anonymized. There is Helsinki approval. The PDFs contain the real patient ID number, which has to be removed; assistants can do that part. Holter files have to be de-identified by Miri herself (remove the name, export, restore the name), and she can't delegate it. This is the **bottleneck** [1:19, 1:26–1:28]. Rambam has no internal AI tools or Copilot.
- **Sampling-rate issue** (raised by the team): earlier QT measurements were imprecise because of the low sampling rate. Boaz thinks a higher export rate may be a configuration setting. Miri thinks Alon told her it was already the maximum. **Open** [1:46–1:47].

## 7. Deployment at Rambam

- Options the team presented [0:35–0:37]: (1) read the recordings Miri already saves, with minimal friction; (2) a desktop app backed by the hospital's own servers, with everything internal.
- Direction now: the plugin on the same computer as the Spacelabs software (section 1).
- Installing anything on hospital computers needs approval and a security/virus check [1:28].
- **Spacelabs** (US company) makes the Holters and the software; Miri bought the system about 15 years ago. It is a 12-lead Holter, which is uncommon. **Ardon** (Israeli distributor; spelled with א according to Miri) is owned by **Alon**, a Technion graduate who has programmers and was interested in Brugada [0:39, 0:52, 1:44–1:46].

## 8. Action items

| Owner | Action | Deadline |
|---|---|---|
| Elia | Send a meeting summary to everyone (Boaz asked) [0:57, 1:49] | not set |
| Miri | Set up a call with Alon (Ardon) for the whole group, ~30–60 min. Alon replied that he is abroad (Canada), so it will happen when he's back [1:38, 1:44] | when Alon returns |
| Miri | Get the commercial/legal green light from Rambam's side (Boaz mentioned Rambam's incubator) [0:58] | Boaz estimates 1–2 weeks of talks [1:00] |
| Elia & Einbar (plugin team) | Write an organized email defining the interface both ways (input files; output annotation format) before the call [0:58] | before the Alon call |
| Yoav & Snir (Boaz asked them in the meeting, before the split was agreed) | Research Spacelabs and its devices [1:46] | before the Alon call |
| Yoav | Send Miri a shared Drive link for the LQT data [1:47–1:48] (in the meeting Boaz said "the interface person"; the teams agreed Yoav sends it) | soon |
| Miri | Upload LQT PDFs + matching Holters, anonymized; try to send the first ~5 earlier [1:48–1:49] | end of January |
| Elia & Einbar | Give Miri the patient numbers of the outlier patients [0:09] **(interpretation: implied, not formally assigned)** | not set |
| Both teams | Agree on the division of work, then confirm it with Boaz [1:49] | not set |
| Team(s) | Draft a conference abstract and send it to Miri ahead of the deadline [1:39–1:42] | Jan 15 (final), Miri wants it about a week before |

**Next meeting:** not set. Next step is the call with Alon.

## 9. Conference

National cardiology conference, **June 7–8**, usually in Tel Aviv. **Abstract: up to 300 words, in English, deadline Jan 15**, with Miri reviewing it first. The Brugada results are mature enough. The talk could cover the AI approach, its advantages and the results (beats tested, data). It may be accepted as a poster or a short talk, and there may be an AI-in-medicine session. Boaz suggested listing "the three of you" as authors **[unclear who]**, with one person presenting. Results obtained after the abstract can still be presented [1:42].

## 10. Open questions and disagreements

1. ~~Division of work between the teams~~ Agreed: Yoav & Snir on Long QT, Elia & Einbar on the plugin (section 4). Still to confirm with Boaz.
2. How Miri will label: she does not want to review every beat, and the team needs exact labels. Boaz's ~100+100-per-recording compromise was not explicitly accepted by Miri.
3. Brugada: whether false positives or false negatives are worse, and the target performance (not asked).
4. Required timing accuracy in ms (not given).
5. ~~HR lower bound for QT: 50 or 55 bpm.~~ Answered later: 55.
6. Whether Holters can be exported at a higher sampling rate.
7. How to scale Holter anonymization, which only Miri can do.
8. Whether the Spacelabs integration is technically possible and allowed, pending the Alon call and Rambam's green light. Miri wanted to see that it really connects first. Boaz said connecting is not the problem; usability is [0:49–0:50].
9. Test-set size: 12 or 17 patients.
10. Who presents at the conference.

## 11. Differences from the context file

- **Miri appears to be Dr. Blich.** Her e-mail address, read out when the Drive link was discussed [1:48], matches that name. The context file listed this as unconfirmed.
- Elia & Einbar's numbers differ from Dec 14: they now present **96.2% accuracy, AUROC 0.99 and ~96% on sick beats**. On Dec 14 it was ~95% overall, ~96% specificity and "sensitivity lower".
- The context file assumed the teams would decide what to reuse from each system. The meeting instead moved toward splitting work by function (integration vs algorithms), with Spacelabs integration as the first goal.
