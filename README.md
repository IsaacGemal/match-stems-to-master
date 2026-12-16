# Match stems to master

Give your agent the original stems or a stereo premaster and the released master of **the same mix**. It uses your DAW to build and test a mastering chain, then reports what changed and where the result still differs.

## Give this to your agent

> Use [match-stems-to-master](https://github.com/IsaacGemal/match-stems-to-master). Get the full repository and follow SKILL.md. My DAW is [name]. The session or stems are in [path] and the released master is [file]. Preserve my current mix. Compare the existing chain with a gain-only baseline, test your changes on sections you held back, and leave me a level-matched A/B. Tell me what improved and what you couldn't verify.

The agent needs file access and [uv](https://docs.astral.sh/uv/). It uses the repository’s Python 3.12 environment and locked dependencies. FFmpeg with the ebur128 filter adds integrated loudness and true peak measurements. If the agent can't control your DAW, it can analyze stereo exports and propose settings, but it can't verify those settings until it has a render.

## What makes a good reference?

Use the same performance, arrangement and mix. A lossless master is ideal. An MP3 can still guide the match, though codec artifacts limit waveform comparisons. AI-separated stems or another artist’s recording won’t support the same test.

Different chains can reproduce similar results. The goal is a simple chain that improves the match across the song. The measurements can't identify the original plugins or settings uniquely.

## Inside the skill

- [Agent workflow](SKILL.md)
- [Measurement tools and report interpretation](references/tools.md)
- [Mathematical model](references/model.md)
- [Ableton Live examples](references/ableton.md)

[MIT license](LICENSE)
