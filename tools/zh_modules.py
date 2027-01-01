#!/usr/bin/env python3
"""Replace English/Vietnamese strings in compiled .mo modules with UTF-8 Chinese.

Reads tools/zh_map.json["module_str"]; replacement must be <= original byte length
and is NUL-padded so all binary offsets stay unchanged.

Usage: python tools/zh_modules.py <card_dir_or_MO_dir> [more_dirs...]
"""
import json, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
zmap = json.load(open(os.path.join(REPO, 'tools', 'zh_map.json'), encoding='utf-8'))
ms = zmap.get('module_str', {})

for root in sys.argv[1:]:
    for name in sorted(os.listdir(root)):
        if not name.endswith('.mo'):
            continue
        path = os.path.join(root, name)
        data = open(path, 'rb').read()
        n = 0
        for en, zh in ms.items():
            a, b = en.encode('ascii'), zh.encode('utf-8')
            if len(b) > len(a):
                raise SystemExit('too long: %s in %s' % (en, name))
            pos = 0
            while True:
                i = data.find(a, pos)
                if i < 0:
                    break
                # only patch whole NUL-terminated strings
                if (i == 0 or data[i-1] == 0) and i + len(a) < len(data) and data[i+len(a)] == 0:
                    data = data[:i] + b + b'\0' * (len(a) - len(b)) + data[i+len(a):]
                    n += 1
                    pos = i + len(a)
                else:
                    pos = i + 1
        if n:
            open(path, 'wb').write(data)
        print(name, 'patched', n)
