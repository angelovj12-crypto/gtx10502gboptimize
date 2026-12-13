# RDNA1 lighting regression: 2026-12-13 follow-up

## Confirmed evidence

- [Issue #73 test result](https://github.com/cgz12345/larp-nomesh-patch/issues/73#issuecomment-7666544782), RX 5700, public v0.8.3. The uploaded launcher log contains several earlier runs using `programs="all"` and a new run using exactly the requested five-hash `LARP_NO_LIVE_QUADS` list, confirming the setting reached the runtime.
- New run: 05:05:34 UTC startup, 05:05:40 effective shader setting, 05:09:31 device removal. The launcher reports `0x887A0005`; the underlying `GetDeviceRemovedReason` is `0x887A0006` (device hung).
- One outstanding graphics submission (54722, fence 55195, 32 command lists) is recorded; it includes compute, mesh and raster work. The log has no debug-layer messages and does not identify a specific failing shader or prove a page fault.
- The test is withdrawn; keep the default workaround. [Issue #91](https://github.com/cgz12345/larp-nomesh-patch/issues/91) separately reports that lighting regressed after the LARP-to-Vodka switch while stability improved.
- No proof yet that the forced early-exit translation is responsible for the entire lighting loss. Do not conflate this with the already-fixed map topology regression (#77) or treat transient ambient initialization warnings as evidence that the ambient pass never ran.

## Code-level path in the full Vodka 0.7.0 integration

In the generated source tree:

| Path | Relevant mechanism |
| --- | --- |
| `crates/larp-shader/src/emit/mod.rs` | `effective_quads` makes the unset policy cover all pixel programs on native Windows AMD no-mesh hosts. `translate_built` selects between early exit, ordinary live-quad handling and the new upstream `KillsGoOn` alternative. |
| `crates/larp-shader/src/emit/lower.rs` | `quad_live` ordinarily reads quad partners' live bits. `with_kills_going_on` bypasses these reads and leaves the lanes alive until export, which discards killed lanes. This preserves derivative partners without the problematic quad-liveness reduction, but is approximate for entirely dead quads. |
| `crates/larp-shader/src/structure.rs` | `live_quad_sources` finds the mask operations that participate in the console's whole-quad execution mode. |
| `crates/larp-gpu/src/shader_cache.rs` | Cache keys include both effective no-live-quads and kills-go-on settings; compare results using the correct translation policy. |
| `crates/larp-gpu/src/pipeline.rs` | Diagnostics currently count source programs with potential live-quad kills using `live_quad_kills`; that count is not proof that the emitted host shader preserves killed lanes. |

The upstream alternative is from LARP #3535. The migration already retains it and disables its default on AMD without mesh support; keep that guard pending validation. It may restore derivative-dependent effects while avoiding the quad liveness operation, but this is **not yet demonstrated on RDNA1**. It is not available in the older public build.

## Next engineering work (developers with appropriate hardware only)

1. Use the full, pinned Vodka 0.7.0 integration; keep the existing default behavior for comparison.
2. Examine shaders with live-quad sources that run in the affected lighting/material passes. Compare the early-exit and alternative lowering offline, particularly derivative-dependent samples after kills, final pixel export guards, and guarded memory side effects. Do not assume all queued shaders in a device-hang report caused the hang.
3. Build a focused synthetic regression for adjacent killed/live pixels, fully killed quads and conditional export. Validate generated DXIL, then verify expected texture derivative/LOD behavior and absence of unexpected exports or side effects on actual RDNA1.
4. Only after the isolated test is stable, use a narrowly scoped developer-only alternative for the relevant shader(s). Compare identical indoor and outdoor scenes, device-removal status and rendered output against the default. No global change or public release without real hardware evidence.
5. Continue investigating independent sources of broad lighting loss, including non-RT fallback resource/dispatch correctness and G-buffer/material sampling. Neither the failed test nor the new lowering proves those paths are correct.

No new AMD player test is requested. Ordinary gameplay reports remain welcome. No game binaries, shader caches or title assets should be committed.

## Follow-up: GTX 1060 result and performance evidence

- [#78](https://github.com/cgz12345/larp-nomesh-patch/issues/78#issuecomment-7666647988): a GTX 1060 6 GB owner confirmed that the same five-shader setting fully restored indoor specular appearance, surface reflections and the phone screen on public v0.8.4. The settings have opposite effects by default: NVIDIA changes from no early-exit workaround to five programs; native Windows AMD without mesh support changes from all programs to five. This is evidence for a narrow NVIDIA workaround, not for relaxing the AMD default. The README now documents the temporary GTX 1060 workaround and explicitly warns AMD users not to use it. Other NVIDIA adapters remain unverified.
- [#6](https://github.com/cgz12345/larp-nomesh-patch/issues/6#issuecomment-7666682420): the RX 5600 XT 6 GB controlled comparison found no crashes across five v0.8.4 runs, but 14–24% lower base FPS, AliasPool growth from 604 MB to 1,217–1,360 MB, and GPU-memory pressure. The placed heap overlap limit protects the correctness of shared console bytes, while tiled aliasing is currently disabled for AMD both in the fork and upstream 0.7.0. Prioritize memory layout and residency/streaming improvements; do not simply disable the overlap limit or force tiled resources on AMD without verification.

## Follow-up: compute queues and missing-depth diffuse recovery

- [LARP-AMD #1117](https://github.com/iceboerg00/larp-amd/issues/1117) has a maintainer-confirmed RX 6000 dark-shadow regression when native async compute was disabled. Re-enabling it fixed the reporter's issue. This is not proof that RDNA1 has the same cause.
- The RX 5700 log in #73 records `host queues: async compute enabled=false default=false`, which means the enhanced-barrier adapter reached the NoMesh direct-compute preference. The legacy-barrier path is distinct and cannot run native compute queues with its current graphics-compatible resource-state transitions. Keep that restriction.
- Vodka's expanded title recording threads independently disable title async compute because the original title has only twelve context tracking slots. An explicit `LARP_ASYNC_COMPUTE=1` now preserves the original five recording contexts when no worker override is specified. An explicit worker expansion retains its existing behavior and warns about the distinction. Default behavior is unchanged.
- The diffuse resolve previously returned without a stand-in if the validated output UAV existed but the expected depth texture was missing or ambiguous. The new AMD NoMesh/no-RT recovery pass uses only freshly measured room radiance, bounds the added diffuse luminance to 0.15, does not bind an unverified depth view, and preserves existing brighter probe values. It only runs in the missing-depth case, with the ordinary depth-aware pass unchanged. It leaves the output unchanged when measurements are absent, non-finite or stale. No graphics or RT setting is changed.
- AMD NoMesh logs now give ten-second counts of attempted/recorded radiance and diffuse passes, including depth-free recoveries, so a recording can distinguish intermittent missing inputs from the stand-in actually being absent. The earlier RX 5700 log does show successful resolves after the initial setup, so the new path is a targeted correctness recovery, not evidence that this is the complete explanation for lost lighting.

Developer-only validation: first use default compatibility settings and compare matching indoor/outdoor frames. If a developer with an enhanced-barrier RDNA1 adapter can test a second run, use the existing explicit async setting `LARP_ASYNC_COMPUTE=1` with original recording contexts (no worker override) and otherwise identical settings. Do not use it on legacy-only adapters and do not change the quad policy at the same time. Preserve the original direct-queue baseline if the GPU hangs. No player test requests, public package or rendering-result claims are made. The shader compile test includes the actual new entry point and the recording-thread policy has a regression test in Windows CI.
