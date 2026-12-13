# Vodka 0.7.0 staged backport (development only)

Upstream comparison: [0.6.3 to 0.7.0](https://github.com/skuza-oss/vodka/compare/b41937665944205050d39aca516887a53b2796c9...ad61e45734ef790fe2de3f16e425eb566e48fc2d). The replay scaffold stays at its existing 0.5.5 revision; changing the pin directly would invalidate the NoMesh patch series. This is not a complete 0.7.0 port.

## First batch

- `v083-11-vodka070-shader-correctness.patch`: port four full-resolution reflection corrections (Vodka #902, LarpCity #5225; thanks to MarkPorohnja and zeldapkmn), including matching LDS allocation and cache identity. Preserve the existing phone-specific conditional rule. Port the bit-preserving move/conditional-select, rounding, and array LOD changes from Jaerin's #893.
- `v083-12-vodka070-memory-barriers.patch`: port valid enhanced-barrier sync scopes, Radeon/Wine descriptor heap policy, unified mip bias policy, and compact texture heap sizing (#871). Radeon can still explicitly request uncapped views on native Windows. Legacy barriers, Mesh emulation, Ambient hooks, and the v0.8.4 low-VRAM shadow slab policy are not replaced.

## Validation and limits

The first batch was replayed on the pinned source using the normal materialization script. All ten changed source files matched the prepared result byte-for-byte. The existing mesh_emu.rs, ambient.rs, draw.rs, ownedslab.rs and host.rs matched their pre-backport versions. The patches pass application and reverse-application checks; Windows compiler and regression tests are covered by the development-only validation workflow, not a release workflow. No GPU gameplay or performance claims are made.

The remaining upstream work includes the 4K lighting indirect dispatch change and accompanying host/draw integration, tiled shadow replacement, AMD compiler/pipeline handling, resource refill and asynchronous storage recovery, queue/list changes and input/save changes. Review those as coherent groups against the current materialized tree before applying; some upstream fixes are already present in the fork. In particular, the descriptor retirement and AMD buffer size-query guards are already present, and the fork's no-RT support must not be removed. Validate on Pascal, Volta and RDNA1 before promotion.

## Shader synchronization

The next two patches merge the 0.7.0 shader translator changes against the existing NoMesh translator, including loop shaping, integer instruction semantics, packed operations, AMD quad policies, and host-dependent cache keys. They retain the fork's Mesh emulation, no-ray paths, phone-specific rule, and selective old-AMD quad policy. The new quad transformation remains conservative for adapters without Mesh support. The full local shader library test suite passed (233 passed, 7 ignored). Native Windows GPU and game validation remain required.
