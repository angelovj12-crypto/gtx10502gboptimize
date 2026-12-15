# Vodka 0.7.2 Legacy integration candidate

This is a development-only source candidate pinned to upstream Vodka 0.7.2 (`eeb86aeed707beb080e1be68b2aec411ac8d9cbd`). It is not a release and does not replace the existing 0.7.1-based stability build or publish 0.8.7. The candidate launcher is versioned 0.8.7, but the public release remains 0.8.6.

## Reproduce

```sh
git init vodka-base
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git eeb86aeed707beb080e1be68b2aec411ac8d9cbd:refs/heads/vodka072
python tools/prepare-vodka072.py --vodka vodka-base --out vodka-candidate --ledger candidate072.json
python tools/verify-vodka071-source.py --source vodka-candidate --ledger candidate072.json --expected-tree 8db72912c17bb12d4bc05696463120996224b439
```

The generator checks the upstream tree and compressed patch digest, regenerates the wide/no-ray compatibility variants, checks the base integration tree, applies the separately hashed mesh recording optimization patch, applies the hashed Polaris, pager and RDNA1 rendering regression patches, pins the final Git tree, and writes hashes of all 1358 tracked files. Only source integration patches are stored; no executable, driver, SDK, shader binary or game dump is distributed.

## Integration decisions

- Retained the memory-pressure backport, dynamic heap sizing, queue-fence protections, legacy resource barriers and low-memory behavior. The upstream pressure controller and descriptor CPU shadow publication are integrated.
- Introduced a new cache format (`VSH6`) including NoMesh metadata and upstream promoted bindings. Rebuild translation caches rather than reusing incompatible old entries.
- Preserved the NoMesh binding space and explicit AMD wave guards. Native shader pipelines can use the new promoted bindings. Emulated mesh pipelines that would require promoted roots explicitly rebuild without promotions, pending native GPU testing of a combined root signature. This may limit the upstream performance improvement specifically for that path.
- Preserved the frame-generation capture extent checks, epoch-aware pending inputs and retirement/lifetime guards while integrating the upstream copy-resource interface.
- Ported the launcher to the new split frontend/backend architecture, preserving the NVIDIA 1/2 GiB request, DittoSR environment, independent Windows data directory and manual Legacy updates. The upstream automatic install/rollback path remains blocked.
- Retained wide/no-ray shader variants and validated promotion sidecars against the actual replacement bindings; regenerated 95 wide and 8 no-ray programs for each applicable layout. No shader binary compilation was performed locally.
- Integrated upstream HDR controls and settings. Existing legacy version numbers are not presented as a new public release.

## Verification

- Upstream 0.7.2 pinned tree: `acc102448c6d19978b8bbe59bc1d5e19260d6329`.
- Original independently replayed integration tree: `7a92ef713ef1a1cd76cfab22a9f2e56e48b29374`; 1361 per-file hashes verified.
- Optimized candidate source tree: `65070d9cf7ba9f37d5cd71a2b8f752b469ff3ee2`; see [mesh recording optimization](v072-mesh-recording-opt.md).
- Shader library on Linux: 347 passed, 0 failed, 7 ignored.
- Launcher TypeScript/Vite build succeeded; all 157 frontend tests passed.
- Windows-target `larp-gpu` diagnostics and test-code type check succeeded in an isolated copy with SDK/native build stubs and pure-Rust BLAKE3. It is not a linked Windows build, DXIL validation, or D3D12 execution.
- The separate native candidate CI is configured for SDK fetching, app/runtime checks, regression tests and launcher checks. Its result is required before this candidate replaces the stability build.
- No actual GTX 1070M, RX 5700 XT, Tesla V100, or Windows gameplay soak has been performed for this candidate. Neither issue #135 nor #137 is claimed resolved. Shader heap request values still cannot prove driver-effective heap size.

See [memory stability](v072-memory-stability.md) for the separately verified targeted backport.


## 0.8.7 preparation: PR integration

- [PR #144](https://github.com/cgz12345/vodka-legacy/pull/144) by lucabae: ported the PSO compatibility fix to 0.7.2 instead of merging the older branch. Only reject confirmed unsupported conservative raster/blend states; keep legal forced sample counts with single-sample color targets. Preserve unknown feature queries, limit sampler changes to AMD (with a legacy-tier fallback for older runtimes), key caches by the precise changed target mask, and support depth bounds in all emulated mesh graphics PSO variants. The extra experimental PSO probes from the original PR are not used; bounded state diagnostics avoid redundant driver compilation.
- [PR #126](https://github.com/cgz12345/vodka-legacy/pull/126) by rafabots: the session parser and tests were already incorporated into the newer memory-lifecycle tool; keep the newer code rather than overwrite it.
- Fix stale VSH5 test assertion (the cache remains VSH6), remove a duplicate test attribute, and use the checked-in pnpm lockfile in candidate CI.
- Set all four launcher package versions to 0.8.7. This is a candidate artifact, not automatic release.
- Windows-target GPU diagnostics and test code type check passed with the same isolated native/SDK build stubs, and all 8 memory-lifecycle Python tests passed. The updated candidate still requires native Windows CI and real gameplay; the PR author's RX 580 2048SP tests were on the earlier branch, not this exact source tree.
- Final source tree: `d00c95925c452f24a2ec8186acb5df80b2abd255`.

Native validation also builds matching driver runtime and launcher executables, verifies build IDs, checks all 294 deployed shader files (208 DXIL containers and 16 promoted-binding sidecars), and creates an Actions artifact with a ZIP checksum. No release or tag is created. The deployment check and all source hashes were reproduced locally using the exact pinned upstream tree.

### Launcher contract follow-up

Native validation of the previous tree `876151704816b1a49e1d1b4c45e6a9fb8bfb2f31` passed shader/runtime checks and runtime regression tests but stopped on a stale launcher test signature. Exercise both supported NVIDIA heap request values (1024 and 2048 MiB) in the no-vendor probe contract, without changing production code. Build and packaging remain pending.

The separate legacy 0.7.1 workflow reported 14 pager test failures; the 0.7.2 candidate did not previously run that suite. Add pager regression coverage to the 0.7.2 CI to establish whether the new base is affected. Do not infer physical-GPU performance from these tests.

## Pager validation follow-up

- The upstream native total pool and elastic budget remain the default. Legacy's lower-total-budget and pause-loan behavior is opt-in with `LARP_STREAM_TOTAL_CAP=1`; the two policies do not write the same budget concurrently. The separate category override `LARP_STREAM_CATEGORIES=scale` still scales proportionally; the default caps category targets without shrinking smaller categories.
- Shared pager tests now use one title fixture and one lock. The map entry points apply pause budget settlement and roll back failed loans; the test gate also covers the standalone pager policy tests. The added serial rerun is diagnostic only and never turns a failure into a pass.


## Issue #128 rendering regression follow-up

The tested candidate was `fb05ae0` (source tree `d5011951d97752988543c23e83c9fd362f10cd19`). The first-run RX 5700 XT log contains 165 coverage windows: zero recorded radiance/diffuse/depth-free passes, 36,000 skipped radiance and 36,001 skipped diffuse passes. All five ambient roles emitted failed-view validation warnings; RayMiss also reported a missing output UAV. The same log records 486 hitches, including 296 with no PSO compilation, and persistent memory pressure after traversal. These observations are separate: no claim is made that the ambient fix resolves stream/pager pressure.

- The ambient hook consumes described table entries. The 0.7.2 promoted binding planner may bypass those lists and the hook does not resolve the actual promoted GPU descriptors. Keep only the five ambient compute families on the existing unpromoted translation/cache variant. The same variant is selected for preparation, runtime, DXIL shedding and reload; this is an ABI compatibility fix, not a neutral lighting override. Other shaders retain the new planner.
- Restore the release 0.8.6 `34fb51b8a0312e82` temporal GI resolve replacement in the portable and wide layouts, removing its four promotion sidecars. The candidate log confirms that the promoted replacement was used. Regenerate the wide variant and verify it against the release source ledger. Ambient replacement application runs with promotions disabled, ensuring stale promoted packs cannot bypass the ABI guard. The other three promoted replacements remain untouched.
- Emulated mesh PSO rebuilding without promotions previously also set replacement fallback unconditionally. Keep compatible unpromoted replacements and preserve the original fallback state; if a driver rejects an actual replacement, the existing retry without replacement remains available. The selected DXIL, root signature and runtime stage metadata agree. This is a plausible contributor to geometry/material regressions, not a hardware-confirmed fix.
- Add shader cache policy, replacement ABI and lean PSO selection regression coverage to the native candidate CI. No unconditional GPU wait, reflection clear, shader skip, new configuration flag or release was added.

The first modified Windows-target check (with isolated native/SDK build stubs) and the exact source replay are static validation, not real GPU results. For physical validation compare the same daytime and nighttime save, water reflections, vehicle details and warm cache FPS; check that `radiance_recorded` and `diffuse_recorded` are no longer persistently zero. Keep 0.8.6 as the public release while this is tested.
