# -*- coding: utf-8 -*-
"""把 yanzha.html 里的内联脚本抽出来，用 new Function() 真解析一遍。

node --check 只做语法扫描，对 HTML 里常见的模板字符串拼接会误报通过；
这里按浏览器的做法真正编译一次，错在哪一行直接说。
"""
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(HERE, 'yanzha.html')

src = io.open(HTML, encoding='utf-8').read()
blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', src, re.S)
print('%s：%d 段内联脚本' % (os.path.basename(HTML), len(blocks)))

bad = 0
for i, b in enumerate(blocks, 1):
    if not b.strip():
        continue
    # 行号：按块内第一个非空行在文件里的位置报
    start = src[:src.find(b)].count('\n') + 1
    payload = json.dumps(b)
    js = ('const s=%s;try{new Function(s);console.log("OK")}'
          'catch(e){console.log("ERR "+e.message)}' % payload)
    tmp = os.path.join(HERE, '_jscheck_tmp.js')
    io.open(tmp, 'w', encoding='utf-8', newline='').write(js)
    r = subprocess.run(['node', tmp], capture_output=True)
    out = (r.stdout + r.stderr).decode('utf-8', 'replace').strip()
    ok = out.startswith('OK')
    print('  第 %4d 行起 %7d 字符  %s' % (start, len(b), '✔' if ok else '✘ ' + out[:200]))
    if not ok:
        bad += 1
    os.remove(tmp)

if bad:
    print('有 %d 段没通过' % bad)
    sys.exit(1)
print('全部通过，可以推。')
