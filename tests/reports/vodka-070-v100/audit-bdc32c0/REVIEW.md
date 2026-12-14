# Independent review of the V100 benchmark

The original report and all evidence are preserved. Review of the raw CSVs,
launcher logs and pinned source identifies a build-provenance problem and
several measurement corrections. Do not use these runs as a release gate.

## Provenance

The reported preparation failure occurred before the pinned tree could be
checked. The manual fallback ran git apply inside a generated directory
nested under the enclosing NoMesh repository. Git can silently skip all
paths outside its current repository prefix: a local fixture reproduced
exit 0, "Skipped patch", and unchanged file contents for both --check and
apply. An independent Git root applied the same fixture properly.

All three candidate logs omit the new application-present rate log,
unretired submission tags and both queue fence backlog figures. Those are
expected from the follow-up source. The original report's expected tree
value is also mistyped. The actual pinned follow-up tree is
97a903488bf71076bc684dd5f6edd236c8bafddd.
The executable hash changed, and the complete shader pack loaded (95 wide,
6 interfaces, 208 DXIL), including the previously rejected decal shader.
These facts do not authenticate the runtime source patch. Treat the
candidate runtime as **not yet independently verified as bdc32c0**.

The preparation scripts now construct the exact pre-backport base without
applying then reversing the final two patches. The existing base, full and
follow-up tree checks remain unchanged. The regenerated final tree matched
the pinned hash locally. The ledger now contains SHA-256 of each tracked
source file; verify it before compilation and after compilation if needed.
No runtime source changes are made by this replay correction.

## Raw benchmark recalculation

120-second tail, per-title-present frame intervals. The original 1% low was
the reciprocal of P99, not the reciprocal of the mean of the slowest 1%
of frames. Using the latter definition (round up the sample count):

| Run | Native FPS | Generated presents/s | Successful application presents/s | P99 ms | Slowest 1% mean FPS |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.8.5 FG off | 28.63 | 0.00 | 28.63 | 38.058 | 25.69 |
| Candidate FG off | 29.11 | 0.00 | 29.11 | 37.088 | 26.23 |
| 0.8.5 FG on | 27.54 | 27.54 | 55.07 | 37.408 | 17.32 |
| Candidate FG on | 28.12 | 28.12 | 56.24 | 36.839 | 26.55 |
| Candidate FG on repeat | 27.95 | 27.95 | 55.89 | 37.024 | 26.87 |

All five windows report zero nonzero Present results. The low 0.8.5 FG-on
worst-1% result includes a 716.643 ms outlier. Application presents are not
the same as monitor-visible refreshes; external PresentMon measurement is
still needed for delivered cadence. FG 2x is nevertheless working at the
application-present level, and no meaningful average FPS loss was measured
in this particular candidate deployment. No attribution to the intended
patch until provenance is verified.

## Remaining diagnostics

- Both builds explicitly log mesh_emulation=true and runtime mesh buffer
  setup. Zero optional counters do not mean mesh emulation is disabled.
- The source increments dropped_draws_total when an indirect execution fails.
  The reports show seven failed indirect executions per title frame in
  both versions, including signatures of kind 2 and kind 10. These are
  real dropped operations, not proof of a geometry regression or of zero
  draw loss. Investigate their actual refusal reasons; do not bypass guards.
- Frame time minus CPU preparation is not GPU time or GPU wait. The logs
  already have sessionwatch "waiting for the GPU" figures. In the last
  two reported minutes, FG-off wait was 0.0–0.1 ms (candidate) vs 0.0–0.4 ms
  (baseline); FG-on was 15.9–16.1 ms vs 16.7–16.9 ms. These are minute
  readings, not exactly synchronized with the CSV tail.
- GPU timestamp phases require LARP_CARD_TIMES=1 (cardzones::report),
  not LARP_BENCH_PHASES. Profile separately from low-overhead FPS runs.
- A 120-second static prologue scene with a 30-ish FPS cadence cannot
  establish long-session streaming stability, open-world throughput,
  phone UI correctness, or shader/geometry correctness.

## Rebuild and verification

Run in a fresh worktree of the updated audit branch, with a clean pinned
Vodka scaffold and the required upstream objects fetched:

```powershell
python tools/prepare-vodka070-full.py --vodka D:/path/to/vodka-base --out vodka-071-verified --ledger verified.json
python tools/verify-vodka071-source.py --source vodka-071-verified --ledger verified.json --expected-tree 97a903488bf71076bc684dd5f6edd236c8bafddd
```

Do not use the previous manually patched directory. Build using a clean
target, verify the deployed shader pack against the new build, and confirm
the new application swap-chain presents and queue retirement fields are
present in the log. Then repeat the short controlled FG-on/off comparison.
For the performance bottleneck investigation, prioritize a playable
open-world save with a repeatable route and a separate LARP_CARD_TIMES=1
capture, plus a 15–30-minute traversal to exercise streaming and residency.
