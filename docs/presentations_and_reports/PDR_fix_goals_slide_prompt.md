# Prompt: fix the "Project Goals" slide

> Copy everything below the line into the agent session that built the PDR deck.

---

Please rebuild the **"Project Goals"** slide in `PDR_11085_LongQT.pptx`. Replace the six goal cards with **three main goals**, each with a few numeric targets under it. Change only this slide and its speaker notes. Keep the rest of the deck, the template's design and the colors you already use.

## Layout

- Title: **"Project Goals"**.
- **Three numbered cards, side by side, left to right, with a small arrow between cards 1→2 and 2→3.** The order reads as measure → classify → deliver.
- Inside each card, top to bottom:
  1. The number and goal title (bold).
  2. One short line on what the goal is.
  3. A thin divider.
  4. **Two targets**, each as a short line with a check mark (✓). Show the numbers in the accent color you used for the old targets.
- **Footnote** at the bottom of the slide, small: "* Proposed targets, to confirm with the supervisor and clinical partner."
- **Timeline strip** under the cards, one line: "Midterm (Jan 20): goal 1 working · Goals 2–3: after labeled data (end of Jan)".
- Use native, editable PowerPoint shapes and text boxes. Keep the slide to 4 colors or fewer. Give the cards the same height and align their tops.

## Card content (use this wording)

**1 · Measure QT**
- What: "Find Q, R, S, T; compute QTc"
- ✓ "QTc error ≤ 20 ms, bias ≤ 10 ms*"
- ✓ "Long QT: sensitivity ≥ 90%, specificity ≥ 85%*"

**2 · Classify the type**
- What: "LQT1 / LQT2 / LQT3 / other"
- ✓ "Per-patient accuracy ≥ 75%*"
- ✓ "Checked against cardiologist's labels"

**3 · Deliver in the plugin**
- What: "One plugin with the Brugada team"
- ✓ "Results shown in the Holter viewer"
- ✓ "24 h Holter analyzed in ≤ 10 min*"

Don't add other numbers. In particular, drop the old "≥ 100× manual" coverage card, and keep the wave-point target (≤ 20 ms) in the speaker notes only.

## Lab design rules

- Body text at least **24 pt**, at most 5–7 words per line, at most 10 lines on the slide, about 1 cm margins.
- If the targets don't fit at 24 pt, you may set **only the target lines and the footnote** to no smaller than 20 pt. Shorten the wording before you shrink the font. Tell me if you had to go below 24 pt.

## Speaker notes (replace this slide's notes with this text)

"Our project has three goals. First, measure QT: find the Q, R, S and T points in every beat where the heart rate is stable, between 50 and 120 bpm, and compute the heart-rate-corrected QTc. The Long QT decision follows directly: QTc above 440 ms for men or 460 ms for women. We'll compare our QTc with the values the cardiologist measured in her reports. The previous project had a systematic offset of about 30 ms, so we aim for a bias of 10 ms or less. We'll also check the wave points themselves on public annotated ECG data at 128 Hz, aiming for an error of 20 ms or less. Second, classify the Long QT type, LQT1, LQT2, LQT3 or other, from the T-wave shape, with one answer per patient. We'll report accuracy against her labels. The 75% target depends on how many patients of each type we receive. Third, deliver the model inside the single plugin, together with the Brugada team, so our markings and QTc values appear in her existing Holter viewer. All numbers are proposed targets that we'll confirm with our supervisor and clinical partner. By the midterm we expect goal 1 to work on public data. Goals 2 and 3 depend on the labeled data arriving at the end of January and on the plugin's file format."

## When you're done

Render the slide to an image, if you can, and check for overflowing text and alignment. Then tell me:
- the font sizes you used
- whether anything didn't fit
- any wording you changed
