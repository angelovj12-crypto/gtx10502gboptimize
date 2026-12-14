# NoMesh candidate: redundant root recording elimination

Development-only follow-up to the pinned 0.7.2 integration. No changes to the 0.7.1 stability build, version number, compatibility defaults or shader output.

## Motivation

The historical 0.7.1 V100 audit measured 17.576 ms/frame of cumulative CPU mesh batch recording across threads and 5.55 + 3.61 + 1.33 ms GPU mesh compute, raster and preparation, respectively. These diagnostic-instrumented measurements are not frame times and are not measurements of the new candidate. See [the original audit](../tests/reports/vodka-070-v100/audit-8e010a6/REPORT.md).

## Changes

- Track the most recent preparation constants and input GPU address inside each PREP_FAST, PREP_COMPACT and compaction pipeline run. Skip only exactly redundant root writes. Always bind each output UAV and retain every dispatch.
- Independently elide identical mesh compute base-group and dummy map bindings only on consecutive draws using exactly the same root signature and PSO. Stage bindings, output UAVs and indirect signatures remain unchanged.
- In deferred stage binding resolution, avoid searching materialized descriptor tables for non-table user values.
- Report `prep_root_elided` and `extra_root_elided` per frame alongside existing mesh counters. At most two relaxed counter updates per nonempty flush; no new atomics per draw and no new configuration switches.

The cache never crosses a root/PSO change, batch or recording phase. ExecuteIndirect signatures contain only a dispatch or draw argument, never a root binding update. See Microsoft D3D12 [root signature semantics](https://learn.microsoft.com/en-us/windows/win32/direct3d12/using-a-root-signature) and [indirect drawing](https://learn.microsoft.com/en-us/windows/win32/direct3d12/indirect-drawing). Resource lifetimes, barriers, draw order, vertex coverage and shader translation are unchanged.

## Verification

| Check | Result |
| --- | --- |
| Pure Rust replay tests | 4 passed |
| Synthetic 128 prep records with four reset boundaries | 256 original constants/SRV writes, 24 optimized writes (16 constants, 8 SRVs); 232 elided (90.625%) |
| Windows-target GPU diagnostics and test-code type check | Passed using isolated SDK/native build stubs; not a linked Windows executable |
| Independent candidate regeneration | Exact tree `65070d9cf7ba9f37d5cd71a2b8f752b469ff3ee2`, all 1362 tracked file hashes verified |
| Windows WARP readback and debug layer test | Added to candidate CI; pending native execution |
| Actual V100/RDNA1 gameplay and performance | Pending |

The write count is benchmark-scenario-dependent and measures only two input root binding calls, not all recording work, GPU time or FPS. WARP exercises the real PREP_FAST shader and shared binding helper with changing source addresses/constants, validates 32 output records and expects 40 of 64 redundant input writes to be removed. Existing output UAV writes and dispatches are not removed. Native CI and real-card A/B testing remain mandatory before release.

For an A/B replay, materialize the original integration tree (previous candidate commit) and optimized tree, using the same driver, scene, resolution, shader cache state and diagnostic settings. Compare mesh CPU recording, GPU prepare/compute/raster zones, p50/p99 frame time, root elision counters and screenshots; disable diagnostic timers for ordinary FPS comparison. No performance gain or rendering fix is claimed before that comparison.
