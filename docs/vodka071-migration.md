# Vodka 0.7.1 full NoMesh source migration

Target: skuza-oss/vodka v0.7.1, `0585b4086b34ce767e0e2e16274ddab240ceba9a`. The full source integration is complete, not a selective backport. A real three-way merge of the complete release into the generated NoMesh development source resolved 45 conflicted files. The independently reconstructed source tree is `1e703d4619ac962e802d45c8a23d4eac4b4548f3`.

## Full integration

- The upstream release changes 233 files relative to the earlier Vodka head. The complete generated source differs from the pre-0.7.1 development baseline in 240 files, with 40,350 insertions and 5,062 deletions, including regenerated replacement variants.
- Integrates the remaining runtime, translator, host, descriptor, shadow, memory, indirect, presentation, cache, diagnostics/replay, packaging, Linux tools and launcher changes. NoMesh-specific emulation, legacy barriers, no-ray/barycentric fallbacks, adapter selection, GPU lifetime protections, temporal epochs, XeSS, Ditto and MVFG options remain.
- Indirect mesh emulation accepts a bounded valid tail without relaxing the native dispatch record bounds. Explicit FrameWarp misses invalidate prediction. Shader cache persistence includes emulation metadata and changed translation scopes.
- Launcher's own NoMesh identity and update source remain separate from upstream; mirror publishing rejects the upstream repository. The port is not a binary release.
- Deterministic source reconstruction applies the complete merge delta, stored as four ordered gzip segments under `tools/vodka070_merge`, verifies its SHA-256 and verifies the final Git tree. The pinned upstream release must be fetched along with the earlier history. The ledger identifies 0.7.1 as the source release, not a partial backport.
- Verification: 308 shader tests passed, 7 ignored; launcher TypeScript production build and 83 frontend tests passed; Linux tool tests 19 passed / 1 skipped; script tests 23 passed. The Windows-target Rust GPU/HLE/game/app and diagnostic/replay checks passed in a separate scratch-only worktree with C/DXC/native build script bypasses. Full native Windows CI and multiple real GPUs remain validation gates, not claimed successes.

## Remaining validation

Windows native compilation, official SDK linkage, launcher Rust validation, WARP mesh emulation, real V100/AMD GCN/RDNA regression, 1–2 GB memory pressure, long sessions, mobile rendering and frame-generation quality. Do not merge to main or publish solely on the basis of source integration or cross-target type checks.

## Historical checkpoints

The sections below describe intermediate backports before the complete source merge.

## Adopted in first safety checkpoint

- Enhanced-barrier coverage: a specific access mask does not cover COMMON (zero). Includes both ordering regression cases.
- BCPack decoder: preserve declared payload retirement and validate the legal end state, with scalar/SIMD and malformed-stream coverage.
- GFX invalid tag ranges and parser boundary handling.
- Save read and enumeration: reject oversized or changed payloads, checked record sizes, preserve duplicate manifest entries by index, exercise synchronous/asynchronous reads.
- NVIDIA profile: no mutations during unit tests, and after saving reload a fresh DRS session and look up the application again before checking all prior/requested bits. This does not establish a literal 1 GB or 2 GB allocation.
- PSO history: terminate torn final key before appending; skip malformed/non-ASCII/overlong keys without discarding subsequent valid history; create cache directory before first metadata checkpoint. Keep the NoMesh compute history extension.

## Launcher and controls checkpoint

- Adopted 0.7.1 launcher frontend/backend, bindings, device detection, settings persistence, save picker and localization changes; NoMesh retains its application ID, release URL, Ditto and MVFG options. Stock updater and rollback remain blocked.
- Adopted matching keyboard/mouse/controller, haptic cadence and F10 menu release/rebind handling; unrelated held buttons and drift retain the shorter 350 ms NoMesh bound.
- Adopted frame clock commit-window protection including 40 fps; clearing a live cap restores the title default. Preserve NoMesh live render-scale request.
- Removed duplicate HDR entry and restored launch-only resolution semantics matching the launcher and ultrawide setup.
- Replay tree `a854fd12233e7fef91f1143b52dbe874c8d6d3bb` matches the independently staged tree. Launcher TypeScript build and 83/83 frontend tests pass; Rust larp-game 67/67, larp-shader 241 passed / 7 ignored, larp-formats 82 passed / 2 ignored. Windows runtime compilation and GPU validation remain separate.

## Particle and compiler-worker checkpoint

- Ported the upstream single-wave lane-pair transform with group-memory ordering checks, retaining existing NoMesh tests. Track unsafe split-wave atomics and divergent-loop barriers per attempted form; on wave32-only hosts retry the paired form instead of silently dispatching a known unsafe split.
- Restored scoped compiler modes on unwinding in lowering, IR retries, live quads, and mesh-exact verify. Added upstream decal replacement interface so translation refusal can fall back to the existing replacement.
- Shader cache hashes the changed source files automatically; no old binary cache can mask the change. GPU validation is still required.
- 257 shader tests pass, 7 ignored. Replayed source tree `0673b0aa5dde4225a562874a61b452967c77dbff` matches the independent staged tree. The preceding particle/launcher checkpoint passed Windows-target Rust type checking of both larp-gpu and larp-hle (including test code), with native C/DXC build scripts bypassed only in a separate scratch worktree; this is not a native build or runtime test.

## Texture and pager checkpoint

- Thick 3D textures now repeat the mip chain per depth slab, and a placed volume rebases depth with its mip instead of retaining the full depth. Preserve descriptor filler and existing NoMesh range checks.
- In-place streamed uploads publish only confirmed complete subresources; CPU readers keep a submitted texture while a compaction copy is pending. Adopt upstream allocation worker and maintenance queue, including bounded pressure-aware compaction and nonblocking trim.
- Count budget refusals separately from space refusals; an elastic budget growth does not spuriously reduce quality, and shrink rechecks title allocations under its lock. Keep NoMesh stream margin, paging-stall threshold and heap credit policy. Log worst headroom and cumulative refusals across the summary window.
- Placed texture lookup caches canonical keys per thread; retain original shared map ownership.
- Replayed source tree `34480d02dd6b1beeee9fb5d4a790b167de06ca66` matches the staged tree. Formats: 85 passed / 2 ignored. Six pure pressure/budget-window regression tests executed directly from the source definitions on Linux; all passed. Windows target Rust type checking (GPU/HLE including test code) passes with scratch-only C/DXC bypasses as above. No native binaries or GPU tests have been run.

## AMD descriptors and wave64 checkpoint

- Use a dedicated stride-table marker for real Radeon constant-buffer descriptors, distinct from nulls/textures; guard both dynamic raw and constant loads before the invalid descriptor can be accessed. Preserve the existing NVIDIA stride convention and NoMesh slot tracking.
- Use the upstream per-program RDNA2 nonuniform policy before lane scalarization; retain our logical Wave32-on-Wave64 path and pixel waterfall workaround outside explicitly selected programs. Shader/PSO cache keys now include RDNA2 selection.
- Port masked binary16 wave64 reduction, preserving the split-wave barrier constraint. Respect minimum mip LOD in explicit cube gradient samples.
- Shader tests: 273 passed, 7 ignored, including synthetic lane-pair, atomic, masked wave, descriptor and gradient cases. Windows-target Rust check passes with the previously described scratch-only native build bypass. Source replay and independent staging both yield `31e0e70c1cacaa3ac12f370f47b3fba7bf582c55`.

## Frame-generation history checkpoint

- Preserve a reset or missed upscale across repeated dispatches on the same live recording and across submissions before present, while respecting the NoMesh temporal epoch.
- Do not evict live records after an arbitrary eight entries. Retire records at submit, command-list reset, or destruction; GPU copies remain bounded by the existing copy pool. Missing input clears FrameWarp data and applies to the correct list, including FrameWarp-only configurations.
- Remove duplicate FrameWarp publication. Preserve the existing FSR history and invalidate it if the runtime API is missing.
- Three pure recording/reset tests and the three FSR history tests pass on CPU. Windows-target GPU/HLE Rust type checking including test code passes with the previously described scratch-only native build bypass. Deterministic replay matches staged source tree `affc2470d3bddbb4999cf51a77f801ade5a618cf`.

## HLE audio, storage and async lifetime checkpoint

- Backported APU/DSP worker pool sizing and opt-in timing, bounded DSP in-flight blocks with a condition variable, and nonfinite/in-place convolution fixes. Retain NoMesh dry-input fallback and exception containment; adapt its existing overlap regression to the new block state.
- DirectStorage separates active staging from idle retained buffers, shares bounded read/inflate scratch storage, improves lane fairness and wakes blocked readers when budget or lane state changes. Adopt the upstream truncated-file and provider lifetime regression cases.
- XAsync keeps provider blocks and queue accounting alive until callbacks/cleanup finish, including nested callbacks and caller-block reuse. Preserve the current saves and NoMesh host behavior.
- Windows-target GPU/HLE Rust type checking with tests passes using the scratch-only native build bypass described above. Three standalone scratch-buffer tests pass. Native CI additionally selects DSP, APU worker, DirectStorage and XAsync tests.
- Deterministic replay and staging both yield source tree `3545ebcccb0634fe35310d9413bc5e8fa42e4df7`.

## Shader optimizer and Radeon branch checkpoint

- Port the scoped AMD shadow classifier branch normalization for shader `9991e29feaa26e3e` (swap the branch destinations while retaining phi predecessors) and the skinning repeated-search proof for `dd24ff46af3ae6ee`. Neither is a global branch rewrite: NVIDIA, other Radeon shaders and WARP retain the existing policy.
- Preserve the strict output/check dataflow cone even when local divisions or nonfinite-sensitive arithmetic already have strict flags. Backport bounded shared offset shifts and the integer-conversion/positive-scale guard, without introducing explicit FMad.
- Include the new optimizer source in the shader and pipeline cache identity. Shader regression suite: 290 passed / 7 ignored (including vendor gating, phi/handle lifetimes, guards, and randomized pass preservation). Windows-target GPU/HLE Rust type checking of test code with the scratch-only native bypass also passes. Replay tree `4e9a03b4a2554a7753d5800efc352384003aad89` matches independent staging.
- This is not proof that all Radeon shadow/lighting defects are fixed. Hardware regression is still required.


## Scoped indirect-light guard (Vodka PR #1531)

Backport [Vodka PR #1531](https://github.com/skuza-oss/vodka/pull/1531) by [hodenbaer](https://github.com/hodenbaer), for the local-light dispatch identified in [issue #1462](https://github.com/skuza-oss/vodka/issues/1462). The patch is applied after the verified issue follow-up tree and retains NoMesh's validated buffer ranges, emulated mesh tail handling, drop counters, and binding diagnostics.

- Add only `7a071f906f98311b` (GatherRaymarchedLocalLightsClassified20) to the sorted, existing lighting guard allowlist. Keep the original writer classification and the optional guard default off. `LARP_GUARD_RT_DISPATCH=1` is a runtime-only setting; toggling it does not invalidate the pipeline manifest.
- Diagnostics inspect the writer's original lighting record rather than the clamped output, without changing expanded/split draw handling. Dropped-signature warnings report argument types, not unused descriptor-union words masquerading as live GPU counts.
- Carry over the upstream guard-list, cache-identity, and D3D12 readback regression tests. The hardware readback test is ignored by default and requires a real D3D12 device.
- Reproducible post-patch tree: `e90e6c0e674f03f0e867db4d4140ee9f363d9775`. This is not a claim that all seven indirect drops are fixed: the upstream guard treats a specific compute program, not all rejected signatures. No real-game or GPU performance results are claimed for this backport.

For physical testing, generate and verify a fresh source tree, use the same save and rendering settings, and compare unset vs `LARP_GUARD_RT_DISPATCH=1`. Look for `indirect lighting guard recorded for classified local lights`, and record indirect drops, frame time, visual differences, and GPU removal. If that log never appears, the guard was not confirmed to record for the target shader. Do not make the guard default-on or suppress the dropped-work counter based only on a guard-recorded message.
