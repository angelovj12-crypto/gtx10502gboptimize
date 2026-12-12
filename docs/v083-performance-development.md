# Vodka 0.8.x source-only development integration

Base: 0.8.2 (Vodka 0.6.1 + AMD compilation fixes). Selective upstream rendering and scheduling integration from [Vodka 0.6.3](https://github.com/skuza-oss/vodka/commit/b41937665944205050d39aca516887a53b2796c9), including 0.6.2 changes.

- Restore the existing no-RT diffuse irradiance resolve and radiance compensation in real direct and indirect dispatch paths. Check resource formats, dimensions, bindings, queue ordering; skip unsupported targets. Air/alpha/reflection experimental passes remain off.
- Enable default FAST_FP and FAST_MUL_LEGACY bits with conservative finite/range/class and rounding guards. Keep unrestricted module fast-math disabled; allow finite bounded non-position/depth FMad contraction. Explicit mask 0x3CFF restores previous default. Shader translator cache will refresh naturally.
- Integrate upstream texture decode reuse and wait isolation, descriptor binding fast paths, upload and memory improvements, deferred descriptor reclamation, pipeline serialization and warm-start/startup scheduling, and compatible DLSS sizing/FG lifecycle changes. Preserve NoMesh resource generation checks, AMD compiler guard, XeSS/FSR/Ditto support, and existing lane limits.
- Keep actual Legacy Barrier protections: coalescing lists can change legacy state decay boundaries; compute queues cannot accept graphics-resource states; shared heap feed cannot represent overlapping legacy resource states. Do not force upgraded features on unsupported hardware. Enhanced mode already enables these paths; log the fallback reason explicitly.
- Select independently verified wide-heap no-ray variants without requiring a narrow variant to load first. Do not restore retired unsafe graphics replacements or bypass actual RT requirements.
- This is a selection of upstream graphics/runtime changes, not a wholesale launcher/localization rebase.
- Source-only status: patch application and reverse checks passed locally; actual Windows compilation, GPU/game verification, performance and publication intentionally not performed. Indoor darkness and truck flicker still warrant real hardware validation.
