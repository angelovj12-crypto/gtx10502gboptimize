# Vodka 0.7.2 memory-stability backports (development checkpoint)

Base: `perf-comprehensive-dev` at `cca795d` (including the V100 audit of round 3). The runtime remains pinned to Vodka 0.7.1 (`0585b4086b34ce767e0e2e16274ddab240ceba9a`); selected changes from Vodka 0.7.2 (`eeb86aeed707beb080e1be68b2aec411ac8d9cbd`, tree `acc102448c6d19978b8bbe59bc1d5e19260d6329`) are integrated. This is not a complete 0.7.2 migration or a release. The next upstream HEAD change `389813d` only changes the anti-malware workflow.

## Evidence and scope

- #137: GTX 1070 Mobile experienced system-wide TDR failures with `STATUS_INSUFFICIENT_RESOURCES`; one log reports E_OUTOFMEMORY on a 64 KiB shared buffer before the relay timeout. Another log ends without an allocation failure or device-removal event. A user-mode guard cannot cancel GPU work already stuck in the kernel.
- #135: RX 5700 XT eventually reports device removal; both fence completed values are `UINT64_MAX`, which is a device-removal sentinel, not a large numeric completion value. The first queued submission snapshot does not prove that 395,113 submissions are unretired.
- Both reports show a 638,402-slot title descriptor capacity shortfall on the portable 1,000,000-slot layout. That limitation is independent of NVIDIA's shader heap memory setting and is not proof of the cause of either hang. Do not force an oversized heap against a rejected D3D12 allocation or silently enlarge shader indices.

## Changes

- `heaps.rs`: pressure policy uses both physical RAM and commit headroom; avoid speculative upload growth under pressure, retain at most one warm upload spare under moderate pressure, and no spares under critical pressure. Release only completely empty card heaps after the idle interval; shorten idle time when above the actual DXGI budget.
- `pager.rs`: small-RAM systems use a 64 MiB default returned-page cache instead of 256 MiB. Pressure reclaims only returned committed pages, with bounded scans and system calls, without waiting on the streaming allocator lock. A failed bookkeeping release cannot wrap the used counter to near `u64::MAX`.
- `host.rs`: split shared-resource creation and mapping failures in the log; report allocation pool, requested bytes, HRESULT, RAM, commit, queue and fence state. Rate-limit repeated warning records without losing the thread-local failure mark used by the copy path.
- `list.rs`: allocate scratch before recording same-resource copies. A critical GPU-owned source or destination allocation/upload failure ends the run instead of continuing with stale/uninitialised content. Unowned title-memory fallback remains intact. No new unconditional GPU waits or changes to NoMesh bounds.
- `memory-lifecycle.py`: `--allocation-failures` parses both the old allocation warning and the detailed new record into structured JSON; absent values stay absent, and an explicitly unavailable headroom sample stays null.

## Verification

- Clean deterministic replay from the pinned upstream history: tree `7c08b3e1eff948438d91ca4340aac9bf1daf66a1`; all 1,228 tracked file hashes verified, and the newly generated ledger matches the previous checkpoint byte-for-byte.
- Previous Windows-target type check of the four changed GPU modules completed; this was a type check, not a native driver/gameplay test. CI must run the additional heap, pager, copy-scratch and failure-marker unit tests.
- Python source verifier, memory parser, compact-view builder and performance comparison tests passed. Native Windows D3D12 and long-session hardware checks remain pending.

## Full 0.7.2 migration remains separate

The 0.7.1-to-0.7.2 delta is 266 files. A preliminary three-way integration hits 50 conflict files, including the descriptor CPU shadow and promoted binding ABI, shader cache/replacement metadata, legacy barriers, mesh dispatch, temporal frame generation, pager and launcher. The full migration must reconcile the promoted ABI with the NoMesh backend and regenerate matched replacement shaders; retaining the old shader cache/layout while marking the runtime as 0.7.2 is not acceptable. Keep the working compatibility runtime as a rollback point and do not publish until native CI and physical GPU validation are complete.
