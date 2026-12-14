# Vodka 0.7.1 NoMesh – V100 audit follow-up

Development only; no release. The starting point is the full integration at
bb816978 and the V100 report at b2c1e1b. Upstream remains pinned to 0585b408.
The original report and evidence remain unchanged.

## Interpret the V100 results correctly

The title FPS and Meter::intervals_line count title-frame presents, not
generated pictures. The FSR log records configuration and successful context
creation; the approximately 35 ms title interval does not prove FG failed.
The actual swap-chain path already calls benchmark::present_result separately
for native and generated presents. The follow-up logs those rates separately
at the existing periodic reporting point, including nonzero HRESULTs. These
are successful application presents, not necessarily physically displayed
frames. Use PresentMon independently for display cadence.

There were two audit-build sessions totaling about 42.6 minutes without a
reported device removal, plus a 20.8-minute separate 0.8.5 baseline. Neither
phone interaction nor free movement was verified. The comparison used the same
save but different cameras/draw counts; the 4.4% difference is not a controlled
regression measurement. The TAAU/FG-off versus FSR/FG-on memory difference is not
an isolated FG cost.

## Confirmed issues and changes

- The audit log refuses e4a9f58e3acfcf7b (decal resolve) because the replacement
  binding interface is absent; its draws are dropped. The 0.8.5 log uses this
  replacement successfully. The audit deployment contains 94 wide variants
  and five interfaces, whereas the integrated source has 95 narrow/wide variants per
  layout source set (95 narrow base and 95 wide), eight no-ray variants per
  heap layout, two Blackwell alternatives and six interfaces.
  Expected tree: 278 files, including 208 DXIL containers. The new verifier
  detects missing, extra or invalid containers and mismatched metadata; with
  --compiled it checks byte identity against the newly built pack. Build
  metadata copying checks contents as well as timestamps. Do not weaken shader
  translation admission to work around a missing interface.
- Windows and Linux packaging now preserve heap-2097152, no-ray and nested
  Blackwell variants. The launcher checks that bundled variants are present;
  its updater recognizes the corresponding safe directory layouts.
- The FSR upscaler already selects the library belonging to the context and
  validates dispatch dimensions in the full migration. Reconnect the previously
  unused FSR FG context/frame validation, before SDK creation and generation.
  No changes to the interpolation algorithm or requested frame multiplier.
- For #108/#124/#125 memory-pressure investigations, reclaim the current upload
  arena only after all its usage is retired, the existing idle grace has elapsed,
  and pressure is present. This is a specific retained allocation fix, not proof
  that texture streaming/descriptor pressure or long-run frame drops are solved.
- For #105 retirement investigations, report graphics/compute fence backlogs,
  unretired submission tags, zero backlog values, and the first queued
  retirement entry/fence snapshot on a device-removed fence value. Do not force
  async off or introduce a synchronization workaround after the reported PC lock.
- Incorporate the memory-lifecycle parser improvements from PR #126 / the
  vodka071-migration-dev branch and the staging/sessionwatch/FSR FG guard
  improvements from that branch (65a5265). Preserve per-session counters and
  parse [stderr] prefixes.

Upstream reports #1896, #1869, #1946, #1935 and #1905 cover similar streaming,
performance and FG symptoms, including newer GPUs. The pinned upstream head
has no newer code to merge at review time. AMD lighting, glass artifacts,
phone hangs, RDNA1 legacy barrier crashes and long-run degradation remain
unverified; no claim of a broad fix is made on the V100 evidence. No forced
wide heaps on AMD, global sync switches or lighting parameter changes.

## Retest

Rebuild a new source tree and deploy it into an empty independent directory.
Do not copy an older shader-replace folder or pipeline cache. Example:

```powershell
python tools/prepare-vodka070-full.py --vodka vodka-base --out vodka-071-followup --ledger followup.json
# Build in vodka-071-followup with the pinned SDK and the existing cargo build procedure.
python tools/verify-vodka071-deployment.py --source vodka-071-followup --deployment D:/path/to/deploy/shader-replace --compiled vodka-071-followup/target/shader-replace
$env:LARP_BENCH_CSV = "D:/path/to/logs/fsr-off.csv"
# Launch with FSR quality and frame_generation=off.
$env:LARP_BENCH_CSV = "D:/path/to/logs/fsr-2x.csv"
# Launch separately with the same FSR quality and frame_generation=2x, frame_generator=fsr.
```

Sample a stable 60-second interval after cold pipeline compilation. Match save,
camera, movement, output/render resolution, FPS cap, upscaler, and other
settings across runs. Subtract first from last cumulative
native_present_ok_total and generated_present_ok_total, divide by elapsed
seconds, and report both plus their sum and present_nonzero_total delta.
Use PresentMon to validate displayed FPS independently. With FG off generated
presents should be zero; with 2x a working generator should produce roughly
one generated present per native present in uninterrupted gameplay.
Capture the corresponding periodic application-present log lines.

Check that the decal refusal/dropped draws no longer occur. Use an open-world
save for phone and lighting (including turning camera past lights), document
character movement, and keep a separate long-run VRAM trace. Use the exact
same settings and scene for 0.8.5 if making a performance comparison.
No release until runtime tests and native CI validate the follow-up.
