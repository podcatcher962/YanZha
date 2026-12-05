# -*- coding: utf-8 -*-
"""言札 v0.8.1 关于页自检：仓库按钮 / 检查更新按钮真的在、能点、话术对。

不转写、不加载模型；检查更新会真连一次 GitHub（这是它唯一的联网动作）。
用法：python tools/preview_about_081.py
截图落在 _tmp/preview/81_*.png；失败返回 1。
"""
import ctypes
import json
import os
import sys
import time

# 本机 WebView2 渲染沙箱起不来，自检窗口按 compat 2 跑，否则白屏无输出
os.environ.setdefault('WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS', '--no-sandbox')

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
OUT = r'D:\Workuddy\_tmp\preview'
os.makedirs(OUT, exist_ok=True)

import webview                                     # noqa: E402
import yanzha_ui as U                              # noqa: E402

TITLE = '言札 v0.8.1 关于页自检'
FAILS = []


def ck(name, cond, extra=''):
    print(('  OK   ' if cond else '  FAIL ') + name + (('   ' + str(extra)) if extra else ''))
    if not cond:
        FAILS.append(name)


class FakeEngine:
    lang_pref = 'auto'
    n_speakers = 0
    use_sv = True

    def models_ok(self):
        return True, []

    def has_speaker_model(self):
        return False

    def engine_name(self):
        return '界面自检'


def mk_api():
    a = U.Api.__new__(U.Api)
    a._window = None
    a._items = []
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


def shot(name):
    from PIL import ImageGrab
    h = ctypes.windll.user32.FindWindowW(None, TITLE)
    if not h:
        print('  没找到窗口', TITLE)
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

    print('[1] 关于页能打开、两个按钮都在')
    js('about()')
    time.sleep(0.8)
    probe = js(r"""
    (function(){
      const g = s => { const e = document.querySelector(s); if(!e) return null;
        const b = e.getBoundingClientRect();
        return {txt: e.textContent.trim(), w: Math.round(b.width),
                h: Math.round(b.height), top: Math.round(b.top),
                left: Math.round(b.left), tag: e.tagName}; };
      return JSON.stringify({
        mask: $('mask').classList.contains('on'),
        repo: g('.aboutbtns .btn-main'),
        upd: g('#btnUpd'),
        msg: ($('updmsg')||{}).textContent || '',
        addr: document.querySelector('#mbody code') ?
              document.querySelector('#mbody code').textContent : '',
        ver: (document.getElementById('mbody').innerText
              .match(/当前版本\s*v[0-9.]+/)||[''])[0]
      });
    })()
    """)
    d = json.loads(probe) if isinstance(probe, str) else probe

    ck('关于弹窗已打开', d['mask'] is True, d['mask'])
    ck('「打开 GitHub 仓库」是按钮', (d['repo'] or {}).get('tag') == 'BUTTON', d['repo'])
    ck('「检查更新」是按钮', (d['upd'] or {}).get('tag') == 'BUTTON', d['upd'])
    ck('按钮文案正确', (d['repo'] or {}).get('txt') == '打开 GitHub 仓库'
       and (d['upd'] or {}).get('txt') == '检查更新', (d['repo'], d['upd']))
    ck('两个按钮都没被挤成 0 宽', (d['repo'] or {}).get('w', 0) > 60
       and (d['upd'] or {}).get('w', 0) > 60, (d['repo'], d['upd']))
    ck('两个按钮同一行（top 相差 < 4px）',
       abs((d['repo'] or {}).get('top', 0) - (d['upd'] or {}).get('top', 0)) < 4,
       ((d['repo'] or {}).get('top'), (d['upd'] or {}).get('top')))
    ck('仓库地址是可选中的文本（不是图片/链接小字）',
       d['addr'] == 'github.com/podcatcher962/YanZha', d['addr'])
    ck('当前版本号写进了正文', 'v' in d['ver'], d['ver'])
    js("$('mbody').scrollTop = $('mbody').scrollHeight")
    time.sleep(0.5)
    shot('81_0_关于页.png')

    print('[2] 点「检查更新」→ 走真实请求')
    js('checkUpd()')
    txt = ''
    for _ in range(14):
        time.sleep(0.7)
        txt = js("($('updmsg')||{}).textContent || ''")
        if txt and '正在连' not in txt:
            break
    print('  结果：', txt)
    ok_same = ('已是最新版本' in txt) or ('发现新版' in txt) or ('比官方最新' in txt) \
        or ('连不上' in txt)
    ck('给出了明确结论（不是一直「正在连」）', bool(ok_same), txt)
    ck('按钮已恢复可点', not js("$('btnUpd').disabled"), js("$('btnUpd').disabled"))
    ck('按钮文案已复原', js("$('btnUpd').textContent") == '检查更新',
       js("$('btnUpd').textContent"))
    shot('81_1_检查更新.png')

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
