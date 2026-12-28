# src

Project source code.

## longqt: wave points, QT and QTc

- `longqt/t_end.py`: three ways to find the T-wave end. `delineation.py` compares them and chooses one.
- `longqt/delineation.py`: finds QRS onset, Q, R, S and T-wave end on the median beat of a steady window, in every lead, and gives QT, a notched-T flag with a confidence level (high or low, with reasons).
- `longqt/pipeline.py`: runs a full 24-hour Holter: reads the file, keeps the clean windows with a stable heart rate, measures each one on all normal beats of the stable minute that ends with it, and writes QTc (Bazett) results.

The Holter reader, R-peak detection and signal-quality checks come from Amit's private repository. Clone it separately, outside this repo, and never copy it here: it contains patient IDs.

```
pip install -r requirements.txt
python src/longqt/pipeline.py recording.ecg --holterai <path to Amit's holterai-1.5.0 folder> --out data/processed/run1 --sex M
```

By default the sex comes from the file header; `--sex` overrides it. When the sex is unknown, the stricter 440 ms limit is used.

Output, in the `--out` folder (keep it under `data/processed/`, which Git ignores):

- `summary.json`: median QTc for the recording, by heart rate, and how many windows were measured or skipped and why. The main values use high-confidence windows only. The fields ending in `_all` use every measured window
  - **Read the `warnings` first.** High confidence rejects long QT more often than normal QT, so its median alone can hide a long QT. There is a warning when fewer than half of the windows have high confidence, when the two medians differ by more than 10 ms, when only one of them is above the limit, and when more than a quarter of the windows have a small T wave (under 0.2 mV)
- `windows.csv`: one row per 10 s window (neighboring rows share beats). `qtc_ms` is the main value; the longest-lead and tangent values are for comparison. `leads` counts the leads used in the QT, and `t_size_mv` is the T-wave height
- `wave_points.csv`: the wave points of each measured window

### Review a recording

Run the pipeline with `--export-templates`, then open the result with the original recording. The run folder should stay under the ignored `data/processed/` directory.

```powershell
python src/longqt/pipeline.py recording.ecg --holterai <path-to-holterai-1.5.0> --out data/processed/run1 --export-templates
python src/longqt/viewer.py recording.ecg --holterai <path-to-holterai-1.5.0> --run data/processed/run1
```

Click the QTc timeline or coverage row, use the arrow keys to step between 10-second windows, or use the buttons to jump to the next high-confidence, low-confidence, or skipped window. Click a lead row to inspect it. Click its **+** to compare two leads on shared axes, and click the checkmark to close the comparison. The raw strips are above the stacked median-beat plots. The lead table shows measured QT and whether each lead contributed to the summaries. QT shading belongs to the measured median waveform. The bottom panel shows the RR value and both Bazett calculations for the selected window.

The optional export adds `median_beats.zip` with one set of compressed waveforms, lead names and time axis per measured window. Rerun an analysis without waveform exports using `--export-templates` before opening it in the viewer. To enable **Overlay contributing beats**, run the pipeline with `--export-contributors` instead. This also exports the templates and makes the archive much larger: about 1.6 GB instead of 0.3 GB for the one Holter we tried. The median beat covers the stable minute that ends with the selected window, while the raw strip shows only its 10 seconds. The faint traces are the aligned, baseline-corrected beats used to build the median.

For a slide figure, add `--window-start <seconds> --lead II --save-figure data/processed/window.png` to the viewer command. Add `--compare-lead V5`, `--zoom` or `--show-contributors` to include those views in the figure.

How accurate it is: [results_v4.md](../docs/research/qt_improvement/results_v4.md).

This is a research tool, not a diagnosis.
