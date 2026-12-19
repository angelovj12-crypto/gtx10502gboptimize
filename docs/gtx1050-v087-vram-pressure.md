# GTX 1050 2 GB: v0.8.7 adaptive VRAM-pressure response

This change is based on the exact `v0.8.7` source tag and is deliberately
limited to the adaptive streamed-texture pressure controller.

## Why

The supplied run log showed GPU use above the local memory budget, failed
texture allocation, D3D12 out-of-memory reports, and long GPU waits. In
v0.8.7, `pressure_tick` samples no more often than once every 250 ms, while
the pressure controller needed 12 consecutive hot samples to raise one
pressure level. That could delay the first texture-detail reduction by about
3 seconds and the next one by another 3 seconds.

## Change

The hot-sample threshold is reduced from 12 to 2. With the existing 250 ms
sampling interval, sustained pressure can now raise one level in about
500 ms at 4+ FPS (or the equivalent two sampled frames at lower frame rates). The existing pressure levels, distance-based texture-band policy,
and 40-sample calm-down threshold are unchanged. This preserves hysteresis
and the rule that far texture bands lose detail before nearby ones.

## Expected effect and limits

The change should make the existing adaptive texture-streaming response react
sooner when the card is over its target or the streaming pool is nearly full.
It does not lower required render-target memory, alter the title's stream-pool
budget, or guarantee that all allocations fit in 2 GB. It may reduce texture
detail sooner during sustained pressure. No FPS gain is claimed without a
same-scene hardware A/B test.

## Validation

The existing `pressure_tests::refusals_raise_fast_and_calm_lowers_slowly`
and `pressure_tests::the_card_past_its_target_thins_far_bands_only_and_holds`
tests now exercise the two-sample ramp threshold. The test suite has not been
run in this environment; build and runtime verification on a Pascal GPU are
still required before treating this as a release-ready fix.
