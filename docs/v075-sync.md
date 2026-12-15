# Vodka 0.7.5 synchronization candidate

This independent branch is based on Legacy candidate `a6bac01` and stock Vodka `926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf` (0.7.5, 21 commits since 0.7.2). It does not advance `perf-comprehensive-dev` or the public release branch. The integrated source tree is `3c6343dbd3201cce9c3aa887fb53ac9f55be388b`, with 1367 tracked files.

## Synchronized

- 0.7.3/0.7.4/0.7.5 upstream launcher features, including Japanese, Auto subrender workers (retains the Legacy explicit async-compute preference), Rain Fix controls, Reflex 2 Frame Warp runtime installation, DLSS 5 runtime choices and localized status.
- Stock NVIDIA sun-tile unpromoted compute guard, runtime shader replacement binding/digest validation adapted to the three still-promoted Legacy shaders, and the Issue #128 ambient binding and unpromoted GI replacement fix.
- Fast BCPack 0.2.0 with the upstream exact decoder-parity guards, XMA/audio updates, DirectStorage scheduling, detile scratch pools, opt-in detile wave batching, mip background maintenance, sharded heap pools and descriptor change tracking, RAM telemetry, core-aware subrender scheduling, input, DXGI and settings fixes.
- Existing NoMesh mesh emulation (including replacement retention), Legacy barriers, cross-queue safety, HD/SD and wide/no-ray variants, pager pause-loan policy, graphics PSO compatibility, old launcher NVIDIA heap requests and independent updater restrictions are retained.

## Deliberate exceptions and risks

The upstream lock-free command-list recording architecture, full host/draw promoted binding cache rewrite, new pager arena lifecycle, enhanced-only scoped barrier and promoted-weather buffer-copy changes are not wholesale ported. These overlap deeply with Legacy mesh emulation, fence/order/lifetime and old-adapter compatibility; their remaining work needs separate incremental integration and real GPU regression testing. The new Rain Fix setting is present, but the upstream promoted-rain GPU barrier fix is not claimed. The normal detile path retains old ordering and the new batched path remains opt-in. The upstream auto-repair of stock shader sidecars and stock pack digest are deliberately not used, since Legacy has different compiled replacements and deliberately deletes four ambient promotion sidecars. Upstream VSH5/stock pack snapshot tests are replaced by the Legacy VSH6 contract test plus pinned source and deployment checks. The upstream release claims of zero shader rebuild are not applicable to this fork.

## Validation

- Exact patch SHA-256 and source tree replay from stock 0.7.5; all 1367 files checked against ledger.
- Windows-target Rust type checks for the app, GPU, HLE, game and tests with diagnostics/replay passed in an isolated cross-check that stubs native SDK, DXC, Opus, libdeflate and allocator build/link steps. This is not a complete Windows build.
- Linux x86-64 format library: 96 tests passed, 2 ignored by upstream.
- Launcher frontend: 167 tests passed and TypeScript check succeeded.
- Native Windows CI is required for shader compilation, Windows runtime tests, launcher backend, package and real hardware. No release or tag is created.

## Reproduce

```powershell
git clone --branch vodka-075-sync https://github.com/cgz12345/vodka-legacy.git
cd vodka-legacy
git init vodka-base
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git 926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf:refs/heads/vodka075
python tools/prepare-vodka075.py --vodka vodka-base --out vodka-candidate --ledger candidate075.json
python tools/verify-vodka071-source.py --source vodka-candidate --ledger candidate075.json --expected-tree 3c6343dbd3201cce9c3aa887fb53ac9f55be388b
```

Compare against the validated 0.7.2 Legacy candidate `a6bac01` before switching hardware testing over. In particular, check the Issue #128 day/night and vehicle geometry, shader-cache warm and cold behavior, long driving, pressure and frame-time pacing. The branch contains source integration and a CI gate, not a tested public build.
