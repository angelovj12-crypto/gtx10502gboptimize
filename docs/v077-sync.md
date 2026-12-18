# Vodka 0.7.7 Legacy development candidate

Upstream source is pinned to [Vodka v0.7.7](https://github.com/skuza-oss/vodka/releases/tag/v0.7.7), commit `6a4f304a73eb96a7ba3504a956ec93f4d6527614`, tree `24811f3a46392e116c27bb63344d4b9301627035`. The released Legacy 0.8.8 baseline remains `2739c1f96376` and is reproducible with its existing 0.7.6 recipe. This is a development candidate, not a release.

## Reproduce the candidate

```bash
git init vodka-base
git -C vodka-base fetch --depth=1 --no-tags https://github.com/skuza-oss/vodka.git 6a4f304a73eb96a7ba3504a956ec93f4d6527614:refs/heads/vodka077
python tools/prepare-vodka077.py --vodka vodka-base --out vodka-candidate --ledger candidate077.json
```

The source ledger checks the upstream tree, the byte checksum and resulting tree of each patch stage, the launcher dependency lock, and the final generated source. Windows validation emits a development artifact only. A green run does not replace RDNA1, Polaris, Vega, or Pascal hardware tests.

## Issue decisions

- [PR #163](https://github.com/cgz12345/vodka-legacy/pull/163): port rafabots's submission-retirement diagnostics onto the current host, preserving the upstream device-removal guard and the existing timeout policy. This does not resolve Pascal hangs by itself. The earlier [PR #144](https://github.com/cgz12345/vodka-legacy/pull/144#issuecomment-7740640913) is already in the Legacy baseline and is not applied twice.
- [#167](https://github.com/cgz12345/vodka-legacy/issues/167#issuecomment-7806832838): the legacy D3D12 backend must not manufacture a named aliasing barrier for a committed host resource just because the title used `UNDEFINED` or `DISCARD`. Preserve state transitions and real alias activations. WARP exercises the named committed and placed cases; Vega boot remains unverified.
- [#208](https://github.com/cgz12345/vodka-legacy/issues/208): separate current layouts from the lifetime of AliasPool accounting tags, flag an inconsistent split, and report added and removed counts/bytes. No residency limit or destruction policy is changed. Upstream [#1532](https://github.com/skuza-oss/vodka/pull/1532) improves late-view retirement, but does not prove the reported RX 580 spike is fixed. [#197](https://github.com/cgz12345/vodka-legacy/issues/197) needs a fixed-scene, warm-cache scaler/FG comparison before attributing the spike to one control.
- [#6](https://github.com/cgz12345/vodka-legacy/issues/6): keep the targeted ScreenProbes routing and isolated telemetry. Upstream [#2073](https://github.com/skuza-oss/vodka/issues/2073) is not a verified fix. Compare actual dispatches/groups and isolated time on the matched 0.8.6/0.8.7 boundary, not the same toggle again.
- [#95](https://github.com/cgz12345/vodka-legacy/issues/95), [#128](https://github.com/cgz12345/vodka-legacy/issues/128), [#204](https://github.com/cgz12345/vodka-legacy/issues/204): the Vega iGPU indirect hang, indoor white speckles, and Arc/ANV pipeline stall remain separate reports. Retain current evidence; don't claim upstream fixes them or bulk-merge unrelated changes to address them.
- **Temporary candidate limit:** the new presentation cadence offers up to 2× MVFG. Restore verified higher-multiplier presentation before wider release; do not silently drop generated frames. A one-time shader/pipeline refresh is expected on migration. Keep experimental Legacy settings off by default.
