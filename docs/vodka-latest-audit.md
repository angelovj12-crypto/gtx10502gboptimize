# Vodka post-0.7.0 synchronization and review

Current upstream release: v0.7.0 (`ad61e45734ef790fe2de3f16e425eb566e48fc2d`). Upstream main pinned at `18918459d5c196a6a7704b281de2ac7b06334567` (10 commits ahead). [Upstream delta](https://github.com/skuza-oss/vodka/compare/ad61e45734ef790fe2de3f16e425eb566e48fc2d...18918459d5c196a6a7704b281de2ac7b06334567). Base: cumulative peer-upload-dev `459f16a06435a547fa5348bcaff258a3f68bd8ab`.

The existing conflict-resolved 0.7.0 replay stays pinned; the complete functional post-release delta is applied after all NoMesh integration scripts. The two shadow classifier changes are already in lighting-mesh.patch (negated branch normalization and AMD integer tile flags, with stricter local override parsing). Do not apply these twice. Import the upstream branch normalization regression test, the RDNA2 glass prepass exclusion (RDNA3 retained, including RX 7600M XT), and default-on LARP_COPY_SLAB opt-out. The builder verifies the expected upstream ancestry/files and labels the ledger with the actual head and release base.

Launcher: upstream changed no launcher files in the ten commits. The launcher is already sourced from v0.7.0 plus local modifications. Correct both NVIDIA PC Setup statuses in all twelve locale catalogs, removing the obsolete French 2 GB advice; DRS bit semantics are undocumented, so do not guess sizes or add an unverified raw-value writer. [Upstream issue #1486](https://github.com/skuza-oss/vodka/issues/1486).

Review follow-ups:
- Upload reuse: remove recycling from Deferred::drop (no explicit fence proof there). The existing fenced HostList clear/release/reset path is the sole reuse path; ordinary drop still releases resources as upstream did. COM reference count is not a GPU completion signal. Idle byte/count caps and pressure guard unchanged.
- Native TAAU: only return a custom title size if selected upscaler is OWN; no override of PC upscaler selection. Keep existing paired hooks and frame-reset snapshot.
- Review of GCN, fixed-wave fallback, descriptor heap classification, paging pressure, compute history, FSR and LOD code: preserve existing guarded policies; no new unverified AMD shader substitutions, queue changes, or driver heap writes.
- CI: fetch both upstream revisions, check RDNA3-only glass gate, and check each previously unguarded cargo result and launcher checkout.

Verification: local Python syntax, patch application on the actual pinned upstream files, and launcher fix anchors checked. Full generated Windows CI required; real game/hardware validation remains separate (RX580/Vega/Radeon VII/RDNA1/V100, FSR/FG, lighting, streaming, DRED). No release.
