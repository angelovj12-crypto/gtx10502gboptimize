# Vodka 0.7.1 migration checkpoint

Target: skuza-oss/vodka v0.7.1, `0585b4086b34ce767e0e2e16274ddab240ceba9a`. Previous NoMesh generated baseline: `42aaf58866c015cb2b8b5680667d16536d18062f` (tree `3ba4ecd246a0b05df22c601ef45caae20a93b5e3`). The upstream delta from `18918459d5c196a6a7704b281de2ac7b06334567` changes 233 files. A real three-way merge produced 42 conflicted files. This checkpoint is deliberately a partial backport, NOT a claim of full 0.7.1 integration.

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

## Remaining integration and audit gates

- GPU draw/list/descriptor/shadow: upstream introduces fallible publication/read APIs, indirect record metadata and deferred table entries; adapt together with NoMesh mesh emulation, frozen slot snapshots and fence ownership.
- Shader translator: remaining water ray-query corrections and newer rule variants require dedicated integration; retain NoMesh native/emulated mesh, barycentric fallback, quad masks and precision policy.
- FSR/DLSS and generation: the core reset/list-disposal backport now preserves NoMesh temporal epochs, XeSS and FrameWarp; upstream presentation/replay and remaining NGX changes need review and native gameplay validation.
- Paging/texture: native Windows and real GPU validation (particularly constrained Radeon/GCN, long sessions and 3D volume rebasing) remain.
- Host and pipeline cache: preserve explicit adapter selection, legacy barriers, no-ray and no-mesh capability fallback; adapt newer worker/cache APIs without discarding the previous guards.
- Launcher: Windows native check and device validation remain; shader-prep protocol requires corresponding GPU cache migration.

The migration may not be labelled v0.7.1 until these coupled groups are integrated and validated. Rebuild uses the pinned 0.7.0 baseline plus explicitly tracked backports, with the actual upstream release still accurately reported in the ledger.

Local verification: the full old replay and the staged replay succeeded; staged tree `c762769479cec25c0baaae5c9bd18d402ee802c2` matches an independent application to the previous generated baseline. Patch and Python syntax checks passed. Windows Rust compilation and actual hardware validation are separate; no release.
