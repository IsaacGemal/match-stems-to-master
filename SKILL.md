---
name: match-stems-to-master
description: "Make my stems sound like the released master, match a premaster to a reference, or reverse-engineer a mastering chain in any DAW. Use with the original production stems or stereo premaster and a high-quality mastered version of the same mix. Exclude AI separations, stylistic references to different songs and mastering from scratch."
---

# Match stems to their released master

**Quick checklist** — verify sources → align → check stereo → establish controls → fit devices → test reserved sections → report and hand back.

Use the Python tools for measurements on exported audio. Use the session’s DAW for routing, processing, rendering and listening. Different chains can fit the same recording. Report what the tested chain reproduces and what remains uncertain.

## 1. Establish the inputs and workflow

- Verify the same song, performance, version and arrangement. Prefer lossless WAV, AIFF or FLAC. Check pickup, fades, missing returns, duplicate buses, pan, printed effects and group processing. Where available, compare the stem sum to the supplied unmastered stereo mix first.
- Identify the DAW, version, devices, routing, latency compensation and available control methods. Preserve the session and existing work. Do not assume any particular plugin, parameter scale, pan law, effect order, export point or remote control interface.
- Route the mix through a dedicated mastering path. Put the reference on a separate path to the same monitor output, bypassing the candidate chain. Verify exclusive A/B and absence of reference audio in the render. Keep monitoring trims outside the measured path.
- Print the reference, untreated mix and existing chain at the same rate and origin, preferably stereo floating-point PCM. Disable unintended warping, transposition, normalization and export processing. Retain tails and let dynamics settle before extracting excerpts. For MP3, print the DAW decode because padding and overshoots can differ by decoder.
- Without DAW access, work from available stereo prints. Sum stems at unity only when they are already balanced and aligned. Report measurements, proposed device functions, initial settings and how to render a check. Label unrendered settings as predictions.

## 2. Measure before touching devices

Run all measurements with `uv run --locked` from the directory containing this file. Keep the full repository together, including `.python-version`, `pyproject.toml` and `uv.lock`. See [tool instructions and interpretation](references/tools.md) for installation, commands and outputs. Work on copies. The scripts read audio files without modifying them.

1. Use [align.py](scripts/align.py) on the release and dry mix. Confirm a stable lag on both channels at early, middle and late transients. A positive reference lag means the release starts late. Correct one verified offset once, then recheck. Investigate changing delays, differences between frequency bands, or low-confidence peaks. Preserve musical timing. See [delay and filtering](references/model.md#delay-or-filtering).
2. Use [measure.py](scripts/measure.py) for loudness, peaks, crest factor and stereo width. Measure the whole deliverable. Distinguish the musical body from different fades and trailing silence.
3. Before widening, check orientation. A swap preserves width and mono but reverses side polarity. Run the [conditional swap test](references/model.md#conditional-swap-test) on the entire mix and then individual aligned stereo contributions when indicated. Treat signs as hypotheses. Require substantial, consistent improvement in active passages, stereo listening and confirmation through the rack on separate sections. Keep uncertain tracks unchanged. Document reversible routing corrections separately.
4. Choose the target property and constraints in advance. Reserve whole musical sections covering different textures. Keep these sections out of fitting. Use [compare.py](scripts/compare.py) on the same time ranges for every candidate. Compare against the dry mix at unity, its optimal constant gain and the existing chain if any. The mathematical gain control may exceed available playback headroom. Never audition it unattenuated.
5. For routing changes, compare dry, corrected dry, original routing through the chain and corrected routing through that same chain. This separates the benefit of each intervention. Nonlinear effects can interact.

## 3. Choose a candidate from the measurements

| Observation | Processing to test | Challenge |
|---|---|---|
| Stable level or side-to-mid offset | Gain or stereo matrix | Check polarity, channel swaps and mono |
| Repeated tonal deviation across levels | Broad parametric EQ | Check band errors at multiple levels and inspect phase |
| Harmonics or peak shape change with level | Clipping or saturation | Compare curves against limiting alone at matched loudness |
| Output depends on recent peaks | Compressor or expander | Compare attack and recovery on quiet and dense sections |
| Overshoot at target level | Limiter | Measure true peak after export and decoding |

These are optional jobs. Start each song from its own evidence. See [model and counterexamples](references/model.md) for what the input can explain. For Live, see [Ableton examples](references/ableton.md).

- Match controls by function. Verify the DAW’s actual slope, knee, detector, makeup gain, release, channel linking, oversampling, wet mix and ceiling. Re-measure after moving a gain stage or changing plugin order.
- Sweep coarse settings first. Use bisection only where a response is monotonic. Estimate interacting parameters by perturbing each control, then test the combined move in a new render. Check both EQ orders around nonlinear processing when useful.
- Compare the simplest candidates first. Remove each device and refit gain before judging its contribution. Prefer the simpler chain if changes disappear on other passages, fall below repeat-render variability or depend on meaningless precision.
- Escalate for repeatable residuals. Test band-specific dynamics for level-dependent changes confined to a band. Check timing, source completeness and deliberate edits before adding processors. Avoid fitting codec cutoffs, phase randomness and noise. Keep creative fades explicit.

## 4. Decide what improved

For tone, inspect signed third-octave deviations first, including upper bands. Cross-check magnitude errors across several FFT lengths and passages. For dynamics, evaluate pooled and channel-specific envelopes, crest, transients and recovery. Check the side signal and mono compatibility separately. For waveform reconstruction, prioritize signed samples and test sensitivity to a single common latency offset.

Use a [null test](references/tools.md#null-test-and-codec-control) to locate differences that are hard to hear in A/B playback. Align the two stereo prints, invert both channels of one print and sum them at unity gain. Listen to what remains, then revisit that passage in a level-matched A/B. Check timing and source renders before changing the chain. A loud residual alone can’t tell you what caused the difference or how audible it is in the mix. High-bitrate MP3 compression typically contributes little to the overall reconstruction error, but it can prevent perfect cancellation even when the recordings sound identical.

Keep these objectives separate. No universal weights, score thresholds or percentage of perceived similarity follow from the math. If results conflict, report the tradeoff and compare matched renders by ear. Never mix in the release, inject a difference signal or automate moment-by-moment gain to force a match.

## 5. Validate and deliver

Freeze the chain before scoring reserved material. If it informs a revision, reserve fresh material or label the result exploratory. Listen to synchronized switches at matched loudness and inspect the worst passages. Render the whole track when possible. Verify routing, device recall, alignment, tail, reference mute and session state.

Keep monitoring levels safe. Apply a common listening target low enough to attenuate louder versions while leaving peak headroom. Preserve system volume. Check original level differences numerically or with a shared playback trim. A sample ceiling can allow positive true peaks. Report overages. For a delivery ceiling, try a static trim of min(0, target dBTP − measured dBTP), remeasure and check lossy encoding if relevant. State the loudness tradeoff.

Report exact settings, controls, test sections, improvements and regressions. Label excerpt-only evidence. Provide reproducible commands or results, an A/B method and a reversible project or settings sheet consistent with the requested scope.
