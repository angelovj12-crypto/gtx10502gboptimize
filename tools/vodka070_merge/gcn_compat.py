import sys
from pathlib import Path


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise RuntimeError(f"expected one source anchor: {before[:120]!r}")
    return text.replace(before, after, 1)


def update_host(text):
    old = "larp_shader::emit::set_host_max_wave(o1.WaveLaneCountMax);"
    if old in text:
        text = replace_once(text, old, """larp_shader::emit::set_host_wave_range(o1.WaveLaneCountMin, o1.WaveLaneCountMax);
            if larp_shader::emit::host_wave64_only() {
                tracing::info!("Wave64-only adapter: partition logical Wave32 on physical Wave64");
            }""")
    elif "larp_shader::emit::set_host_wave_range(o1.WaveLaneCountMin," not in text:
        raise RuntimeError("missing hardware wave-range initialization")
    anchor = "let mut o1 = D3D12_FEATURE_DATA_D3D12_OPTIONS1::default();"
    return replace_once(text, anchor, """let mut binding_caps = D3D12_FEATURE_DATA_D3D12_OPTIONS::default();
        if device.CheckFeatureSupport(
            D3D12_FEATURE_D3D12_OPTIONS, (&raw mut binding_caps).cast(),
            size_of_val(&binding_caps) as u32,
        ).is_ok() {
            tracing::info!(binding_tier = binding_caps.ResourceBindingTier.0, "host device: resource binding");
        }
        """ + anchor)


def update_cache(text):
    if "host_wave64_only()" in text:
        return text
    anchor = "hash.update(&[u8::from(larp_shader::emit::host_uses_wave32())]);"
    return replace_once(text, anchor, anchor + """
        hash.update(&[u8::from(larp_shader::emit::host_wave64_only())]);""")


def update_pipeline(text):
    text = replace_once(text, "fn quad_mask_stage(first: &Shader)", "fn quad_mask_stage(first: &Shader, fallback: bool)")
    text = replace_once(text, "    let first_dxil = first.dxil_bytes(false, false)?;", """    let translated = if fallback && first.translated().is_some_and(|t| t.replaced) {
        first.unreplaced_translated()?
    } else {
        first.translated()?
    };
    let first_dxil: Arc<[u8]> = if let Some(mesh) = translated.host.mesh_emu.as_ref() {
        match larp_shader::emit::unpack_vertex_shader(mesh, None) {
            Ok(vs) => Arc::from(vs),
            Err(error) => {
                tracing::warn!(first = %first.hash, %error, "quad mask variant: mesh unpack vertex shader failed");
                return None;
            }
        }
    } else {
        first.dxil_bytes(false, fallback)?
    };""")
    return text


def update_mesh_pipeline(text):
    text = replace_once(text, "super::quad_mask_stage(first)?", "super::quad_mask_stage(first, fallback)?")
    anchor = "            let ps_dxil = dxils.get(1).and_then(Option::as_deref);"
    return replace_once(text, anchor, """            let ps_dxil = if stages.len() > 1 {
                Some(dxils.get(1)?.as_deref()?)
            } else {
                None
            };""")


def update_mesh_tests(text):
    anchor = "    fn sample_emu() -> MeshEmu {"
    return replace_once(text, anchor, """    #[test]
    fn emulated_mesh_depth_quad_mask_uses_unpack_position() {
        let layout = sample_emu();
        let unpack = unpack_vertex_shader(&layout, None).expect("position-producing unpack VS");
        let mask = crate::emit::quad_mask_ps(&unpack).expect("quad mask pixel shader");
        assert!(!mask.dxil.is_empty());
        let linked = unpack_vertex_shader(&layout, Some(&mask.dxil)).expect("linked unpack VS");
        let linked_mask = crate::emit::quad_mask_ps(&linked).expect("linked position signature");
        assert!(!linked_mask.dxil.is_empty());
    }

""" + anchor)


def update_cardmem(text):
    text = replace_once(text, """fn stream_margin_pct_from(value: Option<&str>) -> u64 {
    value.and_then(|v| v.trim().parse::<u64>().ok()).filter(|&v| v <= 20).unwrap_or(STREAM_MARGIN_DEFAULT)
}""", """fn stream_margin_pct_for(value: Option<&str>, dedicated: u64) -> u64 {
    let default = if (5 * 1024_u64.pow(3)..=6 * 1024_u64.pow(3)).contains(&dedicated) {
        2
    } else {
        STREAM_MARGIN_DEFAULT
    };
    value.and_then(|v| v.trim().parse::<u64>().ok()).filter(|&v| v <= 20).unwrap_or(default)
}""")
    text = replace_once(text, """        let pct = stream_margin_pct_from(std::env::var("LARP_STREAM_PRESSURE_MARGIN_PCT").ok().as_deref());
        tracing::info!(pct, "streaming pressure: VRAM headroom percentage");""", """        let dedicated = crate::host::host().map_or(0, |h| h.adapter_memory());
        let pct = stream_margin_pct_for(std::env::var("LARP_STREAM_PRESSURE_MARGIN_PCT").ok().as_deref(), dedicated);
        tracing::info!(pct, dedicated_mb = dedicated >> 20, "streaming pressure: VRAM headroom percentage");""")
    text = replace_once(text, """        assert_eq!(stream_margin_pct_from(None), 5);
        assert_eq!(stream_margin_pct_from(Some(" 0 ")), 0);
        assert_eq!(stream_margin_pct_from(Some("10")), 10);
        for invalid in ["-1", "abc", "100", ""] {
            assert_eq!(stream_margin_pct_from(Some(invalid)), 5);
        }""", """        let gib = 1024_u64.pow(3);
        assert_eq!(stream_margin_pct_for(None, 0), 5);
        assert_eq!(stream_margin_pct_for(None, 4 * gib), 5);
        assert_eq!(stream_margin_pct_for(None, 6 * gib), 2);
        assert_eq!(stream_margin_pct_for(None, 8 * gib), 5);
        assert_eq!(stream_margin_pct_for(None, 16 * gib), 5);
        assert_eq!(stream_margin_pct_for(Some(" 0 "), 6 * gib), 0);
        assert_eq!(stream_margin_pct_for(Some("10"), 6 * gib), 10);
        for invalid in ["-1", "abc", "100", ""] {
            assert_eq!(stream_margin_pct_for(Some(invalid), 0), 5);
            assert_eq!(stream_margin_pct_for(Some(invalid), 6 * gib), 2);
        }""")
    return text


def update_pressure_growth(text):
    anchor = "fn stream_target(f: Figures, pct: u64) -> u64 {"
    text = replace_once(text, anchor, """fn credit_texture_heap_room(f: Figures, pct: u64, nomesh: bool) -> bool {
    !nomesh || f.budget == 0 || f.used < stream_target(f, pct)
}

""" + anchor)
    text = replace_once(text, """        // #101: fragmented free space is not extra budget on an over-budget NoMesh card.
        let room = if f.budget != 0 && f.used >= f.budget && larp_shader::emit::mesh_emulation() {""", """        let room = if !credit_texture_heap_room(f, margin_pct, larp_shader::emit::mesh_emulation()) {""")
    anchor = "    fn early_pressure_margin_can_restore_the_previous_policy() {"
    return replace_once(text, anchor, """    fn nomesh_elastic_growth_does_not_credit_heap_slack_at_stream_target() {
        let budget = 8u64 << 30;
        let mut figures = Figures { budget, system: budget, used: 0 };
        let target = stream_target(figures, 5);
        figures.used = target - 1;
        assert!(credit_texture_heap_room(figures, 5, true));
        figures.used = target;
        assert!(!credit_texture_heap_room(figures, 5, true));
        assert!(credit_texture_heap_room(figures, 5, false));
        figures.used = budget;
        assert!(!credit_texture_heap_room(figures, 5, true));
        assert!(credit_texture_heap_room(Figures { budget: 0, system: 0, used: 0 }, 5, true));
    }

    #[test]
""" + anchor)


def update_rounded_point(text):
    text = replace_once(text, """                    let last = self.s.m.bin(c, Bin::Sub, levels, one);
                    self.s.op(c, "binary.i32", Attr::ReadNone, i32t, 40, &[mip, last])""", """                    let levels = self.s.op(c, "binary.i32", Attr::ReadNone, i32t, 39, &[levels, one]);
                    let last = self.s.m.bin(c, Bin::Sub, levels, one);
                    self.s.op(c, "binary.i32", Attr::ReadNone, i32t, 40, &[mip, last])""")
    return replace_once(text, """                    let n = self.s.m.extract(c, d, k as u32);
                    let n = self.s.m.cast(c, Cast::UiToFp, n, f32t);
                    let by = self.s.m.bin(c, Bin::SDiv, step, n);
                    *slot = self.s.m.bin(c, Bin::Add, *slot, by);""", """                    let n = self.s.m.extract(c, d, k as u32);
                    let one = self.s.m.i32(1);
                    let safe = self.s.op(c, "binary.i32", Attr::ReadNone, i32t, 39, &[n, one]);
                    let nonzero = self.s.m.cmp(c, pred::NE, n, zero);
                    let denom = self.s.m.cast(c, Cast::UiToFp, safe, f32t);
                    let by = self.s.m.bin(c, Bin::SDiv, step, denom);
                    let zero_f = self.s.m.f32(0);
                    let by = self.s.m.select(c, nonzero, by, zero_f);
                    *slot = self.s.m.bin(c, Bin::Add, *slot, by);""")


def update_gcn_fast(text):
    text = replace_once(text, """fn fast_enabled_for(value: Option<&str>, wine: bool, clear: bool) -> bool {
    value == Some("1") && !wine && !clear
}

pub(crate) fn fast_enabled() -> bool {
    static ON: OnceLock<bool> = OnceLock::new();
    *ON.get_or_init(|| fast_enabled_for(
        std::env::var("LARP_MESH_FAST").ok().as_deref(),
        crate::host::on_wine(),
        std::env::var_os("LARP_MESH_EMU_CLEAR").is_some_and(|v| v == "1"),
    ))
}""", """fn gcn_fast_default(amd: bool, wave64: bool, dedicated: u64) -> bool {
    amd && wave64 && dedicated >= 7 << 30
}

fn fast_enabled_for(value: Option<&str>, wine: bool, clear: bool, auto: bool) -> bool {
    !wine && !clear && match value {
        Some("1") => true,
        None => auto,
        _ => false,
    }
}

pub(crate) fn fast_enabled() -> bool {
    static ON: OnceLock<bool> = OnceLock::new();
    *ON.get_or_init(|| {
        let value = std::env::var("LARP_MESH_FAST").ok();
        let amd = larp_shader::emit::host_is_amd();
        let wave64 = larp_shader::emit::host_wave64_only();
        let dedicated = if amd && wave64 { host().map_or(0, |h| h.adapter_memory()) } else { 0 };
        let auto = gcn_fast_default(amd, wave64, dedicated);
        let enabled = fast_enabled_for(value.as_deref(), crate::host::on_wine(),
            std::env::var_os("LARP_MESH_EMU_CLEAR").is_some_and(|v| v == "1"), auto);
        tracing::info!(enabled, auto = enabled && value.is_none(), dedicated_mb = dedicated >> 20,
            "mesh fast: indexed vertex recomputation profile");
        enabled
    })
}

pub(crate) fn fast_requires_minimal() -> bool {
    std::env::var_os("LARP_MESH_FAST").is_none()
}""")
    text = replace_once(text,
        'assert_eq!(fast_enabled_for(value, wine, clear), value == Some("1") && !wine && !clear);',
        """for auto in [false, true] {
                        assert_eq!(fast_enabled_for(value, wine, clear, auto),
                            !wine && !clear && (value == Some("1") || (value.is_none() && auto)));
                    }""")
    anchor = "    fn mesh_switch_matrix() {"
    text = replace_once(text, anchor, """    fn gcn_fast_profile_preserves_low_memory_and_non_gcn_defaults() {
        assert!(gcn_fast_default(true, true, 8 << 30));
        assert!(gcn_fast_default(true, true, 16 << 30));
        assert!(!gcn_fast_default(true, true, 4 << 30));
        assert!(!gcn_fast_default(true, true, 0));
        assert!(!gcn_fast_default(true, false, 16 << 30));
        assert!(!gcn_fast_default(false, true, 16 << 30));
        assert!(!fast_enabled_for(Some("0"), false, false, true));
        assert!(!fast_enabled_for(None, true, false, true));
        assert!(!fast_enabled_for(None, false, true, true));
        assert!(fast_enabled_for(Some("1"), false, false, false));
    }

    #[test]
""" + anchor)
    return text


def update_fast_pipeline(text):
    text = replace_once(text,
        "                    Err(_) => (crate::shader_cache::mesh_vertex_shader(&ms_shader.container, &emu_meta, ps_dxil, false).ok()?, false),",
        """                    Err(_) if crate::mesh_emu::fast_requires_minimal() => return None,
                    Err(_) => (crate::shader_cache::mesh_vertex_shader(&ms_shader.container, &emu_meta, ps_dxil, false).ok()?, false),""")
    text = replace_once(text, """                let indices_only = minimal.is_some();
                let cs = match minimal {""", """                let indices_only = minimal.is_some();
                if crate::mesh_emu::fast_requires_minimal() && !indices_only {
                    return None;
                }
                let cs = match minimal {""")
    return text


def main(root):
    gpu = "crates/larp-gpu/src/"
    shader = "crates/larp-shader/src/emit/"
    edits = [
        (gpu + "host.rs", update_host),
        (gpu + "shader_cache.rs", update_cache),
        (gpu + "pipeline.rs", update_pipeline),
        (gpu + "pipeline/host.rs", lambda text: update_fast_pipeline(update_mesh_pipeline(text))),
        (gpu + "mesh_emu.rs", update_gcn_fast),
        (shader + "mesh_emu.rs", update_mesh_tests),
        (gpu + "cardmem.rs", lambda text: update_pressure_growth(update_cardmem(text))),
        (shader + "lower.rs", update_rounded_point),
    ]
    pending = [(root / path, change((root / path).read_text(encoding="utf-8"))) for path, change in edits]
    for path, result in pending:
        path.write_text(result, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
