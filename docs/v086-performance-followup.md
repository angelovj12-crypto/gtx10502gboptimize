# v0.8.6 development follow-up: profile selector and performance

Development only. Published 0.8.6 is unchanged.

## Profile

- Settings → Game → Paths & Driver Profile → NVIDIA shader heap request: 1 GiB (default), 2 GiB.
- Old launcher JSON without the new option defaults to 1024 MiB. Both values round-trip; other values are rejected. The saved selection is passed explicitly to normal Apply, elevated Apply, PC Setup check/fix, and the runtime environment for Play. A saved choice is not overridden by an inherited environment variable.
- Existing standalone NVAPI profiles are retained unless explicitly changed, except missing/512 MiB requests, which default to 1 GiB. The DWORD must read back exactly as requested; this is virtual address-space configuration, not physical VRAM reservation. A declined UAC is not success. Restart after changing it.

## Performance evidence and changes

User reports [#132](https://github.com/cgz12345/vodka-legacy/issues/132) (RX 5700 XT) and [#130](https://github.com/cgz12345/vodka-legacy/issues/130) (GTX 1080 Ti) describe a regression relative to 0.8.5. The former's grouped samples suggest a fixed frame-time increase of roughly 4–5 ms; draw bins are not identical camera captures and thus cannot establish causality. Previous V100 tests of bdc32c0 were not tests of the final 0.8.6 release.

Source comparison between 0.8.5 and 0.8.6 identifies additional copy-to-tile ordering to protect resource state, an earlier texture compaction threshold, different AMD floating-point optimization defaults, some restored indirect executions, and new graphics/compute command-list isolation. Those alter actual workloads. Do not disable tile ordering or legacy barriers, re-drop indirect executions, or force fast floating point globally just to increase FPS.

Changes in this follow-up:

- Earlier proactive compaction can call allocator heap-statistics queries every frame after passing the placement threshold. If a scan finds no worthwhile fragmentation or no eligible sparse heaps/free space, retry at most four frames later. Above the actual target policy remains as before (the existing strict `used > target` pressure check); the `always` diagnostic also bypasses the cooldown. Successful scans, trimming, actual moves and revalidation are unchanged.
- Build the sparse-heap rank lookup before locking streamed texture handles, using the original first rank for duplicate heap IDs; avoid a linear scan across up to 64 candidate heaps for every kept/shown texture. Existing alias membership, settled fences, and compaction caps stay intact.
- Iterate closed title lists without allocating a temporary vector for each list; keep up to four host-list pointers inline per list in the split planner. Preserve ordering, repeated lists and null handling.
- Avoid repeated linear executed-list membership searches on sorted recycling batches; retain fallback for unordered batches. No change to recycling ownership or fences.
- Avoid an unnecessary device-removal query when the descriptor pass has no slots to remake and avoid clearing close-trace storage when tracing is disabled.
- Wire the previously unused submission/copyback/upload CPU zones and add `sendprep_plan`, `list_recycle`, `mip_maintenance`, `heap_pick_pass`, and `tile_order_submit`. These are opt-in (`LARP_BENCH_CSV`, `LARP_BENCH_CPU=1`); values are cumulative inclusive CPU durations and counts, not GPU durations or mutually exclusive percentages. `LARP_CARD_TIMES=1` records GPU phase summaries separately.

The source changes remove unnecessary CPU work; their FPS benefit and the cause of the reported fixed GPU frame-time regression remain unverified. AMD's changed shader pass mask is a specific GPU-side hypothesis; `LARP_AMD_FAST_FP=1` is an existing separate diagnostic, not a default change or a proven correctness-safe fix.

## Local test (V100)

1. Pull the development branch. Rebuild the complete pinned tree using `tools/prepare-vodka070-full.py` and verify the ledger via `tools/verify-vodka071-source.py --source vodka-integration --ledger full071.json --expected-tree 99cdafbab43f93664d375afc47ec4962086c29c9`. Build runtime and launcher; deploy the matching shader replacement folder and runtime libraries in a new directory. No release.
2. Check a clean launcher config starts at 1 GiB; Apply and confirm log/DRS readback key 0x001ABC0F is 0x40000000. Select 2 GiB, restart launcher, verify saved value and Apply → 0x80000000. Play must preserve it. Switch back to 1 GiB, repeat. Check an existing config missing the field, cancel UAC and ensure no false success. Do not apply profiles while the game is running.
3. Compare published 0.8.5, published 0.8.6 and new development build with 1 GiB on all three (explicitly apply externally for older packages), same driver, save, idle player/camera, fixed 1280×720 **client and render output**, same internal render scale, FSR Quality, high enough identical frame cap, FG off, debug layer/DRED off. Independent warm caches; ensure `compiling=0 waiting=0`. Record at least 120 s each, preferably two repetitions per version. Repeat FG 2x separately; verify actual native/generated successful presents and the setting rather than window-title FPS.
4. For each scored run, use a fresh absolute path as `LARP_BENCH_CSV`. Compare native FPS, median/p95/p99 native frame time, true 1% low (1000 / mean slowest 1% native frame times in ms), VRAM, draws, dropped indirect counts, lighting, phone and geometry. Successful present counts are application presents, not compositor output. Do not compare nonidentical scenes or shader-compilation intervals as steady performance.
5. Separate profile runs use `LARP_BENCH_CPU=1` plus `LARP_CARD_TIMES=1` with new CSV paths. Also set `LARP_LOG_FENCE_WAITS=1` for a distinct profiling run if needed. Save CSV + CPU/GPU phases + full log; use elapsed time matched phase deltas and native frames. Do not conflate inclusive/summed CPU durations with wall-clock or GPU time, and do not substitute frame time minus CPU prepare time for measured GPU wait.
6. RX 5700 XT community follow-up, if available: repeat exact scene with default shader mask and separate `LARP_AMD_FAST_FP=1` warm profile; monitor lighting/phone/driver faults. This is a shader-changing experiment that requires a separate cache. A V100 test cannot establish this AMD-specific result.

Do not publish before reviewing these results.
