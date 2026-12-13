import sys
from pathlib import Path

EDITS = {
  "apps/larp/src/hooks.rs": [
    [
      "    h\n}\n\n/// Detours the title's upscaler pick in the image at `base` so that the\n/// FidelityFX path is taken (`LARP_UPSCALER`), and that path's render size;\n/// false if not placed, which leaves the pick as it was. Call before the",
      "    h\n}\n\nstatic OWN_RENDER_SIZE: AtomicUsize = AtomicUsize::new(0);\nstatic OWN_RESOLVE_SIZE: AtomicUsize = AtomicUsize::new(0);\nstatic OWN_BOTH: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);\n\nstatic OWN_SAID: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);\n\ntype OwnSize = extern \"system\" fn(usize, *mut i32, *mut i32, i32, i32) -> i32;\n\nextern \"system\" fn own_render_size(this: usize, width: *mut i32, height: *mut i32, out_width: i32, out_height: i32) -> i32 {\n    let original: OwnSize = unsafe { std::mem::transmute(OWN_RENDER_SIZE.load(Ordering::Acquire)) };\n    let result = original(this, width, height, out_width, out_height);\n    if width.is_null() || height.is_null() {\n        return result;\n    }\n    let title = unsafe { (width.read(), height.read()) };\n    let taken = own_sizes_if_both(out_width, out_height).map(|(render, _)| render);\n    if let Some((w, h)) = taken {\n        unsafe {\n            width.write(w);\n            height.write(h);\n        }\n    }\n    let (w, h) = taken.unwrap_or(title);\n    let said = (u64::from(w as u32) << 32) | u64::from(h as u32);\n    if OWN_SAID.swap(said, Ordering::Relaxed) != said {\n        tracing::info!(\n            \"upscaler: the title's own renders at {w}x{h} of a {out_width}x{out_height} output ({})\",\n            if taken.is_some() {\n                format!(\"the render scale set; the title's own would be {}x{}\", title.0, title.1)\n            } else {\n                \"the title's own scale; set the render scale to change it\".to_owned()\n            }\n        );\n    }\n    result\n}\n\nextern \"system\" fn own_resolve_size(this: usize, width: *mut i32, height: *mut i32, out_width: i32, out_height: i32) -> i32 {\n    let original: OwnSize = unsafe { std::mem::transmute(OWN_RESOLVE_SIZE.load(Ordering::Acquire)) };\n    let result = original(this, width, height, out_width, out_height);\n    if width.is_null() || height.is_null() {\n        return result;\n    }\n    if let Some((_, (w, h))) = own_sizes_if_both(out_width, out_height) {\n        unsafe {\n            width.write(w);\n            height.write(h);\n        }\n    }\n    result\n}\n\nfn own_sizes_if_both(out_width: i32, out_height: i32) -> Option<((i32, i32), (i32, i32))> {\n    if !OWN_BOTH.load(Ordering::Acquire) {\n        return None;\n    }\n    larp_hle::dlss::own_sizes(out_width, out_height)\n}\n\nfn first_other_code<'a>(base: usize, fs: &[&'a larp_game::hooks::Function]) -> Option<&'a larp_game::hooks::Function> {\n    fs.iter().copied().find(|f| {\n        unsafe { std::slice::from_raw_parts((base + f.rva) as *const u8, f.entry.len()) != f.entry }\n    })\n}\n\npub fn own_upscaler_sizes(base: usize, mode: &larp_game::hooks::UpscalerMode) -> bool {\n    if let Some(f) = first_other_code(base, &[&mode.own_render_size, &mode.own_resolve_size]) {\n        tracing::warn!(\n            \"upscaler: the title's own upscaler's sizes not placed: the code at title+{:#x} is not the code the \\\n             hook was written for; it renders at two thirds of the output whatever the render scale\",\n            f.rva\n        );\n        return false;\n    }\n    for (f, entry, slot, name) in [\n        (&mode.own_render_size, own_render_size as *const () as usize, &OWN_RENDER_SIZE, \"render size\"),\n        (&mode.own_resolve_size, own_resolve_size as *const () as usize, &OWN_RESOLVE_SIZE, \"resolve size\"),\n    ] {\n        match unsafe { larp_loader::detour(base + f.rva, f.entry, f.rip_relative, entry, slot) } {\n            Ok(()) => tracing::debug!(\"hook: the title's own upscaler's {name} at title+{:#x}: the render scale set\", f.rva),\n            Err(e) => {\n                tracing::warn!(\n                    \"upscaler: the title's own upscaler's {name} at title+{:#x} not placed: {e}; it renders at two \\\n                     thirds of the output whatever the render scale\",\n                    f.rva\n                );\n                return false;\n            }\n        }\n    }\n    OWN_BOTH.store(true, Ordering::Release);\n    true\n}\n\n/// Detours the title's upscaler pick in the image at `base` so that the\n/// FidelityFX path is taken (`LARP_UPSCALER`), and that path's render size;\n/// false if not placed, which leaves the pick as it was. Call before the"
    ],
    [
      "            let f = &mode.reset_sizes;\n            let entry = reset_sizes as *const () as usize;\n            // SAFETY: as above.\n            match unsafe { larp_loader::detour(base + f.rva, f.entry, f.rip_relative, entry, &RESET_SIZES) } {\n                Ok(()) => {\n                    larp_hle::dlss::reset_hooked(base + mode.reset_request);\n                    tracing::debug!(\n                        \"hook: frame_reset_cb_output_render_size at title+{:#x} (LARP_UPSCALER): the settings' \\\n                         upscaler and render size taken at the title's frame reset\",\n                        f.rva\n                    );\n                }\n                Err(e) => tracing::warn!(\n                    \"upscaler: frame_reset_cb_output_render_size at title+{:#x} not placed: {e}; a change of upscaler \\\n                     or its render size waits for the next start\",\n                    f.rva\n                ),\n            }",
      "            ensure_peer_reset_hook(base, mode);"
    ],
    [
      "pub fn own_upscaler_sizes(base: usize, mode: &larp_game::hooks::UpscalerMode) -> bool {",
      "fn ensure_peer_reset_hook(base: usize, mode: &larp_game::hooks::UpscalerMode) -> bool {\n    if RESET_SIZES.load(Ordering::Acquire) != 0 {\n        return true;\n    }\n    let f = &mode.reset_sizes;\n    match unsafe { larp_loader::detour(base + f.rva, f.entry, f.rip_relative, reset_sizes as *const () as usize, &RESET_SIZES) } {\n        Ok(()) => {\n            larp_hle::dlss::reset_hooked(base + mode.reset_request);\n            true\n        }\n        Err(e) => {\n            tracing::warn!(%e, \"upscaler: frame reset hook not available\");\n            false\n        }\n    }\n}\n\npub fn own_upscaler_sizes(base: usize, mode: &larp_game::hooks::UpscalerMode) -> bool {\n    if !ensure_peer_reset_hook(base, mode) {\n        return false;\n    }"
    ]
  ],
  "apps/larp/src/run.rs": [
    [
      "fn dlss(hash: &str, image: &larp_loader::LoadedImage) -> Result<bool> {\n    use larp_hle::dlss;\n    let mode = larp_game::hooks::hooks(hash).and_then(|h| h.upscaler_mode);\n    if !dlss::wanted() {\n        if let Some(mode) = mode {\n            crate::hooks::upscaler_fallback(image.base(), &mode);",
      "fn dlss(hash: &str, image: &larp_loader::LoadedImage) -> Result<bool> {\n    use larp_hle::dlss;\n    let mode = larp_game::hooks::hooks(hash).and_then(|h| h.upscaler_mode);\n    if let Some(mode) = mode {\n        crate::hooks::own_upscaler_sizes(image.base(), &mode);\n    }\n    if !dlss::wanted() {\n        if let Some(mode) = mode {\n            crate::hooks::upscaler_fallback(image.base(), &mode);"
    ]
  ],
  "crates/larp-game/src/hooks.rs": [
    [
      "    /// (after the one that commits the settings), called only by the\n    /// reset.\n    pub reset_sizes: Function,\n    /// Offset in the image of `g_frame_reset_request`, the byte the\n    /// title's settings set to 1 to have the frame reset run.\n    pub reset_request: usize,",
      "    /// (after the one that commits the settings), called only by the\n    /// reset.\n    pub reset_sizes: Function,\n    pub own_render_size: Function,\n    pub own_resolve_size: Function,\n    /// Offset in the image of `g_frame_reset_request`, the byte the\n    /// title's settings set to 1 to have the frame reset run.\n    pub reset_request: usize,"
    ],
    [
      "            entry: &[0x56, 0x48, 0x81, 0xEC, 0x10, 0x02, 0x00, 0x00],\n            rip_relative: &[],\n        },\n        reset_request: 0x75D_E420,\n    }),\n    // sub rsp, 28h; mov dl, 1.",
      "            entry: &[0x56, 0x48, 0x81, 0xEC, 0x10, 0x02, 0x00, 0x00],\n            rip_relative: &[],\n        },\n        own_render_size: Function {\n            rva: 0x7E_9440,\n            entry: &[0xC5, 0xFA, 0x10, 0x81, 0x90, 0x00, 0x00, 0x00],\n            rip_relative: &[],\n        },\n        own_resolve_size: Function {\n            rva: 0x7E_9380,\n            entry: &[0xC5, 0xFA, 0x10, 0x89, 0x94, 0x00, 0x00, 0x00],\n            rip_relative: &[],\n        },\n        reset_request: 0x75D_E420,\n    }),\n    // sub rsp, 28h; mov dl, 1."
    ]
  ],
  "crates/larp-game/src/settings.rs": [
    [
      "        key: \"scaling_mode\",\n        page: Page::Picture,\n        label: \"Render scale (title's)\",\n        about: \"The title's own render size as a part of the output size; while DLSS or FSR upscales its size is used instead.\",\n        // advancedGraphics.scalingMode: frame_render_ratio_by_mode_q.\n        target: field(0x594, Kind::I32),\n        choices: &[",
      "        key: \"scaling_mode\",\n        page: Page::Picture,\n        label: \"Render scale (title's)\",\n        about: \"The title's own upscaler's render size as a part of the output size, 1/1 the whole output; with no setting it renders at two thirds. While DLSS or FSR upscales its size is used instead.\",\n        // advancedGraphics.scalingMode: frame_render_ratio_by_mode_q.\n        target: field(0x594, Kind::I32),\n        choices: &["
    ]
  ],
  "crates/larp-gpu/src/dlss.rs": [
    [
      "pub fn render_frame_begins() {\n    let request = RESET_REQUEST.load(Relaxed);\n    let taken = TAKEN.load(Relaxed);\n    if request != 0 && taken != NOT_TAKEN && taken != asked_for() {\n        // SAFETY: the title's global in its mapped image, a byte its own\n        // code sets to 1 (`frame_reset_request`) and reads on its update\n        // and render threads.",
      "pub fn render_frame_begins() {\n    let request = RESET_REQUEST.load(Relaxed);\n    let taken = TAKEN.load(Relaxed);\n    let scale_waits = own_scale_waits(upscaler_of(taken), OWN_SCALE.load(Relaxed), OWN_TAKEN.load(Relaxed));\n    if request != 0 && taken != NOT_TAKEN && (taken != asked_for() || scale_waits) {\n        // SAFETY: the title's global in its mapped image, a byte its own\n        // code sets to 1 (`frame_reset_request`) and reads on its update\n        // and render threads."
    ],
    [
      "    SIZES.store(0, Relaxed);\n    crate::slotfree::frame_reset();\n    crate::rr::reset_guides(None);\n    let asked = asked_for();\n    let active = wanted() && NOT_USED.get().is_none() && upscaler_of(asked) != OWN;\n    crate::mip_bias::set_scale(active.then(|| f32::from_bits(asked as u32)));",
      "    SIZES.store(0, Relaxed);\n    crate::slotfree::frame_reset();\n    crate::rr::reset_guides(None);\n    OWN_TAKEN.store(OWN_SCALE.load(Relaxed), Relaxed);\n    let asked = asked_for();\n    let active = wanted() && NOT_USED.get().is_none() && upscaler_of(asked) != OWN;\n    crate::mip_bias::set_scale(active.then(|| f32::from_bits(asked as u32)));"
    ],
    [
      "    (side(width), side(height))\n}\n\n// FidelityFX API constants (`ffx_api.h`, `ffx_upscale.h`).\nconst FFX_OK: u32 = 0;\nconst FFX_ERROR: u32 = 1;",
      "    (side(width), side(height))\n}\n\nstatic OWN_SCALE: AtomicU64 = AtomicU64::new(0);\nstatic OWN_TAKEN: AtomicU64 = AtomicU64::new(0);\n\nfn own_scale_waits(upscaler: u32, scale: u64, taken: u64) -> bool {\n    upscaler == OWN && scale != taken\n}\n\npub fn ask_own_scale(ratio: Option<(u32, u32)>) {\n    let packed = match ratio {\n        Some((n, d)) if n > 0 && d > 0 && n <= d => u64::from(n) << 32 | u64::from(d),\n        _ => 0,\n    };\n    OWN_SCALE.store(packed, Relaxed);\n}\n\npub fn own_scale_asked() -> bool {\n    OWN_SCALE.load(Relaxed) != 0\n}\n\npub fn own_sizes(width: i32, height: i32) -> Option<((i32, i32), (i32, i32))> {\n    own_sizes_at(OWN_SCALE.load(Relaxed), width, height)\n}\n\nfn own_sizes_at(packed: u64, width: i32, height: i32) -> Option<((i32, i32), (i32, i32))> {\n    if packed == 0 || width <= 0 || height <= 0 {\n        return None;\n    }\n    let (n, d) = (i64::from((packed >> 32) as u32), i64::from(packed as u32));\n    let side = |output: i32| ((n * i64::from(output)) / d).clamp(1, i64::from(output)) as i32;\n    Some(((side(width), side(height)), (width, height)))\n}\n\n#[cfg(test)]\nmod own_scale_tests {\n    use super::{DLSS, OWN, own_scale_waits, own_sizes_at};\n\n    #[test]\n    fn a_scale_change_the_block_does_not_show_still_resets_the_frame() {\n        assert!(own_scale_waits(OWN, 0, packed(1, 1)));\n        assert!(own_scale_waits(OWN, packed(1, 1), 0));\n        assert!(!own_scale_waits(OWN, packed(1, 1), packed(1, 1)));\n        assert!(!own_scale_waits(DLSS, packed(1, 1), 0));\n    }\n\n    fn packed(n: u64, d: u64) -> u64 {\n        n << 32 | d\n    }\n\n    #[test]\n    fn the_titles_own_two_thirds_is_kept_while_nothing_is_set() {\n        assert_eq!(own_sizes_at(0, 2560, 1440), None);\n    }\n\n    #[test]\n    fn one_to_one_renders_the_whole_output() {\n        assert_eq!(own_sizes_at(packed(1, 1), 2560, 1440), Some(((2560, 1440), (2560, 1440))));\n    }\n\n    #[test]\n    fn a_part_is_of_the_output_not_of_two_thirds_of_it() {\n        assert_eq!(own_sizes_at(packed(2, 3), 2560, 1440), Some(((1706, 960), (2560, 1440))));\n        assert_eq!(own_sizes_at(packed(1, 2), 2560, 1440), Some(((1280, 720), (2560, 1440))));\n        assert_eq!(own_sizes_at(packed(29, 30), 3840, 2160), Some(((3712, 2088), (3840, 2160))));\n    }\n\n    #[test]\n    fn no_output_size_is_left_to_the_title() {\n        assert_eq!(own_sizes_at(packed(1, 1), 0, 1440), None);\n    }\n}\n\n// FidelityFX API constants (`ffx_api.h`, `ffx_upscale.h`).\nconst FFX_OK: u32 = 0;\nconst FFX_ERROR: u32 = 1;"
    ],
    [
      "Some((n, d)) if n > 0 && d > 0 && n <= d =>",
      "Some((n, d)) if n > 0 && d > 0 && n <= d && u64::from(n) * 5 >= u64::from(d) =>"
    ],
    [
      "own_sizes_at(OWN_SCALE.load(Relaxed), width, height)",
      "own_sizes_at(OWN_TAKEN.load(Relaxed), width, height)"
    ],
    [
      "    if packed == 0 || width <= 0 || height <= 0 {",
      "    if packed == 0 || packed as u32 == 0 || width <= 0 || height <= 0 {"
    ]
  ],
  "crates/larp-hle/src/settings.rs": [
    [
      "    }\n}\n\n/// At the entry of `frame_settings_mgr_apply(manager, block, flag)`: our\n/// values into `block`, which the title is about to make current; the\n/// title's own values read from it first where ours are not in it.",
      "    }\n}\n\nfn render_scale(def: &Setting, value: Option<f64>) -> Option<(u32, u32)> {\n    let v = value?;\n    let text = def.choices.iter().find(|c| (c.value - v).abs() < 1e-4)?.text;\n    let (n, d) = text.split_once('/')?;\n    Some((n.trim().parse().ok()?, d.trim().parse().ok()?))\n}\n\nfn env_render_scale() -> Option<(u32, u32)> {\n    let text = std::env::var(\"LARP_RENDER_SCALE\").ok()?;\n    let t = text.trim();\n    if let Some((n, d)) = t.split_once('/') {\n        let n: u32 = n.trim().parse().ok()?;\n        let d: u32 = d.trim().parse().ok()?;\n        return (n > 0 && d > 0 && n <= d).then_some((n, d));\n    }\n    let v: f64 = t.parse().ok()?;\n    if !(v > 0.0 && v <= 1.0) {\n        return None;\n    }\n    let den = 1000u32;\n    let num = (v * f64::from(den)).round() as u32;\n    let g = gcd(num, den);\n    Some((num / g, den / g))\n}\n\nfn gcd(mut a: u32, mut b: u32) -> u32 {\n    while b != 0 {\n        let t = b;\n        b = a % b;\n        a = t;\n    }\n    a.max(1)\n}\n\nfn ask_render_scale(o: &Opt) {\n    larp_gpu::dlss::ask_own_scale(env_render_scale().or_else(|| render_scale(o.def, o.written())));\n}\n\n/// At the entry of `frame_settings_mgr_apply(manager, block, flag)`: our\n/// values into `block`, which the title is about to make current; the\n/// title's own values read from it first where ours are not in it."
    ],
    [
      "    let draw_scale = draw_scale_value(&s.opts);\n    let mut ours = Vec::new();\n    for o in &mut s.opts {\n        // SAFETY: the caller's block.\n        let Some(was) = (unsafe { get(block, o.def.target) }) else {\n            continue;",
      "    let draw_scale = draw_scale_value(&s.opts);\n    let mut ours = Vec::new();\n    for o in &mut s.opts {\n        if o.def.key == \"scaling_mode\" {\n            ask_render_scale(o);\n        }\n        // SAFETY: the caller's block.\n        let Some(was) = (unsafe { get(block, o.def.target) }) else {\n            continue;"
    ],
    [
      "            continue;\n        };\n        o.running = pick;\n        if o.def.target == Target::DrawScale {\n            recalc_draw_scale = true;\n            given.push(format!(",
      "            continue;\n        };\n        o.running = pick;\n        if o.def.key == \"scaling_mode\" {\n            ask_render_scale(o);\n        }\n        if o.def.target == Target::DrawScale {\n            recalc_draw_scale = true;\n            given.push(format!("
    ]
  ],
  "crates/larp-gpu/src/sampler.rs": [
    [
      "pub(crate) fn console(words: &[u32; 27]) -> D3D12_SAMPLER_DESC {",
      "pub(crate) fn secondary_lod_enabled() -> bool {\n    static ENABLED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();\n    *ENABLED.get_or_init(|| std::env::var_os(\"LARP_SECONDARY_LOD_BIAS\").is_none_or(|v| v != \"0\"))\n}\n\npub(crate) fn secondary_lod_present(words: &[u32; 27]) -> bool {\n    let secondary = f32::from_bits(words[12]);\n    secondary_lod_enabled() && secondary.is_finite() && secondary != 0.0\n}\n\nfn combined_lod(first: f32, secondary: f32) -> f32 {\n    let first = if first.is_finite() { first } else { 0.0 };\n    let secondary = if secondary.is_finite() { secondary.clamp(-2.0, 31.0 / 16.0) } else { 0.0 };\n    let result = if secondary == 0.0 { first } else { first + secondary };\n    result.clamp(D3D12_MIP_LOD_BIAS_MIN, D3D12_MIP_LOD_BIAS_MAX)\n}\n\n#[test]\nfn peer_secondary_lod_bounds_and_signed_zero() {\n    assert_eq!(combined_lod(0.0, -1.585), -1.585);\n    assert_eq!(combined_lod(0.5, -1.5), -1.0);\n    assert_eq!(combined_lod(0.0, -20.0), -2.0);\n    assert_eq!(combined_lod(0.0, 20.0), 31.0 / 16.0);\n    assert_eq!(combined_lod(-0.0, 0.0).to_bits(), (-0.0f32).to_bits());\n    assert_eq!(combined_lod(f32::NAN, 1.0), 1.0);\n    assert_eq!(combined_lod(0.5, f32::INFINITY), 0.5);\n    assert_eq!(combined_lod(15.0, 1.0), D3D12_MIP_LOD_BIAS_MAX);\n}\n\npub(crate) fn console(words: &[u32; 27]) -> D3D12_SAMPLER_DESC {"
    ],
    [
      "        bias: f(11),",
      "        bias: if secondary_lod_present(words) { combined_lod(f(11), f(12)) } else { f(11) },"
    ]
  ],
  "crates/larp-gpu/src/mip_bias.rs": [
    [
      "pub(crate) fn adjust_console(words: &[u32; 27]) -> D3D12_SAMPLER_DESC {\n    adjust(crate::sampler::console(words))\n}",
      "fn peer_auto_already_supplied(mode: Mode, secondary: bool) -> bool {\n    secondary && matches!(mode, Mode::Auto | Mode::AutoSoft)\n}\n\n#[test]\nfn peer_secondary_bias_is_not_counted_twice() {\n    assert!(peer_auto_already_supplied(Mode::Auto, true));\n    assert!(peer_auto_already_supplied(Mode::AutoSoft, true));\n    assert!(!peer_auto_already_supplied(Mode::Auto, false));\n    assert!(!peer_auto_already_supplied(Mode::Offset(-0.5), true));\n    assert!(!peer_auto_already_supplied(Mode::Off, true));\n}\n\npub(crate) fn adjust_console(words: &[u32; 27]) -> D3D12_SAMPLER_DESC {\n    let desc = crate::sampler::console(words);\n    if peer_auto_already_supplied(mode(), crate::sampler::secondary_lod_present(words)) {\n        desc\n    } else {\n        adjust(desc)\n    }\n}"
    ]
  ],
  "crates/larp-gpu/src/capture.rs": [
    [
      "        if let Some(rgba) = to_rgba(f.Format.0 as u32, f.Width as usize, f.Height as usize, pitch, rows) {",
      "        let format = peer_capture_format(f.Format.0 as u32, d.Flags.contains(D3D12_RESOURCE_FLAG_ALLOW_DEPTH_STENCIL));\n        if let Some(rgba) = to_rgba(format, f.Width as usize, f.Height as usize, pitch, rows) {"
    ],
    [
      "#[cfg(any(test, feature = \"diagnostics\"))]\n/// Rows of a host format",
      "#[cfg(any(test, feature = \"diagnostics\"))]\nfn peer_capture_format(format: u32, depth: bool) -> u32 {\n    if format == 53 && depth { 56 } else { format }\n}\n\n#[test]\nfn peer_r16_typeless_uses_depth_interpretation_only_for_depth() {\n    assert_eq!(peer_capture_format(53, true), 56);\n    assert_eq!(peer_capture_format(53, false), 53);\n    assert_eq!(peer_capture_format(54, true), 54);\n    let rows = [0, 0, 0, 64, 0, 128];\n    assert_eq!(to_rgba(peer_capture_format(53, true), 3, 1, 6, &rows),\n        Some(vec![0, 0, 0, 255, 127, 127, 127, 255, 255, 255, 255, 255]));\n}\n\n#[cfg(any(test, feature = \"diagnostics\"))]\n/// Rows of a host format"
    ]
  ]
}


def main(root):
    pending = []
    for path, edits in EDITS.items():
        file = root / path
        text = file.read_text(encoding="utf-8")
        for before, after in edits:
            count = text.count(before)
            if count != 1:
                raise RuntimeError(f"{path}: expected one source anchor, found {count}: {before[:160]!r}")
            text = text.replace(before, after, 1)
        pending.append((file, text))
    for path, text in pending:
        path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
