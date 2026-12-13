import sys
from pathlib import Path

def edit(s, a, b):
    if s.count(a) != 1:
        raise RuntimeError(f"source anchor {a[:150]!r}: {s.count(a)}")
    return s.replace(a, b, 1)

def history(s):
    for a,b in [
        ('const DRAWN_FILE: &str = "drawn-pipelines.txt";','const DRAWN_FILE: &str = "drawn-pipelines.txt";\nconst DISPATCHED_FILE: &str = "dispatched-compute.txt";'),
        ('    fresh_drawn: Vec<String>,','    fresh_drawn: Vec<String>,\n    dispatched: HashSet<String>,\n    fresh_dispatched: Vec<String>,'),
        ('pub(crate) fn waiting() -> bool {','pub(crate) fn note_dispatched(key: &str) {\n    if super::blobs::dir().is_none() { return; }\n    let mut noted = NOTED.lock().unwrap_or_else(|e| e.into_inner());\n    let noted = noted.get_or_insert_with(Noted::default);\n    if noted.dispatched.insert(key.to_owned()) {\n        noted.fresh_dispatched.push(key.to_owned());\n    }\n}\n\npub(crate) fn waiting() -> bool {'),
        ('                || !n.fresh_drawn.is_empty()','                || !n.fresh_drawn.is_empty()\n                || !n.fresh_dispatched.is_empty()'),
        ('    drawn: HashSet<String>,\n}\n\nstatic DISK','    drawn: HashSet<String>,\n    dispatched: HashSet<String>,\n}\n\nstatic DISK'),
        ('        drawn: read_keys(&dir.join(DRAWN_FILE)),','        drawn: read_keys(&dir.join(DRAWN_FILE)),\n        dispatched: read_keys(&dir.join(DISPATCHED_FILE)),'),
        ('let (fresh, fresh_shaders, fresh_quads, fresh_drawn) = {','let (fresh, fresh_shaders, fresh_quads, fresh_drawn, fresh_dispatched) = {'),
        ('            std::mem::take(&mut noted.fresh_drawn),','            std::mem::take(&mut noted.fresh_drawn),\n            std::mem::take(&mut noted.fresh_dispatched),'),
        ('&& fresh_drawn.is_empty() {','&& fresh_drawn.is_empty() && fresh_dispatched.is_empty() {'),
        ('    let put_back = |new_shaders, new, new_quads: Vec<String>, new_drawn: Vec<String>| {','    let new_dispatched: Vec<_> = fresh_dispatched.into_iter().filter(|key| !disk.dispatched.contains(key)).collect();\n    let put_back = |new_shaders, new, new_quads: Vec<String>, new_drawn: Vec<String>, new_dispatched: Vec<String>| {'),
        ('            noted.fresh_drawn.extend(new_drawn);','            noted.fresh_drawn.extend(new_drawn);\n            noted.fresh_dispatched.extend(new_dispatched);'),
        ('put_back(new_shaders, new, new_quads, new_drawn);','put_back(new_shaders, new, new_quads, new_drawn, new_dispatched);'),
        ('put_back(Vec::new(), new, new_quads, new_drawn);','put_back(Vec::new(), new, new_quads, new_drawn, new_dispatched);'),
        ('put_back(Vec::new(), Vec::new(), new_quads, new_drawn);','put_back(Vec::new(), Vec::new(), new_quads, new_drawn, new_dispatched);'),
        ('put_back(Vec::new(), Vec::new(), Vec::new(), new_drawn);','put_back(Vec::new(), Vec::new(), Vec::new(), new_drawn, new_dispatched);'),
        ('    Some(Ok((count, disk.keys.len())))','    if !new_dispatched.is_empty() {\n        match append_keys(&dir.join(DISPATCHED_FILE), &new_dispatched) {\n            Ok(()) => disk.dispatched.extend(new_dispatched),\n            Err(e) => {\n                put_back(Vec::new(), Vec::new(), Vec::new(), Vec::new(), new_dispatched);\n                return Some(Err(e));\n            }\n        }\n    }\n    Some(Ok((count, disk.keys.len())))'),
        ('type Shaders = Vec<(&\'static str, String)>;', 'pub(crate) fn dispatched() -> HashSet<String> {\n    let Some(dir) = super::blobs::dir() else { return HashSet::new() };\n    read_keys(&dir.join(DISPATCHED_FILE)).into_iter()\n        .filter(|key| key.len() == 32 && key.bytes().all(|b| b.is_ascii_hexdigit()))\n        .collect()\n}\n\ntype Shaders = Vec<(&\'static str, String)>;')
    ]:
        s=edit(s,a,b)
    return s

def preload(s):
    for spaces in (16,8):
        p=' '*spaces
        s=edit(s,p+'if !p.computes() {\n'+p+'    super::created::note_drawn(&p.key);',p+'if p.computes() {\n'+p+'    super::created::note_dispatched(&p.key);\n'+p+'} else {\n'+p+'    super::created::note_drawn(&p.key);')
    s=edit(s,'fn preload_on_creation(lazy: bool, compute: bool, tier: u8) -> bool {', '''const MIN_COMPUTE_HISTORY: usize = 50;

fn preload_compute(lazy: bool, asked: bool, history: usize, known: bool, essential: bool) -> bool {
    !lazy || !asked || history < MIN_COMPUTE_HISTORY || known || essential
}

fn compute_history() -> &'static HashSet<String> {
    static HISTORY: OnceLock<HashSet<String>> = OnceLock::new();
    HISTORY.get_or_init(super::created::dispatched)
}

fn selective_compute() -> bool {
    static ENABLED: OnceLock<bool> = OnceLock::new();
    *ENABLED.get_or_init(|| std::env::var("LARP_LAZY_COMPUTE").is_ok_and(|v|
        matches!(v.trim().to_ascii_lowercase().as_str(), "1" | "on" | "true" | "yes")))
}

fn preload_on_creation(lazy: bool, compute: bool, tier: u8) -> bool {''')
    s=edit(s,'    if preload_on_creation(lazy, p.computes(), p.preload_tier()) {','''    let should_queue = if p.computes() && lazy && selective_compute() {
        let history = compute_history();
        preload_compute(true, true, history.len(), history.contains(p.key()),
            p.shaders.iter().any(|shader| shader.cull))
    } else {
        preload_on_creation(lazy, p.computes(), p.preload_tier())
    };
    if should_queue {''')
    s=edit(s,'tracing::info!(drawn = prior_draws().len(), "pipelines: selective startup for lazy compilation");','''tracing::info!(drawn = prior_draws().len(),
                dispatched = if selective_compute() { compute_history().len() } else { 0 },
                selective_compute = selective_compute() && compute_history().len() >= MIN_COMPUTE_HISTORY,
                "pipelines: selective startup for lazy compilation");''')
    s=edit(s,'    start(p, REQUESTED);\n    if p.shaders.iter().any(|shader| shader.cull) {','    start(p, REQUESTED);\n    if p.computes() && lazy_pipelines() && selective_compute() {\n        wait_for(p, frame);\n    } else if p.shaders.iter().any(|shader| shader.cull) {')
    s=edit(s,'    use super::*;\n','''    use super::*;

    #[test]
    fn peer_compute_preload_requires_opt_in_and_history() {
        assert!(preload_compute(false, true, 100, false, false));
        assert!(preload_compute(true, false, 100, false, false));
        assert!(preload_compute(true, true, 49, false, false));
        assert!(preload_compute(true, true, 50, true, false));
        assert!(preload_compute(true, true, 50, false, true));
        assert!(!preload_compute(true, true, 50, false, false));
    }
''')
    return s

def fsr(s):
    s=edit(s,'|| (upscaler == DLSS\n            && matches!(output,','|| (matches!(upscaler, DLSS | FSR)\n            && matches!(output,')
    s=edit(s,'DLAA requires DLSS, scale 1.0','Native mode needs DLSS or FSR, scale 1.0')
    s=edit(s,'fn series_s_native_requires_checked_pools_dlss_and_an_exact_supported_output()','fn series_s_native_requires_checked_pools_a_pc_upscaler_and_an_exact_supported_output()')
    s=edit(s,'            assert_eq!(resolved_scale(1.0, s, DLSS, Some((w, h))), 1.0);','            assert_eq!(resolved_scale(1.0, s, DLSS, Some((w, h))), 1.0);\n            assert_eq!(resolved_scale(1.0, s, FSR, Some((w, h))), 1.0);')
    s=edit(s,'            assert_eq!(resolved_scale(1.0, s, DLSS, output), QUALITY);','            assert_eq!(resolved_scale(1.0, s, DLSS, output), QUALITY);\n            assert_eq!(resolved_scale(1.0, s, FSR, output), QUALITY);')
    return edit(s,'let ok = Some((1280, 720));\n        for backend in [OWN, FSR, XESS] {','let ok = Some((1280, 720));\n        for backend in [OWN, XESS] {')

def host(s):
    s=edit(s,'    SUBMISSION_US[1].fetch_add(us, Ordering::Relaxed);','    SUBMISSION_US[1].fetch_add(us, Ordering::Relaxed);\n    crate::cardmem::peer_waited(us);')
    s=edit(s,'        SUBMISSION_US[1].fetch_add(gpu_us, Ordering::Relaxed);','        SUBMISSION_US[1].fetch_add(gpu_us, Ordering::Relaxed);\n        crate::cardmem::peer_waited(gpu_us);')
    return edit(s,'        Some([own.Budget, own.CurrentUsage, shared.Budget, shared.CurrentUsage])','        crate::cardmem::peer_shared_sample(shared.Budget, shared.CurrentUsage);\n        Some([own.Budget, own.CurrentUsage, shared.Budget, shared.CurrentUsage])')

def pressure(s):
    s=edit(s,'const RAISE_FRAMES: u32 = 8;', '''static PEER_WAIT_US: AtomicU64 = AtomicU64::new(0);

fn shared_level(previous: u64, budget: u64, used: u64) -> u64 {
    if budget == 0 { return 0; }
    let pct = u128::from(used) * 100 / u128::from(budget);
    if pct >= 88 || (previous == 2 && pct >= 80) { 2 }
    else if pct >= 80 || (previous != 0 && pct >= 70) { 1 }
    else { 0 }
}

pub(crate) fn peer_shared_sample(budget: u64, used: u64) {
    static LEVEL: AtomicU64 = AtomicU64::new(0);
    let old = LEVEL.load(Relaxed);
    let next = shared_level(old, budget, used);
    if old != next && LEVEL.compare_exchange(old, next, Relaxed, Relaxed).is_ok() {
        tracing::info!(level = next, previous = old, budget_mb = budget >> 20, used_mb = used >> 20,
            "WDDM non-local memory pressure (0 normal, 1 high, 2 critical)");
    }
}

pub(crate) fn peer_waited(us: u64) {
    PEER_WAIT_US.fetch_add(us, Relaxed);
}

fn near_paging(f: Figures, elapsed_us: u64, waited_us: u64) -> bool {
    let margin = (384u64 << 20).min(f.system / 8);
    f.system != 0 && elapsed_us >= 1_000_000 && elapsed_us <= 3_000_000
        && f.used.saturating_add(margin) >= f.system
        && waited_us >= elapsed_us / 4
}

fn stall_streak(previous: u8, hot: bool) -> u8 {
    if hot { previous.saturating_add(1).min(2) } else { 0 }
}

fn paging_stall(card: Option<Figures>) -> bool {
    static SAMPLE: Mutex<Option<(Instant, u8)>> = Mutex::new(None);
    let mut state = SAMPLE.lock().unwrap_or_else(|e| e.into_inner());
    let now = Instant::now();
    let Some((at, streak)) = *state else {
        PEER_WAIT_US.swap(0, Relaxed);
        *state = Some((now, 0));
        return false;
    };
    let elapsed = now.duration_since(at);
    if elapsed < Duration::from_secs(1) { return streak >= 2; }
    let waited = PEER_WAIT_US.swap(0, Relaxed);
    let hot = card.is_some_and(|f| near_paging(f, elapsed.as_micros() as u64, waited));
    let next = stall_streak(streak, hot);
    if next == 2 && streak != 2 {
        tracing::warn!(waited_ms = waited / 1000, interval_ms = elapsed.as_millis() as u64,
            "streaming: sustained GPU waits near the WDDM local budget; restraining elastic growth");
    }
    *state = Some((now, next));
    next >= 2
}

const RAISE_FRAMES: u32 = 8;''')
    s=edit(s,'    let card_limit = card.map_or(0, |f| card_pressure_limit(f, margin_pct));','''    let paging = paging_stall(card);
    let stalled = paging && margin_pct != 0 && larp_shader::emit::mesh_emulation();
    let card_limit = card.map_or(0, |f| card_pressure_limit(f, margin_pct))
        .max(if stalled { CARD_OVER_MOST } else { 0 });''')
    s=edit(s,'        let room = if !credit_texture_heap_room(f, margin_pct, larp_shader::emit::mesh_emulation()) {','        let room = if stalled || !credit_texture_heap_room(f, margin_pct, larp_shader::emit::mesh_emulation()) {')
    s=edit(s,'        crate::pager::elastic_tick(f.used, room, stream_target(f, margin_pct));','''        let target = stream_target(f, margin_pct);
        crate::pager::elastic_tick(f.used, room, if stalled { target.min(f.used) } else { target });''')
    s=edit(s,'    fn nomesh_elastic_growth_does_not_credit_heap_slack_at_stream_target() {','''    fn peer_paging_needs_near_budget_and_sustained_waits() {
        let budget = 6u64 << 30;
        let f = Figures { budget, system: budget, used: budget - (256 << 20) };
        assert!(near_paging(f, 1_000_000, 250_000));
        assert!(!near_paging(f, 1_000_000, 249_999));
        assert!(!near_paging(f, 4_000_000, 4_000_000));
        assert!(!near_paging(Figures { used: budget - (512 << 20), ..f }, 1_000_000, 900_000));
        assert!(!near_paging(Figures { system: 0, ..f }, 1_000_000, 900_000));
        assert_eq!(stall_streak(stall_streak(0, true), true), 2);
        assert_eq!(stall_streak(2, false), 0);
        assert_eq!(shared_level(0, 100, 79), 0);
        assert_eq!(shared_level(0, 100, 80), 1);
        assert_eq!(shared_level(1, 100, 88), 2);
        assert_eq!(shared_level(2, 100, 82), 2);
        assert_eq!(shared_level(2, 100, 79), 1);
        assert_eq!(shared_level(1, 100, 69), 0);
        assert_eq!(shared_level(2, 0, 100), 0);
    }

    #[test]
    fn nomesh_elastic_growth_does_not_credit_heap_slack_at_stream_target() {''')
    return s

def manifest(s):
    return edit(s,'const RUNTIME_ONLY: &[&str] = &[','const RUNTIME_ONLY: &[&str] = &[\n    "LARP_LAZY_COMPUTE",')

def descriptor(s):
    s=edit(s,'fn null_sampler(at: D3D12_CPU_DESCRIPTOR_HANDLE) {','''fn peer_heap_matches(sampler: bool, view: &View) -> bool {
    sampler == matches!(view, View::Sampler(_) | View::ConsoleSampler(_))
}

fn peer_wrong_heap(sampler: bool) {
    static COUNT: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
    let count = COUNT.fetch_add(1, std::sync::atomic::Ordering::Relaxed) + 1;
    if count.is_power_of_two() {
        tracing::warn!(sampler_heap = sampler, count, "descriptor record rejected: wrong heap type");
    }
}

fn null_sampler(at: D3D12_CPU_DESCRIPTOR_HANDLE) {''')
    s=edit(s,'''        let stand_in = match view_at(key as u32, (key >> 32) as u32) {
            Some(view) => neutral_for(&view, self.cpu(index)),
            None => {
                null_view(self.cpu(index));
                None
            }
        };''','''        let stand_in = if self.sampler {
            self.null_sampler(index);
            None
        } else {
            match view_at(key as u32, (key >> 32) as u32) {
                Some(view) if peer_heap_matches(false, &view) => neutral_for(&view, self.cpu(index)),
                _ => {
                    null_view(self.cpu(index));
                    None
                }
            }
        };''')
    s=edit(s,'    pub(crate) fn make_held(&self, index: u32, view: &View) -> Option<ID3D12Resource> {','''    pub(crate) fn make_held(&self, index: u32, view: &View) -> Option<ID3D12Resource> {
        if !peer_heap_matches(self.sampler, view) {
            peer_wrong_heap(self.sampler);
            self.make_null(index);
            return None;
        }''')
    s=edit(s,'        let stand_in = if kept.is_none() { neutral_for(view, self.cpu(index)) } else { None };','''        let stand_in = if kept.is_some() {
            None
        } else if self.sampler {
            self.null_sampler(index);
            None
        } else {
            neutral_for(view, self.cpu(index))
        };''')
    s=edit(s,'    pub(crate) fn make_null_for(&self, index: u32, view: &View) {','''    pub(crate) fn make_null_for(&self, index: u32, view: &View) {
        if !peer_heap_matches(self.sampler, view) {
            peer_wrong_heap(self.sampler);
            self.make_null(index);
            return;
        }
        if self.sampler {
            self.null_sampler(index);
            self.set_shift(index, 0);
            return;
        }''')
    s=edit(s,'''            let stand_in = if kept.is_none() && !self.sampler {
                neutral_for(&view, self.cpu(index))
            } else {
                None
            };''','''            let stand_in = if kept.is_some() {
                None
            } else if self.sampler {
                self.null_sampler(index);
                None
            } else {
                neutral_for(&view, self.cpu(index))
            };''')
    s=edit(s,'                    && let Some(view) = view_at(i, generation)\n','                    && let Some(view) = view_at(i, generation)\n                    && peer_heap_matches(self.sampler, &view)\n')
    s=edit(s,'        let view = (tag == VIEW_TAG).then(|| view_at(i, generation)).flatten();','''        let view = (tag == VIEW_TAG).then(|| view_at(i, generation)).flatten();
        if view.as_ref().is_some_and(|v| !peer_heap_matches(self.sampler, v)) {
            peer_wrong_heap(self.sampler);
            self.clear_stale(&mut made, index);
            crate::texevents::not_shown(handle);
            return None;
        }''')
    s=edit(s,'mod tests {','''mod tests {
    #[test]
    fn peer_descriptor_heap_classes_are_disjoint() {
        use super::{View, peer_heap_matches};
        for resource in [View::Constant(0, 256), View::Shader(0, None), View::Unordered(0, 0, None)] {
            assert!(peer_heap_matches(false, &resource));
            assert!(!peer_heap_matches(true, &resource));
        }
        for sampler in [View::Sampler([0; 13]), View::ConsoleSampler([0; 27])] {
            assert!(peer_heap_matches(true, &sampler));
            assert!(!peer_heap_matches(false, &sampler));
        }
    }
''')
    return s

def main(root):
    src=root/"crates/larp-gpu/src"
    changes={"pipeline/created.rs": history, "pipeline/make.rs": preload, "dlss.rs": fsr, "host.rs": host, "cardmem.rs": pressure, "pipeline/manifest.rs": manifest, "descriptor/host.rs": descriptor}
    pending=[(src/path, fn((src/path).read_text(encoding="utf-8"))) for path,fn in changes.items()]
    for path, body in pending:
        path.write_text(body, encoding="utf-8", newline="\n")

if __name__=="__main__":
    main(Path(sys.argv[1]))
