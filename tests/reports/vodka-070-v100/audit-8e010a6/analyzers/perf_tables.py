"""Turn tools/perf-compare.py JSON output into markdown comparison tables.

Usage: python perf_tables.py <fg-off.json> <fg-on.json>
Each JSON file is the list emitted by tools/perf-compare.py for the runs of one
FG group, in the fixed order: 0.8.5, 0.8.6, dev 8e010a6.
True 1% low is computed by the repository tool (mean of slowest 1% frame
intervals, then reciprocal); it is not P99.
"""
import json
import sys

ORDER = ['0.8.5', '0.8.6', 'dev 8e010a6']


def fmt(value, digits=2, suffix=''):
    return 'n/a' if value is None else f'{value:.{digits}f}{suffix}'


def delta(base, cand):
    if base in (None, 0) or cand is None:
        return 'n/a'
    return f'{100.0 * (cand - base) / base:+.1f}%'


def table(rows):
    out = []
    out.append('| 指标 | 0.8.5 正式版 | 0.8.6 正式版 | dev 8e010a6 | dev vs 0.8.6 | dev vs 0.8.5 |')
    out.append('|---|---:|---:|---:|---:|---:|')
    fields = [
        ('原生 FPS（应用成功 Present）', lambda r: r['native_present_fps'], 2, ''),
        ('生成帧 FPS', lambda r: r['generated_present_fps'], 2, ''),
        ('送显 FPS（原生+生成）', lambda r: r['application_present_fps'], 2, ''),
        ('标题帧节奏 FPS（1/平均帧时间）', lambda r: r['title_fps'], 2, ''),
        ('帧数（标题帧）', lambda r: r['title_frames'], 0, ''),
        ('P50 帧时间 ms', lambda r: r['p50_ms'], 2, ''),
        ('P95 帧时间 ms', lambda r: r['p95_ms'], 2, ''),
        ('P99 帧时间 ms', lambda r: r['p99_ms'], 2, ''),
        ('真实 1% Low FPS（最慢 1% 帧时间均值取倒数）', lambda r: r['true_1pct_low_fps'], 2, ''),
        ('Present 失败计数', lambda r: r['present_nonzero'], 0, ''),
        ('本地显存峰值 MiB', lambda r: r['local_used_bytes']['max_mib'] if r['local_used_bytes'] else None, 0, ''),
        ('本地显存区间 MiB', lambda r: f"{r['local_used_bytes']['min_mib']:.0f}..{r['local_used_bytes']['max_mib']:.0f}" if r['local_used_bytes'] else None, 0, ''),
        ('本地显存末-初 MiB', lambda r: r['local_used_bytes']['end_minus_start_mib'] if r['local_used_bytes'] else None, 0, ''),
        ('后 1/4 vs 前 1/4 帧时间', lambda r: r['last_vs_first_quarter_frame_time_pct'], 2, '%'),
        ('间接绘制丢弃/帧', lambda r: (r['dropped_draws_total_delta'] / r['title_frames']) if r['dropped_draws_total_delta'] is not None else None, 2, ''),
    ]
    for label, get, digits, suffix in fields:
        values = [get(r) for r in rows]
        base86, base85, dev = values[1], values[0], values[2]
        if digits == 0 and isinstance(dev, str):
            cells = [str(v) if v is not None else 'n/a' for v in values]
            out.append(f'| {label} | ' + ' | '.join(cells) + ' | n/a | n/a |')
            continue
        out.append('| {} | {} | {} | {} | {} | {} |'.format(
            label,
            fmt(base85, digits, suffix), fmt(base86, digits, suffix), fmt(dev, digits, suffix),
            delta(base86, dev) if not isinstance(dev, str) else 'n/a',
            delta(base85, dev) if not isinstance(dev, str) else 'n/a'))
    return '\n'.join(out)


def wall_table(rows):
    keys = ['submission_prepare_us', 'submission_pre_prepare_us', 'submission_wait_us',
            'present_call_us', 'framegen_call_us', 'thin_wait_us', 'reflex_wait_us',
            'pacer_wait_us', 'heapfeed_us', 'pso_wait_us']
    if not any(r['profile_frame_counters'] for r in rows):
        return '（本轮正式跑分关闭 CPU/GPU 插桩，逐帧墙钟计数器为空）'
    out = ['| 逐帧墙钟计数（ms/标题帧，均值） | 0.8.5 | 0.8.6 | dev 8e010a6 |', '|---|---:|---:|---:|']
    for k in keys:
        cells = []
        for r in rows:
            w = r['profile_frame_counters'].get(k)
            cells.append(fmt(w['mean_ms_per_title_frame'], 3) if w else '-')
        out.append(f'| {k} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(out)


def main():
    fg_off = json.load(open(sys.argv[1], encoding='utf-8-sig'))
    fg_on = json.load(open(sys.argv[2], encoding='utf-8-sig'))
    print('### 关闭帧生成（FG off）\n')
    print(table(fg_off))
    print('\n### 开启 FSR 2x 帧生成（FG on）\n')
    print(table(fg_on))
    print('\n### 逐帧墙钟计数\n')
    print(wall_table(fg_off))


if __name__ == '__main__':
    main()
