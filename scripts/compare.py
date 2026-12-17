"""Compare aligned stereo PCM, preserving separate objectives. Requires numpy and soundfile."""

import argparse, csv, json, math
from pathlib import Path
import numpy as np
import soundfile as sf


def stats(y, x, rate, sizes=(512, 2048, 8192)):
    """Return additive inner products over one passage. y is the reference."""
    if (
        x.shape != y.shape
        or y.ndim != 2
        or y.shape[1] != 2
        or len(y) < max(max(sizes), round(rate / 10))
    ):
        raise ValueError(
            "Expected equally long stereo passages covering every FFT size and 100 ms"
        )
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Nonfinite audio")

    def dots(a, b):
        return tuple(float(np.sum(v, dtype=np.float64)) for v in (a * a, b * b, a * b))

    q = {"samples": dots(y, x)}
    for n in sizes:

        def mag(a):
            w = np.lib.stride_tricks.sliding_window_view(a, n, axis=0)[:: n // 2]
            z = np.abs(np.fft.rfft(w * np.hanning(n), axis=-1))
            z[:, :, 1:-1] *= math.sqrt(2)  # include both halves of the real spectrum
            return z

        a, b = mag(y), mag(x)
        yy, xx, xy = dots(a, b)
        # Fit a different real gain to every stereo frame for diagnosis only.
        bx = np.sum(b * b, axis=(1, 2))
        cross = np.sum(a * b, axis=(1, 2))
        fitted = np.sum(np.divide(cross**2, bx, out=np.zeros_like(bx), where=bx > 0))
        q["fft_" + str(n)] = (yy, xx, xy, fitted)
        del a, b

    def levels(a):
        n = round(rate / 10)
        return np.sqrt(
            np.mean(a[: len(a) // n * n].reshape(-1, n, 2) ** 2, axis=(1, 2))
        )

    q["envelope"] = dots(levels(y), levels(x))
    n = round(rate / 10)

    def stereo_env(a):
        return np.sqrt(np.mean(a[: len(a) // n * n].reshape(-1, n, 2) ** 2, axis=1))

    q["channel_envelope"] = dots(stereo_env(y), stereo_env(x))
    q["side"] = dots(y[:, 0] - y[:, 1], x[:, 0] - x[:, 1])
    return q


def metrics(blocks):
    """Pool energies before dividing. Each representation gets its own best constant gain."""
    out = {}
    for k in blocks[0]:
        yy, xx, yx, *extra = map(float, np.sum([b[k] for b in blocks], axis=0))
        if yy <= 0:
            out[k] = None
            continue
        g = max(0.0, yx / xx) if xx > 0 else 0.0
        out[k] = {
            "raw_error_power": max(0.0, (yy + xx - 2 * yx) / yy),
            "best_gain": g,
            "shape_error_power": max(0.0, 1 - g * yx / yy),
        }
        if extra:
            out[k]["frame_shape_error_power"] = max(0.0, 1 - extra[0] / yy)
    return out


def intervals(rate, stop, start=0, end=None, spans=None, block=10):
    minimum = max(8192, round(rate / 10))
    size = round(rate * block)
    if size < minimum:
        raise ValueError(
            f"Block must cover 100 ms and 8192 samples (at least {minimum} frames)"
        )
    if spans and (start or end is not None):
        raise ValueError("Use --range alone or --start/--end")
    spans = spans or [(start, stop / rate if end is None else end)]
    last = 0
    for a, b in sorted(spans):
        i, j = round(a * rate), round(b * rate)
        if i < last or j > stop or j - i < minimum:
            raise ValueError(
                f"Check range {a}..{b} for overlap, file bounds or length (minimum {minimum} frames)"
            )
        last = j
        while i < j:
            nxt = min(i + size, j)
            if j - nxt < minimum:
                nxt = j
            yield i, nxt
            i = nxt


def bandpower(a, rate):
    # Rectangular one-third octave bin groups. Omit bands with fewer than two bins.
    n = min(len(a), 2 ** round(math.log2(rate * 0.37)))
    n -= n % 2
    f = np.fft.rfftfreq(n, 1 / rate)
    edges = 1000 * 2 ** (np.arange(-16.5, 13) / 3)
    w = np.hanning(n)
    windows = np.lib.stride_tricks.sliding_window_view(a, n, axis=0)[:: n // 2]
    powers = (abs(np.fft.rfft(windows * w, axis=-1)) ** 2).mean((0, 1))
    p = np.histogram(f, bins=edges, weights=powers)[0] * 2 / (n * (w @ w))
    ok = (np.histogram(f, bins=edges)[0] >= 2) & (edges[1:] <= rate / 2)
    return {
        (l * h) ** 0.5: float(v) for l, h, v, use in zip(edges, edges[1:], p, ok) if use
    }


def tonal(pairs, floor_db=-60):
    # Pool by duration per resolved band. Remove one median gain across active bands.
    energies = {}
    for duration, a, b in pairs:
        for f in a:
            row = energies.setdefault(f, np.zeros(3))
            row += duration * np.array([a[f], b[f], 1.0])
    peaks = {f: (u / t, v / t) for f, (u, v, t) in energies.items()}
    top = max((u for u, v in peaks.values()), default=0)
    if top <= 0:
        return dict(mae_db=None, bands=[])
    gate = top * 10 ** (floor_db / 10)
    rows = []
    for f, (u, v) in sorted(peaks.items()):
        if u >= gate:
            rows.append(
                dict(hz=round(f, 2), delta_db=10 * math.log10(max(v, gate * 1e-3) / u))
            )
    if not rows:
        return dict(mae_db=None, bands=[])
    offset = float(np.median([r["delta_db"] for r in rows]))
    for row in rows:
        row["shape_db"] = row["delta_db"] - offset
    return dict(
        mae_db=(
            float(np.mean([abs(r["shape_db"]) for r in rows]))
            if len(rows) > 1
            else None
        ),
        median_delta_db=offset,
        bands=rows,
    )


def null_energy(y, x, n):
    """Return stereo magnitude and total residual energy in sample units."""
    hop = n // 2
    # Squared overlapping sine windows sum to one, including the padded edges.
    window = np.sin(np.pi * np.arange(n) / n)

    def spectrum(a):
        padded = np.pad(a, ((hop, n), (0, 0)))
        frames = np.lib.stride_tricks.sliding_window_view(padded, n, axis=0)[::hop]
        return np.fft.rfft(frames * window, axis=-1, norm="ortho")

    def energy(a):
        a[..., 1:-1] *= math.sqrt(2)
        return float(np.sum(np.square(a)))

    mag = energy(np.abs(spectrum(y)) - np.abs(spectrum(x)))
    return mag, float(np.sum(np.square(y - x)))


def null_report(pairs, reference_energy):
    """Pool before dividing. Perfect cancellation has no phase share."""
    mag, total = map(float, np.sum(pairs, axis=0))
    return {
        "relative_db": 10 * math.log10(total / reference_energy)
        if total and reference_energy else None,
        "residual_energy": total,
        "magnitude_energy": mag,
        "phase_share": max(0.0, 1 - mag / total) if total else None,
    }


def compare(reference, paths, start, end, block, out, spans=None, floor_db=-60):
    if not -160 <= floor_db <= 0:
        raise ValueError("Use --floor-db in [-160,0]")
    info = sf.info(reference)
    rate = info.samplerate
    bounds = list(intervals(rate, info.frames, start, end, spans, block))
    signals = [reference] + paths
    if len({p.stem for p in signals}) != len(signals):
        raise ValueError("Use unique filenames")
    for p in signals:
        f = sf.info(p)
        if f.samplerate != rate or f.channels != 2 or f.frames < bounds[-1][1]:
            raise ValueError("Check alignment, length, channels and rate of " + str(p))
    rows = []
    bands = []
    result = {}
    for p in paths:
        blocks = []
        pairs = []
        nulls = {n: [] for n in (512, 2048, 8192)}
        for i, j in bounds:
            y, x = [
                sf.read(f, start=i, stop=j, dtype="float64")[0] for f in (reference, p)
            ]
            b = stats(y, x, rate)
            blocks.append(b)
            for n in nulls:
                nulls[n].append(null_energy(y, x, n))
            pair = (j - i, bandpower(y, rate), bandpower(x, rate))
            pairs.append(pair)
            meta = dict(file=p.stem, start=i / rate, end=j / rate)
            for k, m in metrics([b]).items():
                yy, xx, xy, *extra = b[k]
                rows.append(
                    dict(
                        **meta,
                        domain=k,
                        yy=yy,
                        xx=xx,
                        xy=xy,
                        fitted=extra[0] if extra else None,
                        **(m or {}),
                    )
                )
            bands.extend(dict(**meta, **r) for r in tonal([pair], floor_db)["bands"])
        result[p.stem] = metrics(blocks)
        reference_energy = sum(b["samples"][0] for b in blocks)
        result[p.stem]["null_test"] = {
            str(n): null_report(values, reference_energy) for n, values in nulls.items()
        }
        result[p.stem]["tonal"] = tonal(pairs, floor_db)
    for suffix, records, fields in [
        (
            ".csv",
            rows,
            "file start end domain yy xx xy fitted raw_error_power best_gain shape_error_power frame_shape_error_power",
        ),
        (".bands.csv", bands, "file start end hz delta_db shape_db"),
    ]:
        with open(str(out) + suffix, "w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=fields.split())
            w.writeheader()
            w.writerows(records)
    Path(str(out) + ".json").write_text(json.dumps(result, indent=2, allow_nan=False))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--end", type=float)
    parser.add_argument(
        "--range",
        type=float,
        nargs=2,
        action="append",
        dest="spans",
        metavar=("START", "END"),
    )
    parser.add_argument("--floor-db", type=float, default=-60)
    parser.add_argument("--block", type=float, default=10)
    parser.add_argument("--out", default="comparison")
    try:
        print(json.dumps(compare(**vars(parser.parse_args())), indent=2))
    except (ValueError, RuntimeError, OSError) as e:
        parser.error(str(e))
