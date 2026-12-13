# Vodka 0.7.0 staged backport (development only)

Upstream comparison: [0.6.3 to 0.7.0](https://github.com/skuza-oss/vodka/compare/b41937665944205050d39aca516887a53b2796c9...ad61e45734ef790fe2de3f16e425eb566e48fc2d). The replay scaffold stays at its existing 0.5.5 revision; changing the pin directly would invalidate the NoMesh patch series. The initial staged backports are superseded by the full development candidate described below.

## First batch

- `v083-11-vodka070-shader-correctness.patch`: port four full-resolution reflection corrections (Vodka #902, LarpCity #5225; thanks to MarkPorohnja and zeldapkmn), including matching LDS allocation and cache identity. Preserve the existing phone-specific conditional rule. Port the bit-preserving move/conditional-select, rounding, and array LOD changes from Jaerin's #893.
- `v083-12-vodka070-memory-barriers.patch`: port valid enhanced-barrier sync scopes, Radeon/Wine descriptor heap policy, unified mip bias policy, and compact texture heap sizing (#871). Radeon can still explicitly request uncapped views on native Windows. Legacy barriers, Mesh emulation, Ambient hooks, and the v0.8.4 low-VRAM shadow slab policy are not replaced.

## Validation and limits

The first batch was replayed on the pinned source using the normal materialization script. All ten changed source files matched the prepared result byte-for-byte. The existing mesh_emu.rs, ambient.rs, draw.rs, ownedslab.rs and host.rs matched their pre-backport versions. The patches pass application and reverse-application checks; Windows compiler and regression tests are covered by the development-only validation workflow, not a release workflow. No GPU gameplay or performance claims are made.

Before the full migration described below, the remaining upstream work included the 4K lighting indirect dispatch change and accompanying host/draw integration, tiled shadow replacement, AMD compiler/pipeline handling, resource refill and asynchronous storage recovery, queue/list changes and input/save changes. Review those as coherent groups against the current materialized tree before applying; some upstream fixes are already present in the fork. In particular, the descriptor retirement and AMD buffer size-query guards are already present, and the fork's no-RT support must not be removed. Validate on Pascal, Volta and RDNA1 before promotion.

## Shader synchronization

The next two patches merge the 0.7.0 shader translator changes against the existing NoMesh translator, including loop shaping, integer instruction semantics, packed operations, AMD quad policies, and host-dependent cache keys. They retain the fork's Mesh emulation, no-ray paths, phone-specific rule, and selective old-AMD quad policy. The new quad transformation remains conservative for adapters without Mesh support. The full local shader library test suite passed (233 passed, 7 ignored). Native Windows GPU and game validation remain required.

## Full 0.7.0 development migration

The development branch now carries a reproducible full-source migration path: `tools/prepare-vodka070-full.py`. It begins from the exact 0.8.4 replay plus the first 0.7.0 correctness backports, merges the pinned 0.7.0 upstream revision, resolves the 71 overlapping files with the compatibility rules under `tools/vodka070_merge/`, applies the reviewed integration corrections, and regenerates the wide-heap and no-ray replacement shader variants. The ordinary partial-backport path is intentionally left available until the full native validation passes.

The full candidate includes upstream queue/list scheduling, PSO prebinding and memory pressure recovery, descriptor-page allocation, HDR tiled-alias isolation, storage retries, asynchronous saves, updated input handling, shadow replacement changes, and launcher/localization improvements. The existing mesh compute emulation, legacy barriers, automatic device capability selection, no-ray policy, AMD compiler guard, Ditto/FSR/XeSS integration and low-memory compatibility paths are retained. Native shader preparation uses the emulated compute PSO for legacy mesh programs; the launcher defaults to Fast as before and exposes Balanced/Full preparation explicitly. Upstream automatic updates are disabled for this fork.

Local verification: full source reconstruction with no remaining merge markers; shader library 233 passed, 7 ignored; launcher frontend builds and all 52 Node tests pass. Windows GNU target Rust type-check of the runtime and test code passed with local check-only C/SDK build-script stubs, not a linked executable. The portable GPU regression suite passed all 33 tests and DSP regressions passed all 3. Full migration retains both the fork’s 6 GB streaming budget floor and upstream NVIDIA/Wine streaming limit. The standalone Linux DXC build compiled all 234 replacement shader variants, including wide heaps and no-ray replacements. Native MSVC/DXC, SDK, C/C++ and launcher Rust verification is delegated to the new development-only workflow. No release, GPU gameplay tests, or measured performance gain is claimed.

To reproduce, fetch the full upstream history including both the replay scaffold and the 0.7.0 target (not two disjoint shallow commits), check out the scaffold, and run:

```sh
python tools/prepare-vodka070-full.py --vodka /path/to/vodka --out vodka-integration --ledger full070.json
```

The generated ledger identifies the merged source tree, target commit and number of resolved conflict files.

## Native validation follow-up

The initial full Windows run passed source reconstruction, SDK fetch, shader regression tests (232 passed, 7 ignored), runtime/test Rust type checking, and the launcher frontend tests. The launcher Rust check exposed duplicate WARP coverage and an omitted cache directory initialization; both are corrected in `native-ci-fixes.patch`. The hardware-only Ambient pipeline test now skips explicitly if no D3D12 host can be created, and still fails if initialization fails on an available host. Shader compile tests remain mandatory. Hardware gameplay is not validated by this change.
