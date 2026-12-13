# Offline visual regression laboratory

This development-only test is intended for the lighting and phone reports in #71, #73, #78, #79 and #91. It does not modify the shipping runtime, change GPU defaults, require game assets, or request additional testing from players.

## Distinct levels of evidence

| Level | What actually runs | What it can establish |
| --- | --- | --- |
| Detector self-test | Original CPU ray-traced box scenes and procedural phone screen | The image comparator rejects black regions, clipping, mosaics, washed colors and darkened screens; not a game or driver result |
| GPU fixture | Exact ambient HLSL extracted from the two materialized source revisions, on D3D12 with the debug layer | Regressions in the offline ambient/reflection path as the camera moves through interior, outdoor day and outdoor night scenes; not the complete runtime or game pixel-shader translator |
| Native final postprocess | Actual `7c649c422f6208e4.pixel.hlsl` from both materialized versions with D3D12 descriptor heap bindings, HDR inputs and CPU reference | Final color output, LUT, local exposure and deliberately nonfinite input handling; not the game's phone/map shader or complete exposure history |
| Matched capture replay analysis | Reference and candidate screenshots/readbacks of real scenes, produced locally by a developer | Whether real indoor, outdoor and phone output matches a known-good reference on the tested hardware |

WARP proves software execution and D3D12 API validation only. V100, Pascal and RDNA1 require native adapters to establish driver correctness. A result from one card does not imply correctness on another. A PASS comparing two builds does not prove either is correct; the GPU fixture also measures reflection against its synthetic analytic target, but that target shares the same diffuse ambient result. An intended visual improvement can be flagged REVIEW and needs inspection.

Phone-indoor and phone-outdoor currently have original synthetic CPU screens and matched-capture analysis. The actual game phone shader, console inputs, descriptors, render states and exposure history are not included. They cannot be validated offline until a local developer captures the relevant render passes and supplies an actual replay path. Never treat the synthetic phone detector as a fix for #78, or use the AMD five-shader override on players' computers.

## Run the detector locally

```sh
python -m pip install numpy pillow
python tools/visual-regression.py selftest --out visual-selftest
```

Five scenes each test five injected faults. Identical captures must pass and blacked-out captures must fail. The output contains reference, deliberately corrupted images, numerical results and a capture manifest.

## Run the actual ambient GPU fixture

The workflow builds the existing D3D12 frame harness, prepares the released 0.8.4 and full 0.7.0 development source, and runs all three scenes. It exports per-frame metrics and images. Both revisions run the same geometry, camera and fixture configuration. The source SHA-256 identifies the exact shader text, not a complete build.

On a developer Windows machine, build the fixture as in the workflow. With the relevant source trees materialized, run from the repository root:

```powershell
python tools/visual-regression.py gpu --exe frame_pipeline.exe --baseline baseline084/crates/larp-gpu/src/ambient.rs --candidate vodka-integration/crates/larp-gpu/src/ambient.rs --out visual-gpu --adapter hardware:0 --width 256 --height 144
```

Use `--adapter warp` for software validation, or the intended DXGI adapter index for driver testing. The fixture uses fixed production-source parameters, not a replay of every runtime binding or default. Preserve raw float files locally; inspect the selected PNGs and report before treating a changed frame as a defect. The synthetic outdoor daylight shadow is an input to the ambient pass, not a real raytraced-shadow shader replay.

## Compare actual game captures

Capture both versions using the same save, exact camera pose, time of day, resolution, HDR/exposure and graphics settings with frame generation off. Use a known-good reference (do not assume a released version is clean). The phone scenes must show the same screen and UI content. All input images and any game data stay private; do not commit game binary assets or shader dumps.

Create a JSON manifest with fields `reference_build`, `candidate_build`, `adapter`, `driver`, `frame_generation: "off"`, `matched_settings: true` and a `scenes` object with exactly the following keys: `indoor`, `outdoor-day`, `outdoor-night`, `phone-indoor`, `phone-outdoor`. Each maps to an object with `reference`, `candidate` image paths relative to the manifest, and `regions`, a map of named normalized rectangles [x0,y0,x1,y1]. Indoor/outdoor scenes require `lit`, `shadow`, `material`; phone scenes require `phone_screen`. Select actual surface locations carefully, avoiding animated assets and HUD.

```powershell
python tools/visual-regression.py capture my-private-capture.json --out inspected-capture
```

The report measures display-space RGB error, newly black lit pixels, newly white non-white pixels, severe pixel differences and contrast loss. It writes side-by-side source images and amplified difference images. Thresholds are initial engineering gates, not perceptual equivalence or scene physical ground truth. Image registration, exact shader input replay and temporal history remain prerequisites for a meaningful shader-level verdict.

## Next replay target

On the local development machine, capture the five affected pixel programs and the relevant phone/reflective surface draw calls using an appropriate local graphics debugger, retaining render-target formats, constants, descriptors, draw geometry, textures, blend/depth state, and preceding exposure/lighting passes. Replay those exact inputs under each translation policy on supported adapters and compare the render targets before and after compositing. Keep all title-dependent data local. Only then can a pass establish whether the actual phone/indoor/outdoor shaders are correct, rather than whether our independent fixture works.

## Private RenderDoc shader substitution and replay

The first replay driver is `tools/replay-visual-shader.py`. It uses the RenderDoc Python module (a compatible Windows RenderDoc installation and Python ABI) to substitute a locally translated DXIL pixel shader in an existing D3D12 frame capture. The game does not need to run during replay. Record separate captures of indoor reflective surfaces, exterior light/shadow, and the phone screen indoors/outdoors. This is an experimental developer tool; the RenderDoc runtime and its GPU backend have not been exercised by the Linux self-test.

Identify the draw event containing the shader in the RenderDoc event browser. Inspect the original shader and capture target IDs:

```powershell
python tools/replay-visual-shader.py private-indoor.rdc --event 1234 --inspect
```

With the locally owned input shader container, the existing translator's `LARP_EMIT_DUMP` plus `translate --list` exports DXIL. Use the exact host and policy under investigation. Ensure the renderer's root signature, inputs, resource binding layout and output formats remain compatible; a different host capability or pipeline binding layout cannot be assumed compatible. Do not disable the known AMD stability protection on player machines.

Replay one or more alternative DXIL files against the same capture:

```powershell
python tools/replay-visual-shader.py private-indoor.rdc --event 1234 --output-event 1500 --slot 0 --expected-shader-sha <SHA_FROM_INSPECT> --variant alternative.dxil --roi 0.25 0.25 0.75 0.75 --out private-replay
```

Event numbers and rectangle are examples. Select the output of the same draw or a downstream composite draw. Pick the correct output slot and mip/slice, and use a display-ready SDR target: PNG readback is not an HDR radiance comparison. Replacement affects all uses of the captured shader resource in the replay, not just the selected event. The driver verifies the captured shader digest, checks bytecode replacement via reflected DXIL, exports A/B images/diffs, and restores the original with a deterministic repeat check. If the replacement cannot be verified through the replay API, the result is REVIEW, not PASS. It cannot reproduce a changed pipeline layout, a different captured frame history, or cross-frame resource lifetimes; use real hardware and multiple captures for those cases.

The test `python tools/test-replay-visual-shader.py` runs four mocked control-flow cases (identical, changed, unverified, non-deterministic restore). It does not execute RenderDoc or validate a real capture. Keep all captures and locally emitted DXIL outside the repository, and submit only permitted source changes and redacted numerical results.

## First measured run (2026-12-13)

[Workflow 49074454663](https://github.com/cgz12345/larp-nomesh-patch/actions/runs/49074454663) completed both detector and Windows D3D12 jobs successfully. The official v0.8.4 and current full Vodka 0.7.0 integration yielded the identical extracted ambient source SHA-256 `7e6707acb9a3ca0cc80ef008507ac24845a344f8bf8e28243d7d52aa9933ba92`. On WARP at 256x144, each scene ran 32 frames per revision; every compared frame had RGB RMSE 0 and no changed-frame flag.

| Scene | Compared frames | Maximum RGB RMSE | Reflection retention (both versions) | Reflection RMSE (both) |
| --- | ---: | ---: | ---: | ---: |
| Indoor | 32 | 0 | 0.70785 | 0.22024 |
| Outdoor daylight | 32 | 0 | 0.70785 | 0.22024 |
| Outdoor night | 32 | 0 | 0.70785 | 0.22024 |

The measured red-contrast ratio is relative to the synthetic analytic reflection target and shares the same light geometry, so it is not a measurement of all game reflections. The fixture still loses about 29% of target contrast in aggregate in both versions; the identical ambient source explains why a migration alone does not change this result. No new regression was observed in this isolated pass, but neither the no-Mesh render pipeline nor the five pixel shaders or phone was exercised by this GPU fixture. Game-level conclusions remain open.

## Native postprocess and exposure regression

The D3D12 postprocess fixture from `scene-render-lab` is included in the main development laboratory. The workflow compiles the unmodified released and development versions of `7c649c422f6208e4.pixel.hlsl` as ps_6_6 with DXC. Both receive identical input: three actual ambient fixture outputs (indoor, day, night) and three original HDR patterns (phone indoors, phone outdoors, map). Each exercises fourteen cases: normal, dim, black, legacy tone mapping, 3D LUT, local exposure, and nonfinite red-channel fault injection. Finite inputs are compared against an independent CPU numeric reference. Nonfinite fault cases are reported as REVIEW if handling is incorrect; their presence must not be silently counted as a successful repair. The test uploads six contact sheets with numerical results, and logs. No game files or player captures are required.

The UI-shaped inputs exercise only the real final postprocess shader. They are **not** a replacement for the original game UI shaders. A failure with these inputs helps isolate the final pass; a PASS does not establish that phone or map rendering is fixed. WARP cannot expose native RDNA or Pascal driver bugs.

Local reporter validation: `python tools/native-postprocess-regression.py --selftest`.

### Measured run (2026-12-13)

[Workflow 49075398923](https://github.com/cgz12345/larp-nomesh-patch/actions/runs/49075398923) completed both jobs successfully. Across six inputs and fourteen cases per input, both revisions executed the real postprocess shader in 168 draws. All 84 pairwise cases passed the CPU reference checks (0 REVIEW, 0 FAIL), no nonfinite output pixels were observed, and the maximum absolute CPU-reference error was 0.0001195. Maximum output A/B error was exactly 0. The extracted source hash of both revisions was `a94a91736f69138aef9f245cae86401bd8c06d92220fe7ed301dc18d89575669`. These results narrow the investigation: the isolated final shader behaves correctly under this fixture's known bindings and does not change in the migration. They do not validate the real phone/map draw or the actual game's exposure inputs and bindings.

[Contact sheets and numerical reports](https://github.com/cgz12345/larp-nomesh-patch/actions/runs/49075398923/artifacts/16660141325).
