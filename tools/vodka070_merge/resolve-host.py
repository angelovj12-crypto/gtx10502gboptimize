import sys;from resolve070 import *
f='crates/larp-gpu/src/host.rs'; p=Path('merge070')/f
resolve(f,['+','t','t','t','t','t','+','o','o','o','o','o','o','t','t','o','o','t','o'])
s=p.read_text(encoding="utf-8")
s=s.replace('let (device, selected, desc) = select_device(usage)?;', '''let (device, selected, desc) = select_device(usage)?;
        require_shader_caps(&device);
        require_ray_queries(&device)?;
        if std::env::var("LARP_LEGACY_BARRIERS").ok().as_deref() == Some("1") || enhanced_barriers(&device).is_err() {
            select_legacy(&device)?;
        }''',1)
# Prefer the user's selected physical adapter, and retain enhanced/legacy capabilities.
old='''    let mut last_error = None;
    let usable = adapters.into_iter().filter_map(|(adapter, desc)| {'''
new='''    let requested = std::env::var("LARP_ADAPTER").ok().filter(|v| !v.trim().is_empty());
    let mut last_error = None;
    let usable = adapters.into_iter().enumerate().filter_map(|(index, (adapter, desc))| {
        if let Some(requested) = requested.as_deref().map(str::trim) {
            let name = String::from_utf16_lossy(&desc.Description);
            let matched = requested.parse::<usize>().map_or_else(|_| name.to_lowercase().contains(&requested.to_lowercase()), |n| n == index);
            if !matched { return None; }
        }'''
assert old in s;s=s.replace(old,new,1)
s=s.replace('''        enhanced_barriers(&device)?;
        let mut arch''','''        let requested = std::env::var("LARP_LEGACY_BARRIERS").ok();
        if requested.as_deref() == Some("1") {
            validate_legacy(&device)?;
        } else if let Err(e) = enhanced_barriers(&device) {
            if requested.as_deref() == Some("0") { return Err(e); }
            validate_legacy(&device)?;
        }
        let mut arch''',1)
s=s.replace('''let rdna2 = amd && larp_shader::emit::rdna2_device(desc.DeviceId);''','''let rdna2 = amd && (larp_shader::emit::rdna2_device(desc.DeviceId)
            || mesh_shaders_supported(&device) == Some(false));''',1)
# Preserve benchmark recording, use upstream hitch metrics.
s=s.replace('let dt_us = (now - before).as_micros().min(u128::from(u32::MAX)) as u32;\n            self.intervals.push(dt_us);', 'let interval = now.saturating_duration_since(before);\n            let dt_us = interval.as_micros().min(u128::from(u32::MAX)) as u32;\n            self.intervals.push(dt_us);\n            crate::benchmark::record(hwnd.0 as usize, now, interval);',1)
p.write_text(s, encoding="utf-8", newline="\n")
