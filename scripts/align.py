"""Estimate reference delay against a stereo mix. Positive means reference late."""

import argparse, json
from pathlib import Path
import numpy as np
import soundfile as sf


def lag(reference, mix, rate, limit, low, high):
    n = 1 << (2 * len(mix) - 1).bit_length()
    if not np.isfinite(reference).all() or not np.isfinite(mix).all():
        raise ValueError("Nonfinite audio")
    a = reference - reference.mean()
    b = mix - mix.mean()
    if min(np.max(abs(a)), np.max(abs(b))) < 1e-9:
        return None
    cross = np.fft.rfft(a, n) * np.fft.rfft(b, n).conj()
    freq = np.fft.rfftfreq(n, 1 / rate)
    mask = (freq >= low) & (freq <= high)
    power = abs(cross)
    if not mask.any() or power[mask].max() == 0:
        return None
    eps = power[mask].max() * 1e-9
    phat = mask * cross / (power + eps)
    indices = np.arange(-limit, limit + 1)

    def peak(s):
        c = np.fft.irfft(s, n)[indices]
        k = np.argmax(abs(c))
        return int(indices[k]), float(c[k])

    ordinary, _ = peak(cross)
    d, p = peak(phat)
    return dict(
        gcc_phat_samples=d,
        ordinary_samples=ordinary,
        signed_peak=p,
        at_search_boundary=abs(d) == limit,
    )


def align(reference, mix, window=4, max_ms=250, low=500, high=12000, at=None):
    a, b = map(sf.info, [reference, mix])
    r = a.samplerate
    if a.channels != 2 or b.channels != 2 or b.samplerate != r:
        raise ValueError("Use stereo files at a shared sample rate")
    count = min(a.frames, b.frames)
    length = min(round(window * r), count)
    limit = round(max_ms * r / 1000)
    if not 0 < limit < length or not 0 <= low < min(high, r / 2):
        raise ValueError("Check window, lag and band limits")
    starts = (
        sorted(set(round(t * r) for t in at))
        if at
        else sorted(set(np.linspace(0, count - length, 7, dtype=int).tolist()))
    )
    rows = []
    votes = []
    for i in starts:
        if i < 0 or i + length > count:
            raise ValueError("Window outside common duration")
        y, x = [
            sf.read(f, start=i, frames=length, always_2d=True)[0]
            for f in (reference, mix)
        ]
        row = {"seconds": i / r}
        for k, j in [("left", 0), ("right", 1), ("mid", 2)]:
            row[k] = lag(
                *[z[:, j] if j != 2 else z.mean(1) for z in (y, x)], r, limit, low, high
            )
        rows.append(row)
        channels = [row[k] for k in ("left", "right")]
        if (
            all(c and not c["at_search_boundary"] for c in channels)
            and abs(channels[0]["gcc_phat_samples"] - channels[1]["gcc_phat_samples"])
            <= 1
        ):
            votes.append(round(sum(c["gcc_phat_samples"] for c in channels) / 2))
    d = round(float(np.median(votes))) if votes else None
    agreeing = sum(abs(v - d) <= 1 for v in votes)
    stable = agreeing >= max(2, len(rows) * 0.6) and (starts[-1] - starts[0] >= length)
    return dict(
        rate=r,
        reference_lag_samples=d if stable else None,
        reference_lag_ms=1000 * d / r if stable else None,
        agreeing_windows=agreeing,
        windows=rows,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference", type=Path)
    p.add_argument("mix", type=Path)
    p.add_argument(
        "--at", type=float, action="append", help="Repeat for window starts in seconds"
    )
    for key, val in [("window", 4), ("max-ms", 250), ("low", 500), ("high", 12000)]:
        p.add_argument("--" + key, type=float, default=val)
    try:
        print(json.dumps(align(**vars(p.parse_args())), indent=2))
    except (ValueError, RuntimeError, OSError) as e:
        p.error(str(e))
