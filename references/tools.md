# Python tools for exported stereo audio

## Setup

Use Python 3.10+ in a virtual environment. From the unzipped skill folder, run the following commands. An agent can resolve each script from the location of SKILL.md. Keep the absolute script paths if changing directories. Use a writable analysis folder for reports. Replace example audio paths and times with actual files.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy soundfile
SCRIPTS="$PWD/scripts"
python "$SCRIPTS/test_tools.py"
ffmpeg -version
```

On Windows PowerShell use the following equivalents.

```powershell
py -m venv .venv
$Python = (Resolve-Path .venv/Scripts/python.exe).Path
$Scripts = (Resolve-Path scripts).Path
& $Python -m pip install numpy soundfile
& $Python "$Scripts/test_tools.py"
ffmpeg -version
```

For the commands below, replace the shell prefix `python "$SCRIPTS/…"` with `& $Python "$Scripts/…"` on PowerShell. Install FFmpeg separately with the ebur128 filter for integrated loudness and true peak. When unavailable the meter reports a warning. Use a verified DAW loudness meter or report missing readings. Smoke tests can run without FFmpeg.

## Align

```sh
python "$SCRIPTS/align.py" Release.wav Dry.wav
python "$SCRIPTS/align.py" Release.wav Dry.wav --at 4 --at 43 --at 93 --window 4 --max-ms 250 --low 500 --high 12000
```

Use a shared sample rate. By default the script compares seven windows. Inspect left, right and mid ordinary cross-correlation and GCC-PHAT peaks. Delays are signed samples. A negative signed peak suggests polarity inversion. The search band applies to GCC-PHAT. Change the band to test dispersion. Enlarge the search and window for larger offsets. Reject silence, peaks at the search limit, inconsistent delays and periodic ambiguities.

The proposed lag is a heuristic. It requires agreement between left and right within one sample, agreement near the median on at least 60% of windows with at least two votes, and a time span covering at least a window. A null result calls for inspection. Verify transients manually. Move a copy of the reference earlier by a positive reported lag, or later by the absolute value of a negative lag. Re-export at the common timeline origin and recheck. The scripts never move files or clips.

## Measure levels and test channel swaps

```sh
python "$SCRIPTS/measure.py" Release.wav Dry.wav Candidate.wav --block 10
python "$SCRIPTS/measure.py" --swaps Release.wav Dry.wav Piano.wav Vocal.wav
```

The first command uses SoundFile for sample peak, crest and side/mid ratio and FFmpeg for integrated LUFS and true peak. Use lossless PCM prints so the decoders agree. Undefined ratios and readings below the loudness gate can be null. A silent side gives undefined width. The second command expects already aligned stereo files starting at the same time. Supply the dry sum and optional contributions at their actual gains and pans. It uses their shared duration. The dry filename represents the whole-mix swap. Each other row tests one stem while keeping all others fixed. Positive keep_minus_swap_relative favors swapping under the fixed-gain linear model. Check block contributions against block side energy. Recompute after any change. No automatic swap decisions.

## Compare

```sh
python "$SCRIPTS/compare.py" Release.wav Dry.wav Candidate.wav --start 2 --end 122 --out body
python "$SCRIPTS/compare.py" Release.wav Dry.wav Candidate.wav --range 12 20 --range 72 88 --block 4 --out reserved
```

These examples illustrate command syntax. Choose disjoint training and validation material in actual use. Supply stereo exports at one rate with unique filename stems. All times are seconds. Ranges are half-open, non-overlapping and must fit every file. Use a different output prefix for each experiment. Existing reports with that prefix will be overwritten. The minimum block and range span is the larger of 8,192 samples and 100 ms. A shorter tail joins the preceding block within its own range. Grids restart at block boundaries. Incomplete FFT and RMS frames are dropped. Keep block size and boundaries fixed between trials.

- **.json** pools energy over all selected ranges before fitting. Long or energetic passages have more influence. **.csv** refits each block and includes the additive sums yy, xx, xy and, for spectra, fitted energy. A zero reference denominator leaves the derived value blank or null. Raw sums are still pooled, so candidate leakage during silence counts when the pooled denominator is positive.
- **.bands.csv** shows approximate third-octave groups centered on powers of two around 1 kHz. Positive delta_db means the candidate is louder in that band. shape_db subtracts the median band difference. The JSON tonal.mae_db is mean absolute shape deviation in dB using duration-pooled band powers. Inspect individual bands too. A uniform gain shift disappears from shape if all bands remain above the numerical floor.
- Band powers use stereo Hann spectra with 50% overlap, typically 16,384 samples at 44.1 kHz, and rectangular bin groups centered around 25 Hz through 16 kHz. Bands with fewer than two bins or extending past Nyquist are omitted. Default --floor-db -60 gates reference bands relative to the strongest one. Candidate powers are floored 30 dB below that gate. These are configurable analysis conventions. Recheck weak bands and inspect added noise separately. A single active band cannot define spectral shape. No active bands or insufficient evidence yield null. These are diagnostic bands, not a calibrated hearing model.

## Energy calculations

For each representation, flatten the two-channel reference y and candidate x together. With yy = y·y, xx = x·x and xy = x·y, minimize over one nonnegative gain.

    g = max(0, xy / xx)    or 0 for silent x
    E(g) = (yy + g² xx − 2g xy) / yy

raw_error_power is E(1). shape_error_power is E(g). Each domain gets its own mathematical gain. Values are fractions of reference energy in that representation. The gain is for diagnosis only. Compare like with like.

- samples preserves phase and polarity. side uses L − R and detects changes hidden by equal width. Near-mono references make side ratios unstable.
- fft_512, fft_2048 and fft_8192 use stereo Hann magnitudes, half-window hops and real-spectrum energy compensation. frame_shape_error_power fits a separate gain per stereo frame. Linear energy can underweight faint treble, so inspect the band report as well.
- envelope pools both channels into one 100 ms RMS value, intentionally invariant to channel swaps. channel_envelope retains left and right RMS separately with one shared gain fit. Equal-level channels can still mask a swap. Check signed side and the swap test.
