import csv

COLS = ['submission_prepare_us', 'submission_pre_prepare_us', 'submission_wait_us',
        'present_call_us', 'framegen_call_us', 'thin_wait_us', 'reflex_wait_us',
        'pacer_wait_us', 'heapfeed_us', 'pso_wait_us']

RUNS = [
    ('0.8.5', r'D:\GTA6.CYBERLEEK\build\v070test\bench\p085-fgoff.csv', None),
    ('0.8.6', r'D:\GTA6.CYBERLEEK\build\v070test\bench\p086-fgoff.csv', None),
    ('dev8', r'D:\GTA6.CYBERLEEK\build\v070test\bench\dev8-prof.csv', (280.0, 430.0)),
]

print('| 逐帧墙钟（ms/帧，窗口均值） | 0.8.5 | 0.8.6 | dev 8e010a6 |')
print('|---|---:|---:|---:|')
comp = {}
for label, path, window in RUNS:
    rows = list(csv.DictReader(open(path, newline='', encoding='utf-8')))
    last = float(rows[-1]['elapsed_us']) / 1e6
    start, end = window if window else (last - 120.0, last)
    sel = [r for r in rows if start <= float(r['elapsed_us']) / 1e6 <= end]
    vals = {}
    for c in COLS:
        nums = []
        for r in sel:
            try:
                nums.append(float(r[c]))
            except (KeyError, ValueError):
                pass
        vals[c] = sum(nums) / len(nums) / 1000.0 if nums else 0.0
    vals['_frame_ms'] = sum(float(r['frame_us']) for r in sel) / len(sel) / 1000.0
    vals['_window'] = f'{start:.0f}..{end:.0f}s'
    comp[label] = vals

for c in COLS + ['_frame_ms']:
    name = '帧时间（标题帧）' if c == '_frame_ms' else c
    print(f'| {name} | ' + ' | '.join(f'{comp[l][c]:.3f}' for l in ('0.8.5', '0.8.6', 'dev8')) + ' |')
print()
for l in ('0.8.5', '0.8.6', 'dev8'):
    print(l, 'window', comp[l]['_window'], 'frame', round(comp[l]['_frame_ms'], 2), 'ms')
