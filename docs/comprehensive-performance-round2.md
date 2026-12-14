# Comprehensive performance work, round 2 — development only

Base: `perf-comprehensive-dev` at `c396cd640307436d146ef81a18fde85ba86f1edc`. First-round native Windows workflow [49309787612](https://github.com/cgz12345/vodka-legacy/actions/runs/49309787612) completed successfully (native and launcher jobs). No release, no default graphics quality reductions, no change to the NVIDIA 1/2 GiB driver request.

## Implemented

| Area | Change | Safety boundary |
|---|---|---|
| Mesh/indirect command recording | Inline up to four transition descriptors, inline up to 16 list-close transition inputs, visit only set bits of the four mesh slot masks. | Same D3D12 resource states, subresources, transition order, ownership and synchronization; larger batches spill to the allocator. No mesh draws skipped. |
| Upload planning | For up to 64 unsorted uploads, a stack sort proves disjoint destination intervals. Return sorted spans directly rather than running the overlap heap planner. | The original sort key, byte coverage and copy coalescing are retained; any overlap, zero length, overflow or larger unhandled batch falls back to the previous planner. The previous linear/interleaved shortcuts remain. |
| Pipeline cache persistence | Request a background metadata checkpoint at render-phase precompile completion as well as at startup drain. | Reuses the existing writer and atomic manifest publication. No foreground disk wait, no reduction in pipeline coverage or hold policy. |
| Long-session analysis | Explicit runtime build markers split log sessions even when the sampled minute increases; record GPU wait separately from frame time. | Does not infer leaks, GPU failure causes or same-scene frame-rate changes from different scenes. |
| GPU failure reporting | Log the returned device-removal reason before collecting the more expensive diagnostic context. | Does not alter timeout, fences, retirement, DRED or driver settings. |

### Synthetic CPU test

Five tests of the extracted real upload planner ran successfully (four regression tests, one measurement). Each case used 200,000 plans per trial, five trials per version, median, Linux optimized build, black-box input/output, a single destination, disjoint but out-of-order 16-byte ranges. Both planners emitted identical commands, including merging. This is not a Windows GPU game benchmark:

| Uploads/batch | Original planner ns | Candidate ns | Reduction |
|---|---:|---:|---:|
| 4 | 134.7 | 110.5 | 18% |
| 16 | 416.5 | 213.9 | 49% |
| 32 | 911.7 | 520.7 | 43% |
| 64 | 2550.3 | 1337.5 | 48% |

The ignored measurement is also registered in the generated GPU crate and can be run explicitly with `cargo test --release -p larp-gpu --lib synthetic_unordered_upload_planning -- --ignored --nocapture`. The runtime performance impact depends on the frequency of qualifying batches.

## Experimental portable descriptor layout — not enabled by default

Credit: [65tiankehan/larp-gtx10xx at 47d541b](https://github.com/65tiankehan/larp-gtx10xx/commit/47d541b), [fork notes](https://github.com/65tiankehan/larp-gtx10xx/blob/47d541b/docs/fork.md), [descriptor design](https://github.com/65tiankehan/larp-gtx10xx/blob/47d541b/docs/patches-05-descriptor-two-heaps.md). The independently implemented fixed compact profile is inspired by the peer's two reserve sizes, not a transplant of its arbitrary environment knobs or dual-heap experiments.

| Slot allocation | Normal portable | Compact portable |
|---|---:|---:|
| Physical shader-visible heap size | 1,000,000 | 1,000,000 |
| Title-addressable slots | 606,782 | 901,694 |
| Title null index | 606,782 | 901,694 |
| Raw heap view | 606,783 | 901,695 |
| Single slots | 131,072 | 32,768 |
| Staged slots | 262,144 | 65,536 |
| Last physical null index | 999,999 | 999,999 |

This adds 294,912 title slots (+48.6%) without increasing the physical heap. It does **not** add 1 GiB of VRAM, implement multiple bound heaps, or guarantee a higher FPS. The reserve reduction may result in more staging fallback or exhaustion on a busy scene. #135's requested title count is 1,245,184: even compact still cannot expose all of it; the missing addressable range would shrink from 638,402 to 343,490 on a portable heap. Current wide 2M profiles remain the default where supported.

Why a separate shader pack: original HLSL uses hardcoded portable indices 606782 and 606783 in addition to the formula in `view_heap_layout.hlsli`. Simply changing Rust reservations will silently misaddress resources. The generator rewrites those exact decimal tokens and the header's reservation formula; it recompiles the 95 base, 8 no-ray and 1 NVIDIA -Od shadow shaders using the ordinary profiles, copies the unchanged base binding metadata, and publishes only once all 104 DXIL files exist. The runtime checks matching file names, metadata, DXIL sizes and container digests of both packs against the generated marker; missing or stale packs fail startup when the experiment is requested. Wide variants are forbidden inside the compact pack. The shader cache hashes both heap clamps. Offline translation explicitly rejects the experimental flag.

Usage, only after building the verified generated source and deploying its normal replacements:

```powershell
python tools/build-compact-views.py --source vodka-integration --normal C:\test\dev\shader-replace --dxc C:\path\to\dxc.exe
$env:LARP_COMPACT_VIEWS = '1'
```

Launch the runtime normally, with `LARP_SHADER_REPLACE` unset or pointing to the **normal parent**. Use a separate warm cache/config for the experiment. Confirm the log explicitly states the compact mode and title limit 901694. To revert, remove the environment flag; do not copy compact DXIL over the normal pack. A new build/replacement set needs a newly generated compact pack, in a separate deployment.

Check staged-region-full fallback, dynamic slot pressure, dropped draws, VRAM, P99/true 1% low, and phone/lighting/traffic/reflections before accepting the profile. A V100 capable of the wide heap should retain that wider default; the profile is aimed at adapters confined to a 1M heap, notably old AMD and Pascal. Keep the experiment opt-in pending real GPU results.

## Issue evidence and other peer review

- [#134](https://github.com/cgz12345/vodka-legacy/issues/134): the peer's GTX 1060 14–24 FPS is useful evidence of playability but not same-resolution/quality or same-scene performance proof. Its dual-heaps 5a–5e probes crashed, including a heap created but not bound; do not enable them. The software BVH traversal is a different rendering path, not demonstrated to improve V100 or RX 5700 XT FPS. It requires separate correctness and GPU timing tests. The peer's pipeline-save idea is adapted to the existing asynchronous writer instead of adding synchronous disk I/O.
- VGLALALA's DCC/layout experiment at `098203d4` preserves SRV layout but its narrowed copy path requires known same-list layout and excludes alias/FG cases. Do not transplant this until reads, cross-list transitions, alias copies, FG and legacy barriers are proven. Loss of resources/incorrect lighting is not an acceptable performance gain.
- [#135](https://github.com/cgz12345/vodka-legacy/issues/135): the provided 0.8.6 log contains three runtime starts, not one continuous multi-hour sample. Final start 13:16:58 UTC, first fence-removal snapshot 13:43:19 UTC, reason reported 13:44:21 UTC. The value 18446744073709551615 is the D3D12 device-removal fence sentinel, not a completion/backlog value. The driver reported DXGI_ERROR_DEVICE_HUNG (0x887A0006). The last gameplay line reports 23.9 FPS, 41.9 ms frame, 6.2 ms preparing, 17 ms on GPU, 5999 draws and seven discarded indirect executions/frame.
- Final run minutes 6–10 versus 22–26 (warmup 2, five samples per window): median local memory 6793→6736 MiB, budget 7224→7267 MiB, process commit 18860→19272 MiB, alias pool 1392→1392 MiB, free layer heaps 305→428 MiB, graphics fence backlog 8→7, GPU wait 9.4→11.0 ms, FPS 21.6→23.3. Different gameplay scenes; this is not controlled performance data. There is no monotonic local-VRAM growth to an exceeded budget in these windows. Root cause of the device hang is unresolved. The last observed seven indirect executions are a counter for the published 0.8.6 build, not evidence that later guards are present or absent in this round.

## Validation and A/B

- Fresh full source replay and SHA-256 manifest verification are required for the final tree. Native CI adds real compact shader compilation, runtime pack loading, layout invariant and upload regression tests.
- Local Python regressions: compact generator 2 passed, memory session analyzer 7 passed. Upload planner 5 passed, including synthetic measurement. Windows-target Rust normal/diagnostics source checks in Linux use native build-script placeholders rather than Windows linking; real GPU timings are not measured here.
- Compare current round, round one and 0.8.5/0.8.6 on identical 1280×720 FSR Quality, same window size, same save and fixed camera, explicit FG off/2x, truly completed pipelines, verified 1/2 GiB request/readback, separate physical GPU and driver version. Repeat at least three 120 s windows and a 30-minute soak. First test default against default; then compact versus normal **only on 1M-limited hardware** with all other switches fixed. Keep `LARP_BENCH_CSV` on, CPU/card timers off for clean scores; collect separate paired `LARP_BENCH_CPU=1` / `LARP_CARD_TIMES=1` profiles. Keep screenshots and dropped-draw counts. No released version, no issue reply, no claim of FPS gains before measurements.
