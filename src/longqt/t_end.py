"""Three ways to find the end of the T wave in a median beat.

largest_wave    takes the end of the largest wave after the QRS in every lead.
vote_on_peaks   collects a possible end after every clear peak, and the leads vote. Best on notched T waves.
vote_on_flanks  collects every flank that returns to the baseline, and the leads vote. Best with one or two leads.

They make different mistakes, so delineation.py compares them. All times are samples.
"""
from __future__ import annotations

import numpy as np
from scipy import signal as sp

OUTLIER_S = 0.050    # leads further than this from the others are dropped
SMOOTH_HZ = 25       # low-pass used when looking for the T end
STRETCH = 0.3        # T end = tangent point + this share of the width (steepest point to tangent point)
MAX_SHIFT_S = 0.015  # the stretch may move the median of the three methods by at most this
TAIL_S = 0.060       # the T peak must come before the search limit, but its tail may run this far past it

# vote_on_peaks
OTHER_WEIGHT = 0.5   # vote of a second-best T end in the same lead
LIMIT_WEIGHT = 0.3   # factor for a T end at the search limit: probably the next P wave

# vote_on_flanks
# Which falling (or rising) flank ends the T wave
FLANK_MIN = 0.06     # smallest flank, as a share of the signal range after the QRS
CLOSE_MIN = 0.02     # lowest score for a flank that ends far from the baseline
QTC_LOW, QTC_HIGH = 330, 560   # ms (Fridericia); ends outside this range get less weight
HIGH_SHARE = 0.3     # weight that is left far above QTC_HIGH: real Long QT must stay possible
NOISE_S = 0.015      # timing uncertainty (noise / steepness) that halves the weight
LIMIT_S, LIMIT_FACTOR = 0.05, 0.1     # an end this near the search limit is probably the next P wave
OVERSHOOT, OVERSHOOT_S = 0.1, 0.12    # a flank that crosses the baseline this far, this fast, goes on
OVERSHOOT_WEIGHT, CARRY = 0.6, 0.7    # weight of such a flank; height handed to the next flank
SUPPORT_S = 0.060    # leads this close support the same T end
COMBINED_WEIGHT = 2.0                 # vote of the combined signal of all leads

# Where the end is placed when the flank stops above the baseline (share of the flank height)
LEVEL, LEVEL_BUMPY = 0.2, 0.5
SHOULDER = 0.15      # how much the climb to the T peak must slow down to count as a shoulder


def _largest_wave_end(s, fall_rate, r, qrs_end, fs, rr, notch_at=None, collect=None, cap=None):
    """T end in one smoothed lead from its largest wave: (sample, method spread, tangent) or None.

    The end is the median of three methods. fall_rate is the slope of s per second.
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
    last = min(len(s), hi + round(TAIL_S * fs))
    u = np.arange(k, min(last, k + round(0.2 * fs)))
    area = sign * (s[k] - s[u]) * (2 * u[-1] - u - k)
    trapezium = u[int(np.argmax(area))]
    flat = np.flatnonzero(fall[k:last] < 0.15 * fall[k])
    slope_end = k + flat[0] if len(flat) else tangent
    values = [tangent, trapezium, slope_end]
    end = float(np.median(values))
    if not p < end < hi + 0.04 * fs:
        return None
    return end, float(np.ptp(values)), float(tangent)


def largest_wave(beat, r, qrs_end, fs, rr):
    """T end per lead after its largest wave. A later bump counts when several leads show it."""
    smooth = sp.sosfiltfilt(sp.butter(2, 25, "low", fs=fs, output="sos"), beat, axis=1)
    slope = np.gradient(smooth, axis=1) * fs
    leads = range(len(beat))
    notch_at = None                                      # a real notch shows in several leads at once
    found = []
    for l in leads:
        c = []
        _largest_wave_end(smooth[l], slope[l], r, qrs_end, fs, rr, collect=c)
        found += c[:1]
    if found:
        found = np.array(found)
        near = np.abs(found[:, None] - found[None]) <= 0.03 * fs
        best = int(np.argmax(near.sum(1)))
        if near[best].sum() >= 3:
            notch_at = float(np.median(found[near[best]]))
    ends = {}
    for l in leads:
        v = _largest_wave_end(smooth[l], slope[l], r, qrs_end, fs, rr, notch_at)
        if v is not None:
            ends[l] = v
    if len(ends) >= 4:
        mid = np.median([v[0] for v in ends.values()])
        for l in list(ends):
            if abs(ends[l][0] - mid) > OUTLIER_S * fs:
                v = _largest_wave_end(smooth[l], slope[l], r, qrs_end, fs, rr, notch_at, cap=mid + OUTLIER_S * fs)
                if v is None or abs(v[0] - mid) > OUTLIER_S * fs:
                    del ends[l]
                else:
                    ends[l] = v
    return ends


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
    last = min(len(s), hi + round(TAIL_S * fs))
    u = np.arange(k, min(last, k + round(0.2 * fs)))
    area = sign * (s[k] - s[u]) * (2 * u[-1] - u - k)
    trapezium = u[int(np.argmax(area))]
    flat = np.flatnonzero(fall[k:last] < 0.15 * fall[k])
    slope_end = k + flat[0] if len(flat) else tangent
    values = [tangent, trapezium, slope_end]
    longer = tangent + STRETCH * (tangent - k)          # a wide T wave ends later after its tangent
    end = float(np.median(values))
    better = (longer + float(np.median([longer, trapezium, slope_end]))) / 2
    end += float(np.clip(better - end, -MAX_SHIFT_S * fs, MAX_SHIFT_S * fs))
    return (end, float(np.ptp(values)), float(tangent)) if p < end < hi + 0.04 * fs else None


def _peak_candidates(s, fall_rate, lo, hi, fs):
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


def vote_on_peaks(beat, r, qrs_end, fs, rr, p_on=None):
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
    cand, height = zip(*[_peak_candidates(rows[l], slope[l], lo, hi, fs) for l in range(len(rows))])
    trust = np.clip(np.sqrt(np.array(height) / 0.1), 0.2, 2.0)     # bigger T waves count more
    trust[n:] = trust[:n].max()
    votes = [(e, w * trust[l], l) for l in range(len(rows)) for e, w, *_ in cand[l]]
    if not votes:
        return {}, False
    at, weight, who = (np.array(v, float) for v in zip(*votes))

    def support(t):
        near = np.maximum(0, 1 - (np.abs(at - t) / (0.045 * fs)) ** 2) * weight
        return sum(near[who == l].max() for l in np.unique(who))
    score = np.array([support(t) for t in at])
    centre = at[int(np.argmax(score))]
    centre = np.median([at[who == l][np.argmin(np.abs(at[who == l] - centre))] for l in np.unique(who)
                        if np.abs(at[who == l] - centre).min() <= 0.045 * fs])
    ends, notch = {}, 0
    big = sum(h >= 0.05 for h in height[:n]) >= 3
    for l in range(n):
        if big and height[l] < 0.05:
            continue                                    # very flat T wave, others are better
        c = min(cand[l], key=lambda c: abs(c[0] - centre), default=None)
        if c is None or abs(c[0] - centre) > OUTLIER_S * fs:
            continue
        ends[l] = (c[0], c[2], c[4])
        notch += c[3]
    return ends, notch >= max(1, len(ends) / 4)


def _end_of(s, slope, p, v, hi, fs, level):
    """T end on the flank from the extreme p to the extreme v: (sample, method spread, tangent, steepness) or None."""
    sign = np.sign(s[p] - s[v])
    fall = -sign * slope
    k = p + int(np.argmax(fall[p:v + 1]))                 # steepest point
    if v - p < 0.02 * fs or fall[k] <= 0:
        return None
    y = sign * (s - level)
    tangent = k + y[k] / fall[k] * fs
    last = min(len(s), hi + round(TAIL_S * fs))
    u = np.arange(k, min(last, k + round(0.2 * fs)))
    if len(u) < 3 or not k < tangent < k + 0.25 * fs:
        return None
    area = (y[k] - y[u]) * (2 * u[-1] - u - k)
    trapezium = u[int(np.argmax(area))]
    flat = np.flatnonzero(fall[k:last] < 0.15 * fall[k])
    slope_end = k + flat[0] if len(flat) else tangent
    values = [tangent, trapezium, slope_end]
    longer = tangent + STRETCH * (tangent - k)
    end = float(np.median(values))
    better = (longer + float(np.median([longer, trapezium, slope_end]))) / 2
    end += float(np.clip(better - end, -MAX_SHIFT_S * fs, MAX_SHIFT_S * fs))
    return end, float(np.ptp(values)), float(tangent), float(fall[k])


def _flank_candidates(s, slope, lo, hi, fs, noise, prior, share):
    """Possible T ends in one lead: [(sample, weight, method spread, tangent, height)]. Every flank that returns
    towards the baseline is one; high flanks that end near the baseline at a plausible time weigh more."""
    if hi - lo < 0.12 * fs:
        return []
    z = s[lo:hi]
    need = max(FLANK_MIN * np.ptp(z), noise, 0.008)
    tops, lows = (sp.find_peaks(q, prominence=need)[0] for q in (z, -z))
    turn = np.unique(np.r_[0, tops, lows, len(z) - 1])
    after = np.median(z[-round(0.06 * fs):-round(0.01 * fs)])      # level before the next P wave
    out, carry = [], 0.0
    for a, b in zip(turn[:-1], turn[1:]):
        p, v = lo + a, lo + b
        own = abs(s[p] - s[v])
        height = max(own, carry)
        carry = 0.0
        if own < need:
            continue
        base = min((0.0, after), key=lambda q: abs(s[v] - q))
        rest = s[v] - base                                # how far from the baseline the flank ends
        e = _end_of(s, slope, p, v, hi, fs, 0.0 if abs(s[v]) <= share * own else s[v] - np.sign(s[v]) * share * own)
        sign = np.sign(s[p] - s[v])
        over = -sign * rest                               # goes on past the baseline without a pause: same wave
        k = p + int(np.argmax(-sign * slope[p:v + 1]))
        passes = b < len(z) - 1 and over > max(OVERSHOOT * height, 2 * noise, 0.01) and v - k < OVERSHOOT_S * fs
        if passes:
            carry = CARRY * height
        if e is None or not lo < e[0] < hi + 0.04 * fs:
            continue
        tail = height > own                   # last part of a wave that began before this flank
        close = np.clip(1 - abs(rest) / (height if tail else own), CLOSE_MIN, 1)
        if abs(s[p] - base) <= abs(rest) and not tail:
            close = CLOSE_MIN
        w = height * close ** 2 * prior(e[0]) / (1 + (noise / e[3] / NOISE_S) ** 2)
        if passes:
            w *= OVERSHOOT_WEIGHT
        if e[0] > hi - LIMIT_S * fs:
            w *= LIMIT_FACTOR
        if w > 0:
            out.append((e[0], w, e[1], e[2], height))
    return out


def vote_on_flanks(beat, r, qrs_end, onset, fs, rr, p_on, noise, share=LEVEL, low_pass=SMOOTH_HZ):
    """T end per lead. Leads and their main combined signal vote between the candidates."""
    smooth = sp.sosfiltfilt(sp.butter(2, low_pass, "low", fs=fs, output="sos"), beat, axis=1)
    n = len(beat)
    lo = qrs_end + round(0.05 * fs)
    hi = min(beat.shape[1] - 2, r + round(min(rr - 0.15, 0.62 * np.sqrt(rr)) * fs))
    if p_on is not None:
        hi = min(hi, r + round(rr * fs) - (r - p_on))     # stop before the next P wave
    rows = smooth
    if n > 1 and hi - lo > 0.12 * fs:
        U, S, _ = np.linalg.svd(smooth[:, lo:hi], full_matrices=False)
        rows = np.vstack([smooth, U[:, 0] @ smooth])
        noise = np.r_[noise, np.sqrt((U[:, 0] ** 2 * noise ** 2).sum())]
    slope = np.gradient(rows, axis=1) * fs

    def prior(t):
        q = 1000 * (t - onset) / fs / rr ** (1 / 3)
        return 1 / (1 + np.exp(-(q - QTC_LOW) / 12)) * (1 / (1 + np.exp((q - QTC_HIGH) / 25)) * (1 - HIGH_SHARE) + HIGH_SHARE)
    cand = [_flank_candidates(rows[l], slope[l], lo, hi, fs, noise[l], prior, share) for l in range(len(rows))]
    norm = []
    for l, c in enumerate(cand):                          # each lead has one vote, scaled by its T size
        total = max([w for _, w, *_ in c], default=0)
        trust = np.clip((max([z[4] for z in c], default=0) / 0.1) ** 0.5, 0.2, 2.0)
        if total > 0:
            clean = 1 / (1 + (noise[l] / 0.03) ** 2)
            c = [(e, w / total * trust * clean, *z) for e, w, *z in c]
        norm.append(c)
    cand = norm
    if n > 1 and len(rows) > n and cand[n]:
        k = COMBINED_WEIGHT * max([z[1] for c in cand[:n] for z in c], default=1) / max(z[1] for z in cand[n])
        cand[n] = [(e, w * k, *z) for e, w, *z in cand[n]]
    votes = [(e, w, l) for l, c in enumerate(cand) for e, w, *_ in c]
    if not votes:
        return {}, 0, 0.0
    at, weight, who = (np.array(v, float) for v in zip(*votes))

    def support(t):
        near = np.maximum(0, 1 - (np.abs(at - t) / (SUPPORT_S * fs)) ** 2) * weight
        return sum(near[who == l].max() for l in np.unique(who))
    score = np.array([support(t) for t in at])
    centre = at[int(np.argmax(score))]
    centre = np.median([at[who == l][np.argmin(np.abs(at[who == l] - centre))] for l in np.unique(who)
                        if np.abs(at[who == l] - centre).min() <= SUPPORT_S * fs])
    rival = max([z for z, t in zip(score, at) if abs(t - centre) > 0.05 * fs], default=0.0) / score.max()
    ends, dropped = {}, 0
    size = [max([z[4] for z in c], default=0) for c in cand[:n]]
    big = sum(h >= 0.05 for h in size) >= 3
    for l in range(n):
        if big and size[l] < 0.05:
            continue                                      # very flat T wave, others are better
        c = min(cand[l], key=lambda c: abs(c[0] - centre), default=None)
        if c is None or abs(c[0] - centre) > OUTLIER_S * fs:
            dropped += 1
            continue
        ends[l] = (c[0], c[2], c[3], c[1])
    return ends, dropped, rival


def second_bump(beat, lo, end, fs):
    """True when the T wave of the combined (RMS) signal has a second bump of 2% or more."""
    smooth = sp.sosfiltfilt(sp.butter(2, 25, "low", fs=fs, output="sos"), beat, axis=1)[:, lo:end]
    if smooth.shape[1] < 0.1 * fs:
        return False
    z = np.sqrt((smooth ** 2).mean(0))
    peaks, _ = sp.find_peaks(z, prominence=0.02 * z.max(), distance=round(0.03 * fs))
    peaks = peaks[z[peaks] > 0.35 * z.max()]
    return any(z[a:b].min() > 0.15 * min(z[a], z[b]) for a, b in zip(peaks[:-1], peaks[1:]))   # else biphasic


def separate_waves(beat, lo, end, fs):
    """True when the measured T wave holds two waves with a pause at the baseline between them."""
    smooth = sp.sosfiltfilt(sp.butter(2, 25, "low", fs=fs, output="sos"), beat, axis=1)[:, lo:end]
    if smooth.shape[1] < 0.1 * fs:
        return False
    z = np.sqrt((smooth ** 2).mean(0))
    peaks, _ = sp.find_peaks(z, prominence=0.1 * z.max(), distance=round(0.03 * fs))
    peaks, pause = peaks[z[peaks] > 0.3 * z.max()], round(0.03 * fs)
    low = [z[a:b] < 0.15 * min(z[a], z[b]) for a, b in zip(peaks[:-1], peaks[1:])]
    return any(len(q) >= pause and np.convolve(q, np.ones(pause), "valid").max() > pause - 0.5 for q in low)


def shoulder(beat, lo, end, fs):
    """True when the climb to the T peak slows down clearly and then speeds up again."""
    smooth = sp.sosfiltfilt(sp.butter(2, 25, "low", fs=fs, output="sos"), beat, axis=1)[:, lo:end]
    if smooth.shape[1] < 0.1 * fs:
        return False
    z = np.sqrt((smooth ** 2).mean(0))
    top = int(np.argmax(z))
    d = np.gradient(z)[:top]
    keep = np.flatnonzero(z[:top] > 0.4 * z[top])
    if len(keep) < 0.04 * fs:
        return False
    a = keep[0] if (np.diff(keep) == 1).all() else keep[np.flatnonzero(np.diff(keep) > 1)[-1] + 1]
    d = d[a:] / (d[max(0, a - round(0.05 * fs)):].max() + 1e-12)
    first = np.maximum.accumulate(d); after = np.maximum.accumulate(d[::-1])[::-1]
    return bool((np.minimum(first, after) - d).max() > SHOULDER)
