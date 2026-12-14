"""Build the cross-version comparison tables from LARP benchmark CSVs.

Usage: python compare.py <bench-dir> [seconds]
Reads <bench-dir>/*.csv + *.cpu.csv, prints markdown tables for
FG-off and FG-on groups (avg / p50 / p95 / p99 / 1% low / VRAM / CPU phases).
"""
import csv
import os
import statistics
import sys


def read(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))


def tail(rows, seconds):
    if not rows:
        return rows
    end = float(rows[-1]['elapsed_us']) / 1e6
    start = end - seconds
    out = [r for r in rows if float(r['elapsed_us']) / 1e6 >= start]
    return out or rows


def summarize(path, seconds):
    rows = tail(read(path), seconds)
    frames = [float(r['frame_us']) for r in rows if r['frame_us']]
    if not frames:
        return None
    srt = sorted(frames)
    mean_ms = statistics.fmean(frames) / 1000.0
    vram = [float(r['local_used_bytes']) for r in rows if r['local_used_bytes']]
    dt = (float(rows[-1]['elapsed_us']) - float(rows[0]['elapsed_us'])) / 1e6
    nat = int(rows[-1]['native_present_ok_total']) - int(rows[0]['native_present_ok_total'])
    gen = int(rows[-1]['generated_present_ok_total']) - int(rows[0]['generated_present_ok_total'])
    q = max(1, len(frames) // 4)
    out = {
        'frames': len(frames),
        'fps': 1000.0 / mean_ms,
        'p50': statistics.median(frames) / 1000.0,
        'p95': srt[int(len(srt) * 0.95) - 1] / 1000.0,
        'p99': srt[int(len(srt) * 0.99) - 1] / 1000.0,
        'low1': 1000.0 / (srt[int(len(srt) * 0.99) - 1] / 1000.0),
        'vram_lo': min(vram) / 2**20 if vram else 0,
        'vram_hi': max(vram) / 2**20 if vram else 0,
        'native': nat / dt,
        'gen': gen / dt,
        'displayed': (nat + gen) / dt,
        'drift_pct': 100 * (statistics.fmean(frames[-q:]) - statistics.fmean(frames[:q])) / statistics.fmean(frames[:q]),
        'dropped': int(rows[-1]['dropped_draws_total']) - int(rows[0]['dropped_draws_total']),
    }
    cpu = path.replace('.csv', '.cpu.csv')
    out['cpu'] = {}
    out['cpu_calls'] = {}
    if os.path.exists(cpu):
        crows = tail(read(cpu), seconds)
        cdt = (float(crows[-1]['elapsed_us']) - float(crows[0]['elapsed_us'])) / 1e6
        nframes = cdt * 1000.0 / mean_ms
        names = []
        for r in crows:
            if r['phase'] not in names:
                names.append(r['phase'])
        for n in names:
            rs = [r for r in crows if r['phase'] == n]
            dn = int(rs[-1]['total_ns']) - int(rs[0]['total_ns'])
            dc = int(rs[-1]['total_calls']) - int(rs[0]['total_calls'])
            out['cpu'][n] = dn / 1000.0 / max(1.0, nframes)
            out['cpu_calls'][n] = dc
    return out


def table(group, names, seconds):
    print(f"\n### {group}\n")
    hdr = "| run | fps | p50 ms | p95 ms | p99 ms | 1% low fps | VRAM MB | drift | native/s | gen/s | displayed/s |"
    print(hdr)
    print("|" + "---|" * 11)
    for label, name in names:
        s = summarize(os.path.join(BENCH, name + '.csv'), seconds)
        if not s:
            print(f"| {label} | (no data) |")
            continue
        print(f"| {label} | {s['fps']:.2f} | {s['p50']:.2f} | {s['p95']:.2f} | {s['p99']:.2f} | "
              f"{s['low1']:.2f} | {s['vram_lo']:.0f}..{s['vram_hi']:.0f} | {s['drift_pct']:+.1f}% | "
              f"{s['native']:.2f} | {s['gen']:.2f} | {s['displayed']:.2f} |")
    print("\n| CPU phase (us/frame) | " + " | ".join(l for l, _ in names) + " |")
    print("|" + "---|" * (len(names) + 1))
    phases = []
    for _, name in names:
        s = summarize(os.path.join(BENCH, name + '.csv'), seconds)
        if not s:
            continue
        for p in s['cpu']:
            if p not in phases:
                phases.append(p)
    for p in phases:
        cells = []
        for _, name in names:
            s = summarize(os.path.join(BENCH, name + '.csv'), seconds)
            if not s or p not in s['cpu'] or s['cpu_calls'][p] == 0:
                cells.append("-")
            else:
                cells.append(f"{s['cpu'][p]:.1f}")
        print(f"| {p} | " + " | ".join(cells) + " |")


if __name__ == '__main__':
    BENCH = sys.argv[1]
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 120.0
    table("FG off (frame_generation = off)", [
        ("0.8.5 published", "p085-fgoff"),
        ("0.8.6 published", "p086-fgoff"),
        ("dev 87e9b22", "dev-fgoff"),
    ], secs)
    table("FG on (frame_generation = 2x, FSR FG)", [
        ("0.8.5 published", "p085-fgon"),
        ("0.8.6 published", "p086-fgon"),
        ("dev 87e9b22", "dev-fgon"),
    ], secs)
