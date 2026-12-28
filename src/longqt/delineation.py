"""Wave points and QT from a short ECG window (about 10 s, any number of leads).

Steps: upsample, median beat with a linear baseline per beat, QRS onset from all
leads together, T end per lead by three methods, then agreement between leads.
All times inside the module are samples at the upsampled rate; results are in
seconds relative to the detected beat position, or in ms where the name says so.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import signal as sp

UPSAMPLE = 8
AGREE_S = 0.030      # leads within 30 ms of the median count as agreeing
OUTLIER_S = 0.050    # leads further than this are measured again, then dropped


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


def _t_end(s, fall_rate, r, qrs_end, fs, rr, notch_at=None, collect=None, cap=None):
    """T end in one smoothed lead as the median of three methods.

    fall_rate is the slope of s per second. Returns (sample, method spread) or None.
    """
    lo = qrs_end + round(0.05 * fs)
    hi = min(len(s) - 2, r + round(min(rr - 0.15, 0.62 * np.sqrt(rr)) * fs))
    if cap is not None:
        hi = min(hi, int(cap))
    if hi - lo < 0.12 * fs:
        return None
    z = s[lo:hi]
    size = np.abs(z)
    peaks, _ = sp.find_peaks(size, prominence=0.12 * size.max(), distance=round(0.04 * fs))
    if len(peaks) == 0 or size[peaks].max() < 0.03:
        return None
    main = peaks[np.argmax(size[peaks])]
    for c in peaks[peaks > main]:                       # a later peak of the same T wave?
        if size[c] < 0.35 * size[main] or c - main > 0.2 * fs:
            continue
        same = np.sign(z[c]) == np.sign(z[main])
        if (same and size[main:c].min() > 0.3 * size[c]) or (not same and size[c] > 0.45 * size[main]):
            if collect is not None:
                collect.append(lo + c)
            if notch_at is not None and abs(lo + c - notch_at) <= 0.04 * fs:
                main = c
                break
    p = lo + main
    sign = np.sign(s[p])
    fall = -sign * fall_rate
    stop = min(hi, p + round(0.25 * fs))
    if stop - p < 0.03 * fs:
        return None
    k = p + 1 + int(np.argmax(fall[p + 1:stop]))        # steepest point after the last peak
    if fall[k] < 0.05:
        return None
    tangent = k + sign * s[k] / fall[k] * fs
    u = np.arange(k, min(hi, k + round(0.2 * fs)))
    area = sign * (s[k] - s[u]) * (2 * u[-1] - u - k)
    trapezium = u[int(np.argmax(area))]
    flat = np.flatnonzero(fall[k:hi] < 0.15 * fall[k])
    slope_end = k + flat[0] if len(flat) else tangent
    values = [tangent, trapezium, slope_end]
    end = float(np.median(values))
    if not p < end < hi + 0.04 * fs:
        return None
    return end, float(np.ptp(values))


def _t_ends(beat, r, qrs_end, fs, rr):
    smooth = sp.sosfiltfilt(sp.butter(2, 25, "low", fs=fs, output="sos"), beat, axis=1)
    slope = np.gradient(smooth, axis=1) * fs
    leads = range(len(beat))
    notch_at = None                                      # a real notch shows in several leads at once
    found = []
    for l in leads:
        c = []
        _t_end(smooth[l], slope[l], r, qrs_end, fs, rr, collect=c)
        found += c[:1]
    if found:
        found = np.array(found)
        near = np.abs(found[:, None] - found[None]) <= 0.03 * fs
        best = int(np.argmax(near.sum(1)))
        if near[best].sum() >= 3:
            notch_at = float(np.median(found[near[best]]))
    ends = {}
    for l in leads:
        v = _t_end(smooth[l], slope[l], r, qrs_end, fs, rr, notch_at)
        if v is not None:
            ends[l] = v
    remeasured = 0
    if len(ends) >= 4:
        mid = np.median([v[0] for v in ends.values()])
        for l in list(ends):
            if abs(ends[l][0] - mid) > OUTLIER_S * fs:
                remeasured += 1
                v = _t_end(smooth[l], slope[l], r, qrs_end, fs, rr, notch_at, cap=mid + OUTLIER_S * fs)
                if v is None or abs(v[0] - mid) > OUTLIER_S * fs:
                    del ends[l]
                else:
                    ends[l] = v
    return ends, notch_at is not None, remeasured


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


def measure(ecg_mv, fs, peaks, usable=None, *, include_template=False,
            include_contributors=False) -> Result | None:
    """ecg_mv: (leads, samples) in mV. peaks: beat positions in samples. usable: bool per lead."""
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
    made = _median_beat(up, f, pk, rr)
    if made is None:
        return None
    beats, r, quiet = made
    beat = np.median(beats, 0)
    if not (np.abs(np.gradient(beat, axis=1)).max() > 0):
        return None
    on, end = _qrs_bounds(beat, r, f, quiet)
    ends, notched, remeasured = _t_ends(beat, r, end, f, rr)
    if not ends:
        return None
    result = Result((on - r) / f, (end - r) / f, {int(index[l]): (v[0] - r) / f for l, v in ends.items()},
                    rr, notched, {int(index[l]): _qrs_points(beat[l], on, r, end, f) for l in range(len(index))})
    result.reasons = _doubts(beats, r, end, f, rr, ends, remeasured, len(index))
    result.confidence = "low" if result.reasons else "high"
    if include_template or include_contributors:
        # The overlay only needs the aligned, corrected traces at native spacing.
        contributors = beats[:, :, ::UPSAMPLE].astype(np.float32) if include_contributors else None
        result.template = MedianBeat((np.arange(beat.shape[1]) - r) / f, beat, index, contributors)
    return result


def _doubts(beats, r, qrs_end, fs, rr, ends, remeasured, n_leads):
    """Reasons not to trust the measurement. An empty list means high confidence."""
    out = []
    t = np.array([v[0] for v in ends.values()])
    agree = np.abs(t - np.median(t)) <= AGREE_S * fs
    if agree.sum() < max(2, np.ceil(n_leads / 2)):
        out.append("leads_disagree")
    if remeasured > n_leads / 3:
        out.append("many_leads_remeasured")
    if np.median([v[1] for v in ends.values()]) > 0.045 * fs:
        out.append("methods_disagree")
    if len(beats) >= 6:                                  # same answer from odd and even beats?
        half = [_t_ends(np.median(beats[i::2], 0), r, qrs_end, fs, rr)[0] for i in (0, 1)]
        if not half[0] or not half[1]:
            out.append("not_repeatable")
        else:
            m = [np.median([v[0] for v in h.values()]) for h in half]
            if abs(m[0] - m[1]) > 0.015 * fs:
                out.append("not_repeatable")
    return out
