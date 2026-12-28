# src

Project source code.

## longqt: wave points, QT and QTc

- `longqt/delineation.py`: finds QRS onset, Q, R, S and T-wave end on the median beat of a steady window, in every lead, and gives QT, a notched-T flag with a confidence level (high or low, with reasons).
- `longqt/pipeline.py`: runs a full 24-hour Holter: reads the file, keeps the clean windows with a stable heart rate, measures each one on all normal beats of the stable minute that ends with it, and writes QTc (Bazett) results.

The Holter reader, R-peak detection and signal-quality checks come from Amit's private repository. Clone it separately, outside this repo, and never copy it here: it contains patient IDs.

```
pip install -r requirements.txt
python src/longqt/pipeline.py recording.ecg --holterai <path to Amit's holterai-1.5.0 folder> --out data/processed/run1 --sex M
```

By default the sex comes from the file header; `--sex` overrides it. When the sex is unknown, the stricter 440 ms limit is used.

Output, in the `--out` folder (keep it under `data/processed/`, which Git ignores):

- `summary.json`: median QTc for the recording, by heart rate, and how many windows were measured or skipped and why
- `windows.csv`: one row per 10 s window (neighboring rows share beats). `qtc_ms` is the main value; the longest-lead and tangent values are for comparison
- `wave_points.csv`: the wave points of each measured window

How accurate it is: [results_v2.md](../docs/research/qt_improvement/results_v2.md).

This is a research tool, not a diagnosis.
