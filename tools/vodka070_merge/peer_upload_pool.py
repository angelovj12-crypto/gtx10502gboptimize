import sys
from pathlib import Path

EDITS = [
  [
    "fn sweep() {",
    "const PEER_UPLOAD_MAX: u64 = 16 << 20;\nconst PEER_UPLOAD_CAP: u64 = 64 << 20;\nconst PEER_UPLOAD_COUNT: usize = 128;\nconst PEER_UPLOAD_IDLE_MS: u64 = 15_000;\nstatic PEER_UPLOAD_ROOM: AtomicBool = AtomicBool::new(false);\n\nstruct PeerUpload {\n    buffer: ID3D12Resource,\n    ptr: usize,\n}\n\nstruct PeerUploadPool<T> {\n    entries: Vec<(T, u64, u64)>,\n    bytes: u64,\n}\n\nimpl<T> PeerUploadPool<T> {\n    fn new() -> Self {\n        Self { entries: Vec::with_capacity(PEER_UPLOAD_COUNT), bytes: 0 }\n    }\n\n    fn take(&mut self, size: u64) -> Option<T> {\n        let i = self.entries.iter().rposition(|(_, stored, _)| *stored == size)?;\n        let (entry, size, _) = self.entries.swap_remove(i);\n        self.bytes -= size;\n        Some(entry)\n    }\n\n    fn give(&mut self, entry: T, size: u64, now: u64) -> Option<T> {\n        if size == 0 || size > PEER_UPLOAD_CAP.saturating_sub(self.bytes) || self.entries.len() >= PEER_UPLOAD_COUNT {\n            return Some(entry);\n        }\n        self.bytes += size;\n        self.entries.push((entry, size, now));\n        None\n    }\n\n    fn trim(&mut self, now: u64, room: bool) -> Vec<(T, u64, u64)> {\n        let removed: Vec<_> = self.entries.extract_if(.., |(_, _, at)| !room || now.saturating_sub(*at) >= PEER_UPLOAD_IDLE_MS).collect();\n        self.bytes -= removed.iter().map(|(_, size, _)| size).sum::<u64>();\n        removed\n    }\n}\n\nstatic PEER_UPLOADS: std::sync::LazyLock<Mutex<PeerUploadPool<PeerUpload>>> =\n    std::sync::LazyLock::new(|| Mutex::new(PeerUploadPool::new()));\n\nfn peer_upload_enabled() -> bool {\n    static ON: OnceLock<bool> = OnceLock::new();\n    *ON.get_or_init(|| std::env::var_os(\"LARP_LIST_UPLOAD_POOL\").is_none_or(|v| v != \"0\"))\n}\n\nfn peer_upload_bucket(bytes: u64) -> Option<u64> {\n    (bytes != 0 && bytes <= PEER_UPLOAD_MAX).then(|| bytes.max(4096).next_power_of_two())\n}\n\nfn peer_upload_headroom(physical: Option<u64>, commit: Option<u64>, pressure: u32) -> bool {\n    physical.is_some_and(|n| n >= 2 * 1024_u64.pow(3))\n        && commit.is_some_and(|n| n >= 2 * 1024_u64.pow(3))\n        && pressure < 2\n}\n\nfn peer_upload_sweep(now: u64) {\n    if !peer_upload_enabled() {\n        return;\n    }\n    let room = peer_upload_headroom(available_physical_ram(), available_commit_headroom(), crate::cardmem::pressure_level());\n    PEER_UPLOAD_ROOM.store(room, Ordering::Relaxed);\n    let removed = PEER_UPLOADS.lock().unwrap_or_else(|e| e.into_inner()).trim(now, room);\n    drop(removed);\n}\n\nfn take_peer_upload(host: &Host, bytes: u64) -> Option<(PeerUpload, u64)> {\n    if !peer_upload_enabled() || !PEER_UPLOAD_ROOM.load(Ordering::Relaxed) {\n        return None;\n    }\n    let size = peer_upload_bucket(bytes)?;\n    if let Some(entry) = PEER_UPLOADS.lock().unwrap_or_else(|e| e.into_inner()).take(size) {\n        return Some((entry, size));\n    }\n    let (buffer, ptr) = host.upload_buffer(Pool::Upload, size)?;\n    name(&buffer, || format!(\"pooled list upload {size:#x}\"));\n    Some((PeerUpload { buffer, ptr: ptr as usize }, size))\n}\n\nfn give_peer_uploads(entries: &mut Vec<(PeerUpload, u64)>) {\n    for (entry, size) in entries.drain(..) {\n        if !PEER_UPLOAD_ROOM.load(Ordering::Relaxed) || references(&entry.buffer) != 1 {\n            continue;\n        }\n        let spare = {\n            let mut pool = PEER_UPLOADS.lock().unwrap_or_else(|e| e.into_inner());\n            if PEER_UPLOAD_ROOM.load(Ordering::Relaxed) {\n                pool.give(entry, size, now_ms())\n            } else {\n                Some(entry)\n            }\n        };\n        drop(spare);\n    }\n}\n\n#[test]\nfn peer_upload_pool_reuses_bounds_and_trims() {\n    assert_eq!(peer_upload_bucket(0), None);\n    assert_eq!(peer_upload_bucket(4097), Some(8192));\n    assert_eq!(peer_upload_bucket(PEER_UPLOAD_MAX), Some(PEER_UPLOAD_MAX));\n    assert_eq!(peer_upload_bucket(PEER_UPLOAD_MAX + 1), None);\n    assert!(peer_upload_headroom(Some(3 << 30), Some(3 << 30), 0));\n    assert!(!peer_upload_headroom(Some(1 << 30), Some(3 << 30), 0));\n    assert!(!peer_upload_headroom(Some(3 << 30), None, 0));\n    assert!(!peer_upload_headroom(Some(3 << 30), Some(3 << 30), 2));\n    let mut pool = PeerUploadPool::new();\n    for n in 0..4 {\n        assert!(pool.give(n, PEER_UPLOAD_MAX, 0).is_none());\n    }\n    assert_eq!(pool.give(4, 4096, 0), Some(4));\n    assert_eq!(pool.take(PEER_UPLOAD_MAX), Some(3));\n    assert_eq!(pool.take(4096), None);\n    assert!(pool.trim(PEER_UPLOAD_IDLE_MS - 1, true).is_empty());\n    assert_eq!(pool.trim(PEER_UPLOAD_IDLE_MS, true).len(), 3);\n    assert_eq!(pool.bytes, 0);\n    assert!(pool.give(9, 4096, 0).is_none());\n    assert_eq!(pool.trim(0, false).len(), 1);\n    assert_eq!(pool.bytes, 0);\n}\n\nfn sweep() {"
  ],
  [
    "    crate::pipeline::save_lists_soon();\n    crate::drivercache::start();",
    "    peer_upload_sweep(now);\n    crate::pipeline::save_lists_soon();\n    crate::drivercache::start();"
  ],
  [
    "    uploads: Vec<ID3D12Resource>,\n    /// The bytes of `uploads`",
    "    uploads: Vec<ID3D12Resource>,\n    peer_uploads: Vec<(PeerUpload, u64)>,\n    /// The bytes of `uploads`"
  ],
  [
    "            uploads,\n            upload_bytes,",
    "            uploads,\n            peer_uploads,\n            upload_bytes,"
  ],
  [
    "        ALIVE[6].fetch_sub(uploads.len() as u64, Ordering::Relaxed);",
    "        ALIVE[6].fetch_sub((uploads.len() + peer_uploads.len()) as u64, Ordering::Relaxed);"
  ],
  [
    "        *ends_at_write = false;\n    }\n}",
    "        *ends_at_write = false;\n        give_peer_uploads(peer_uploads);\n    }\n}"
  ],
  [
    "        ALIVE[6].fetch_sub(self.uploads.len() as u64, Ordering::Relaxed);\n        ALIVE[7].fetch_sub(self.upload_bytes, Ordering::Relaxed);",
    "        ALIVE[6].fetch_sub((self.uploads.len() + self.peer_uploads.len()) as u64, Ordering::Relaxed);\n        ALIVE[7].fetch_sub(self.upload_bytes, Ordering::Relaxed);\n        give_peer_uploads(&mut self.peer_uploads);"
  ],
  [
    "    pub(crate) fn upload(&self, host: &Host, size: u64) -> Option<(ID3D12Resource, *mut u8)> {\n        let (buffer, data) = host.upload_buffer(Pool::Upload, size)?;",
    "    pub(crate) fn upload(&self, host: &Host, size: u64) -> Option<(ID3D12Resource, *mut u8)> {\n        if let Some((entry, allocated)) = take_peer_upload(host, size) {\n            let result = (entry.buffer.clone(), entry.ptr as *mut u8);\n            let mut deferred = self.deferred();\n            ALIVE[6].fetch_add(1, Ordering::Relaxed);\n            ALIVE[7].fetch_add(allocated, Ordering::Relaxed);\n            deferred.upload_bytes += allocated;\n            deferred.peer_uploads.push((entry, allocated));\n            return Some(result);\n        }\n        let (buffer, data) = host.upload_buffer(Pool::Upload, size)?;"
  ]
]

def main(root):
    file = root / "crates/larp-gpu/src/host.rs"
    text = file.read_text(encoding="utf-8")
    for before, after in EDITS:
        if text.count(before) != 1:
            raise RuntimeError(f"upload pool source anchor: {before[:160]!r}")
        text = text.replace(before, after, 1)
    file.write_text(text, encoding="utf-8", newline="\n")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
