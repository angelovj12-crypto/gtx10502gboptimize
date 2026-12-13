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
    start = text.index("if let Some(ms_shader) = mesh")
    end = text.index("let create_cs =", start)
    region = text[start:end]
    if "let ps_translated =" in region and "t.host.dxil.as_slice()" in region:
        import re
        pattern = r"(?m)^([ \t]*)let ps_translated = [^\n]+;\n[ \t]*let ps_dxil = ps_translated\.map\(\|t\| t\.host\.dxil\.as_slice\(\)\);"
        region2, count = re.subn(pattern, """            let ps_bytes = match stages.get(1) {
                Some(&(s, _, sq)) => Some(s.dxil_bytes(sq, fallback)?),
                None => None,
            };
            let ps_dxil = ps_bytes.as_deref();""", region)
        if count != 1:
            raise RuntimeError("unrecognized mesh pixel shader setup: " + region[-1400:])
        text = text[:start] + region2 + text[end:]
    elif "dxil_bytes(" not in region or "let ps_dxil" not in region:
        raise RuntimeError("unrecognized mesh pixel shader setup: " + region[-1400:])
    else:
        print("GCN: preserving existing mesh DXIL lookup")
        print(region[-850:])
    if "create_cs(&ms_translated.host.dxil)" in text:
        text = replace_once(text, "let create_cs = |dxil: &[u8]|", "let gcn_ms_dxil = ms_shader.dxil_bytes(false, fallback)?;\n            let create_cs = |dxil: &[u8]|")
        text = replace_once(text, "create_cs(&ms_translated.host.dxil)", "create_cs(&gcn_ms_dxil)")
    return text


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


def main(root):
    gpu = "crates/larp-gpu/src/"
    shader = "crates/larp-shader/src/emit/"
    edits = [
        (gpu + "host.rs", update_host),
        (gpu + "shader_cache.rs", update_cache),
        (gpu + "pipeline.rs", update_pipeline),
        (gpu + "pipeline/host.rs", update_mesh_pipeline),
        (shader + "mesh_emu.rs", update_mesh_tests),
        (gpu + "cardmem.rs", update_cardmem),
    ]
    pending = [(root / path, change((root / path).read_text(encoding="utf-8"))) for path, change in edits]
    for path, result in pending:
        path.write_text(result, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
