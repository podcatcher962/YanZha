# -*- coding: utf-8 -*-
"""言札 v0.8.0 整批导出单测。

覆盖：按导入时的子目录结构落盘（根 / CD1 / CD2 三层）、重复导出另起名不覆盖。

用法：python tools/test_export_080.py
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import yanzha_ui as U                                    # noqa: E402
from yanzha_core import Sentence                          # noqa: E402

FAILS = []


def ck(name, cond, extra=''):
    print(('  OK   ' if cond else '  FAIL ') + name + (('   ' + str(extra)) if extra else ''))
    if not cond:
        FAILS.append(name)


def mk_api(outdir):
    a = U.Api.__new__(U.Api)
    a._items = []
    a._window = None
    a._running = False
    a._no_touch = False
    a._batch_no = 0

    def item(name, sub):
        ss = [Sentence(0.0, 2.0, '这是 %s 的一句稿子' % name, '1')]
        return {'path': os.path.join(r'D:\tmp\专辑', sub, name) if sub
                else os.path.join(r'D:\tmp\专辑', name),
                'name': name, 'sub': sub, 'size': 1, 'duration': 2.0,
                'status': 'done', 'progress': 1.0, 'msg': '', 'error': '',
                'sentences': ss, 'raw': [], 'hints': []}

    a._items = [item('a.mp3', ''), item('01.mp3', 'CD1'),
                item('02.mp3', 'CD1'), item('01.mp3', 'CD2')]

    def fake_write(i, kind, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write('idx=%d kind=%s' % (i, kind))
        return True

    a._write = fake_write
    a._draft_save = lambda i, exported=False: None
    return a


def walk_rel(root):
    out = []
    for dp, _, fns in os.walk(root):
        for fn in fns:
            out.append(os.path.relpath(os.path.join(dp, fn), root).replace('\\', '/'))
    return sorted(out)


def main():
    outdir = tempfile.mkdtemp(prefix='yanzha080_out_')
    # 拦掉目录对话框与设置落盘，单测不碰用户配置
    U.ND.open_folder = lambda *a, **k: outdir
    U.save_setting = lambda *a, **k: None
    try:
        a = mk_api(outdir)

        print('[1] 首次导出：按子目录结构落盘')
        r = a.export_all('txt')
        ck('4 份全部成功', r.get('ok') and r.get('n') == 4 and r.get('fail') == 0, r)
        got = walk_rel(outdir)
        want = ['CD1/01.txt', 'CD1/02.txt', 'CD2/01.txt', 'a.txt']
        ck('目录结构 根 / CD1 / CD2', got == want, got)

        print('[2] 重复导出：另起名不覆盖')
        r2 = a.export_all('txt')
        ck('第二次同样 4 份', r2.get('ok') and r2.get('n') == 4, r2)
        got2 = walk_rel(outdir)
        want2 = ['CD1/01-2.txt', 'CD1/01.txt', 'CD1/02-2.txt', 'CD1/02.txt',
                 'CD2/01-2.txt', 'CD2/01.txt', 'a-2.txt', 'a.txt']
        ck('同名文件加 -2 而不是覆盖', got2 == want2, got2)

        print('[3] 换格式不影响原稿')
        r3 = a.export_all('srt')
        ck('srt 也 4 份', r3.get('ok') and r3.get('n') == 4, r3)
        srt = [x for x in walk_rel(outdir) if x.endswith('.srt')]
        ck('srt 同样分三层', sorted(srt) == ['CD1/01.srt', 'CD1/02.srt',
                                             'CD2/01.srt', 'a.srt'], srt)
    finally:
        shutil.rmtree(outdir, ignore_errors=True)

    print('\n%s（失败 %d 项）' % ('全部通过' if not FAILS else '有失败：' + '、'.join(FAILS),
                              len(FAILS)))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
