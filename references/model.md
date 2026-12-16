# What a mastering chain can represent

Let x[n] be the left and right input samples together. Ask what information is needed to predict the two output samples y[n]. Compensate for a fixed output latency first, including any finite lookahead.

## A useful approximation theorem

For bounded inputs, a causal time-invariant system with fading memory can be approximated to arbitrary accuracy by a sufficiently large polynomial of recent samples. Fading memory means that changing the distant past has arbitrarily little effect once the recent inputs agree closely enough. Apply the same construction to both output channels using the history of both inputs.

    y[n] ≈ P(x[n], x[n−1], …, x[n−M+1])

The intuition is to discard the history whose influence is negligible, then approximate the remaining continuous function on a bounded, closed window of samples. The required memory M and polynomial degree can grow with the system and accuracy. An adjustable polynomial with arbitrary cross terms is far more flexible than one stock waveshaper.

See [Boyd and Chua, Fading Memory and the Problem of Approximating Nonlinear Operators with Volterra Series](https://web.stanford.edu/~boyd/papers/pdf/fading_volterra.pdf) and [Boyd, Theorem 7.1](https://web.stanford.edu/~boyd/papers/pdf/boyd_phd_thesis.pdf#page=75).

## Why the candidate devices make sense

| Structure | Example | What to test |
|---|---|---|
| Linear, instantaneous | y[n] = A x[n] | Constant gain and stereo crossfeed. Check which matrices the available device can implement. |
| Linear, with memory | y[n] = Σ H[k] x[n−k] | Frequency-dependent gain and phase. A parametric EQ covers a subset of filters. |
| Nonlinear, instantaneous | y[n] = f(x[n]) | A repeatable bend in the input-output curve. Test different shapers at matched output level. |
| Nonlinear, with memory | y[n] = g(state[n], x[n]) x[n] | Gain depends on recent signal history. Test compression or expansion. |
| Peak constraint | max absolute output ≤ c | A limiter is a specialized dynamics processor. Check true peak separately from sample peak. |

These are five practical jobs. Limiting overlaps dynamics, and gain overlaps filtering. They do not form a unique mathematical basis.

A simple cross term shows why history matters. For a scalar channel, consider y[n] = x[n](1 − a x[n−1]²) with 0 < a < 1 and normalized samples. After silence the current sample passes unchanged. After a full-scale sample it is attenuated by a factor 1 − a. A static shaper alone must return the same result for both histories. A dynamics processor can respond to the difference.

## Counterexamples and decisions

**A deliberate fade.** Feed the same passage twice from identical device state. A deterministic time-invariant chain must give the same result both times. If the reference requires the second output 6 dB quieter, the chain needs another input such as timeline position. Use a verified fade envelope. Check the preceding audio and reset state before treating a repeated passage as evidence.

**Frequency-selective ducking.** If the high band drops only on sibilants while bass stays stable, one linked broadband gain cannot independently control both. Test band-specific dynamics against broadband compression. Examine crossover artifacts and the mono sum.

**Different inputs.** A master may use an external sidechain, a missing stem, edits or independently generated noise. A stem sum alone may omit necessary information. Test source completeness before expanding the rack.

**Identifiability.** Even an exact match on one recording does not identify the original devices. For example, two adjacent linear gains can be replaced by their product. A signal that never reaches a clipper’s knee cannot tell us the shape above that level. Report the simplest verified explanation and the limits of the test.

## Delay or filtering

Let X and Y be the Fourier transforms of aligned-length dry and reference excerpts. Zero-pad for linear correlation. To check a bass-dominated lag, compute the generalized cross-correlation with phase transform (GCC-PHAT) over reliable shared frequencies.

    C = Y × conjugate(X)
    lag = signed_peak_location(inverse_FFT(mask × C / (abs(C) + epsilon)))

Exclude weak bins and codec roll-off. Interpret late FFT indices as negative lags. A positive lag here means the reference is late. Check for consistent peaks in several transient-rich sections, channels and bands. A delay produces a constant phase slope. Disagreement confined to bass can come from filtering. Verify the chosen offset on a new print. A stable peak alone cannot distinguish every source of phase shift.

## Conditional swap test

Write M = (L + R)/2 and S = (L − R)/2. Swapping channels maps (M,S) to (M,−S). Let y be the aligned reference side, s the candidate stem side and b the sum of all other stem sides. Fix a positive gain g for both trials, for example the ratio of reference to original side RMS across active material. Skip near-mono signals.

    E_keep = ‖y − g(b+s)‖²
    E_swap = ‖y − g(b−s)‖²
    E_keep − E_swap = −4g ⟨y − gb, s⟩

A positive difference favors swapping for this fixed-gain linear test. Inspect the sign and size across active sections. Tiny changes, repeated copies of the same passage, correlated stems or independently rendered stereo effects can mislead. Recompute after changes to other stems. Check coherent frequency bands if filtering alters phase. A solo swap can affect a whole group after summation, so verify the combined result through the actual rack, listen in stereo and check mono compatibility. Treat the result as a matching hypothesis, never as proof of a production mistake.
