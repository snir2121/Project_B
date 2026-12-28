"""Synthetic checks with known answers. Run: python -m pytest tests/test_longqt.py"""
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from longqt.delineation import UPSAMPLE, Result, _median_beat, measure  # noqa: E402
from longqt.pipeline import LEADS, TEMPLATE_ARCHIVE, measured, save, summarize, write_template  # noqa: E402
from longqt.viewer import Run  # noqa: E402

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


def test_leads_with_negative_t_are_left_out():
    r = measure(*_args("normal"))
    negative = {i for i, g in enumerate(GAIN) if g < 0}
    assert set(r.negative_t) == negative
    assert not negative & set(r.agreeing_leads)


def _paced(spike, before=.055):
    """A wide QRS, with a very narrow spike this many seconds before the beat position."""
    n, rng = 10 * FS, np.random.default_rng(0)
    time, x, beats = np.arange(n) / FS, rng.normal(0, .005, (12, 10 * FS)), np.arange(0.6, 9.8, .95)
    for b in beats:
        t = time - b
        x += GAIN[:, None] * bump(t, .02, .024) + np.abs(GAIN)[:, None] * .3 * bump(t, .34, .035)
        x += np.sign(GAIN)[:, None] * spike * bump(t, -before, .003)
    return measure(x, FS, np.round(beats * FS).astype(int))


def test_qt_starts_after_a_pacemaker_spike():
    plain, touching, apart = _paced(0), _paced(.6), _paced(.6, before=.1)
    assert "pacemaker_spike" not in plain.reasons
    assert "pacemaker_spike" in touching.reasons and touching.confidence == "low"
    assert abs(touching.qt_ms - plain.qt_ms) < 20
    assert abs(apart.qt_ms - plain.qt_ms) < 20


def test_separate_u_wave_is_not_part_of_qt():
    alone = measure(*_args("normal")).qt_ms
    with_u = measure(*_args(lambda t: .30 * bump(t, .28, .035) + .06 * bump(t, .50, .025))).qt_ms
    assert abs(with_u - alone) < 10


def test_large_second_wave_gives_low_confidence():
    r = measure(*_args(lambda t: .15 * bump(t, .25, .03) + .30 * bump(t, .47, .03)))
    assert r.qt_ms < 400 or "large_second_wave" in r.reasons
    for name in SHAPES:                                 # a notched T wave is one wave
        assert "large_second_wave" not in measure(*_args(name)).reasons


@pytest.mark.parametrize("bpm", (100, 110, 118))
def test_long_qt_at_a_fast_heart_rate_is_not_cut_short(bpm):
    def wave(t):
        return .3 * bump(t, .25, .045)
    x, beats = ecg(wave, rr=60 / bpm)
    r, slow = measure(x, FS, beats), measure(*_args(wave))
    assert r.confidence == "low" or abs(r.qt_ms - slow.qt_ms) < 9


def test_late_t_wave_is_not_taken_for_the_next_p_wave():
    x, beats = ecg(lambda t: .3 * bump(t, .28, .03), rr=60 / 110)
    r = measure(x, FS, beats)
    assert r is not None and "t_wave_meets_p_wave" in r.reasons


def test_baseline_uses_the_real_next_beat():
    """Uneven beats: the flat part after the T wave must come out at zero in every beat."""
    fs = 1024
    at = np.round((.6 + np.r_[0, np.cumsum(np.tile([.80, 1.0, .86, 1.04], 3))]) * fs).astype(int)
    x = np.zeros((2, at[-1] + fs))
    for b in at:
        t = (np.arange(x.shape[1]) - b) / fs
        x += bump(t, 0, .010) + .1 * bump(t, -.17, .02) + .3 * bump(t, .28, .035)
    beats, r, _ = _median_beat(x, fs, at, .93, np.r_[at[1:], 0])
    assert np.abs(beats[:, :, r + round(.46 * fs)]).max() < .003


def test_heart_rate_limits_use_the_averaged_minute():
    def row(bpm):
        return measured(Result(0, .09, {1: .38}, 60 / bpm, False, {}, "high", tangent_s={1: .37}), 60)
    assert row(54.8)["status"] == "heart_rate_outside_range" and "qtc_ms" not in row(54.8)
    assert row(121)["status"] == "heart_rate_outside_range"
    assert row(55)["status"] == "ok"
    assert row(100)["hr_bpm"] == pytest.approx(100)


def _rows(n, qtc, confidence="high", hr=70, size=.4):
    return [dict(status="ok", hr_bpm=hr, qtc_ms=qtc, qtc_longest_ms=qtc, notched_t=False, t_size_mv=size,
                 confidence=confidence)] * n


def test_fastest_allowed_heart_rate_is_in_the_last_band():
    assert summarize(_rows(3, 400, hr=120), "M")["by_heart_rate"]["100-120"]["windows"] == 3


def test_summary_warns_when_high_confidence_windows_do_not_tell_the_whole_story():
    assert summarize(_rows(9, 400) + _rows(1, 405, "low"), "M")["warnings"] == []
    hidden = summarize(_rows(4, 420) + _rows(6, 475, "low"), "M")
    assert hidden["median_qtc_ms"] == 420 and hidden["median_qtc_ms_all"] == 475
    assert hidden["high_confidence_share"] == .4 and len(hidden["warnings"]) == 3
    assert "small T wave" in summarize(_rows(5, 400, size=.1), "M")["warnings"][0]
    assert summarize([{"status": "not_measurable"}], "M")["warnings"]


def test_bad_input_gives_no_number():
    assert measure(np.zeros((12, 1280)), FS, np.arange(80, 1200, 120)) is None
    x, beats = ecg(SHAPES["normal"][0])
    assert measure(x, FS, beats[:2]) is None
    r = measure(np.random.default_rng(1).normal(0, .1, (12, 1280)), FS, beats)
    assert r is None or r.confidence == "low"


def test_viewer_export_keeps_template_and_landmark_coordinates(tmp_path):
    x, fs, peaks = _args("normal")
    usable = np.ones(len(LEADS), dtype=bool)
    usable[0] = False
    measured = measure(x, fs, peaks, usable)
    result = measure(x, fs, peaks, usable, include_contributors=True)
    assert result == measured
    archive_path = tmp_path / TEMPLATE_ARCHIVE
    with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
        write_template(archive, 70, result)
    save([{"start_s": 70, "status": "ok", "result": result}],
         {"median_beat_export": TEMPLATE_ARCHIVE}, tmp_path)
    run = Run(tmp_path)
    template = run.template(70)
    np.testing.assert_array_equal(template.time_ms, result.template.time_s * 1000)
    np.testing.assert_array_equal(template.waveform_mv, result.template.waveform_mv)
    assert tuple(template.leads) == LEADS[1:]
    assert tuple(template.agreeing_leads) == tuple(LEADS[i] for i in result.agreeing_leads)
    assert run.lead_qt(70, template)["II"] == (result.t_end_s[1] - result.onset_s) * 1000
    np.testing.assert_array_equal(template.contributor_time_ms, template.time_ms[::UPSAMPLE])
    np.testing.assert_array_equal(template.contributors_mv, result.template.contributing_beats_mv)
    np.testing.assert_allclose(np.median(template.contributors_mv, axis=0),
                               template.waveform_mv[:, ::UPSAMPLE], atol=1e-7)
    assert (70, "I") not in run.points
    assert float(run.points[70, "II"]["t_end_ms"]) == pytest.approx(result.t_end_s[1] * 1000, abs=0.05)


def _args(wave):
    x, beats = ecg(SHAPES[wave][0] if isinstance(wave, str) else wave)
    return x, FS, beats
