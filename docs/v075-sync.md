# Vodka 0.7.5 synchronization candidate

This independent branch is based on Legacy candidate `a6bac01` and stock Vodka `926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf` (0.7.5, 21 commits since 0.7.2). It does not advance `perf-comprehensive-dev` or the public release branch. The integrated source tree is `861589d6715d2fd7afb4ef7092015aafe98a5cee`, with 1367 tracked files.

## Synchronized

- 0.7.3/0.7.4/0.7.5 upstream launcher features, including Japanese, Auto subrender workers (retains the Legacy explicit async-compute preference), Rain Fix controls, Reflex 2 Frame Warp runtime installation, DLSS 5 runtime choices and localized status.
- Stock NVIDIA sun-tile unpromoted compute guard, runtime shader replacement binding/digest validation adapted to the three still-promoted Legacy shaders, and the Issue #128 ambient binding and unpromoted GI replacement fix.
- Fast BCPack 0.2.0 with the upstream exact decoder-parity guards, XMA/audio updates, DirectStorage scheduling, detile scratch pools, opt-in detile wave batching, mip background maintenance, sharded heap pools and descriptor change tracking, RAM telemetry, core-aware subrender scheduling, input, DXGI and settings fixes.
- Existing NoMesh mesh emulation (including replacement retention), Legacy barriers, cross-queue safety, HD/SD and wide/no-ray variants, pager pause-loan policy, graphics PSO compatibility, old launcher NVIDIA heap requests and independent updater restrictions are retained.

## Deliberate exceptions and risks

The follow-up core integration adds the upstream pager's arena publication, warm committed-block pool and off-lock bounded reclaim/retry while retaining Legacy category budgets, streaming-pause loans and refusal rollback. The upstream command-list recording ownership/pinning and thin direct translation now retain Legacy mesh batch ordering, indirect-emulation fallback and HUD-less cleanup. The new submission snapshot/card planner preserves Legacy indexed writes and its cross-queue synchronization. The promoted-stage cache, per-stage epoch checking, typed raw views and target-specific retirement invalidation are integrated; the cache is not used when mesh emulation binds a stage with different title and host root domains. The scoped texture/barrier experiment remains opt-in and is disabled on Legacy barriers; the upstream rain constant-buffer copy barriers run only with enhanced barrier support, while the existing explicit legacy transitions and UAV ordering are retained. Detile batching still respects ordering and remains opt-in.

The upstream auto-repair of stock shader sidecars and stock pack digest remain deliberately excluded, since Legacy has different compiled replacements and deliberately deletes four ambient promotion sidecars. Upstream stock cache snapshot tests are replaced by the Legacy VSH6 contract test plus pinned source and deployment checks. The upstream release claims of zero shader rebuild are not applicable to this fork. New architecture and GPU-dependent behavior require actual Windows/GPU regression testing before release.

## Validation

- Both integration patch SHA-256 digests and source tree replay from stock 0.7.5; all 1367 files checked against ledger.
- Windows-target Rust type checks for the app, GPU, HLE, game and tests with diagnostics/replay passed in an isolated cross-check that stubs native SDK, DXC, Opus, libdeflate and allocator build/link steps. This is not a complete Windows build.
- Linux x86-64 format library: 96 tests passed, 2 ignored by upstream.
- Launcher frontend: 167 tests passed and TypeScript check succeeded.
- First-pass native Windows CI passed shader, runtime type checks and runtime regression tests; the follow-up runs a separate gate including pager, barriers, thin recording, promoted stage cache, card planning and legacy copy tests. Native Windows CI is required for the follow-up shader compilation/runtime tests, launcher backend and package; actual GPU testing is still required. No release or tag is created.

## Reproduce

```powershell
git clone --branch vodka-075-sync https://github.com/cgz12345/vodka-legacy.git
cd vodka-legacy
git init vodka-base
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git 926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf:refs/heads/vodka075
python tools/prepare-vodka075.py --vodka vodka-base --out vodka-candidate --ledger candidate075.json
python tools/verify-vodka071-source.py --source vodka-candidate --ledger candidate075.json --expected-tree 861589d6715d2fd7afb4ef7092015aafe98a5cee
```

Compare against the validated 0.7.2 Legacy candidate `a6bac01` before switching hardware testing over. In particular, check the Issue #128 day/night and vehicle geometry, shader-cache warm and cold behavior, long driving, pressure and frame-time pacing. The branch contains source integration and a CI gate, not a tested public build.
