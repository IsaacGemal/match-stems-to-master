# Python tools for exported stereo audio

## Agent setup

Set the command working directory to the folder containing SKILL.md. Use absolute, quoted audio paths and a writable report prefix outside the skill folder. Replace example paths and times with the session’s actual values. The commands work in both PowerShell and POSIX shells.

```sh
uv run --locked scripts/test_tools.py
ffmpeg -version
```

The first run provisions the project environment and installs dependencies from uv.lock. Use uv for every invocation. If uv is unavailable or the lockfile is stale, report the setup issue. Avoid changing the lockfile or falling back to system Python during a session.

FFmpeg is a separate optional executable. Without its ebur128 filter, use a verified DAW loudness meter or report the missing integrated LUFS and true peak readings. The tests can run without FFmpeg.

## Align

```sh
uv run --locked scripts/align.py Release.wav Dry.wav
uv run --locked scripts/align.py Release.wav Dry.wav --at 4 --at 43 --at 93 --window 4 --max-ms 250 --low 500 --high 12000
```

Use a shared sample rate. By default the script compares seven windows. Inspect left, right and mid ordinary cross-correlation and GCC-PHAT peaks. Delays are signed samples. A negative signed peak suggests polarity inversion. The search band applies to GCC-PHAT. Change the band to test dispersion. Enlarge the search and window for larger offsets. Reject silence, peaks at the search limit, inconsistent delays and periodic ambiguities.

The proposed lag is a heuristic. It requires agreement between left and right within one sample, agreement near the median on at least 60% of windows with at least two votes, and a time span covering at least a window. A null result calls for inspection. Verify against transient positions. Move a copy of the reference earlier by a positive reported lag, or later by the absolute value of a negative lag. Re-export at the common timeline origin and recheck. The scripts never move files or clips.

## Measure levels and test channel swaps

```sh
uv run --locked scripts/measure.py Release.wav Dry.wav Candidate.wav --block 10
uv run --locked scripts/measure.py --swaps Release.wav Dry.wav Piano.wav Vocal.wav
```

The first command uses SoundFile for sample peak, crest and side/mid ratio and FFmpeg for integrated LUFS and true peak. Use lossless PCM prints so the decoders agree. Undefined ratios and readings below the loudness gate can be null. A silent side gives undefined width. The second command expects already aligned stereo files starting at the same time. Supply the dry sum and optional contributions at their actual gains and pans. It uses their shared duration. The dry filename represents the whole-mix swap. Each other row tests one stem while keeping all others fixed. Positive keep_minus_swap_relative favors swapping under the fixed-gain linear model. Check block contributions against block side energy. Recompute after any change. No automatic swap decisions.

## Compare

```sh
uv run --locked scripts/compare.py Release.wav Dry.wav Candidate.wav --start 2 --end 122 --out body
uv run --locked scripts/compare.py Release.wav Dry.wav Candidate.wav --range 12 20 --range 72 88 --block 4 --out reserved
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

## Null test and codec control

A null test subtracts one recording from another. Identical samples cancel, leaving silence. What survives is the **residual**. Use it to find passages worth investigating.

### Run the test in any DAW

1. Put the release and reconstructed master on two stereo tracks at the same sample rate. Disable warping, normalization and clip fades. Align the same musical passage to the sample and check transients near the start, middle and end. Matching BPM alone does not guarantee alignment.
2. Route both tracks at 0 dB with centered pans to a clean stereo bus. Bypass sends and other processing on the comparison path. Keep unrelated tracks silent. Turn down monitoring before summing because the difference can peak above either input.
3. Invert the polarity of **both** left and right channels on the reconstructed master using a utility device or the DAW’s polarity switches. Play both tracks together. To check the routing, try two copies of the same file first. They should cancel completely.
4. Measure the raw residual first. If it sounds like a quieter copy of the song, repeat with one constant gain adjustment to test for a level mismatch. Keep those results separate. Restore normal polarity and exclusive A/B routing before judging the mix.

### Measure or export the residual

With aligned stereo files at the same sample rate and origin, run the comparison from the skill folder. The optional FFmpeg command writes a stereo floating-point WAV for listening. It stops at the shorter file and preserves levels above full scale. Use a low monitor level.

```sh
uv run --locked scripts/align.py Release.wav Candidate.wav
# Verify alignment and correct any confirmed offset before continuing.
uv run --locked scripts/compare.py Release.wav Candidate.wav --out comparison
ffmpeg -n -i Release.wav -i Candidate.wav -filter_complex "[1:a]volume=-1:precision=double[inv];[0:a][inv]amix=inputs=2:duration=shortest:normalize=0[out]" -map "[out]" -c:a pcm_f32le Residual.wav
```

### Interpret the result

- **A recognizable instrument remains.** Compare the untreated stem sum with the producer’s unmastered mix if available. A separately rendered synth or modulated effect can sound similar yet cancel poorly. An instrumental plus vocal stems is only an approximation of the full premaster.
- **Transients sound doubled or hollow.** Recheck latency and channel order. Test a one-sample shift in each direction on copies. Keep a correction only if it holds across multiple sections.
- **The residual is loud but A/B sounds close.** Two equal-level sine waves 60° apart leave a difference as loud as either input. Listen for the suspected difference in the original A/B before adjusting any processor. A null measures waveform agreement and cannot establish perceptual equivalence.

### Read the numbers

The comparison JSON reports `null_test` at three window lengths. The raw residual is measured before fitting gain. Its level in dB is 10 log10 of summed residual energy divided by summed release energy. A zero residual means perfect cancellation (−∞ dB). JSON uses null for this and for a silent reference. Check residual_energy and the samples metric to distinguish them.

For complex coefficients X and Y, the following identity separates magnitude mismatch from angular mismatch.

    |Y − X|² = (|Y| − |X|)² + 2 |Y| |X| (1 − cos(phase Y − phase X))

Padded sine windows at half overlap conserve energy. The second term summed over time, channels and frequencies divided by total residual energy gives `phase_share`. It is undefined for perfect cancellation. This split depends on window length. The phase term includes unrelated sound, modulation, timing and different source renders. A large share alone cannot identify the cause or predict a phase correction. Check a common delay across multiple sections, then test any proposed correction on reserved material. Compare the untreated sum to an official unmastered bounce when available.

### Check a lossy reference

Keep the DAW render lossless. To estimate codec effects, compare a known print with its own aligned MP3 round trip using comparable encoder settings.

```sh
ffmpeg -n -i Candidate.wav -c:a libmp3lame -b:a 320k Control.mp3
ffmpeg -n -i Control.mp3 -c:a pcm_f32le Decoded.wav
uv run --locked scripts/align.py Candidate.wav Decoded.wav
# After confirming alignment
uv run --locked scripts/compare.py Candidate.wav Decoded.wav --out codec-control
```

Encoder settings and transcode history can differ. Avoid treating the control as a universal floor or subtracting it from the measured error.
