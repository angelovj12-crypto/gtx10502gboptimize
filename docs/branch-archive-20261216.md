# Branch archive — 2026-12-16

The repository has one active Vodka development branch, [`vodka-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-dev), one public/default branch, [`vodka-patch`](https://github.com/cgz12345/vodka-legacy/tree/vodka-patch). The final LARP source remains on [`larp-patch`](https://github.com/cgz12345/vodka-legacy/tree/larp-patch), restored to its exact archived commit at the maintainer's request. Submit new Vodka development PRs against `vodka-dev`. The formerly version-specific development ref was renamed to `vodka-dev` without changing its commit history. Use version tags to reproduce release builds. Do not recreate retired long-lived branches for normal work.

The branches below were archived at their exact final commits before deletion. The `larp-patch` branch has since been restored unchanged; its archive tag remains available. Each lightweight tag preserves the original commit history and author attribution; no experimental commits were indiscriminately merged into the active codebase. Historical work may be inspected or selectively ported after review.

| Former branch | Archive tag | Final commit |
| --- | --- | --- |
| `gcn-compat-dev` | [`archive/2026-12-16/gcn-compat-dev`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/gcn-compat-dev) | [`56832ceab516`](https://github.com/cgz12345/vodka-legacy/commit/56832ceab51651a8947d196a1c69d3d24a1814df) |
| `larp-patch` | [`archive/2026-12-16/larp-patch`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/larp-patch) | [`daec7e03cd4b`](https://github.com/cgz12345/vodka-legacy/commit/daec7e03cd4b195de42c8365c831c629dd5b1583) |
| `peer-integration-dev` | [`archive/2026-12-16/peer-integration-dev`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/peer-integration-dev) | [`28588d819429`](https://github.com/cgz12345/vodka-legacy/commit/28588d819429830ab8114eea5f1b7a911c223f28) |
| `peer-performance-dev` | [`archive/2026-12-16/peer-performance-dev`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/peer-performance-dev) | [`98956d550501`](https://github.com/cgz12345/vodka-legacy/commit/98956d550501e3fab21c7f4a4ccca68f7b4cfae7) |
| `peer-rendering-dev` | [`archive/2026-12-16/peer-rendering-dev`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/peer-rendering-dev) | [`a2bdd4ec10fe`](https://github.com/cgz12345/vodka-legacy/commit/a2bdd4ec10fe7a94d7051bc64eb35c40c8342690) |
| `peer-upload-dev` | [`archive/2026-12-16/peer-upload-dev`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/peer-upload-dev) | [`459f16a06435`](https://github.com/cgz12345/vodka-legacy/commit/459f16a06435a547fa5348bcaff258a3f68bd8ab) |
| `perf-comprehensive-dev` | [`archive/2026-12-16/perf-comprehensive-dev`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/perf-comprehensive-dev) | [`a6bac01298f4`](https://github.com/cgz12345/vodka-legacy/commit/a6bac01298f471f584032acf21d64d14b9f74701) |
| `publish-v087-a6bac01` | [`archive/2026-12-16/publish-v087-a6bac01`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/publish-v087-a6bac01) | [`6f6bbfcb90a1`](https://github.com/cgz12345/vodka-legacy/commit/6f6bbfcb90a1fce0c5122549c3f157bc1d095ef1) |
| `scene-render-lab` | [`archive/2026-12-16/scene-render-lab`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/scene-render-lab) | [`242343481990`](https://github.com/cgz12345/vodka-legacy/commit/2423434819904abf66c826d6f3b0725bcaf5e739) |
| `vodka071-migration-dev` | [`archive/2026-12-16/vodka071-migration-dev`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/vodka071-migration-dev) | [`46b7695e72a6`](https://github.com/cgz12345/vodka-legacy/commit/46b7695e72a6d4f9505034d83c133d8026c58f51) |
| `vodka-latest-audit-dev` | [`archive/2026-12-16/vodka-latest-audit-dev`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/vodka-latest-audit-dev) | [`a9572b16e7f4`](https://github.com/cgz12345/vodka-legacy/commit/a9572b16e7f4b8dddc21781d0cb12a933dd32258) |
| `vodka-nomesh-audit-dev` | [`archive/2026-12-16/vodka-nomesh-audit-dev`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/vodka-nomesh-audit-dev) | [`c1fc5b11d10c`](https://github.com/cgz12345/vodka-legacy/commit/c1fc5b11d10c9e0647d6bebf4b64f366b3d350eb) |
| `vodka-performance-dev` | [`archive/2026-12-16/vodka-performance-dev`](https://github.com/cgz12345/vodka-legacy/tree/archive/2026-12-16/vodka-performance-dev) | [`1703b3d6516c`](https://github.com/cgz12345/vodka-legacy/commit/1703b3d6516ceacc793d3af623a09aa6e996d04f) |

To inspect an archived branch locally:

```bash
git fetch origin --tags
git switch --detach archive/2026-12-16/larp-patch
```

- [PR #126](https://github.com/cgz12345/vodka-legacy/pull/126) was merged into its original target before archiving, retaining the contributor's original commits. Its parser fix is already integrated in the maintained development line.
- [PR #144](https://github.com/cgz12345/vodka-legacy/pull/144) remains open against the public branch; the adapted compatibility fix and original contributor credit are retained.
- [v0.8.7](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.7) remains the published preview based on commit [`a6bac01`](https://github.com/cgz12345/vodka-legacy/commit/a6bac01298f471f584032acf21d64d14b9f74701). The active Vodka 0.7.5 integration is a separate development build pending validation.
- [Archive workflow verification](https://github.com/cgz12345/vodka-legacy/actions/runs/49588503365) confirmed the archive tags, the remaining branches, and the release tag.
