# Comprehensive performance work — development only

Base: `a9572b16e7f4b8dddc21781d0cb12a933dd32258`, the Windows/V100 audit of `87e9b22`. Generated source baseline `99cdafbab43f93664d375afc47ec4962086c29c9`. This work does not change the published 0.8.6 release, render resolution, default quality, shader replacement files, NoMesh compatibility switches, AMD floating-point policy, indirect bounds, resource lifetime rules, queue depth, or the NVIDIA 1/2 GiB selector.

## Why

The V100 audit retained nearly identical average native FPS, but its reported "1% low" was the inverse of p99 rather than the mean FPS-equivalent of the slowest 1% of native frame intervals. Reanalysis of the existing raw 120-second tails with the new tool (no new GPU runs):

| Version | FG | Native application presents/s | p99, ms (nearest rank) | True 1% low FPS | Mesh CPU ms/s |
|---|---|---:|---:|---:|---:|
| published 0.8.5 | off | 28.12 | 41.43 | 17.53 | 328.46 |
| published 0.8.6 | off | 28.04 | 40.30 | 9.08 | 324.19 |
| 87e9b22 | off | 28.48 | 42.28 | 17.67 | 422.84 |
| 87e9b22 rerun | off | 28.48 | 41.94 | 20.15 | 421.82 |
| published 0.8.5 | 2x | 27.53 | 42.65 | 20.82 | 150.14 |
| published 0.8.6 | 2x | 27.53 | 42.06 | 18.89 | 150.62 |
| 87e9b22 | 2x | 27.62 | 42.15 | 21.04 | 149.79 |

Large tail spikes in a scored interval may include streaming/compilation; do not remove them retrospectively or infer a definite source regression without matching replay windows. The earlier audit lacks a driver readback for 1/2 GiB and some runs lack explicit zero pending pipelines throughout the sample. Treat these as directional baselines, not a definitive three-version controlled benchmark. CPU timers are inclusive and overlap across threads. They do not establish a GPU bottleneck.

## Implementation in this patch

| Area | Change | Preserved invariant |
|---|---|---|
| Mesh recording | Determine direct/indirect, indexed/legacy compact eligibility and needed prep once with 64-slot masks instead of recomputing compact bounds in every phase; test reference equivalence. | Same slot uniqueness, original order, cap/eligibility, all six compute/graphics paths and their barriers. |
| Mesh recording | Record transition descriptors directly in an uninitialized, bounded stack buffer, reuse it between phases and issue the same ResourceBarrier calls; remove initialized intermediate Option arrays and second pass. | Borrowed resources outlive the batch; no AddRef/Release churn; no skipped required transitions. |
| Mesh recording / descriptor heaps | Bind at most two shader-visible heaps using the same stack-array approach as the normal draw path; retain both objects as before. Pipeline and root holds share one deferred lock for each pair. | Same root/PSO identity, object lifetime until reset, heap order. |
| Cross-queue submission | Publish per-queue atomic copy-ready watermark only after completed-fence check or successfully enqueued Wait, under the original lock. Avoid lock for already-covered values. | Signal first; no wait is omitted unless fence completion or prior wait was established. Device-removal-aware query remains. |
| Flight planning | Return early when the signalled value cannot exceed the floor; store up to eight flights inline, spill for longer queues. | Same ordered flight/touch list; no run or unknown touch discarded. |
| Shader interning | 32 shards keyed by full BLAKE3 hash; aggregate single global trim limit across shards; drop evictions outside locks. | Same hash identity and cache-only eligibility, counts, unchanged shader translations. |
| Shadow snapshots | Allocate a new buffer only after releasing the snapshot pool lock. | Same size policy, pool limits and snapshot bytes. |
| Layout ranges | Inline four ranges, spill for large split-resource layouts. | Same exact state and subresource order. |
| List recycle | Advance a cursor through sorted executed indices; unordered fallback; handle duplicate indices and missing indices. | Only genuine executed entries recycled, original fences and ownership. |
| Profiling | Shard CPU phase atomic counters by thread and suppress CSV-only draw-counter increments when capture not requested; preserve present logs. Add explicit per-frame accumulated prepare, pre-prepare, submission wait, Present, FG, thin, Reflex, pacer, heapfeed, PSO timings only in CPU profile mode. | Existing columns unchanged; new fields blank when disabled. The wait counter includes CPU-side submission/landing time and is not GPU execution time. |
| Scoring | `tools/perf-compare.py` computes proper 1% low, nearest-rank percentiles, independent native/generated successful app present counts, elapsed-matched CPU deltas per native present and per second, VRAM, quarter drift, and optional GPU phase summaries. | No silent removal of hitches; reject mixed windows unless explicitly selected, counter resets and unavailable tail windows. |

These are source-level reductions in work, not measured FPS improvements. The largest known GPU-side hypothesis (AMD fast-float default change) is not silently enabled. The new per-frame counters are useful for distinguishing CPU preparation, frame pacing and GPU/landing wait, not for summing as exclusive stage times.

## Peer research and attribution

Full [inventory](comprehensive-performance-inventory.md) contains 92 candidate labels and current inspected revisions. Focused source-diff findings:

- [Dipuuu111/VIctory-NVIDIA-Lite, a4184643](https://github.com/Dipuuu111/VIctory-NVIDIA-Lite/commit/a4184643): copy-ready watermark, stack-backed flights, grouped pipeline holds, texture-layout snapshot, shader-cache sharding. Independently adapted to Vodka's own locks, DeviceRemoved handling, SmallVec, full-hash identity and bounded reclaim. [295419a7](https://github.com/Dipuuu111/VIctory-NVIDIA-Lite/commit/295419a7): buffer allocation outside lock adopted; AVX2 diff, BC-pack bounded history and fence fast path already have analogous implementations, retained. [3a3501c8](https://github.com/Dipuuu111/VIctory-NVIDIA-Lite/commit/3a3501c8): adaptive pools worth a 4/6/8 GiB experiment; existing adaptive texture pools are 32/64/128 MiB, not blindly replaced with 8 MiB allocations.
- [VGLALALA/vodka-rdna, 098203d4](https://github.com/VGLALALA/vodka-rdna/commit/098203d4): preserve DCC/HTILE on SRV layouts could materially reduce AMD bandwidth, but requires identical resource-state, decompression and RDNA1/GCN checks. Their off-lock retired-slab destruction is not directly adopted: retaining an otherwise fully free heap during new allocation can cause peak pressure/accounting mismatch. [ff63505b](https://github.com/VGLALALA/vodka-rdna/commit/ff63505b): sharded texture workers, longer staging retention; first establish nonoverlapping ownership and queue ordering in our reader, avoid blanket 60-second retention.
- [lucasamaralg4/aura-gtx-1660-ti, e64088bb](https://github.com/lucasamaralg4/aura-gtx-1660-ti/commit/e64088bb): heapfeed aggregation, but our existing range clipping, cross-shard chronological merge, gap budget, bounded scratch and fallback are more complete. Do not enlarge the 2048-byte gap or suppress upload measurements without proving destination safety.
- [RicerBoy/DropItLikeItsHot, b01eee1d](https://github.com/RicerBoy/DropItLikeItsHot/commit/b01eee1d): comparable pieces sharing flags/dispatches already implemented in `CardCompares`, root signatures already interned using structural keys in `pipeline/host.rs`; stack descriptor-heap arrays now used in mesh path too. Their zero-work skip is optional and may bypass title/state/query side effects; not enabled. Do not duplicate existing mechanisms.
- [Lanza17/VIctory-GTX1060-ES, 797cf065](https://github.com/Lanza17/VIctory-GTX1060-ES/commit/797cf065): sharded texture reads and memory/queue tuning warrant later isolated tests. Shadow skips, quality changes and longer arena residency not comparable to unchanged-quality targets. Existing selective compute prewarm/history mechanism retained.
- [JustNowaa/JustCity, 448a2a8c](https://github.com/JustNowaa/JustCity/commit/448a2a8c): hot-first streamed pages and quality presets. No potato default or aggressive resource discard: verify fidelity and actual residency first.
- [m0rsec/vodka-amd](https://github.com/m0rsec/vodka-amd): now shares pinned Vodka 0.7.1; upstream AMD/Wine shader-specific behavior and reflection-history controls need separate hardware comparisons. [LarpCity Neo](https://github.com/larpcity/larpcity-neo) uses a different architecture; correctness-oriented descriptor staging/command tracking are leads, not direct source patches.
- Earlier audit's [Old Wolf RX580 mesh-as-vertex](https://github.com/bymsec/victory-rx580/commit/84b3f22a89535d6eab09f2cdc632f886029e07a2) shares our minimal Mesh fast/recompute principle; do not assume the same eligibility or default. Existing AVX2, cold/warm shader cache, pressure/trim, copy slabs, command lists, per-hardware fallback, and async residency work are retained. More detailed dispositions are in [peer-integration-audit.md](peer-integration-audit.md).

## Validation and next experiments (not release gates passed yet)

1. Generate/verify exact source tree using `tools/prepare-vodka070-full.py`. The Windows workflow checks runtime and diagnostics/replay code, shader tests and debug-layer GPU tests, including Mesh E2E and ambient/sparse regressions. No game binaries or pipeline caches belong in the repository.
2. Build baseline a9572b1 and this branch with identical release flags (fat LTO, CGU=1, target-cpu=x86-64-v3), runtime, SDK, launcher and shader policy. Use separate deployment/cache directories. Verify driver profile readback 1 GiB, fixed output/client resolution and internal scale, actual save/camera, quality, frame cap, same adapter/driver clocks, debug layer/DRED off for scoring; debug-layer tests separate. Let pipelines precompile and record explicit `compiling=0 waiting=0` throughout scoring.
3. Each configuration: at least two 120-second idle and traversal samples, plus one 15–30 minute gameplay soak. Alternate version order. Score FG off and 2x separately with `LARP_BENCH_CSV=<fresh absolute path>` and `LARP_BENCH_CPU=0`, `LARP_CARD_TIMES=0`. Run a separate CPU/GPU profile with `LARP_BENCH_CPU=1`, `LARP_CARD_TIMES=1`; optionally a separate fence-wait diagnostic. Same scene and duration, ensure no background CPU builds.
4. `python tools/perf-compare.py baseline.csv candidate.csv --start 180 --end 300` (use actual confirmed timestamps, not 180 automatically). Tail selection only when the whole tail is verified gameplay; note CSV frame intervals are title cadence, counters are successful application presents, not display/compositor FPS. GPU phase rows are weighted reported windows; inclusive sums cannot be exclusive percentages.
5. Rank hardware targets: V100 16 GB, Pascal 6/8/11 GB, Polaris RX 580 4/8 GB, Vega/VII, RDNA1 RX 5700 XT, Turing 4/6 GB. Test at least a low VRAM and an appropriate VRAM budget. Score CPU prep, GPU/card phases, Mesh record/calls, descriptor pass, upload, VRAM/shared, uneven frametimes and soak drift alongside dropped indirect count and screenshots, including phone, reflection, lighting, particles, traffic and moving camera.
6. Only after safe baseline passes: one existing switch per experiment on developer-controlled hardware, starting with root delta, indexed/compact Mesh variants and scoped barriers; A/B actual workload versus default, inspect DRED and geometry/lighting; separate cache for AMD fast-float and other shader changes. Deep texture sharding and compressed-layout retention require focused ordering/aliasing tests before changing defaults. Do not skip shadows, indirect work, texture detail, ray/lighting effects or lower render resolution in equivalence scoring.

Proceed with safe verified changes first. Reject changes with reproducible stutter, visual regressions, crashes or increased low-memory pressure; do not infer FPS from synthetic CPU measurements or claim release-ready.

### Local validation record

- Fresh replay and SHA-256 source verification: 1228 tracked files, tree `581e5ec11b0a403d183a7777c8e4283224f40729`.
- Four extracted pure Rust logic tests passed (mesh batch selection, sorted and unordered recycle membership, shader shard distribution, CPU cumulative counters). The original test functions are registered in the Windows workflow.
- Two Python scoring tests passed; historical raw CSVs were re-scored. No new GPU performance or stability result is claimed.
- Native Windows runtime build and real GPU validation are pending; Linux cross-check without the Windows SDK/MASM is not a native build.

### Follow-up source review and cross-check

- [Old Wolf v0.3.5](https://github.com/bymsec/victory-rx580/commit/533901a4adc77b69e80072069e4e6e82f380f445): its bounded BC-pack scratch and two-level XMA lookup are already in our baseline (`larp-formats/src/bcpack.rs`, `xma.rs`), as is asynchronous Opus work (`larp-hle/src/modules/apu.rs`). Its 50 ms live PSO wait can discard compute/screen work; retain our lasting-work safeguards and target successful prewarming instead. Its reported iGPU improvements use a different quality and residency profile, not an unchanged-quality FPS comparison.
- [VIctory-LITE, 7b26ecba](https://github.com/vix0e0e/VIctory-LITE/commit/7b26ecba): experimental GPU_UPLOAD write-combined shadow backing bypasses upload/compare but explicitly allows GPU writes to be lost on a later page refresh. Our direct heapfeed and buffer-object GPU_UPLOAD capabilities already exist; a general replacement of dual shadows is unsafe without proving ownership and actual heap support. Retain off-by-default experiments, particularly on older hardware.
- Windows-target Rust type-check of `larp-gpu --tests` passed both normal and diagnostics/replay configurations in a separate Linux validation tree, using build-script placeholders for native binaries and the pure-Rust BLAKE3 feature. This checks Rust/Windows API types, not actual shader compilation, linking, or GPU execution. Native workflow started for code commit `b220336467a46104effb25b5ac707a1f0474a337`.
