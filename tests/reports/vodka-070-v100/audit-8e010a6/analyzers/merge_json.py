import json
import os
import sys

rp = sys.argv[1]


def load(name):
    return json.load(open(os.path.join(rp, name), encoding='utf-8-sig'))[0]


off = [load('p085b-fgoff.json'), load('p086c-fgoff.json'), load('dev8-fgoff.json')]
on = [load('p085b-fgon2x.json'), load('p086b-fgon2x.json'), load('dev8-fgon2x-b.json')]
json.dump(off, open(os.path.join(rp, 'fg-off.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(on, open(os.path.join(rp, 'fg-on.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok')
