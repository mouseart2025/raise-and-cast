"""学员手册回归。在项目目录（学员手册/）里运行：python3 源码/test_handbook.py [手册文件]

检查 40 多项：脚本不报错、22 屏逐屏能出、中英文案键一致、两次手动确认、三处自动证据（含过期证据不算）、
记住进度（同一标签页回到原屏，新标签页给「接着上次」）、旁路跳转、切换语言、重新开始、键盘翻页、窄屏不出横向滚动条。
最后用真实的游戏和手势运行器走一遍：它们写下的证据，手册要能自动读到。
截图写到 回归截图/。
"""
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HB = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '举手施法_学员手册_v0.1.html'))
SHOTS = os.path.join(ROOT, '回归截图')
URL = 'file://' + HB
LABELS = ['charge', 'release', 'block']

results = []


def ok(name, cond, detail=''):
    results.append((bool(cond), name, detail))
    print(('  ok   ' if cond else '  FAIL ') + name + (('  <- ' + str(detail)) if (detail and not cond) else ''))


def js(page, code):
    return page.evaluate(code)


def cur_no(page):
    return js(page, "Number((document.getElementById('pageNo').textContent.match(/\\d+/) || [0])[0])")


def click_text(page, selector, text):
    page.locator("%s:has-text('%s')" % (selector, text)).first.click()


def launch(p):
    """优先用 Playwright 自带的 Chromium；没装时退回系统里的 Chromium。"""
    try:
        return p.chromium.launch()
    except Exception:
        import shutil
        exe = shutil.which('chromium') or shutil.which('chromium-browser') or shutil.which('google-chrome')
        return p.chromium.launch(executable_path=exe, args=['--no-sandbox'])


def main():
    os.makedirs(SHOTS, exist_ok=True)
    errors = []
    with sync_playwright() as p:
        browser = launch(p)
        ctx = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = ctx.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('dialog', lambda d: d.accept())
        page.goto(URL)
        page.wait_for_timeout(300)

        ok('脚本不报错', not errors, errors)
        ok('22 屏', js(page, 'window.__hb.S.length') == 22)
        ok('四关的起止屏', js(page, 'JSON.stringify(window.__hb.STAGES.map(function(s){return [s.n,s.start,s.end]}))') == '[[1,2,6],[2,7,12],[3,13,17],[4,18,21]]')

        # 中英文案一一对应
        bad = js(page, """(function(){var S=window.__hb.S,I=window.__hb.I18N,out=[],i,k;
          function keys(o){var r=[];for(k in o)r.push(k);return r.sort().join(',')}
          if(keys(I.zh)!==keys(I.en)) out.push('I18N');
          for(i=0;i<S.length;i++){ if(keys(S[i].zh)!==keys(S[i].en)) out.push('P'+S[i].id);
            if(S[i].zh.lines&&S[i].zh.lines.length!==S[i].en.lines.length) out.push('lines P'+S[i].id);
            if(S[i].stuck&&S[i].stuckEn&&S[i].stuck.length!==S[i].stuckEn.length) out.push('stuck P'+S[i].id); }
          return out;})()""")
        ok('中英文案键一致', bad == [], bad)
        ok('每屏最多三行', js(page, 'window.__hb.S.every(function(s){return !s.zh.lines || s.zh.lines.length<=3})'))

        # 默认中文；封面只有「开始」
        ok('默认中文', js(page, "document.getElementById('brand').textContent") == '举手施法')
        ok('封面在窄窗口里不横向滚动', js(page, 'document.documentElement.scrollWidth') <= 1280)
        page.screenshot(path=os.path.join(SHOTS, 'p01_zh.png'))
        click_text(page, '#app button', '开始')
        ok('点「开始」进第 2 屏', cur_no(page) == 2)

        # 22 屏逐屏截图，查每屏都有标题、没有横向滚动
        wide = []
        for n in range(2, 23):
            js(page, 'window.__hb.go(%d)' % n)
            if not js(page, "!!document.querySelector('#app h1')"): wide.append('P%d 无标题' % n)
            if js(page, 'document.documentElement.scrollWidth') > 1280: wide.append('P%d 横向滚动' % n)
            if n in (1, 3, 5, 7, 8, 9, 10, 14, 15, 17, 19, 20, 21, 22):
                page.screenshot(path=os.path.join(SHOTS, 'p%02d_zh.png' % n), full_page=True)
        ok('第 2 到 22 屏都有标题、不横向滚动', not wide, wide)

        # 第一次手动确认
        js(page, 'window.__hb.go(5)')
        click_text(page, 'button', '我看到画面了')
        ok('P5 确认后进 P6，并记下 sawCam', cur_no(page) == 6 and js(page, 'window.__hb.state().sawCam') is True)
        ok('P6 里程碑变绿', js(page, "document.querySelector('.medal').classList.contains('ok')"))
        ok('页顶第 1 关打勾', js(page, "document.querySelectorAll('#stages .stg')[0].classList.contains('done')"))

        # 第二关：没有证据时要手动确认；有了类别证据自动变绿
        js(page, 'window.__hb.go(12)')
        ok('P12 没有证据时给「我做完了」', js(page, "!!document.querySelector('[data-act=\"manual:s2\"]')"))
        ok('页顶第 2 关未打勾', not js(page, "document.querySelectorAll('#stages .stg')[1].classList.contains('done')"))
        js(page, 'window.__hb.go(14)')
        page.wait_for_timeout(1300)
        ok('P14 连板子前是等待提示', js(page, "document.querySelector('[data-ev=\"labels\"]').textContent.indexOf('charge') < 0"))
        js(page, "localStorage.setItem('jssf_labels', JSON.stringify(['charge','release','block']))")
        page.wait_for_timeout(1400)
        ok('P14 另一个标签页写入类别后自动核对', js(page, "!!document.querySelector('[data-ev=\"labels\"].ok') && document.querySelector('[data-ev=\"labels\"]').textContent.indexOf('charge、release、block') > 0"))
        js(page, 'window.__hb.go(12)')
        ok('P12 有了类别证据自动变绿', js(page, "!!document.querySelector('.ev.ok') && !document.querySelector('[data-act=\"manual:s2\"]')"))
        ok('页顶第 2 关打勾', js(page, "document.querySelectorAll('#stages .stg')[1].classList.contains('done')"))
        # 过期的类别不算：和开始时一样的类别，不会让新一轮回 到「已核对」
        js(page, "window.__hb.state().labSnap = localStorage.getItem('jssf_labels'); window.__hb.go(14)")
        page.wait_for_timeout(1300)
        ok('和开始时相同的类别不算新证据', not js(page, "document.querySelector('[data-ev=\"labels\"]').classList.contains('ok')"))
        # 新版游戏和手势运行器写的格式是 { t, labels }：这一场写的算，上一场留下的不算
        js(page, "localStorage.setItem('jssf_labels', JSON.stringify({ t: window.__hb.state().t0 - 5000, labels: ['x', 'y', 'z'] }))")
        page.wait_for_timeout(1400)
        ok('上一场留下的类别不算（带时间的格式）', not js(page, "document.querySelector('[data-ev=\"labels\"]').classList.contains('ok')"))
        js(page, "localStorage.setItem('jssf_labels', JSON.stringify({ t: Date.now(), labels: ['charge', 'release', 'block'] }))")
        page.wait_for_timeout(1400)
        ok('这一场写入的类别算数（带时间的格式）', js(page, "document.querySelector('[data-ev=\"labels\"]').classList.contains('ok') && document.querySelector('[data-ev=\"labels\"]').textContent.indexOf('charge、release、block') > 0"))
        js(page, 'window.__hb.go(11)')
        click_text(page, 'button', '部署完成')
        ok('P11 确认后进 P12，并记下 deployed', cur_no(page) == 12 and js(page, 'window.__hb.state().deployed') is True)

        # 第三关：一局结果
        js(page, "localStorage.setItem('jssf_result', JSON.stringify({t: Date.now(), title: '手稳法师', wave: 3, score: 120, win: false}))")
        js(page, 'window.__hb.go(17)')
        page.wait_for_timeout(1400)
        txt = js(page, "document.querySelector('[data-ev=\"s3\"]').textContent")
        ok('P17 读到一局结果', js(page, "document.querySelector('[data-ev=\"s3\"]').classList.contains('ok')") and '手稳法师' in txt and '第 3 波' in txt, txt)
        ok('P17 副标题带称号', '手稳法师' in js(page, "document.querySelector('.sub').textContent"))
        js(page, "localStorage.setItem('jssf_result', JSON.stringify({t: window.__hb.state().t0 - 1000, title: '见习法师', wave: 1, score: 9, win: false}))")
        page.wait_for_timeout(1400)
        ok('上一场留下的结果不算', not js(page, "document.querySelector('[data-ev=\"s3\"]').classList.contains('ok')"))
        click_text(page, 'button', '我做完了')
        ok('P17 点「我做完了」后变绿', js(page, "document.querySelector('[data-ev=\"s3\"]').classList.contains('ok')"))

        # 第四关：自己的游戏收到手势；按钮测试写下的不算
        js(page, "localStorage.setItem('runner_run', JSON.stringify({t: Date.now(), n: 3, last: 'release', board: false, cnt: {charge: 2, release: 1, block: 0}}))")
        js(page, 'window.__hb.go(21)')
        page.wait_for_timeout(1400)
        ok('P21 只用按钮测试过：不显示已收到手势', js(page, "document.querySelector('.ev.ok') && document.querySelector('.ev.ok').textContent.indexOf('收到手势') < 0"))
        js(page, "localStorage.setItem('runner_run', JSON.stringify({t: Date.now(), n: 5, last: 'block', board: true, cnt: {charge: 2, release: 1, block: 2}}))")
        page.wait_for_timeout(1400)
        txt = js(page, "document.querySelector('[data-ev=\"s4\"]').textContent")
        ok('P21 板子手势到了自己的游戏', js(page, "document.querySelector('[data-ev=\"s4\"]').classList.contains('ok')") and '举手 2 次' in txt and '握拳 2 次' in txt, txt)
        ok('页顶四关全部打勾', js(page, "document.querySelectorAll('#stages .stg.done').length") == 4)

        # 旁路
        js(page, 'window.__hb.go(10)')
        click_text(page, 'button', '先看')
        ok('P10 等待时跳到 P15', cur_no(page) == 15)
        click_text(page, 'button', '回到第 10 屏')
        ok('P15 回到 P10', cur_no(page) == 10)
        js(page, 'window.__hb.go(12)')
        click_text(page, 'button', '备用板')
        ok('P12 备用板旁路到 P13', cur_no(page) == 13)
        js(page, 'window.__hb.go(17)')
        click_text(page, 'button', '今天先到这里')
        ok('P17 今天先到这里到 P22', cur_no(page) == 22)
        ok('P22 没有下一步', js(page, "document.getElementById('btnNext').hidden") is True)

        # 切换语言
        js(page, 'window.__hb.go(5)')
        js(page, "document.getElementById('btnLang').click()")
        ok('切到英文', js(page, 'window.__hb.lang()') == 'en' and js(page, "document.getElementById('brand').textContent") == 'Raise & Cast' and js(page, 'document.documentElement.lang') == 'en')
        ok('英文下折叠区标题是 Stuck?', js(page, "document.querySelector('details.stuck summary').textContent") == 'Stuck?')
        en_bad = []
        # 英文下正文不应出现连续 4 个以上的汉字（引号「」或 "" 里是游戏按钮的原名，不算）
        cjk = '(function(){var t=document.querySelector(".card").innerText.replace(/「[^」]*」|"[^"]*"/g,""); return /[\\u4e00-\\u9fa5]{4,}/.test(t);})()'
        for n in range(1, 23):
            js(page, 'window.__hb.go(%d)' % n)
            if js(page, cjk): en_bad.append(n)
            if n in (5, 15, 17):
                page.screenshot(path=os.path.join(SHOTS, 'p%02d_en.png' % n), full_page=True)
        ok('英文下正文没有成串中文（游戏按钮名除外）', not en_bad, en_bad)

        # 界面截图跟着语言走（中文手册用中文界面，英文手册用英文界面），而且每张图都内联进来了（不是缺图时的透明占位）
        def figs(pg, n):
            js(pg, 'window.__hb.go(%d)' % n)
            return js(pg, "Array.from(document.querySelectorAll('#app .fig img')).map(function(i){return (i.naturalWidth>0&&i.src.indexOf('data:image/webp')===0?'':'坏图:')+i.src.slice(-48)})")
        bad_img, by_lang = [], {}
        for lg in ('en', 'zh'):
            if lg != js(page, 'window.__hb.lang()'):
                js(page, "document.getElementById('btnLang').click()")
            for n in (5, 8, 9, 10, 14):
                by_lang[lg, n] = figs(page, n)
                bad_img += ['%s P%d %s' % (lg, n, s) for s in by_lang[lg, n] if s.startswith('坏图')]
        ok('P5/P8/P9/P10/P14 的截图都已内联、能显示', not bad_img, bad_img)
        diff = [n for n in (5, 8, 9, 10, 14) if [a[-48:] for a in by_lang['zh', n]] == [a[-48:] for a in by_lang['en', n]]]
        ok('中文和英文手册的界面截图是两套', not diff and len(by_lang['zh', 10]) == 2, diff)
        if js(page, 'window.__hb.lang()') != 'en':  # 下面几步是从英文切回中文，先把语言放回英文
            js(page, "document.getElementById('btnLang').click()")
        js(page, 'window.__hb.go(8)')
        click_text(page, 'button', '中文')

        # 记住进度：同一标签页刷新回到原屏；新标签页从封面开始并可接着上次
        js(page, 'window.__hb.go(8)')
        page.reload()
        page.wait_for_timeout(300)
        ok('同一标签页刷新后回到第 8 屏', cur_no(page) == 8)
        ok('刷新后语言仍是中文', js(page, 'window.__hb.lang()') == 'zh')
        p2 = ctx.new_page()
        p2.goto(URL)
        p2.wait_for_timeout(300)
        ok('新标签页从封面开始', cur_no(p2) == 1)
        ok('封面给出「接着上次」', '接着上次：第 8 屏' in js(p2, "document.querySelector('.acts').textContent"))
        click_text(p2, 'button', '接着上次')
        ok('接着上次回到第 8 屏', cur_no(p2) == 8)
        p2.close()

        # 键盘翻页
        js(page, 'window.__hb.go(3)')
        page.keyboard.press('ArrowRight')
        ok('→ 下一屏', cur_no(page) == 4)
        page.keyboard.press('ArrowLeft')
        ok('← 上一屏', cur_no(page) == 3)

        # 真实链路：游戏和运行器真的写下证据，手册自动读到（三个文件都从本地打开，共用同一份本机存储）
        PROJ = os.path.dirname(ROOT)
        def find(name):
            for d in (ROOT, PROJ):
                if os.path.exists(os.path.join(d, name)):
                    return os.path.join(d, name)
        GAME, RUNNER = find('举手施法_游戏_v0.4.html'), find('举手施法_手势运行器_v0.1.html')
        if GAME and RUNNER:
            g = ctx.new_page()
            g.goto('file://' + GAME)
            g.wait_for_timeout(700)
            g.evaluate("window.__jssf.parseSscma(JSON.stringify({type: 1, name: 'NAME', code: 0, data: 'fdai (charge, release, block)'}))")
            js(page, 'window.__hb.go(14)')
            page.wait_for_timeout(1400)
            ok('游戏连上板子后，手册 P14 自动显示类别', js(page, "document.querySelector('[data-ev=\"labels\"]').classList.contains('ok')"))
            g.evaluate('window.__jssf.S.stats = { ticks: 10, seen: 5, overloads: 0, ults: 0, crits: 0, casts: 3, weak: 1 }; window.__jssf.gameOver(false)')  # 一局的数据要开局后才有，这里直接补上
            js(page, 'window.__hb.go(17)')
            page.wait_for_timeout(1400)
            txt = js(page, "document.querySelector('[data-ev=\"s3\"]').textContent")
            ok('游戏里结束一局，手册 P17 自动显示结果', js(page, "document.querySelector('[data-ev=\"s3\"]').classList.contains('ok')") and '见习法师' in txt, txt)
            g.close()
            r = ctx.new_page()
            r.goto('file://' + RUNNER)
            r.wait_for_timeout(600)
            r.click('#btnDemo')
            r.wait_for_timeout(1500)
            r.evaluate("window.__runner.onDecision({name: 'charge', score: 0.9}, false)")
            js(page, 'window.__hb.go(21)')
            page.wait_for_timeout(1400)
            txt = js(page, "document.querySelector('[data-ev=\"s4\"]').textContent")
            ok('运行器向学员的游戏发出手势，手册 P21 自动显示', js(page, "document.querySelector('[data-ev=\"s4\"]').classList.contains('ok')") and '举手 1 次' in txt, txt)
            r.close()
        else:
            ok('找到游戏和手势运行器的文件，跑真实链路', False, GAME and RUNNER)

        # 重新开始
        js(page, 'window.__hb.go(14)')
        js(page, "localStorage.setItem('jssf_result', 'x')")
        js(page, "document.getElementById('btnReset').click()")
        ok('重新开始回到封面并清空进度', cur_no(page) == 1 and js(page, 'window.__hb.state().t0') is None)
        ok('重新开始清掉证据', js(page, "localStorage.getItem('jssf_result') === null"))
        ok('全程脚本不报错', not errors, errors)

        # 窄屏
        m = browser.new_context(viewport={'width': 390, 'height': 780}, device_scale_factor=2)
        mp = m.new_page()
        mp.goto(URL)
        mp.wait_for_timeout(300)
        click_text(mp, '#app button', '开始')
        over = []
        for n in range(1, 23):
            js(mp, 'window.__hb.go(%d)' % n)
            if js(mp, 'document.documentElement.scrollWidth') > 390: over.append(n)
            if n in (1, 5, 7, 8, 15, 17, 22):
                mp.screenshot(path=os.path.join(SHOTS, 'm%02d_zh.png' % n), full_page=True)
        ok('窄屏 22 屏都不横向滚动', not over, over)
        ok('窄屏下折叠区能展开', js(mp, "(function(){window.__hb.go(5); var d=document.querySelector('details.stuck'); d.open=true; return d.open && d.querySelectorAll('li').length===6;})()"))  # P5 的「卡住了怎么办」有 6 条
        browser.close()

    failed = [r for r in results if not r[0]]
    print('\n手册回归 %d 项，通过 %d，失败 %d' % (len(results), len(results) - len(failed), len(failed)))
    for r in failed:
        print('  FAIL ' + r[1] + '  ' + str(r[2]))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
