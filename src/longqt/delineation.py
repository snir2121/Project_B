"""Wave points and QT from a steady ECG window (10 s or longer, any number of leads).

Steps: upsample, align the beats, median beat with a linear baseline per beat, QRS
onset from all leads together, T end by three methods (t_end.py), and a choice between them.
Leads with a negative T wave are used only when there are too few others (Miri's rule).
All times inside the module are samples at the upsampled rate; results are in
seconds relative to the detected beat position, or in ms where the name says so.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import signal as sp

from longqt.t_end import (LEVEL, LEVEL_BUMPY, QTC_LOW, SMOOTH_HZ, largest_wave, second_bump, separate_waves,
                          shoulder, vote_on_flanks, vote_on_peaks)

UPSAMPLE = 8
AGREE_S = 0.030      # leads within 30 ms of the median count as agreeing
OVERRULE_S = 0.030   # vote_on_peaks is used unless it is further than this from the middle one of the three
HUM_RATIO = 6        # mains peak this much above its neighbours: remove it

# Pacemaker spike: a very narrow bump, back near the baseline, and then a wide QRS
SPIKE_S, MAYBE_SPIKE_S = 0.017, 0.030     # width at half height: surely a spike / perhaps one
PACED_QRS_S = 0.100  # least QRS duration after the spike

SMALL_T_MV = 0.2     # below this a long QT is measured too short (about 17 ms on the public ECGs)
NEXT_BEAT = 0.25     # the next beat is used for the baseline when its distance is within 25% of the median RR

# Confidence: doubts are graded and added up
MAX_DOUBT, MAX_DOUBT_FEW_LEADS = 1.5, 0.5     # few = under 6 leads


@dataclass
class MedianBeat:
    time_s: np.ndarray
    waveform_mv: np.ndarray
    lead_indices: np.ndarray
    contributing_beats_mv: np.ndarray | None = None


@dataclass
class Result:
    onset_s: float                      # QRS onset relative to the beat position
    qrs_end_s: float
    t_end_s: dict[int, float]           # per lead index
    rr_s: float
    notched_t: bool
    qrs_points_s: dict[int, dict]       # per lead: Q, R, S (None when absent)
    confidence: str = "low"             # "high" or "low"
    reasons: list[str] = field(default_factory=list)  # why confidence is low
    tangent_s: dict[int, float] = field(default_factory=dict)  # tangent T end of the same leads
    negative_t: tuple = ()               # leads left out of the QT because their T wave is negative
    t_size_mv: float = 0.0               # T wave height, median of the leads
    template: MedianBeat | None = field(default=None, repr=False, compare=False)

    @property
    def qt_ms(self) -> float | None:
        """Median of the agreeing leads."""
        v = self._agreeing()
        return None if v is None else float(np.median(v))

    @property
    def qt_longest_ms(self) -> float | None:
        """Longest of the agreeing leads."""
        v = self._agreeing()
        return None if v is None else float(np.max(v))

    @property
    def qt_tangent_ms(self) -> float | None:
        """QT with the plain tangent T end, for comparison with tangent-based QT values."""
        if not self.tangent_s:
            return None
        return 1000 * float(np.median([v for lead, v in self.tangent_s.items() if lead not in self.negative_t]) - self.onset_s)

    def _agreeing(self):
        if not self.t_end_s:
            return None
        return 1000 * (np.array([self.t_end_s[lead] for lead in self.agreeing_leads]) - self.onset_s)

    @property
    def agreeing_leads(self):
        """Lead indices contributing to both QT summaries."""
        used = {lead: end for lead, end in self.t_end_s.items() if lead not in self.negative_t}
        values = np.array(list(used.values())) - self.onset_s
        if not values.size:
            return ()
        keep = np.abs(values - np.median(values)) <= AGREE_S
        # If there is no agreement, the existing estimate uses all measured leads.
        if not keep.any():
            return tuple(used)
        return tuple(lead for lead, included in zip(used, keep) if included)


def _remove_hum(x, fs):
    """Take out 50 or 60 Hz mains hum, only in leads where it is clearly there."""
    if x.shape[1] < 4 * fs:
        return x
    f, power = sp.welch(np.gradient(x, axis=1), fs, nperseg=2 * fs, axis=1)
    out = x
    for mains in (50, 60):
        near = (np.abs(f - mains) > 2) & (np.abs(f - mains) < 7) & (f < fs / 2 - 1)
        ratio = power[:, np.abs(f - mains) <= 0.6].max(1) / (np.median(power[:, near], 1) + 1e-15)
        hum = ratio > HUM_RATIO
        if hum.any():
            out = out.copy() if out is x else out
            out[hum] = sp.filtfilt(*sp.iirnotch(mains, 25, fs), out[hum], axis=1)
    return out


def _align(up, fs, peaks):
    """Move every beat by a few ms so the QRS complexes overlap exactly."""
    w, m = round(0.05 * fs), round(0.012 * fs)
    ok = (peaks - w - m >= 0) & (peaks + w + m < up.shape[1])
    if ok.sum() < 3:
        return peaks
    d = np.gradient(up, axis=1)
    d = d / (np.std(d, axis=1, keepdims=True) + 1e-9)
    out, moves = peaks.copy(), np.arange(-m, m + 1)
    cut = np.stack([d[:, p - w - m:p + w + m] for p in peaks[ok]])
    windows = np.lib.stride_tricks.sliding_window_view(cut, 2 * w, axis=2)      # beat, lead, move, sample
    best = np.full(ok.sum(), m)
    for _ in range(2):
        ref = np.median(windows[np.arange(len(best)), :, best], 0)
        best = np.argmax(np.einsum("blmt,lt->bm", windows, ref, optimize=True), 1)
    out[ok] += moves[best]
    return out


def _median_beat(up, fs, peaks, rr, following):
    """Median beat after removing a straight baseline between consecutive PR segments.
    following: the beat after each peak (0 when there is none)."""
    a, b = round(0.32 * fs), round(min(0.95, rr + 0.02) * fs)
    pad = fs // 50
    inside = (peaks - a - pad >= 0) & (peaks + b + pad < up.shape[1])
    peaks, gaps = peaks[inside], (following - peaks)[inside]
    if len(peaks) < 3:
        return None
    raw = np.median(np.stack([up[:, p - a:p + b] for p in peaks]), 0)
    slope = np.abs(np.gradient(raw, axis=1))
    activity = np.sqrt(np.mean((slope / (slope.max(1, keepdims=True) + 1e-9)) ** 2, 0))
    k = round(0.016 * fs)
    activity = np.convolve(activity, np.ones(k) / k, "same")
    lo, hi = a - round(0.12 * fs), a - round(0.045 * fs)
    quiet = lo + int(np.argmin(activity[lo:hi]))        # quietest point before the QRS
    o, h, n = quiet - a, k // 2, round(rr * fs)
    gaps = np.where(np.abs(gaps - n) <= NEXT_BEAT * n, gaps, n)     # no usable next beat: assume a median RR

    def level(p):
        return np.median(up[:, p + o - h:p + o + h], 1)

    beats = []
    for p, n in zip(peaks, gaps):
        first = level(p)
        last = level(p + n) if p + n + o + h < up.shape[1] else first
        t = np.clip((np.arange(-a, b) - o) / n, 0, 1.1)
        beats.append(up[:, p - a:p + b] - first[:, None] - (last - first)[:, None] * t)
    return np.stack(beats), a, quiet


def _qrs_bounds(beat, r, fs, quiet, fraction=0.04, percentile=75):
    slope = np.abs(np.gradient(beat, axis=1))
    scale = slope[:, r - round(0.08 * fs):r + round(0.1 * fs)].max(1)
    ok = scale > 0
    act = np.percentile(slope[ok] / scale[ok, None], percentile, axis=0)
    k = round(0.006 * fs)
    act = np.convolve(act, np.ones(k) / k, "same")
    w = round(0.008 * fs)
    floor = np.median(act[quiet - w:quiet + w])
    top = act[r - round(0.05 * fs):r + round(0.05 * fs)].max()
    limit = floor + fraction * (top - floor)
    i = r - round(0.012 * fs)
    while i > quiet and not (act[i - w:i] < limit).all():
        i -= 1
    j = r + round(0.02 * fs)
    while j < r + round(0.16 * fs) and not (act[j:j + w] < limit).all():
        j += 1
    return i, j


def _pacing(beat, on, end, fs):
    """Look for a pacemaker spike at the QRS onset. Returns (QRS onset after the spike, spike seen or possible)."""
    k = round(0.004 * fs)
    z = np.sqrt(((beat - beat[:, [on]]) ** 2).mean(0))
    z = np.convolve(z, np.ones(k) / k, "same")
    top, best = z[on:end].max(), None
    for p in on + sp.find_peaks(z[on:min(on + round(0.075 * fs), end - k)])[0]:
        if z[p] < 0.04 * top:
            continue
        stop = min(end, p + round(0.03 * fs))
        dip = p + int(np.argmin(z[p:stop]))
        left, right = p, p
        while left > on and z[left] > z[p] / 2:
            left -= 1
        while right < stop and z[right] > z[p] / 2:
            right += 1
        if best is None or z[p] - z[dip] > best[0]:
            best = z[p] - z[dip], z[dip] / z[p], (right - left) / fs, dip
    if best is None or best[1] > 0.4 or best[2] > MAYBE_SPIKE_S or end - best[3] < PACED_QRS_S * fs:
        return on, False
    return (best[3] if best[2] <= SPIKE_S else on), True


def _p_onset(beat, r, quiet, fs):
    """Start of the P wave before this QRS (sample), or None when no P wave is seen."""
    lo, hi = r - round(0.29 * fs), quiet - round(0.01 * fs)
    if lo < 0 or hi - lo < 0.05 * fs:
        return None
    z = np.sqrt(np.mean((beat[:, lo:hi] / (np.ptp(beat, axis=1)[:, None] + 1e-9)) ** 2, 0))
    peaks, _ = sp.find_peaks(z, prominence=0.25 * z.max(), distance=round(0.03 * fs))
    if len(peaks) == 0 or z[peaks].max() < 0.02:
        return None
    return lo + peaks[-1] - round(0.055 * fs)


def _qrs_points(y, on, r, end, fs):
    """Q, R, S extrema in one lead. A deflection under 0.03 mV counts as absent."""
    seg = y[on:end + 1]
    top = int(np.argmax(seg))
    if seg[top] < 0.03:                                  # no positive wave: QS complex
        low = int(np.argmin(seg))
        return {"Q": (on + low - r) / fs, "R": None, "S": None}
    q = int(np.argmin(seg[:top + 1]))
    s = top + int(np.argmin(seg[top:]))
    return {"Q": (on + q - r) / fs if seg[q] < -0.03 else None, "R": (on + top - r) / fs,
            "S": (on + s - r) / fs if seg[s] < -0.03 else None}


def measure(ecg_mv, fs, peaks, usable=None, use=None, *, include_template=False,
            include_contributors=False) -> Result | None:
    """ecg_mv: (leads, samples) in mV. peaks: beat positions in samples.
    usable: bool per lead. use: bool per beat, False leaves a beat out of the average."""
    x = np.nan_to_num(np.asarray(ecg_mv, float))
    if usable is None:
        usable = x.any(axis=1)
    usable = np.asarray(usable, bool)
    index = np.flatnonzero(usable)
    if len(index) == 0 or len(peaks) < 4:
        return None
    x = _remove_hum(x[index], fs)
    up = sp.resample_poly(x, UPSAMPLE, 1, axis=1)
    f = fs * UPSAMPLE
    pk = np.asarray(peaks) * UPSAMPLE
    rr = float(np.median(np.diff(pk)) / f)
    use = np.ones(len(pk), bool) if use is None else np.asarray(use, bool)
    pk[use] = _align(up, f, pk[use])
    made = _median_beat(up, f, pk[use], rr, np.r_[pk[1:], 0][use])
    if made is None:
        return None
    beats, r, quiet = made
    beat = np.median(beats, 0)
    if not (np.abs(np.gradient(beat, axis=1)).max() > 0):
        return None
    on, end = _qrs_bounds(beat, r, f, quiet)
    on, paced = _pacing(beat, on, end, f)
    p_on = _p_onset(beat, r, quiet, f)
    a, b = end + round(0.05 * f), min(beat.shape[1], r + round(0.6 * f))
    rest = beats[:, :, a:b:8] - beat[None, :, a:b:8]      # what differs from beat to beat is noise
    rest = sp.sosfiltfilt(sp.butter(2, SMOOTH_HZ, "low", fs=f / 8, output="sos"), rest, axis=2)
    noise = 1.25 * 1.4826 * np.median(np.abs(rest), axis=(0, 2)) / np.sqrt(len(beats))
    flanks = vote_on_flanks(beat, r, end, on, f, rr, p_on, noise)
    merged = p_on is not None and (not flanks[0] or _too_short(flanks[0], on, f, rr))
    if merged:                                            # no T wave before the "P wave": it was the last T wave
        p_on = None
        flanks = vote_on_flanks(beat, r, end, on, f, rr, p_on, noise)
    if not flanks[0]:
        return None
    # A bump or shoulder must repeat in odd and even beats
    parts = [beat] + ([np.median(beats[i::2], 0) for i in (0, 1)] if len(beats) >= 6 else [])

    def repeats(test, ends):
        lo, stop = end + round(0.05 * f), round(np.median([v[0] for v in ends.values()]))
        return all(test(b, lo, stop, f) for b in parts)
    share = LEVEL
    if repeats(second_bump, flanks[0]) or repeats(shoulder, flanks[0]):
        share = LEVEL_BUMPY                               # its last flank is short: place the end lower
        again = vote_on_flanks(beat, r, end, on, f, rr, p_on, noise, share)
        flanks = again if again[0] else flanks
    peaks_ends, notched = vote_on_peaks(beat, r, end, f, rr, p_on)
    found = [largest_wave(beat, r, end, f, rr), peaks_ends, flanks[0]]
    negative = _negative_t(beat, end, peaks_ends or flanks[0], f)
    ends, disagree = _choose(found, negative, len(index), f)
    notched = notched or repeats(second_bump, ends)
    result = Result((on - r) / f, (end - r) / f, {int(index[l]): (v[0] - r) / f for l, v in ends.items()},
                    rr, notched, {int(index[l]): _qrs_points(beat[l], on, r, end, f) for l in range(len(index))})
    result.tangent_s = {int(index[l]): (v[2] - r) / f for l, v in ends.items()}
    if _enough(ends, negative, len(index)):
        result.negative_t = tuple(int(index[l]) for l in ends if l in negative)
    wave = beat[:, end + round(0.05 * f):r + round(0.5 * f)]
    result.t_size_mv = float(np.median(np.ptp(wave, axis=1))) if wave.shape[1] else 0.0
    result.reasons = _doubts(beats, r, end, f, rr, flanks, len(index), p_on, on, noise, share, disagree, result.t_size_mv)
    if separate_waves(beat, end + round(0.05 * f), round(np.median([v[0] for v in ends.values()])), f):
        result.reasons.insert(0, "large_second_wave")     # may be a U wave, which must not be counted
    if merged:
        result.reasons.insert(0, "t_wave_meets_p_wave")
    if paced:                                             # the QTc limits do not apply to paced beats
        result.reasons.insert(0, "pacemaker_spike")
    result.confidence = "low" if result.reasons else "high"
    if include_template or include_contributors:
        # The overlay only needs the aligned, corrected traces at native spacing.
        contributors = beats[:, :, ::UPSAMPLE].astype(np.float32) if include_contributors else None
        result.template = MedianBeat((np.arange(beat.shape[1]) - r) / f, beat, index, contributors)
    return result


def _too_short(ends, on, fs, rr):
    """True when the QT is too short to be real."""
    return 1000 * (np.median([v[0] for v in ends.values()]) - on) / fs / rr ** (1 / 3) < QTC_LOW


def _negative_t(beat, qrs_end, ends, fs):
    """Leads whose T wave is mainly negative."""
    stop = round(np.median([v[0] for v in ends.values()]) + 0.03 * fs)
    wave = beat[:, qrs_end + round(0.06 * fs):stop]
    return {l for l in range(len(beat)) if wave.shape[1] and wave[l].max() <= -wave[l].min()}


def _enough(ends, negative, n_leads):
    """True when enough leads stay after leaving out the negative ones: 3 of 12, 1 of 2."""
    return len([l for l in ends if l not in negative]) >= np.ceil(n_leads / 4)


def _middle(ends, negative, n_leads, fs):
    """T end of one method: median of the agreeing leads."""
    t = np.array([v[0] for l, v in ends.items() if l not in negative or not _enough(ends, negative, n_leads)])
    near = t[np.abs(t - np.median(t)) <= AGREE_S * fs]
    return float(np.median(near if len(near) else t))


def _choose(found, negative, n_leads, fs):
    """Choose one of the three methods. Returns its T ends and the largest distance to the others in ms.

    vote_on_peaks places the end best, so it is used unless the middle one of the three is far away.
    Then it probably followed the wrong wave.
    """
    at = [_middle(ends, negative, n_leads, fs) if ends else None for ends in found]
    known = [t for t in at if t is not None]
    chosen = at[1]
    if chosen is None or abs(chosen - np.median(known)) > OVERRULE_S * fs:
        middle = float(np.median(known))
        chosen = min(known[::-1], key=lambda t: abs(t - middle))
    distance = [abs(t - chosen) if t is not None else 0.04 * fs for t in at]
    return found[at.index(chosen)], 1000 * max(distance) / fs


def _ramp(x, a, b):
    """0 below a, 1 at b, at most 1.5."""
    return float(np.clip((x - a) / (b - a), 0, 1.5))


def _doubts(beats, r, qrs_end, fs, rr, flanks, n_leads, p_on, on, noise, share, disagree, size):
    """Reasons not to trust the measurement. An empty list means high confidence.

    Every sign of trouble gives points that grow with its size, so one clear problem or
    several small ones both lead to low confidence. The checks use vote_on_flanks, the method
    that reacts most to a doubtful signal. Limits: docs/research/qt_improvement.
    """
    ends, dropped, rival = flanks
    t = np.array([v[0] for v in ends.values()])
    w = np.array([v[3] for v in ends.values()]) + 1e-9
    middle, beat = np.median(t), np.median(beats, 0)

    def change(b, level, low_pass=SMOOTH_HZ):
        """How far (ms) the T end moves when it is measured again from b."""
        e = vote_on_flanks(b, r, qrs_end, on, fs, rr, p_on, level, share, low_pass)[0]
        return 1000 * abs(np.median([v[0] for v in e.values()]) - middle) / fs if e else 200.0

    half = max(change(np.median(beats[i::2], 0), noise * 1.4) for i in (0, 1)) if len(beats) >= 6 else 15.0
    smoothing = max(change(beat, noise, hz) for hz in (15, 40))
    half_leads = max(change(beat[i::2], noise[i::2]) for i in (0, 1)) if n_leads >= 6 else 0.0
    spread = 1000 * np.sqrt(np.average((t - middle) ** 2, weights=w)) / fs
    methods = 1000 * np.average([v[1] for v in ends.values()], weights=w) / fs
    points = {
        "t_end_methods_disagree": 2 * _ramp(disagree, 10, 40),   # the three T-end methods
        "not_repeatable": _ramp(half, 4, 15),                        # odd against even beats
        "two_possible_ends": _ramp(rival, 0.35, 0.7),
        "leads_disagree": _ramp(spread, 10, 20) + 0.6 * _ramp(half_leads, 8, 20),
        "sensitive_to_smoothing": _ramp(smoothing, 6, 18),
        "methods_disagree": 0.6 * _ramp(methods, 35, 60),
        "low_t_wave": 0.6 * _ramp(0.22 - size, 0, 0.12),
        "very_short_qt": 1.5 * _too_short(ends, on, fs, rr),
        "many_leads_dropped": 1.0 * (dropped > n_leads / 3),
    }
    if sum(points.values()) <= (MAX_DOUBT if n_leads >= 6 else MAX_DOUBT_FEW_LEADS):
        return []
    return [k for k, v in sorted(points.items(), key=lambda z: -z[1]) if v >= 0.25] or ["several_small_doubts"]
