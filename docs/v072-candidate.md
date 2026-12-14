# Vodka 0.7.2 Legacy integration candidate

This is a development-only source candidate pinned to upstream Vodka 0.7.2 (`eeb86aeed707beb080e1be68b2aec411ac8d9cbd`). It is not a release and does not replace the existing 0.7.1-based stability build or change the Legacy version (0.8.6).

## Reproduce

```sh
git init vodka-base
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git eeb86aeed707beb080e1be68b2aec411ac8d9cbd:refs/heads/vodka072
python tools/prepare-vodka072.py --vodka vodka-base --out vodka-candidate --ledger candidate072.json
python tools/verify-vodka071-source.py --source vodka-candidate --ledger candidate072.json --expected-tree 65070d9cf7ba9f37d5cd71a2b8f752b469ff3ee2
```

The generator checks the upstream tree and compressed patch digest, regenerates the wide/no-ray compatibility variants, checks the base integration tree, applies the separately hashed mesh recording optimization patch, pins the final Git tree, and writes hashes of all 1362 tracked files. Only source integration patches are stored; no executable, driver, SDK, shader binary or game dump is distributed.

## Integration decisions

- Retained the memory-pressure backport, dynamic heap sizing, queue-fence protections, legacy resource barriers and low-memory behavior. The upstream pressure controller and descriptor CPU shadow publication are integrated.
- Introduced a new cache format (`VSH6`) including NoMesh metadata and upstream promoted bindings. Rebuild translation caches rather than reusing incompatible old entries.
- Preserved the NoMesh binding space and explicit AMD wave guards. Native shader pipelines can use the new promoted bindings. Emulated mesh pipelines that would require promoted roots explicitly rebuild without promotions, pending native GPU testing of a combined root signature. This may limit the upstream performance improvement specifically for that path.
- Preserved the frame-generation capture extent checks, epoch-aware pending inputs and retirement/lifetime guards while integrating the upstream copy-resource interface.
- Ported the launcher to the new split frontend/backend architecture, preserving the NVIDIA 1/2 GiB request, DittoSR environment, independent Windows data directory and manual Legacy updates. The upstream automatic install/rollback path remains blocked.
- Retained wide/no-ray shader variants and validated promotion sidecars against the actual replacement bindings; regenerated 95 wide and 8 no-ray programs for each applicable layout. No shader binary compilation was performed locally.
- Integrated upstream HDR controls and settings. Existing legacy version numbers are not presented as a new public release.

## Verification

- Upstream 0.7.2 pinned tree: `acc102448c6d19978b8bbe59bc1d5e19260d6329`.
- Original independently replayed integration tree: `7a92ef713ef1a1cd76cfab22a9f2e56e48b29374`; 1361 per-file hashes verified.
- Optimized candidate source tree: `65070d9cf7ba9f37d5cd71a2b8f752b469ff3ee2`; see [mesh recording optimization](v072-mesh-recording-opt.md).
- Shader library on Linux: 347 passed, 0 failed, 7 ignored.
- Launcher TypeScript/Vite build succeeded; all 157 frontend tests passed.
- Windows-target `larp-gpu` diagnostics and test-code type check succeeded in an isolated copy with SDK/native build stubs and pure-Rust BLAKE3. It is not a linked Windows build, DXIL validation, or D3D12 execution.
- The separate native candidate CI is configured for SDK fetching, app/runtime checks, regression tests and launcher checks. Its result is required before this candidate replaces the stability build.
- No actual GTX 1070M, RX 5700 XT, Tesla V100, or Windows gameplay soak has been performed for this candidate. Neither issue #135 nor #137 is claimed resolved. Shader heap request values still cannot prove driver-effective heap size.

See [memory stability](v072-memory-stability.md) for the separately verified targeted backport.
