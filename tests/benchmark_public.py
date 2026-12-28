"""Compare QT measurement with doctors' marks in public databases (testing only, never training).

    python tests/benchmark_public.py --data <public_data folder> --holterai <Amit's holterai-1.5.0 folder>

Signals are at 128 Hz, like our Holters. Beat detection is Amit's in both methods.
The design half was looked at while building the method. The test half gives the score to report:
do not change the method because of it. See public_data.py for the databases and the split.
"""
import argparse
import importlib.util
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "src")]
from longqt.delineation import measure  # noqa: E402
from public_data import agreed, load  # noqa: E402

LEAD_SETS = {"all leads": None, "II+V5": [1, 10], "II": [1]}


def amit(holterai, r, ok):
    sys.path.insert(0, holterai + "/src")
    from holterai.config import Config
    from holterai.delineation import qrs_bounds, tangent_t_end
    from holterai.signal import build_template
    cfg = Config.load(holterai + "/configs/doctor_trend_maxlead_128hz.json")
    t, _ = build_template(r["x"], r["valid"] & ok[:, None], r["peaks"], 128, 0, r["x"].shape[1], cfg)
    b = qrs_bounds(t, 128)[0] if t is not None else None
    if b is None:
        return None
    ends = [tangent_t_end(t.values[l] - b.baseline[l], 128, t.r_index, b.offset, t.next_rr_s, cfg)[0]
            for l in np.flatnonzero(t.valid_leads)]
    ends = [(e["t_end_index"] - b.onset) / 128 for e in ends if e]
    return (1000 * agreed(ends), None) if ends else None


def other(file, r, ok):
    """Another version of delineation.py, for example an older one from Git."""
    spec = importlib.util.spec_from_file_location("other_delineation", file)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    q = m.measure(r["x"], 128, r["peaks"], ok)
    return (q.qt_ms, q.confidence) if q else None


def ours(r, ok):
    q = measure(r["x"], 128, r["peaks"], ok)
    return (q.qt_ms, q.confidence) if q else None


def error(method, leads, r):
    warnings.filterwarnings("ignore")
    ok = np.isfinite(r["x"]).all(1) & (np.nan_to_num(r["x"]).std(1) > 0)
    if leads:
        ok &= np.isin(np.arange(12), leads)
    try:
        q = method(r, ok)
    except (ValueError, IndexError):
        q = None
    return (q[0] - r["ref"], q[1]) if q else None


def line(name, d, total, people):
    if not len(d):
        return
    d, a = np.array(d), np.abs(d)
    each = [a[people == p].mean() for p in np.unique(people)]
    print(f"    {name:24s} {len(d):4d}/{total:<4d} bias {d.mean():+6.1f}  MAE {a.mean():5.1f}  (per person {np.mean(each):5.1f})"
          f"  median {np.median(a):5.1f}  p95 {np.percentile(a, 95):5.0f}  within 20 ms {100 * (a <= 20).mean():3.0f}%")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--holterai", required=True)
    ap.add_argument("--only", nargs="*", default=["ludb", "qtdb", "ecgrdvq", "ecgdmmld", "ptbdb", "isp"])
    ap.add_argument("--half", choices=["design", "test"], default="design")
    ap.add_argument("--other", help="another delineation.py to compare with")
    a = ap.parse_args()
    methods = {"Amit": partial(amit, a.holterai), "ours": ours}
    if a.other:
        methods["other version"] = partial(other, a.other)
    print(f"QT error in ms (method minus reference), {a.half} half")
    with ProcessPoolExecutor() as pool:
        for name in a.only:
            rows = [r for r in load(name, a.data, a.holterai) if r["half"] == a.half]
            groups = {s: [r for r in rows if r["shape"] == s] for s in ("unknown", "normal", "flat", "notched")}
            groups["QT 460 ms or more"] = [r for r in rows if r["ref"] >= 460]
            for group, g in groups.items():
                for leads, index in LEAD_SETS.items() if g else ():
                    if name == "qtdb" and leads == "II+V5":
                        continue                        # QTDB has only two leads
                    print(f"\n{name}, T wave: {group}, {leads}: {len(g)} ECGs, {len({r['person'] for r in g})} people")
                    for m, f in methods.items():
                        out = [(e, r["person"]) for e, r in zip(pool.map(partial(error, f, index), g, chunksize=8), g) if e]
                        for part, keep in (("", ("high", "low", None)), (", high confidence", ("high",))):
                            v = [(e[0], p) for e, p in out if e[1] in keep]
                            line(m + part, [e for e, _ in v], len(g), np.array([p for _, p in v]))


if __name__ == "__main__":
    main()
