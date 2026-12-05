# -*- coding: utf-8 -*-
"""言札 v0.8.0 文件夹扫描单测。

覆盖：自然排序（2 在 10 前）、两层子目录递归、跳过隐藏与回收站类目录、
重复导入全跳过、子目录标记、不存在的路径不崩、空目录不崩。

用法：python tools/test_folder_080.py
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import yanzha_ui as U                                    # noqa: E402

FAILS = []


def ck(name, cond, extra=''):
    print(('  OK   ' if cond else '  FAIL ') + name + (('   ' + str(extra)) if extra else ''))
    if not cond:
        FAILS.append(name)


def touch(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(b'\x00' * 16)


def build_tree(root):
    # 顶层：故意用 01 / 2 / 10 检验自然排序
    for n in ('01.mp3', '2.mp3', '10.mp3', 'readme.txt', '.hidden.mp3'):
        touch(os.path.join(root, n))
    # 两层子目录
    touch(os.path.join(root, 'CD1', '01.mp3'))
    touch(os.path.join(root, 'CD1', '02.m4a'))
    touch(os.path.join(root, 'CD2', '01.wav'))
    # 应该被跳过的目录
    touch(os.path.join(root, '.hidden', 'x.mp3'))
    touch(os.path.join(root, '$RECYCLE.BIN', 'y.mp3'))
    touch(os.path.join(root, 'System Volume Information', 'z.mp3'))
    touch(os.path.join(root, '__pycache__', 'w.mp3'))


def names(paths, root):
    return [os.path.relpath(p, root).replace('\\', '/') for p in paths]


def main():
    root = tempfile.mkdtemp(prefix='yanzha080_')
    try:
        build_tree(root)

        print('[1] scan_audio_folder 顺序与过滤')
        got = names(U.scan_audio_folder(root), root)
        want = ['01.mp3', '2.mp3', '10.mp3',
                'CD1/01.mp3', 'CD1/02.m4a', 'CD2/01.wav']
        ck('自然排序 + 递归 + 跳过隐藏/回收站', got == want, got)

        print('[2] add_paths 导入与子目录标记')
        a = U.Api.__new__(U.Api)
        a._items = []
        a._sync = lambda: None
        r1 = a.add_paths([root])
        ck('首次导入 6 条', r1['added'] == 6 and r1['skipped'] == 0, r1)
        subs = {os.path.relpath(it['path'], root).replace('\\', '/'): it['sub']
                for it in a._items}
        ck('顶层文件 sub 为空', subs['01.mp3'] == '' and subs['2.mp3'] == '', subs)
        ck('CD1 / CD2 带子目录标记',
           subs['CD1/01.mp3'] == 'CD1' and subs['CD1/02.m4a'] == 'CD1'
           and subs['CD2/01.wav'] == 'CD2', subs)

        print('[3] 重复导入全跳过')
        r2 = a.add_paths([root])
        ck('第二次 added=0 skipped=6', r2['added'] == 0 and r2['skipped'] == 6, r2)

        print('[4] 不存在的路径 / 空目录不崩')
        r3 = a.add_paths([os.path.join(root, 'no_such_dir_080')])
        ck('不存在路径 skipped=1', r3['added'] == 0 and r3['skipped'] == 1, r3)
        empty = tempfile.mkdtemp(prefix='yanzha080_empty_')
        r4 = a.add_paths([empty])
        ck('空目录 skipped=1', r4['added'] == 0 and r4['skipped'] == 1, r4)
        shutil.rmtree(empty, ignore_errors=True)

        print('[5] 单文件直接导入')
        r5 = a.add_paths([os.path.join(root, '10.mp3')])
        ck('单文件重复时跳过', r5['added'] == 0 and r5['skipped'] == 1, r5)
    finally:
        shutil.rmtree(root, ignore_errors=True)

    print('\n%s（失败 %d 项）' % ('全部通过' if not FAILS else '有失败：' + '、'.join(FAILS),
                              len(FAILS)))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
