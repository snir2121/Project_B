"""Wave points and QT from a steady ECG window (10 s or longer, any number of leads).

Steps: upsample, align the beats, median beat with a linear baseline per beat, QRS
onset from all leads together, possible T ends per lead, and a vote between leads.
All times inside the module are samples at the upsampled rate; results are in
seconds relative to the detected beat position, or in ms where the name says so.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import signal as sp

UPSAMPLE = 8
AGREE_S = 0.030      # leads within 30 ms of the median count as agreeing
OUTLIER_S = 0.050    # leads further than this are dropped
STRETCH = 0.3        # T end = tangent point + this share of the width (steepest point to tangent point)
MAX_SHIFT_S = 0.015  # the stretch may move the median of the three methods by at most this
OTHER_WEIGHT = 0.5   # vote of a second-best T end in the same lead
LIMIT_WEIGHT = 0.3   # factor for a T end at the search limit: probably the next P wave
RIVAL = 0.45         # another T end with this share of the votes makes the result doubtful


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
        return 1000 * float(np.median(list(self.tangent_s.values())) - self.onset_s)

    def _agreeing(self):
        if not self.t_end_s:
            return None
        return 1000 * (np.array([self.t_end_s[lead] for lead in self.agreeing_leads]) - self.onset_s)

    @property
    def agreeing_leads(self):
        """Lead indices contributing to both QT summaries."""
        values = np.array(list(self.t_end_s.values())) - self.onset_s
        if not values.size:
            return ()
        keep = np.abs(values - np.median(values)) <= AGREE_S
        # If there is no agreement, the existing estimate uses all measured leads.
        if not keep.any():
            return tuple(self.t_end_s)
        return tuple(lead for lead, included in zip(self.t_end_s, keep) if included)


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


def _median_beat(up, fs, peaks, rr):
    """Median beat after removing a straight baseline between consecutive PR segments."""
    a, b = round(0.32 * fs), round(min(0.95, rr + 0.02) * fs)
    pad = fs // 50
    peaks = peaks[(peaks - a - pad >= 0) & (peaks + b + pad < up.shape[1])]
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

    def level(p):
        return np.median(up[:, p + o - h:p + o + h], 1)

    t = np.clip((np.arange(-a, b) - o) / n, 0, 1.1)
    beats = []
    for p in peaks:
        first = level(p)
        last = level(p + n) if p + n + o + h < up.shape[1] else first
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


def _end_after(s, fall_rate, p, hi, fs):
    """T end after the peak p from three methods: (sample, method spread, tangent point) or None."""
    sign = np.sign(s[p])
    fall = -sign * fall_rate
    stop = min(hi, p + round(0.25 * fs))
    if stop - p < 0.03 * fs:
        return None
    k = p + 1 + int(np.argmax(fall[p + 1:stop]))        # steepest point after the peak
    if fall[k] < 0.05 * min(1.0, abs(s[p]) / 0.1):
        return None
    tangent = k + sign * s[k] / fall[k] * fs
    u = np.arange(k, min(hi, k + round(0.2 * fs)))
    area = sign * (s[k] - s[u]) * (2 * u[-1] - u - k)
    trapezium = u[int(np.argmax(area))]
    flat = np.flatnonzero(fall[k:hi] < 0.15 * fall[k])
    slope_end = k + flat[0] if len(flat) else tangent
    values = [tangent, trapezium, slope_end]
    longer = tangent + STRETCH * (tangent - k)          # a wide T wave ends later after its tangent
    end = float(np.median(values))
    better = (longer + float(np.median([longer, trapezium, slope_end]))) / 2
    end += float(np.clip(better - end, -MAX_SHIFT_S * fs, MAX_SHIFT_S * fs))
    return (end, float(np.ptp(values)), float(tangent)) if p < end < hi + 0.04 * fs else None


def _candidates(s, fall_rate, lo, hi, fs):
    """Possible T ends in one lead: [(sample, weight, method spread, after a notch, tangent point)].

    The best explanation has weight 1 and the alternatives have less.
    """
    if hi - lo < 0.12 * fs:
        return [], 0.0
    z = s[lo:hi]
    size = np.abs(z)
    peaks, _ = sp.find_peaks(size, prominence=0.10 * size.max(), distance=round(0.04 * fs))
    if len(peaks) == 0 or size[peaks].max() < 0.02:
        return [], 0.0
    top = size[peaks].max()
    out, first = [], peaks[np.flatnonzero(size[peaks] >= 0.5 * top)[0]]
    chain, later = first, []
    for c in peaks[peaks > first]:
        dip = size[chain:c].min() if np.sign(z[c]) == np.sign(z[chain]) else 0.0
        low = min(size[c], size[chain])
        near = c - chain <= 0.2 * fs
        shallow = dip > 0.5 * low and size[c] >= 0.35 * size[first]
        twins = dip > 0.2 * low and size[c] >= 0.6 * size[first]      # deeper dip, similar height
        if near and (shallow or twins):
            later.append((c, "notch"))                  # same wave
            chain = c
        elif near and dip == 0.0 and np.sign(z[c]) != np.sign(z[chain]) and size[c] > 0.45 * size[first]:
            later.append((c, "biphasic"))
            chain = c
        elif size[c] >= 0.5 * size[first]:
            later.append((c, "other"))                  # maybe a U wave: only an alternative
    same = [first] + [c for c, k in later if k != "other"]
    for c, kind in [(first, "first")] + later:
        v = _end_after(s, fall_rate, lo + c, hi, fs)
        if v is not None:
            w = 1.0 if c == same[-1] else OTHER_WEIGHT
            if v[0] > hi - 0.05 * fs:                # ends at the limit: probably the next P wave
                w *= LIMIT_WEIGHT
            out.append((v[0], w, v[1], kind == "notch", v[2]))
    return out, float(size[first])


def _t_ends(beat, r, qrs_end, fs, rr, p_on=None):
    """T end per lead. Leads (and one combined signal) vote between their candidates."""
    smooth = sp.sosfiltfilt(sp.butter(2, 25, "low", fs=fs, output="sos"), beat, axis=1)
    n = len(beat)
    lo = qrs_end + round(0.05 * fs)
    hi = min(beat.shape[1] - 2, r + round(min(rr - 0.15, 0.62 * np.sqrt(rr)) * fs))
    if p_on is not None:
        hi = min(hi, r + round(rr * fs) - (r - p_on))   # stop before the next P wave
    rows = smooth
    if n > 1 and hi - lo > 0.12 * fs:
        part = smooth[:, lo:hi]
        u = np.linalg.svd(part, full_matrices=False)[0][:, 0]
        rows = np.vstack([smooth, u @ smooth])
    slope = np.gradient(rows, axis=1) * fs
    cand, height = zip(*[_candidates(rows[l], slope[l], lo, hi, fs) for l in range(len(rows))])
    trust = np.clip(np.sqrt(np.array(height) / 0.1), 0.2, 2.0)     # bigger T waves count more
    trust[n:] = trust[:n].max()
    votes = [(e, w * trust[l], l) for l in range(len(rows)) for e, w, *_ in cand[l]]
    if not votes:
        return {}, False, 0, 0.0
    at, weight, who = (np.array(v, float) for v in zip(*votes))

    def support(t):
        near = np.maximum(0, 1 - (np.abs(at - t) / (0.045 * fs)) ** 2) * weight
        return sum(near[who == l].max() for l in np.unique(who))
    score = np.array([support(t) for t in at])
    centre = at[int(np.argmax(score))]
    centre = np.median([at[who == l][np.argmin(np.abs(at[who == l] - centre))] for l in np.unique(who)
                        if np.abs(at[who == l] - centre).min() <= 0.045 * fs])
    rival = max([s for s, t in zip(score, at) if abs(t - centre) > 0.05 * fs], default=0.0) / score.max()
    ends, dropped, notch = {}, 0, 0
    big = sum(h >= 0.05 for h in height[:n]) >= 3
    for l in range(n):
        if big and height[l] < 0.05:
            continue                                    # very flat T wave, others are better
        c = min(cand[l], key=lambda c: abs(c[0] - centre), default=None)
        if c is None or abs(c[0] - centre) > OUTLIER_S * fs:
            dropped += 1
            continue
        ends[l] = (c[0], c[2], c[4])
        notch += c[3]
    return ends, notch >= max(1, len(ends) / 4), dropped, rival


def _second_bump(beat, lo, end, fs):
    """True when the T wave of the combined (RMS) signal has a second bump of 2% or more."""
    smooth = sp.sosfiltfilt(sp.butter(2, 25, "low", fs=fs, output="sos"), beat, axis=1)[:, lo:end]
    if smooth.shape[1] < 0.1 * fs:
        return False
    z = np.sqrt((smooth ** 2).mean(0))
    peaks, _ = sp.find_peaks(z, prominence=0.02 * z.max(), distance=round(0.03 * fs))
    peaks = peaks[z[peaks] > 0.35 * z.max()]
    return any(z[a:b].min() > 0.15 * min(z[a], z[b]) for a, b in zip(peaks[:-1], peaks[1:]))   # else biphasic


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
    up = sp.resample_poly(x[index], UPSAMPLE, 1, axis=1)
    f = fs * UPSAMPLE
    pk = np.asarray(peaks) * UPSAMPLE
    rr = float(np.median(np.diff(pk)) / f)
    if use is not None:
        pk = pk[np.asarray(use, bool)]
    pk = _align(up, f, pk)
    made = _median_beat(up, f, pk, rr)
    if made is None:
        return None
    beats, r, quiet = made
    beat = np.median(beats, 0)
    if not (np.abs(np.gradient(beat, axis=1)).max() > 0):
        return None
    on, end = _qrs_bounds(beat, r, f, quiet)
    p_on = _p_onset(beat, r, quiet, f)
    ends, notched, dropped, rival = _t_ends(beat, r, end, f, rr, p_on)
    if not ends:
        return None
    if not notched:                                      # small notch: must repeat in odd and even beats
        lo, stop = end + round(0.05 * f), round(np.median([v[0] for v in ends.values()]))
        parts = [beat] + ([np.median(beats[i::2], 0) for i in (0, 1)] if len(beats) >= 6 else [])
        notched = all(_second_bump(b, lo, stop, f) for b in parts)
    result = Result((on - r) / f, (end - r) / f, {int(index[l]): (v[0] - r) / f for l, v in ends.items()},
                    rr, notched, {int(index[l]): _qrs_points(beat[l], on, r, end, f) for l in range(len(index))})
    result.tangent_s = {int(index[l]): (v[2] - r) / f for l, v in ends.items()}
    result.reasons = _doubts(beats, r, end, f, rr, ends, dropped, len(index), p_on, rival)
    result.confidence = "low" if result.reasons else "high"
    if include_template or include_contributors:
        # The overlay only needs the aligned, corrected traces at native spacing.
        contributors = beats[:, :, ::UPSAMPLE].astype(np.float32) if include_contributors else None
        result.template = MedianBeat((np.arange(beat.shape[1]) - r) / f, beat, index, contributors)
    return result


def _doubts(beats, r, qrs_end, fs, rr, ends, dropped, n_leads, p_on, rival):
    """Reasons not to trust the measurement. An empty list means high confidence."""
    out = []
    t = np.array([v[0] for v in ends.values()])
    agree = np.abs(t - np.median(t)) <= AGREE_S * fs
    if agree.sum() < max(1, np.ceil(n_leads / 2)) or (len(t) < 4 and np.ptp(t) > AGREE_S * fs):
        out.append("leads_disagree")
    if dropped > n_leads / 3:
        out.append("many_leads_dropped")
    if rival > RIVAL:
        out.append("two_possible_ends")
    if np.median([v[1] for v in ends.values()]) > 0.045 * fs:
        out.append("methods_disagree")
    if len(beats) >= 6:                                  # same answer from odd and even beats?
        half = [_t_ends(np.median(beats[i::2], 0), r, qrs_end, fs, rr, p_on)[0] for i in (0, 1)]
        if not half[0] or not half[1]:
            out.append("not_repeatable")
        else:
            m = [np.median([v[0] for v in h.values()]) for h in half]
            if abs(m[0] - m[1]) > 0.015 * fs:
                out.append("not_repeatable")
    return out
