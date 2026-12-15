# Vodka 0.7.5 synchronization candidate

This independent branch is based on Legacy candidate `a6bac01` and stock Vodka `926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf` (0.7.5, 21 commits since 0.7.2). It does not advance `perf-comprehensive-dev` or the public release branch. The core integration tree is `861589d6715d2fd7afb4ef7092015aafe98a5cee` (1367 files). The community follow-up tree is `61047aef1eb4e3206f2894edab2e2f0ea10e7c72` (1368 files).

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
git clone --branch vodka-dev https://github.com/cgz12345/vodka-legacy.git
cd vodka-legacy
git init vodka-base
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git 926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf:refs/heads/vodka075
python tools/prepare-vodka075.py --vodka vodka-base --out vodka-candidate --ledger candidate075.json
python tools/verify-vodka071-source.py --source vodka-candidate --ledger candidate075.json --expected-tree 61047aef1eb4e3206f2894edab2e2f0ea10e7c72
```

Compare against the validated 0.7.2 Legacy candidate `a6bac01` before switching hardware testing over. In particular, check the Issue #128 day/night and vehicle geometry, shader-cache warm and cold behavior, long driving, pressure and frame-time pacing. The branch contains source integration and a CI gate, not a tested public build.

## Community contribution follow-up

Credit: [@65tiankehan](https://github.com/65tiankehan), [larp-gtx10xx source and documented measurements at 47d541b](https://github.com/65tiankehan/larp-gtx10xx/blob/47d541b639d08ba740ecf2a35d1fb1156bb87a67/docs/fork.md), GPL-3.0-or-later.

- [Warm manifest checkpoint (477d4fe)](https://github.com/65tiankehan/larp-gtx10xx/commit/477d4fe): keep Legacy's existing asynchronous startup and render-phase checkpoint; incorporate explicit disk-cache-disabled and missing-host messages. This avoids adding synchronous I/O.
- [Descriptor reservations (d7c6288)](https://github.com/65tiankehan/larp-gtx10xx/commit/d7c6288): the fixed experimental 1M-slot compact profile already enlarges title capacity from 606,782 to 901,694 slots; preserve separate matching shader packs. It remains opt-in; no arbitrary reservation values or heap-limit override.
- [Descriptor table demand (f40fe1c)](https://github.com/65tiankehan/larp-gtx10xx/commit/f40fe1c): adapt the peer's counters to the shared direct/thin state application point. Set `LARP_DESC_STATS=1` for a diagnostic run; normal frame reports log interval request counts, same-slot repeats without a refill, and distinct title base handles. The set is bounded to 65,536 distinct handles; `truncated=true` means a lower bound, not a precise working-set size. No raw addresses are written and the diagnostic does not change cache identity, heap layout, or bindings. Turn it off for performance benchmarks.
- Software BVH traversal (3e0212b) is not enabled: bypassing all recognized ray sites on the newer architecture can change non-RT replacement/AS behavior. Dual heaps (5a–5e) crashed on the peer’s actual GTX 1060. The paging dry run is not actual paging; these experimental paths are not merged.

The peer follow-up contains no shader source edits and changes neither default rendering nor heap reservations. Rebuilding the executable can change the existing warm-manifest executable identity. Its new Rust tests and the compact generator are included in native CI. Actual GPU validation is still required.
