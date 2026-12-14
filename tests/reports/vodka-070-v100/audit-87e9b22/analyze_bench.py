import csv, statistics, sys, os

def read(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))

def tail_rows(rows, seconds, key='elapsed_us'):
    if not rows: return rows
    end = float(rows[-1][key]) / 1e6
    start = end - seconds
    out = [r for r in rows if float(r[key]) / 1e6 >= start]
    return out or rows

def main(path, seconds=60.0):
    rows = read(path)
    sel = tail_rows(rows, seconds)
    frames = [float(r['frame_us']) for r in sel if r['frame_us']]
    print(f"== {os.path.basename(path)}  windows={len(sel)}  span={len(frames)}")
    if not frames:
        return
    mean_ms = statistics.fmean(frames) / 1000.0
    p50 = statistics.median(frames) / 1000.0
    srt = sorted(frames)
    p95 = srt[int(len(srt) * 0.95) - 1] / 1000.0
    p99 = srt[int(len(srt) * 0.99) - 1] / 1000.0
    print(f"avg {1000/mean_ms:6.2f} fps ({mean_ms:6.2f} ms)  p50 {p50:6.2f} ms  p95 {p95:6.2f}  p99 {p99:6.2f}  1%low {1000/p99:6.2f} fps")
    vram = [float(r['local_used_bytes']) for r in sel if r['local_used_bytes']]
    if vram:
        print(f"vram {min(vram)/2**20:7.0f}..{max(vram)/2**20:7.0f} MB  (budget {float(sel[-1]['local_budget_bytes'])/2**20:6.0f} MB)")
    def d(k):
        return int(sel[-1][k]) - int(sel[0][k])
    t = (float(sel[-1]['elapsed_us']) - float(sel[0]['elapsed_us'])) / 1e6
    nat, gen = d('native_present_ok_total'), d('generated_present_ok_total')
    print(f"presents: native={nat} gen={gen} ok/s native={nat/t:.2f} gen={gen/t:.2f} displayed={(nat+gen)/t:.2f}  nonzero={d('present_nonzero_total')}")
    print(f"draws: fast={d('fast_draws_total')} dropped={d('dropped_draws_total')}  mesh indexed={d('mesh_indexed_draws_total')} fused={d('mesh_fused_draws_total')} pruned={d('mesh_pruned_draws_total')} scoped_barriers={d('mesh_scoped_barriers_total')}")
    # first vs last quarter drift
    q = len(frames) // 4 or 1
    head = statistics.fmean(frames[:q]); tail = statistics.fmean(frames[-q:])
    print(f"drift first-quarter {head/1000:6.2f} ms -> last-quarter {tail/1000:6.2f} ms ({100*(tail-head)/head:+.1f}%)")

    cpu = path.replace('.csv', '.cpu.csv')
    if os.path.exists(cpu):
        rows = read(cpu)
        sel = tail_rows(rows, seconds)
        names = []
        for r in sel:
            if r['phase'] not in names: names.append(r['phase'])
        print("-- CPU phases (us/frame) --")
        res = []
        for n in names:
            rs = [r for r in sel if r['phase'] == n]
            dn = int(rs[-1]['total_ns']) - int(rs[0]['total_ns'])
            dc = int(rs[-1]['total_calls']) - int(rs[0]['total_calls'])
            dt_s = (float(sel[-1]['elapsed_us']) - float(sel[0]['elapsed_us'])) / 1e6
            nframes = dt_s * 1000.0 / mean_ms
            res.append((dn / 1000.0 / max(1.0, nframes), n, dc))
        for us, n, calls in sorted(res, reverse=True):
            print(f"  {n:20s} {us:8.1f} us/frame  calls={calls}")

    ph = path.replace('.csv', '.phases.csv')
    if os.path.exists(ph):
        rows = read(ph)
        sel = tail_rows(rows, seconds)
        print("-- GPU phases (ms/frame) --")
        names = []
        for r in sel:
            if r['phase'] not in names: names.append(r['phase'])
        out = []
        for n in names:
            rs = [r for r in sel if r['phase'] == n]
            ms = statistics.fmean(float(r['ms_per_frame']) for r in rs)
            longest = max(float(r['longest_ms']) for r in rs)
            out.append((ms, n, longest))
        for ms, n, longest in sorted(out, reverse=True):
            print(f"  {n:28s} {ms:7.2f} ms/frame  longest {longest:7.2f}")

if __name__ == '__main__':
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
    main(sys.argv[1], secs)
