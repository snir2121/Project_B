"""Synthetic checks with known answers. Run: python -m pytest tests/test_longqt.py"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from longqt.delineation import measure  # noqa: E402

FS = 128
GAIN = np.array([.65, 1, .35, -.8, .18, .7, -.45, .5, .6, 1.1, .9, .7])


def bump(t, center, width):
    return np.exp(-(t - center) ** 2 / (2 * width ** 2))


def ecg(t_wave, noise=0.005, seconds=10, rr=0.95, seed=0):
    rng = np.random.default_rng(seed)
    n = seconds * FS
    time, x, beats = np.arange(n) / FS, np.zeros((12, n)), np.arange(0.6, seconds - 0.2, rr) + 0.003
    for b in beats:
        t = time - b
        qrs = -.12 * bump(t, -.022, .007) + bump(t, 0, .010) - .22 * bump(t, .028, .009)
        x += GAIN[:, None] * qrs + np.abs(GAIN)[:, None] * .1 * bump(t, -.17, .02)
        x += (np.sign(GAIN) * np.maximum(.4, np.abs(GAIN)))[:, None] * t_wave(t)
    return x + rng.normal(0, noise, x.shape), np.round(beats * FS).astype(int)


SHAPES = {   # T wave and the time where its last component ends (center + 2 widths)
    "normal": (lambda t: .30 * bump(t, .28, .035), .350),
    "broad, LQT1-like": (lambda t: .35 * bump(t, .36, .065), .490),
    "notched, LQT2-like": (lambda t: .22 * bump(t, .31, .028) + .22 * bump(t, .42, .028), .476),
    "late, LQT3-like": (lambda t: .30 * bump(t, .45, .030), .510),
}


@pytest.mark.parametrize("name", SHAPES)
def test_t_end_is_found(name):
    wave, end = SHAPES[name]
    x, beats = ecg(wave)
    r = measure(x, FS, beats)
    assert r is not None
    assert abs(np.median(list(r.t_end_s.values())) - end) < 0.035


def test_notch_is_flagged_only_when_present():
    assert measure(*_args("notched, LQT2-like")).notched_t
    assert not measure(*_args("normal")).notched_t


def test_clean_signal_has_high_confidence():
    assert measure(*_args("normal")).confidence == "high"


def test_qt_difference_is_tracked():
    short = measure(*_args(lambda t: .3 * bump(t, .28, .035))).qt_ms
    long = measure(*_args(lambda t: .3 * bump(t, .34, .035))).qt_ms
    assert abs((long - short) - 60) < 8


def test_bad_input_gives_no_number():
    assert measure(np.zeros((12, 1280)), FS, np.arange(80, 1200, 120)) is None
    x, beats = ecg(SHAPES["normal"][0])
    assert measure(x, FS, beats[:2]) is None
    r = measure(np.random.default_rng(1).normal(0, .1, (12, 1280)), FS, beats)
    assert r is None or r.confidence == "low"


def _args(wave):
    x, beats = ecg(SHAPES[wave][0] if isinstance(wave, str) else wave)
    return x, FS, beats
