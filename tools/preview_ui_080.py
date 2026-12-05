# -*- coding: utf-8 -*-
"""言札 v0.8.0 界面自检：塞假队列渲染，量按钮是否同一行、子目录小字、汇总行文案。

不转写、不加载模型。用法：python tools/preview_ui_080.py
截图落在 _tmp/preview/80_*.png；结果同时打印，失败返回 1。
"""
import ctypes
import json
import os
import sys
import time

# 本机 WebView2 的渲染沙箱起不来（和 0.8.0 自动兼容要解决的是同一个毛病），
# 自检窗口先按 compat 2 的方式跑，否则窗口卡在白屏、脚本一行都出不来。
os.environ.setdefault('WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS', '--no-sandbox')

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
OUT = r'D:\Workuddy\_tmp\preview'
os.makedirs(OUT, exist_ok=True)

import webview                                     # noqa: E402
import yanzha_ui as U                              # noqa: E402
from yanzha_core import Sentence                    # noqa: E402

TITLE = '言札 v0.8.0 界面自检'
U.DRAFT_DIR = os.path.join(OUT, 'drafts')

FAILS = []


def ck(name, cond, extra=''):
    print(('  OK   ' if cond else '  FAIL ') + name + (('   ' + str(extra)) if extra else ''))
    if not cond:
        FAILS.append(name)


class FakeEngine:
    """不加载模型，只回答「模型在不在」。"""
    lang_pref = 'auto'
    n_speakers = 0
    use_sv = True

    def models_ok(self):
        return True, []

    def has_speaker_model(self):
        return False

    def engine_name(self):
        return '界面自检'


def mk_items():
    def one(name, sub, status, chars=0, dur=0.0, prog=1.0, msg=''):
        ss = [Sentence(i * 3.0, i * 3.0 + 2.5, '第 %d 句稿子内容' % i, '1')
              for i in range(chars)]
        return {'path': os.path.join(r'D:\tmp\专辑', sub, name) if sub
                else os.path.join(r'D:\tmp\专辑', name),
                'name': name, 'sub': sub, 'size': 1024 * 1024, 'duration': dur,
                'status': status, 'progress': prog, 'msg': msg, 'error': '',
                'sentences': ss, 'raw': [], 'hints': []}

    return [
        one('01 - 开场.mp3', 'CD1', 'done', chars=42, dur=1520.0),
        one('02 - 第一夜.mp3', 'CD1', 'done', chars=63, dur=2405.0),
        one('01 - 雨声.mp3', 'CD2', 'run', chars=0, dur=3600.0, prog=0.34,
            msg='识别中 210/640'),
        one('02 - 站台.mp3', 'CD2', 'wait', dur=2100.0, prog=0.0),
        one('10 - 尾声.mp3', '', 'wait', dur=980.0, prog=0.0),
        one('11 - 附记.mp3', '', 'wait', dur=640.0, prog=0.0),
    ]


def mk_api():
    a = U.Api.__new__(U.Api)
    a._window = None
    a._items = mk_items()
    a._running = False
    a._no_touch = False
    a._batch_no = 0
    a._clips = {}
    a._undo = []
    a._lock = None
    a._worker = None
    a._speaker_on = False
    a._engine = FakeEngine()
    return a


def hwnd_of(title):
    return ctypes.windll.user32.FindWindowW(None, title)


def shot(name):
    from PIL import ImageGrab
    h = hwnd_of(TITLE)
    if not h:
        print('没找到窗口', TITLE)
        return
    r = ctypes.wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(h, ctypes.byref(r))
    img = ImageGrab.grab(bbox=(r.left, r.top, r.right, r.bottom))
    p = os.path.join(OUT, name)
    img.save(p)
    print('  shot', p, img.size)


def run(win):
    time.sleep(3.0)
    js = win.evaluate_js
    state = json.dumps(api._state(), ensure_ascii=False)
    js('renderList(%s);' % state)
    time.sleep(1.2)

    probe = js(r"""
    (function(){
      const r = id => { const e = $(id); if(!e) return null;
        const b = e.getBoundingClientRect();
        return {top: Math.round(b.top), h: Math.round(b.height), w: Math.round(b.width),
                txt: e.textContent.trim(), disabled: !!e.disabled}; };
      return JSON.stringify({
        add: r('btnAdd'), folder: r('btnFolder'), clear: r('btnClear'),
        subs: Array.from(document.querySelectorAll('.meta .sub')).map(e=>e.textContent),
        qbar: $('qbar').hidden ? '' : $('qbar').textContent.trim(),
        names: Array.from(document.querySelectorAll('.nm')).map(e=>e.textContent),
        meta: Array.from(document.querySelectorAll('.meta')).map(e=>e.textContent),
        empty: $('emptyTip') ? getComputedStyle($('emptyTip')).display : 'none'
      });
    })()
    """)
    d = json.loads(probe) if isinstance(probe, str) else probe

    print('[1] 顶部三个按钮')
    btns = [d['add'], d['folder'], d['clear']]
    ck('三个按钮都存在', all(btns), btns)
    tops = {b['top'] for b in btns}
    ck('三个按钮同一行（top 相同）', len(tops) == 1, tops)
    ck('三个按钮都有宽度、没被挤成 0', all(b['w'] > 40 for b in btns),
       [(b['txt'], b['w']) for b in btns])
    ck('文案正确：添加文件 / 文件夹 / 清空',
       [b['txt'] for b in btns] == ['添加文件', '文件夹', '清空'],
       [b['txt'] for b in btns])

    print('[2] 子目录小字与列表')
    ck('列表 6 条', len(d['names']) == 6, d['names'])
    ck('CD1 / CD2 小字都在', d['subs'] == ['CD1', 'CD1', 'CD2', 'CD2'], d['subs'])
    ck('空提示已隐藏', d['empty'] == 'none', d['empty'])

    print('[3] 队列汇总行')
    ck('汇总行文案 = 共 6 条 · 已完成 2 · 正在转 1',
       d['qbar'] == '共 6 条 · 已完成 2 · 正在转 1', d['qbar'])

    shot('80_0_主界面.png')

    print('[4] 只剩 1 条时汇总行隐藏')
    js('renderList(%s);' % json.dumps([api._state()[0]], ensure_ascii=False))
    time.sleep(0.6)
    hidden = js('$("qbar").hidden')
    ck('单条时 qbar hidden', bool(hidden), hidden)
    shot('80_1_单条.png')

    print('\n%s（失败 %d 项）' % ('全部通过' if not FAILS else '有失败：' + '、'.join(FAILS),
                              len(FAILS)))
    sys.stdout.flush()
    try:
        win.destroy()
    except Exception:
        pass


api = mk_api()
win = webview.create_window(TITLE, os.path.join(HERE, 'yanzha.html'),
                            js_api=api, width=1180, height=780,
                            background_color='#1b1d21')
api.bind(win)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass
webview.start(run, win)
sys.exit(1 if FAILS else 0)
