"""Public ECG databases with QT marks, at 128 Hz like our Holters. For testing only, never training.

Every record belongs to a "design" half (may be looked at while changing the method)
or a "test" half (used only for a final score). The halves never share a person
in LUDB, PTB and the drug studies. QTDB and ISP are split by record.

    python tests/public_data.py --data D:/projectB_data/public_data --holterai <Amit's holterai-1.5.0 folder>

builds a cache next to the data. Databases: ludb, qtdb, ecgrdvq, ecgdmmld and ptbdb from
PhysioNet (ptbdb: first 15 s of each file, with reference-QT.txt of the 2006 QT challenge),
and isp from Zenodo (record 14679837).
"""
from __future__ import annotations

import argparse
import glob
import pickle
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

FS = 128
LEADS = ["i", "ii", "iii", "avr", "avl", "avf", "v1", "v2", "v3", "v4", "v5", "v6"]


def _amit(holterai):
    sys.path.insert(0, holterai + "/src")
    from holterai.benchmark import parse_waves
    from holterai.config import Config
    from holterai.signal import detect_qrs, quality_mask
    cfg = Config.load(holterai + "/configs/doctor_trend_maxlead_128hz.json")

    def detect(x):
        valid, _ = quality_mask(x, FS, cfg)
        return valid, detect_qrs(x, FS, valid, cfg)[0]
    return detect, parse_waves


def regular(peaks, share=0.0):
    rr = np.diff(peaks)
    return len(peaks) >= 5 and np.mean(np.abs(rr - np.median(rr)) > 0.2 * np.median(rr)) <= share


def agreed(v):
    """Median of the values within 30 ms of the median (all of them if none are)."""
    v = np.array(v)
    keep = np.abs(v - np.median(v)) <= 0.03
    return np.median(v[keep]) if keep.any() else np.median(v)


def _record(x, detect, irregular=0.0, **info):
    x = x.astype(np.float32)
    valid, peaks = detect(x)
    return dict(info, x=x, peaks=peaks, valid=valid) if regular(peaks, irregular) else None


def _ludb(holterai, folder, i):
    import wfdb
    detect, parse_waves = _amit(holterai)
    rec = wfdb.rdrecord(f"{folder}/{i}")
    per_lead = {}
    for n, lead in enumerate(LEADS):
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
            per_lead[n] = 1000 * float(np.median(v))
    if len(per_lead) < 2:
        return None
    ref = 1000 * agreed(np.array(list(per_lead.values())) / 1000)
    return _record(resample_poly(rec.p_signal.T, 32, 125, axis=1), detect, id=str(i), person=str(i), ref=float(ref),
                   per_lead=per_lead, half="design" if i % 2 else "test", shape="unknown")


def _qtdb(holterai, path):
    import wfdb
    detect, _ = _amit(holterai)
    a = wfdb.rdann(path[:-4], "q1c")
    s, y, beats = np.array(a.sample), list(a.symbol), []
    for i, c in enumerate(y):
        if c == "N" and i and y[i - 1] == "(":
            for j in range(i + 1, min(i + 8, len(y) - 1)):
                if y[j] == "N":
                    break
                if y[j] == "t" and y[j + 1] == ")":
                    beats.append((s[i - 1] / 250, s[j + 1] / 250))
    if len(beats) < 5:
        return None
    lo = int(max(0, beats[0][0] - 3) * 250)
    rec = wfdb.rdrecord(path[:-4], sampfrom=lo, sampto=min(225000, int((beats[-1][1] + 3) * 250)))
    p = resample_poly(np.nan_to_num(rec.p_signal.T), 64, 125, axis=1)
    x = np.full((12, p.shape[1]), np.nan)
    x[1], x[10] = p[0], p[1]                    # the leads vary; two free places are used
    name = Path(path).stem
    order = sorted(Path(q).stem for q in glob.glob(str(Path(path).parent / "*.q1c")))
    return _record(x, detect, 0.1, id=name, person=name, ref=float(1000 * np.median([b - a for a, b in beats])),
                   half="design" if order.index(name) % 2 == 0 else "test", shape="unknown")


def _drug(holterai, job):
    import wfdb
    detect, _ = _amit(holterai)
    path, row = job
    rec = wfdb.rdrecord(path)
    names = [n.lower() for n in rec.sig_name]
    x = np.stack([rec.p_signal[:, names.index(l)] for l in LEADS])
    scale = {"mv": 1.0, "uv": 1e-3, "nv": 1e-6}[rec.units[0].lower()]
    second = row["TPEAKTPEAKP"] == row["TPEAKTPEAKP"]
    shape = "notched" if second else "flat" if row["Twave_flatness"] >= 0.6 or row["Twave_amplitude"] < 200 else "normal"
    return _record(resample_poly(np.nan_to_num(x) * scale, FS, round(rec.fs), axis=1), detect, id=row["EGREFID"],
                   person=int(row["RANDID"]), ref=float(row["QT"]), half="design" if int(row["RANDID"]) % 2 else "test",
                   shape=shape, drug=row["drug"], baseline=row["BASELINE"] == "Y", visit=row["VISIT"], time=row["TPT"],
                   t_amplitude=row["Twave_amplitude"], second_peak=row["TPEAKTPEAKP"],
                   t_peak_end=row["TPEAKTEND"], rr_ref=row["RR"])


def _ptb(holterai, job):
    import wfdb
    detect, _ = _amit(holterai)
    path, qt, spread = job                      # spread of the hand measurements, ms
    head = wfdb.rdheader(path)
    raw = np.fromfile(path + ".dat", "<i2").reshape(-1, 12)[:12000].T     # lead order is the same as LEADS
    x = raw / np.array(head.adc_gain[:12])[:, None]
    x = resample_poly(x - np.median(x, 1, keepdims=True), 16, 125, axis=1)
    person = Path(path).parent.name
    text = " ".join(head.comments).lower()
    return _record(x, detect, 0.1, id=Path(path).name, person=person, ref=float(qt), ref_spread=float(spread),
                   half="design" if int(person[-3:]) % 2 else "test", shape="unknown",
                   healthy="healthy control" in text)


def _isp(holterai, job):
    import wfdb
    detect, _ = _amit(holterai)
    path, marks = job                           # one set of marks for all leads: 0 P, 1 QRS, 2 T
    rec = wfdb.rdrecord(path)
    qrs = [(a, b) for k, a, b in marks if k == 1]
    qt = []
    for i, (a, b) in enumerate(qrs):
        nxt = qrs[i + 1][0] if i + 1 < len(qrs) else np.inf
        t = [z for k, y, z in marks if k == 2 and b <= y < nxt]
        if t:
            qt.append((t[0] - a) * 1000 / rec.fs)
    if len(qt) < 3:
        return None
    number = int(Path(path).name)
    name = f"{Path(path).parent.name[:-5]}_{number}"      # train_7 and test_7 are different people
    x = np.nan_to_num(rec.p_signal.T) / 1000     # the files are in microvolts ("mkv")
    return _record(resample_poly(x, FS, round(rec.fs), axis=1), detect, 0.1, id=name,
                   person=name, ref=float(np.median(qt)), half="design" if number % 2 else "test", shape="unknown")


def _safe(f, job):
    warnings.filterwarnings("ignore")
    try:
        return f(job)
    except Exception as e:                      # one broken file must not stop the build
        return f"{job if isinstance(job, (str, int)) else job[0]}: {type(e).__name__}: {e}"


def _jobs(name, data, holterai):
    if name == "ludb":
        folder = str(next(Path(data, "ludb").rglob("1.hea")).parent)
        return partial(_ludb, holterai, folder), list(range(1, 201))
    if name == "qtdb":
        return partial(_qtdb, holterai), sorted(str(p) for p in Path(data, "qtdb").rglob("*.q1c"))
    if name == "ptbdb":
        rows = [z.split() for z in Path(data, name, "reference-QT.txt").read_text().splitlines()]
        return partial(_ptb, holterai), [(str(Path(data, name, z[0])), float(z[1]), float(z[2])) for z in rows
                                         if len(z) == 4 and z[0].startswith("patient")]
    if name == "isp":
        import ast
        import csv
        jobs, root = [], next(Path(data, name).rglob("test_data")).parent
        for part in ("train", "test"):
            with open(root / f"{part}_isp_delineation_data.csv", newline="") as f:
                jobs += [(str(root / f"{part}_data" / z["file_name"]), ast.literal_eval(z["target"])) for z in csv.DictReader(f)]
        return partial(_isp, holterai), jobs
    import pandas as pd
    table = pd.read_csv(next(Path(data, name).rglob("*.Clinical.Data.csv")))
    table["drug"] = table["EXTRT"] if "EXTRT" in table else table["TRTA"]
    files = {p.stem.lower(): str(p.with_suffix("")) for p in Path(data, name).rglob("*.hea") if "medians" not in p.parts}
    rows = [r for r in table.to_dict("records") if str(r["EGREFID"]).lower() in files and r["QT"] == r["QT"]]
    return partial(_drug, holterai), [(files[str(r["EGREFID"]).lower()], r) for r in rows]


def load(name, data, holterai=None, workers=6):
    """All usable records of one database (from the cache when it exists)."""
    cache = Path(data, "cache", f"{name}_128hz.pkl")
    if not cache.exists():
        f, jobs = _jobs(name, data, holterai)
        with ProcessPoolExecutor(workers) as pool:
            out = list(pool.map(partial(_safe, f), jobs, chunksize=8))
        for e in [r for r in out if isinstance(r, str)][:5]:
            print("skipped", e)
        rows = [r for r in out if isinstance(r, dict)]
        print(f"{name}: {len(rows)} usable of {len(jobs)}")
        assert len({r["id"] for r in rows}) == len(rows), f"{name}: two records share an id"
        cache.parent.mkdir(exist_ok=True)
        cache.write_bytes(pickle.dumps(rows))
    return pickle.loads(cache.read_bytes())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--holterai", required=True)
    ap.add_argument("--only", nargs="*", default=["ludb", "qtdb", "ecgrdvq", "ecgdmmld", "ptbdb", "isp"])
    a = ap.parse_args()
    for name in a.only:
        rows = load(name, a.data, a.holterai)
        print(name, len(rows), {h: sum(r["half"] == h for r in rows) for h in ("design", "test")},
              {s: sum(r["shape"] == s for r in rows) for s in ("normal", "flat", "notched")})
