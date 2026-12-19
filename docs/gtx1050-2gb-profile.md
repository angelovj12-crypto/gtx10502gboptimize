# GTX 1050 2 GB balanced profile

This is a conservative, user-selectable starting profile for a Pascal GTX 1050 2 GB,
Intel Core i5-7400 (4 cores / 4 threads), and 8 GB system RAM on Windows 11.
It is not a claim of measured FPS or guaranteed stability: no GTX 1050 2 GB
hardware run has been performed for this profile.

## Important compatibility note

The current README lists Pascal device loss as a known issue in v0.8.9. Keep a
known-working release available before testing a newer build. The README also
identifies v0.8.5 as a community-tested Pascal-era fallback; that does not
guarantee it will run on every GTX 1050.

## Starting settings

Use these as the first controlled baseline, then change one setting at a time:

| Setting | Starting point | Reason |
|---|---|---|
| Console / performance profile | Series S | Lower resource pressure than Series X |
| Output resolution | 1280x720 | Sensible starting point for 2 GB VRAM |
| Upscaling | FSR Balanced, if available | Balances image quality and render cost |
| Texture detail | Low | Keeps the small VRAM budget from filling as quickly |
| Shadows | Low | Reduces GPU work |
| Reflections | Low | Reduces GPU work and memory pressure |
| Frame generation | Off for the baseline | Establishes real base frame rate and avoids added latency/artifacts |
| Stream budget | Automatic/default | Do not force a value; the runtime manages the title's streaming pool |
| Card / VRAM budget | Automatic/default | Avoids an unverified hard cap |
| GPU compatibility flags | Keep defaults | Do not disable synchronization or compatibility workarounds |

If 720p is still too slow, try 1280x720 with FSR Performance only after recording
the Balanced baseline. If the image becomes too soft, return to Balanced.

## Diagnosis from the supplied v0.8.7 run

The supplied runtime log is a single-machine observation, not a benchmark:

- Reported GPU memory use reached 2,078 MiB against a local budget of about 1,600 MiB.
- The worst measured section fell to about 0.7 FPS, with GPU waits exceeding 1,000 ms.
- A texture allocation of roughly 11 MiB failed and the log reported D3D12 out-of-memory errors.
- Frame generation was enabled at 2x. The output was 1920x1080 while FSR was rendering internally at 640x368 (Ultra Performance).

This points to GPU-memory pressure and GPU stalls as the immediate bottleneck; simply lowering unrelated CPU settings is unlikely to address it. The first controlled baseline should therefore use 1280x720 output, FSR Balanced if available, and frame generation off. Keep memory and streaming budgets automatic. Do not force a smaller streaming pool: starving the title's stream pool can cause missing assets or scripted streaming failures.

## Why this profile does not include a runtime allocator patch

The log identifies allocation pressure, but it does not identify which allocator, residency, descriptor, or texture-streaming code path caused the over-budget condition. A speculative hard cap or more aggressive eviction could make streaming worse or introduce device-loss bugs. The active development branch is newer than the user's installed v0.8.7 build, so a change against that branch cannot be represented as a fix for the installed binary without a matching build and test.

A runtime optimization should be accepted only after it is made against the exact v0.8.7 source/replay inputs and passes a same-scene before/after comparison with frame generation off, a warmed cache, GPU memory telemetry, frame times, and a regression test. Until then, the profile above is a conservative configuration change, not a claim that the source code has been optimized or that FPS will improve by a particular amount.

## Compilation and cache

- Use the complete Windows release package, not the GitHub source-code archive.
- Keep the shader/pipeline cache between launches; deleting it forces recompilation.
- If the release's shader-preparation command supports a worker count, start with
  2–4 workers on an 8 GB RAM machine. Do not run multiple preparations at once.
- Allow first-run shader compilation to finish before judging gameplay stutter.

## NVIDIA driver profile

Do not apply the README's 1024 MiB or 2048 MiB shader-heap examples blindly:
those examples are documented for higher-VRAM card classes, not a 2 GB GTX 1050.
Keep the driver's existing profile unless the exact build's own diagnostics
identify a shader-heap failure and a maintainer-supported remedy.

## What this profile cannot fix

The i5-7400 is a 4-core / 4-thread CPU and the GTX 1050 2 GB is below the VRAM
capacity of the Pascal cards discussed in most community reports. Some scenes
may remain CPU- or VRAM-limited even at low settings. No configuration can
guarantee a stable frame rate or remove a driver/device-hang bug.

## Useful test report

For a useful before/after comparison, record:

- exact release version and build/commit;
- NVIDIA driver version;
- same save, location, camera direction, and weather/time;
- average FPS and frame-time graph after shader compilation;
- whether frame generation is on or off;
- the runtime log and any device-removed error.

Change one setting per run. Do not submit a source-level performance change
without repeatable before/after measurements and a regression test, in keeping
with the repository's contributor rules.
