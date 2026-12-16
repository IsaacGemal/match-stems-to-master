"""Measure stereo files. Optionally test conditional swaps on aligned source contributions."""

import argparse, json, math, re, shutil, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf


def dbp(a):
    return 10 * math.log10(a) if a > 0 else None


def ratio(a, b):
    return dbp(a / b) if a > 0 and b > 0 else None


def meter(path, block):
    f = sf.info(path)
    r = f.samplerate
    if f.channels != 2 or round(block * r) < 1:
        raise ValueError("Use stereo audio and positive block length")
    bins = []
    m = s = energy = pk = 0.0
    for z in sf.blocks(path, blocksize=round(block * r)):
        if not np.isfinite(z).all():
            raise ValueError("Nonfinite audio")
        a = float(np.sum(z.mean(1) ** 2))
        b = float(np.sum(((z[:, 0] - z[:, 1]) / 2) ** 2))
        m += a
        s += b
        energy += a + b
        pk = max(pk, float(abs(z).max()))
        bins.append(ratio(b, a))
    out = dict(
        rate=r,
        duration=f.duration,
        sample_peak_dbfs=dbp(pk**2),
        crest_db=ratio(pk**2, energy / f.frames) if f.frames else None,
        side_mid_db=ratio(s, m),
        block_seconds=block,
        block_side_mid_db=bins,
    )
    if not shutil.which("ffmpeg"):
        out["meter_warning"] = "Install FFmpeg with ebur128 for LUFS and true peak"
        return out
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-i",
        str(path.resolve()),
        "-map",
        "0:a:0",
        "-af",
        "ebur128=peak=true:framelog=verbose",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    summary = proc.stderr.split("Summary:")[-1]
    i = re.search(r"I:\s+([-\d.]+) LUFS", summary)
    t = re.search(r"Peak:\s+([-\d.]+) dBFS", summary)
    if proc.returncode or not i or (pk > 0 and not t):
        out["meter_warning"] = "Check FFmpeg ebur128 support and input format"
    else:
        out["integrated_lufs"] = float(i[1]) if float(i[1]) > -70 else None
        out["true_peak_dbtp"] = float(t[1]) if t else None
    return out


def swaps(reference, dry, stems, block):
    files = [reference, dry] + stems
    infos = [sf.info(f) for f in files]
    rate = infos[0].samplerate
    if any(i.samplerate != rate or i.channels != 2 for i in infos):
        raise ValueError("Align stereo stems, dry and reference at one rate")
    length = min(i.frames for i in infos)
    step = round(block * rate)
    if not length or step < 1:
        raise ValueError("Empty comparison")

    def side(f, i):
        x = sf.read(f, start=i, stop=min(i + step, length))[0]
        if not np.isfinite(x).all():
            raise ValueError("Nonfinite audio")
        return (x[:, 0] - x[:, 1]) / 2

    yy = xx = 0.0
    parts = {str(f): [] for f in files[1:]}
    for i in range(0, length, step):
        y, x = [side(f, i) for f in files[:2]]
        yy += np.sum(y * y)
        xx += np.sum(x * x)
        for f in files[1:]:
            z = x if f == dry else side(f, i)
            parts[str(f)].append(
                (float(np.sum(z * z)), float(np.sum(y * z)), float(np.sum((x - z) * z)))
            )
    if min(xx, yy) / length < 1e-14:
        return {"warning": "Side signal absent or too weak"}
    gain = math.sqrt(yy / xx)
    out = {}
    for name, v in parts.items():
        zz, ys, bs = np.array(v).T
        if zz.sum() < 1e-10 * xx:
            out[name] = None
            continue
        delta = -4 * gain * (ys - gain * bs) / yy
        out[name] = dict(
            keep_minus_swap_relative=float(delta.sum()),
            block_contributions=delta.tolist(),
            block_side_energy=zz.tolist(),
        )
    return dict(
        common_seconds=length / rate, block_seconds=block, side_gain=gain, tests=out
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", type=Path, nargs="+")
    p.add_argument(
        "--swaps",
        action="store_true",
        help="Supply reference, dry sum, then optional stems",
    )
    p.add_argument("--block", type=float, default=10)
    a = p.parse_args()
    if a.swaps and len(a.files) < 2:
        p.error("Provide reference and dry sum")
    try:
        result = (
            swaps(a.files[0], a.files[1], a.files[2:], a.block)
            if a.swaps
            else {str(f): meter(f, a.block) for f in a.files}
        )
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, RuntimeError, OSError) as e:
        p.error(str(e))
