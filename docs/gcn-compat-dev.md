# GCN compatibility development

Experimental branch from Vodka 0.7.0 / NoMesh 0.8.5 development. No release or hardware compatibility guarantee.

- RX 470/480/570/580 (Polaris), Vega 56/64 and Radeon VII (Vega 20): pass the actual minimum and maximum physical wave size to the existing logical Wave32-on-Wave64 translation and replacement/cache policy. Do not identify GCN by the absence of mesh shaders alone. Keep the Shader Model 6.6 requirement and real hardware capability checks. Report resource binding tier.
- #78: build a depth-only quad-mask pixel shader from the emulated mesh's unpack vertex signature, not from the compute shader. Use the same replacement fallback, preserve existing sheddable DXIL cache lookups and reject a missing required pixel stage instead of silently building depth-only. The shader regression tests cover the generated vertex/quad-mask signature link.
- #85: select the existing 2% streaming-pressure policy on physical 5–6 GiB adapters, preserving manual overrides, the existing target clamp, allocation refusal handling and budget enforcement. No change for unknown capacity, 4 GiB, 8 GiB or 16 GiB.
- #101/#105/#108/#109: memory-pressure and rendering reports still need runtime reproduction. No broad disabling of synchronization, no arbitrary lighting changes, no global frame-generation override.
- #113: distinguish unsupported game build from a GPU crash; not changed here. #114: Vega 64 hardware validation remains to be done.

Validation: full Windows CI compiles the generated source and runs shader/GPU tests. A release additionally needs actual GCN hardware gameplay, stable frame pacing, correct depth/shadows/quad masks, no device removal, and prolonged streaming/VRAM tests on 4/6/8/16 GiB. Never assume a Windows/WARP test proves GCN-driver behavior.
