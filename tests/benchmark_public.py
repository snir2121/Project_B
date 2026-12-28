"""Compare QT measurement with doctors' marks in public databases (testing only, never training).

    python tests/benchmark_public.py --holterai <Amit's holterai-1.5.0 folder> --ludb <LUDB data folder> --qtdb <QTDB folder>

Signals are resampled to 128 Hz, like our Holters. Beat detection is Amit's in both methods.
LUDB odd records were used to design the method; even records are the held-out half.
"""
import argparse
import glob
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
ap = argparse.ArgumentParser()
ap.add_argument("--holterai", required=True)
ap.add_argument("--ludb")
ap.add_argument("--qtdb")
args = ap.parse_args()
sys.path.insert(0, args.holterai + "/src")
import wfdb  # noqa: E402
from holterai.benchmark import parse_waves  # noqa: E402
from holterai.config import Config  # noqa: E402
from holterai.delineation import qrs_bounds, tangent_t_end  # noqa: E402
from holterai.signal import build_template, detect_qrs, quality_mask  # noqa: E402
from longqt.delineation import measure  # noqa: E402

cfg = Config.load(args.holterai + "/configs/doctor_trend_maxlead_128hz.json")
LEADS = ["i", "ii", "iii", "avr", "avl", "avf", "v1", "v2", "v3", "v4", "v5", "v6"]


def amit(x, peaks, valid):
    t, _ = build_template(x, valid, peaks, 128, 0, x.shape[1], cfg)
    b = qrs_bounds(t, 128)[0] if t is not None else None
    if b is None:
        return None
    ends = {}
    for l in np.flatnonzero(t.valid_leads):
        e, _ = tangent_t_end(t.values[l] - b.baseline[l], 128, t.r_index, b.offset, t.next_rr_s, cfg)
        if e:
            ends[int(l)] = (e["t_end_index"] - t.r_index) / 128
    return ((b.onset - t.r_index) / 128, ends, None) if ends else None


def ours(x, peaks, valid):
    r = measure(x, 128, peaks, np.isfinite(x).all(1) & (np.nan_to_num(x).std(1) > 0))
    return (r.onset_s, r.t_end_s, r) if r else None


def agreed(v):
    """Median of the leads that agree within 30 ms (all leads if none do)."""
    v = np.array(v)
    keep = np.abs(v - np.median(v)) <= 0.03
    return np.median(v[keep]) if keep.any() else np.median(v)


def line(name, d, total):
    d = 1000 * np.array(d)
    if len(d):
        print(f"  {name:32s} measured {len(d):3d}/{total}  bias {d.mean():+6.1f}  MAE {np.abs(d).mean():5.1f}  median {np.median(np.abs(d)):5.1f}"
              f"  p95 {np.percentile(np.abs(d), 95):5.0f}  within 20 ms {100 * (np.abs(d) <= 20).mean():3.0f}%")


def regular(peaks, share=0.0):
    rr = np.diff(peaks)
    return len(peaks) >= 5 and np.mean(np.abs(rr - np.median(rr)) > 0.2 * np.median(rr)) <= share


def report(title, rows):
    print(f"\n{title}: {len(rows)} recordings")
    line("Amit", [r["amit"] for r in rows if "amit" in r], len(rows))
    line("ours, all", [r["ours"] for r in rows if "ours" in r], len(rows))
    line("ours, high confidence", [r["ours"] for r in rows if r.get("conf") == "high"], len(rows))
    line("ours, low confidence", [r["ours"] for r in rows if r.get("conf") == "low"], len(rows))


def detect(x):
    valid, _ = quality_mask(x, 128, cfg)
    peaks, _ = detect_qrs(x, 128, valid, cfg)
    return valid, peaks


def ludb(folder, odd):
    rows = []
    for i in range(1 if odd else 2, 201, 2):
        rec = wfdb.rdrecord(f"{folder}/{i}")
        x = resample_poly(rec.p_signal.T, 32, 125, axis=1).astype(np.float32)
        valid, peaks = detect(x)
        if not regular(peaks):
            continue
        qts = []
        for lead in LEADS:
            a = wfdb.rdann(f"{folder}/{i}", lead)
            w = parse_waves(a.sample, a.symbol)
            q = [z for z in w if z["kind"] == "N"]
            v = []
            for j, z in enumerate(q):
                nxt = q[j + 1]["onset"] if j + 1 < len(q) else np.inf
                t = [y for y in w if y["kind"] == "t" and z["offset"] <= y["onset"] < nxt]
                if t:
                    v.append((t[0]["offset"] - z["onset"]) / 500)
            if len(v) >= 2:
                qts.append(np.median(v))
        if len(qts) < 2:
            continue
        row = {}
        for name, f in (("amit", amit), ("ours", ours)):
            o = f(x, peaks, valid)
            if o:
                row[name] = agreed([t - o[0] for t in o[1].values()]) - agreed(qts)
                if o[2]:
                    row["conf"] = o[2].confidence
        rows.append(row)
    return rows


def qtdb(folder):
    rows = []
    for path in sorted(glob.glob(folder + "/*.q1c")):
        a = wfdb.rdann(path[:-4], "q1c")
        s, y = np.array(a.sample), list(a.symbol)
        beats = []
        for i, c in enumerate(y):
            if c == "N" and i and y[i - 1] == "(":
                for j in range(i + 1, min(i + 8, len(y) - 1)):
                    if y[j] == "N":
                        break
                    if y[j] == "t" and y[j + 1] == ")":
                        beats.append((s[i - 1] / 250, s[j + 1] / 250))
        if len(beats) < 5:
            continue
        lo = int(max(0, beats[0][0] - 3) * 250)
        rec = wfdb.rdrecord(path[:-4], sampfrom=lo, sampto=min(225000, int((beats[-1][1] + 3) * 250)))
        p = resample_poly(np.nan_to_num(rec.p_signal.T), 64, 125, axis=1)
        x = np.full((12, p.shape[1]), np.nan, np.float32)
        x[1], x[10] = p[0], p[1]
        valid, peaks = detect(x)
        if not regular(peaks, 0.1):
            continue
        ref = np.median([b - a for a, b in beats])
        row = {}
        for name, f in (("amit", amit), ("ours", ours)):
            o = f(x, peaks, valid)
            if o:
                row[name] = np.median(list(o[1].values())) - o[0] - ref
                if o[2]:
                    row["conf"] = o[2].confidence
        rows.append(row)
    return rows


print("QT error in ms (method minus doctors)")
if args.ludb:
    report("LUDB design half", ludb(args.ludb, True))
    report("LUDB held-out half", ludb(args.ludb, False))
if args.qtdb:
    report("QTDB (2 leads)", qtdb(args.qtdb))
