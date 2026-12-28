"""24-hour Holter in, wave points and QTc summary out.

    python src/longqt/pipeline.py recording.ecg --holterai <Amit's holterai-1.5.0 folder> --out data/processed/run1 [--sex M|F]

File reading, noise checks, beat detection and the heart-rate stability rule come from
Amit's HolterAI package. It is a private repository, so it is used from its own folder
and never copied here. Outputs may contain patient data: keep them under data/ (ignored by Git).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from functools import partial
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from longqt.delineation import SMALL_T_MV, UPSAMPLE, measure  # noqa: E402

LEADS = ("I", "II", "III", "aVR", "aVL", "aVF", "V1", "V2", "V3", "V4", "V5", "V6")
TEMPLATE_ARCHIVE = "median_beats.zip"
WINDOW_S = 10
AVERAGE_S = 60                    # beats averaged for each window: the minute that ends with it, already checked as stable
BLOCK_S = 600
BEFORE_S, AFTER_S = 65, 5         # context for the one-minute stability rule and the last beat
HR_RANGE = (55, 120)              # Miri: measure only here; Bazett is less reliable below 55
LIMIT_MS = {"M": 440, "F": 460, "U": 440}   # unknown sex: the stricter limit
BANDS = ((55, 60), (60, 70), (70, 80), (80, 90), (90, 100), (100, 120))
MIN_ACCEPTED, MAX_MEDIAN_GAP_MS, MAX_SMALL_T = 0.5, 10, 0.25     # limits for the warnings in the summary


def read(path, header, start_s, end_s):
    """Leads x samples in mV. Cleared samples (minimum value on all leads) become NaN."""
    fs, n = header["fs_hz"], header["n_leads"]
    a, b = max(0, round(start_s * fs)), min(header["n_samples"], round(end_s * fs))
    raw = np.fromfile(path, "<i2", count=(b - a) * n, offset=header["data_offset"] + a * n * 2).reshape(-1, n).T
    x = raw * (np.array(header["resolution_nv_per_count"], np.float32)[:, None] / 1e6)
    x[:, (raw == -32768).all(0)] = np.nan
    return x.astype(np.float32), a


def _block(path, holterai, header, templates, contributors, start):
    """Rows of one 10-minute block. With templates, a measured row also holds its export as "template_npz"."""
    sys.path.insert(0, str(Path(holterai) / "src"))
    from holterai.config import Config
    from holterai.io import canonical_array
    from holterai.signal import detect_qrs, heart_rate_stability, quality_mask
    cfg = Config.load(Path(holterai) / "configs" / "doctor_trend_maxlead_128hz.json")
    fs, rows = header["fs_hz"], []
    x, first = read(path, header, start - BEFORE_S, start + BLOCK_S + AFTER_S)
    x = canonical_array(x, header["lead_names"])
    valid, _ = quality_mask(x, fs, cfg)
    peaks, timing = detect_qrs(x, fs, valid, cfg)
    for t in range(start, start + BLOCK_S, WINDOW_S):
        if t + WINDOW_S > header["duration_s"]:
            break
        a = t * fs - first
        b = a + WINDOW_S * fs
        row = {"start_s": t, "status": "ok", "hr_bpm": None}
        rows.append(row)
        stable = heart_rate_stability(peaks, fs, timing, b / fs, cfg)
        row["hr_bpm"] = stable["hr_bpm"]
        if not stable["stable"]:
            row["status"] = stable["reason"]
            continue
        pk = peaks[(peaks >= a) & (peaks < b)]
        usable = valid[:, a:b].mean(1) >= cfg.min_lead_coverage
        rr = np.diff(pk) / fs
        if usable.sum() < 2 or len(pk) < 5:
            row["status"] = "too_few_leads_or_beats"
            continue
        if (np.abs(rr - np.median(rr)) > cfg.rr_deviation * np.median(rr)).any():
            row["status"] = "irregular_beats"
            continue
        hr = 60 / np.median(rr)
        row["hr_bpm"] = hr
        if not HR_RANGE[0] <= hr <= HR_RANGE[1]:
            row["status"] = "heart_rate_outside_range"
            continue
        c = max(0, b - AVERAGE_S * fs)
        minute = peaks[(peaks >= c) & (peaks < b)]
        steady = valid[:, c:b].mean(1) >= cfg.min_lead_coverage
        if steady.sum() < 2:                            # leads are clean only in the last 10 seconds
            c, minute, steady = a, pk, usable
        gap = np.diff(minute) / fs
        odd = np.abs(gap - np.median(gap)) > cfg.rr_deviation * np.median(gap)
        normal = ~(np.r_[False, odd] | np.r_[odd, False])           # leave out early and late beats
        r = measure(x[:, c:b], fs, minute - c, steady, normal, include_template=templates or contributors,
                    include_contributors=contributors)
        row.update(measured(r, int(normal.sum())))
        if row["status"] != "ok":
            continue
        if r.template is not None:
            row["template_npz"] = template_bytes(r)
            r.template = None                           # keeps full-record memory bounded
    return rows


def measured(r, beats):
    """The row values of one measurement, or only the status when it must not be used."""
    if r is None:
        return {"status": "not_measurable"}
    hr = 60 / r.rr_s                                    # of the averaged minute, the same RR as in the QTc
    if not HR_RANGE[0] <= hr <= HR_RANGE[1]:
        return {"status": "heart_rate_outside_range", "hr_bpm": hr}
    if (r.qrs_end_s - r.onset_s) > 0.140:
        return {"status": "wide_qrs", "hr_bpm": hr}
    root = np.sqrt(r.rr_s)
    return dict(status="ok", hr_bpm=hr, qt_ms=r.qt_ms, qt_longest_ms=r.qt_longest_ms, rr_ms=1000 * r.rr_s, beats=beats,
                qtc_ms=r.qt_ms / root, qtc_tangent_ms=r.qt_tangent_ms / root, qtc_longest_ms=r.qt_longest_ms / root,
                leads=len(r.agreeing_leads), notched_t=r.notched_t, t_size_mv=r.t_size_mv, confidence=r.confidence,
                reasons=";".join(r.reasons), result=r)


def analyze(path, holterai, progress=None, workers=None, *, template_archive=None, include_contributors=False):
    """One row per 10-second window, measured or not. Returns (header, rows).

    The last minute before the end of a window must be stable, so all its normal beats are
    averaged, not only the last 10 seconds. Neighboring rows therefore share beats.
    Blocks are measured in parallel (workers=1 turns this off).
    """
    sys.path.insert(0, str(Path(holterai) / "src"))
    from holterai.ishne import read_header
    header = read_header(path)
    starts, rows = range(0, int(header["duration_s"]), BLOCK_S), []
    job = partial(_block, path, holterai, header, template_archive is not None,
                  template_archive is not None and include_contributors)
    workers = workers or max(1, min(8, (os.cpu_count() or 2) - 1))
    with ProcessPoolExecutor(workers) if workers > 1 else nullcontext() as pool:
        for n, block in enumerate((pool.map if pool else map)(job, starts), 1):
            for row in block:
                if "template_npz" in row:
                    template_archive.writestr(f"{row['start_s']}.npz", row.pop("template_npz"))
            rows += block
            if progress:
                progress(n / len(starts))
    return header, rows


def template_bytes(result):
    """The median beat of one window as the content of an npz file."""
    template = result.template
    data = BytesIO()
    arrays = dict(time_s=template.time_s, waveform_mv=template.waveform_mv,
                  leads=np.array(LEADS)[template.lead_indices],
                  lead_qt_ms=np.array([
                      (result.t_end_s.get(lead, np.nan) - result.onset_s) * 1000
                      for lead in template.lead_indices
                  ]),
                  agreeing_leads=np.array(LEADS)[list(result.agreeing_leads)])
    if template.contributing_beats_mv is not None:
        arrays.update(contributor_time_s=template.time_s[::UPSAMPLE],
                      contributors_mv=template.contributing_beats_mv)
    np.savez(data, **arrays)
    return data.getvalue()


def write_template(archive, start_s, result):
    archive.writestr(f"{start_s}.npz", template_bytes(result))


def recording_key(path):
    """Identify the source for viewer pairing without storing its local path."""
    with path.open("rb") as file:
        start = file.read(8192)
        size = file.seek(0, 2)
        file.seek(max(0, size - 8192))
        return sha256(size.to_bytes(8, "little") + start + file.read()).hexdigest()


def summarize(rows, sex):
    limit = LIMIT_MS[sex]
    every = [r for r in rows if r["status"] == "ok"]
    good = [r for r in every if r["confidence"] == "high"]
    counts = {}
    for r in rows:
        k = r["status"] if r["status"] != "ok" else f"measured_{r['confidence']}_confidence"
        counts[k] = counts.get(k, 0) + 1
    out = {"windows": len(rows), "window_s": WINDOW_S, "averaged_s": AVERAGE_S, "status_counts": counts, "sex": sex, "qtc_limit_ms": limit,
           "formula": "Bazett", "note": "High-confidence windows only, except the fields ending in _all. Research tool, not a diagnosis."}
    if every:
        q = np.array([r["qtc_ms"] for r in every])
        out.update(measured_windows=len(every), high_confidence_share=round(len(good) / len(every), 4),
                   median_qtc_ms_all=round(float(np.median(q)), 1), share_above_limit_all=round(float(np.mean(q > limit)), 4),
                   share_small_t_all=round(float(np.mean([r["t_size_mv"] < SMALL_T_MV for r in every])), 4))
    if good:
        q = np.array([r["qtc_ms"] for r in good])
        out.update(high_confidence_windows=len(good), median_qtc_ms=round(float(np.median(q)), 1),
                   qtc_p10_p90_ms=[round(float(v), 1) for v in np.percentile(q, [10, 90])],
                   median_qtc_longest_lead_ms=round(float(np.median([r["qtc_longest_ms"] for r in good])), 1),
                   share_above_limit=round(float(np.mean(q > limit)), 4),
                   median_qtc_above_limit=bool(np.median(q) > limit),
                   share_notched_t=round(float(np.mean([r["notched_t"] for r in good])), 4), by_heart_rate={})
        for lo, hi in BANDS:
            v = [r["qtc_ms"] for r in good if lo <= r["hr_bpm"] < hi or r["hr_bpm"] == hi == HR_RANGE[1]]
            if v:
                out["by_heart_rate"][f"{lo}-{hi}"] = {"windows": len(v), "median_qtc_ms": round(float(np.median(v)), 1)}
    out["warnings"] = _warnings(out)
    return out


def _warnings(out):
    """Signs that the high-confidence median alone may be misleading. Long QT is rejected more often than normal QT."""
    if "measured_windows" not in out:
        return ["No window could be measured."]
    found, every, good = [], out["median_qtc_ms_all"], out.get("median_qtc_ms")
    if out["high_confidence_share"] < MIN_ACCEPTED:
        found.append(f"Only {out['high_confidence_share']:.0%} of the measured windows have high confidence.")
    if good is not None and abs(good - every) > MAX_MEDIAN_GAP_MS:
        found.append(f"The median QTc of all windows ({every:.0f} ms) and of the high-confidence windows ({good:.0f} ms) differ.")
    if good is not None and (good > out["qtc_limit_ms"]) != (every > out["qtc_limit_ms"]):
        found.append("Only one of the two median QTc values is above the limit.")
    if out["share_small_t_all"] > MAX_SMALL_T:
        found.append(f"{out['share_small_t_all']:.0%} of the measured windows have a small T wave: a long QT may be measured too short.")
    return found


def save(rows, summary, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    keys = ["start_s", "status", "hr_bpm", "rr_ms", "qt_ms", "qtc_ms", "qt_longest_ms", "qtc_longest_ms",
            "qtc_tangent_ms",
            "leads", "beats", "notched_t", "t_size_mv", "confidence", "reasons"]
    with open(folder / "windows.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, keys, extrasaction="ignore")
        w.writeheader()
        w.writerows({k: round(v, 2 if k == "t_size_mv" else 1) if isinstance(v, float) else v for k, v in r.items()} for r in rows)
    with open(folder / "wave_points.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)               # median beat of each window, ms from the detected beat position
        w.writerow(["start_s", "lead", "qrs_onset_ms", "q_ms", "r_ms", "s_ms", "qrs_end_ms", "t_end_ms"])
        for r in rows:
            m = r.get("result")
            for l, p in (m.qrs_points_s.items() if m else ()):
                v = [m.onset_s, p["Q"], p["R"], p["S"], m.qrs_end_s, m.t_end_s.get(l)]
                w.writerow([r["start_s"], LEADS[l]] + ["" if z is None else round(1000 * z, 1) for z in v])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("recording", type=Path)
    ap.add_argument("--holterai", required=True, help="Amit's holterai-1.5.0 folder")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--export-templates", action="store_true", help="Save median waveforms for the review viewer")
    ap.add_argument("--export-contributors", action="store_true",
                    help="Save median waveforms and their aligned beats for the overlay")
    ap.add_argument("--sex", choices=["M", "F", "U"], help="default: from the file header")
    a = ap.parse_args()
    began = time.time()
    def progress(fraction):
        print(f"\r{100 * fraction:3.0f}%", end="", file=sys.stderr)

    a.out.mkdir(parents=True, exist_ok=True)
    export = {}
    if a.export_templates or a.export_contributors:
        scratch = NamedTemporaryFile(dir=a.out, suffix=".zip", delete=False)
        archive_path = Path(scratch.name)
        try:
            with scratch, ZipFile(scratch, "w", compression=ZIP_DEFLATED) as archive:
                header, rows = analyze(a.recording, a.holterai, progress, template_archive=archive,
                                       include_contributors=a.export_contributors)
            export = {"median_beat_export": TEMPLATE_ARCHIVE, "recording_key": recording_key(a.recording)}
            archive_path.replace(a.out / TEMPLATE_ARCHIVE)
        finally:
            archive_path.unlink(missing_ok=True)
    else:
        header, rows = analyze(a.recording, a.holterai, progress)
    summary = summarize(rows, a.sex or header["sex"])
    summary.update(export, runtime_s=round(time.time() - began, 1))
    save(rows, summary, a.out)
    print("\n" + json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
