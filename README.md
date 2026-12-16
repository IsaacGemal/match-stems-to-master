# Match stems to master

Reconstruct a mastering chain from the original stems or stereo premaster and a released master of the **same mix**. This agent skill includes Python tools you can also run independently on stereo exports from any DAW.

The goal is to find a simple chain that gets closer to the release across the whole song. Several different chains can produce a similar result. The measurements alone cannot identify the original plugins or settings.

## Start here

- **With an agent** — point it to [SKILL.md](SKILL.md) and supply your DAW, the source files and the reference.
- **By hand** — follow the [measurement guide](references/tools.md), including Windows instructions, or try the commands below.
- **In Ableton Live** — see the [routing and device examples](references/ableton.md).

Use original multitracks with their mix balances intact or an unmastered stereo bounce. Prefer a lossless reference. An MP3 can help, but codec artifacts limit how closely the waveforms can match. AI-separated stems and references from different songs are outside the scope of this workflow.

## Quick start

From the repository root on macOS or Linux, use Python 3.10 or later. Install FFmpeg separately for integrated loudness and true peak readings.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install numpy soundfile
python scripts/test_tools.py
```

Export the release, untreated mix and processed candidate as stereo files at the same sample rate. Keep the reference out of the processing chain. Replace the example filenames with your own paths.

```sh
python scripts/align.py Release.wav Dry.wav
python scripts/align.py Release.wav Candidate.wav
```

Verify the suggested offsets against transients. Correct timing in your DAW and export again if needed. The scripts leave the audio untouched.

```sh
python scripts/measure.py Release.wav Dry.wav Candidate.wav
mkdir -p reports
python scripts/compare.py Release.wav Dry.wav Candidate.wav --out reports/full
```

## Decide what to change

Compare the processed render with a gain-only baseline. Look for consistent differences in the band report before reaching for EQ. If the tonal balance already matches but peaks still overshoot, investigate dynamics. Change one thing at a time and render again.

Reserve whole sections before tuning. Check that improvements carry over to those sections and listen at matched loudness. For details on the error measures and their limits, see the [mathematical model](references/model.md) and [report guide](references/tools.md).

## License

[MIT](LICENSE)
