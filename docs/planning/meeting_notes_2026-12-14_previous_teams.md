# Meetings with the previous teams — 2026-12-14

<!--
AGENT NOTES: Summary of two separate talks Yoav and Snir had with the previous teams on 2026-12-14.
Statements are what the previous team members said, not verified facts. Points marked "to confirm" are uncertain.
Decisions go in project_plans.md; tasks go in TODO.md.
-->

Yoav and Snir (the team now continuing the project) talked with two previous teams:

- **Elia**, from Elia & Einbar's team.
- **Amit**, who worked alone.

On Thursday (2026-12-17) we all go to Rambam Hospital to meet Miri, the physician.

---

## Elia (Elia & Einbar's team)

### Her answers to our questions

1. **What are you presenting on Thursday, and how good is the model?**
   About 95% overall accuracy. Specificity (healthy classified correctly) is about 96%; sensitivity (sick classified correctly) is lower. They will also demo the UI.
2. **How does the UI work?**
   Two modes:
   - **Mode 1:** Miri labels sick / healthy on the 5 leads, then the model shows her where they disagree ("you may have missed this").
   - **Mode 2:** the model labels first, and Miri only confirms or rejects. Meant for once she trusts the system.
3. **Why 5 leads and not 12?**
   Only 5 leads in the data are relevant.
4. **What hasn't been built yet?**
   Two things: the self-retraining loop that learns from Miri's new labels, and the deployment at Rambam.
5. **Where is the code, and how will it be handed over?**
   On the lab computer; there are several models. If Boaz decides to hand it over, we get the model, the system and their Claude files. Not everything is in Git yet, but she agreed to push an organized final folder there.
6. **What's unfinished, and what would you add next?**
   QT measurement. J-point detection came out very well, but T-point detection wasn't good enough, so she dropped a planned deterministic (rule-based) system for computing QT duration. Amit may have done QT.
7. **How long does training take?**
   Minutes, because the dataset is small. The final model is probably an MLP (to confirm); the other models are basic.
8. **Any bugs or limitations?**
   Runtime depends heavily on the hardware: anywhere from about a minute to half an hour. The heavy part is computing the wave points (Fourier transforms). A GPU is needed mainly for training.
9. **Is Thursday the first time Miri sees the results?**
   Yes. But they defined the product requirements together with her at the start of the project, so it should match what she wants.

### Other important points

- **How Miri labeled the data:** she labeled only a short sample, about 7 beats, then skipped ahead instead of labeling the whole recording. She also marked all leads as sick, although by her own explanation not every lead is affected. As a result, healthy segments inside a sick patient's recording are unusable, and after filtering only a few reliable samples were left. This confirms what we suspected.
- **Purpose of the UI:** to fix exactly this problem: get Miri to go through each recording from start to end and label it properly, so the dataset becomes reliable.
- **Retraining plan:** retrain after every X new samples, not after each label. Running it in the cloud is also an option.
- **UI vs. model:** in Elia's words, their UI is excellent but their model may not be the best, so combining parts with Amit's system is possible.
- **Her plans:** she and Einbar are considering continuing the project as their Project B if Miri chooses their system. What worries her is Boaz, not us.
- **Boaz:** according to her, he committed to delivering a product to Rambam, and money was invested in it. We are already the fourth pair working on the project. She doesn't understand his plan for the two systems.

### Next steps from this talk

- Elia will send us their presentation.
- We should set up a joint meeting with Boaz to understand his plan.

---

## Amit

Translated from our Hebrew notes.

- **Long QT:** no model; it is mostly a calculation (rule-based).
- **No feedback loop:** there is no feedback from the doctor during use, and no retraining of the model.
- **Code:** there is a Git repository, and also an external hard drive.
- **Model:** he went in the direction of ResNet, but thought it might be worth trying... (our note is cut off here; to confirm what he suggested).
- **Training time:** about a day, without any GPU. With a GPU, a more complex model would therefore be possible.
- **Cloud:** he had problems with the cloud: it was slower and had failures.

---

## Comparing the two teams

Our own summary of the two talks, for deciding what to reuse.

| | Elia & Einbar | Amit |
|---|---|---|
| Brugada model | Probably an MLP (to confirm), several basic models; ~95% accuracy, ~96% specificity, lower sensitivity | ResNet direction |
| Long QT | Not done: J-point good, T-point not good enough, QT system dropped | Rule-based calculation, no model |
| Leads used | 5 | Unknown |
| UI | Yes, two modes (doctor labels first / model labels first) | Unknown |
| Doctor feedback and retraining | Planned (retrain every X samples), not built | None |
| Training time | Minutes | About a day without a GPU |
| Runtime | 1 minute to 30 minutes per recording, depending on hardware | Unknown |
| Code location | Lab computer; final folder to be pushed to Git | Git repository and an external hard drive |
| Cloud | Possible option for retraining | Had problems: slower, failures |

## What this means for us

- **The labels are the main weakness, confirmed.** Miri labeled only ~7 beats per recording and marked all leads, so few reliable window-level samples exist. This supports features that collect better labels: the doctor review tool and multiple-instance learning (`feature_ideas.md`, ideas 3 and 8).
- **The pieces fit together.** Elia's UI is strong and her model may be weak; Amit has Long QT (rule-based) and a different model. Combining them matches `feature_ideas.md` ideas 1 and 2 (compare the models on one test set, then combine the best parts).
- **Open gaps nobody built:** the retraining loop from Miri's labels, deployment at Rambam, and a reliable T-point / QT measurement.
- **Boaz's plan is unclear**, including whether Elia & Einbar continue in parallel. We need the joint meeting before deciding what to build.

## Open questions

- What was the end of Amit's sentence about what to try besides ResNet?
- Which model is Elia & Einbar's final one (MLP?), and what are its exact sensitivity and specificity?
- Which 5 leads did Elia & Einbar use?
- Did Amit build a UI? How many leads does his model use, and what are its results?
- What is Boaz's plan for the two systems and for us?
