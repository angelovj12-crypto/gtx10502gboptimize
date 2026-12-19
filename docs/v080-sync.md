# Vodka 0.8.0 integration candidate

This is a **development** candidate, not a release. The comparison build is
Legacy commit `89e7e3b` ([Windows CI 50254451138](https://github.com/cgz12345/vodka-legacy/actions/runs/50254451138)).
The new source baseline is upstream tag `v0.8.0`, commit
`7fc1ea06e380a0159d895c24743615d24f23bcdc`. The recipe checks the upstream
tree, overlay digest and exact generated tree before building. The upstream tag
identifies source rather than promising a downloadable upstream release.

## What to validate

- [#159](https://github.com/cgz12345/vodka-legacy/issues/159#issuecomment-7850120632):
  the AMD terrain shader fix from upstream #3969 is already present. Compare
  the same beach approach, camera, lighting and preset on RDNA1, with warmed
  caches and FG off. Check all four reported DXIL variants. Truck flicker is a
  separate case, even with FG off. Do not reapply the older scoped backport.
- [#216](https://github.com/cgz12345/vodka-legacy/issues/216): the upstream
  texture-view lifetime and RTAS synchronization changes are already present.
  The 0.8.5 backport report is Proton-specific and changed the worker count as
  well. Hold Proton, driver, save, preset and workers fixed; vary texture-view
  lifetime and RTAS ordering **separately**; count Xids and actual wait events.
  Do not infer native Windows Pascal or V100 behavior.
- [#167](https://github.com/cgz12345/vodka-legacy/issues/167): preserve committed
  resource discard handling and placed resource aliasing; check WARP debug
  layer and separately verify Vega.
- [#208](https://github.com/cgz12345/vodka-legacy/issues/208): compare at fixed
  resolution and across a scaler change; retain AliasPool diagnostics.
- [#6](https://github.com/cgz12345/vodka-legacy/issues/6): compare dispatch count,
  group count and per-unit cost. Binding toggles alone did not restore 0.8.6
  timing. Do not repeat the async-off configuration reported to freeze the host.

Do not share a shader cache across the A/B initially. Verify a cold run and a
same-build warm restart before testing reuse of older entries. Windows CI and
WARP do not replace a physical GPU test.
