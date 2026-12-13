import sys
from pathlib import Path


def once(text, before, after):
    if text.count(before) != 1:
        raise RuntimeError(f"expected one wave-policy anchor: {before!r}")
    return text.replace(before, after, 1)


def lower(text):
    anchor = "pub fn host_wave64_only() -> bool {"
    return once(text, anchor, """fn fixed_width_supported(required: u32, min: u32, max: u32) -> bool {
    (min == 0 || required >= min) && (max == 0 || required <= max)
}

pub fn host_fixed_wave_supported(required: u32) -> bool {
    use std::sync::atomic::Ordering::Relaxed;
    fixed_width_supported(required, HOST_MIN_WAVE.load(Relaxed), HOST_MAX_WAVE.load(Relaxed))
}

#[test]
fn peer_fixed_wave_requires_physical_hardware_bounds() {
    assert!(fixed_width_supported(32, 32, 32));
    assert!(!fixed_width_supported(64, 32, 32));
    assert!(!fixed_width_supported(32, 64, 64));
    assert!(fixed_width_supported(64, 64, 64));
    assert!(fixed_width_supported(32, 32, 64));
    assert!(fixed_width_supported(64, 32, 64));
    assert!(!fixed_width_supported(128, 32, 64));
    assert!(fixed_width_supported(64, 0, 0));
    assert!(!fixed_width_supported(64, 0, 32));
    assert!(!fixed_width_supported(16, 32, 0));
}

""" + anchor)


def emit(text):
    anchor = "pub use lower::{"
    if text.count(anchor) < 1:
        raise RuntimeError("missing lower exports")
    return text.replace(anchor, "pub use lower::host_fixed_wave_supported;\n" + anchor, 1)


def replacement(text):
    anchor = "wave_compatible(file.fixed_wave, larp_shader::emit::host_wave64_only())"
    text = once(text, anchor, """wave_compatible(file.fixed_wave, larp_shader::emit::host_wave64_only())
        && file.fixed_wave.is_none_or(larp_shader::emit::host_fixed_wave_supported)""")
    return text.replace("fixed wave width unsupported by this Wave64-only host", "fixed wave width unsupported by the host hardware")


def main(root):
    changes = {
        "crates/larp-shader/src/emit/lower.rs": lower,
        "crates/larp-shader/src/emit/mod.rs": emit,
        "crates/larp-gpu/src/shader_replace.rs": replacement,
    }
    pending = [(root / path, fn((root / path).read_text(encoding="utf-8"))) for path, fn in changes.items()]
    for path, body in pending:
        path.write_text(body, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
