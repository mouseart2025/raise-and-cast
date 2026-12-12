"""手势运行器自检：python3 源码/test_runner.py
检查：示例游戏能收到手势、板子的真实输出能翻译成手势、测试按钮、粘贴代码运行与报错、中英切换。
截图输出到 /tmp/jssf_dbg/runner_*.png
"""
import json
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
RUNNER = os.path.normpath(os.path.join(HERE, '..', '举手施法_手势运行器_v0.1.html'))
OUT = '/tmp/jssf_dbg'
os.makedirs(OUT, exist_ok=True)
ok = True


def check(name, cond, extra=''):
    global ok
    ok = ok and bool(cond)
    print(('通过  ' if cond else '未通过 ') + name + (('   ' + str(extra)) if extra != '' else ''))


def line(*classes):  # 板子的一行识别结果：(分数, 类别序号) 列表，可以同时带几个手势的分数
    return json.dumps({"type": 1, "name": "INVOKE", "code": 0, "data": {"count": 1, "classes": [[s, c] for s, c in classes], "perf": [72, 426, 0], "rotation": 0, "width": 240, "height": 240}})


ACK = json.dumps({"type": 0, "name": "INVOKE", "code": 0, "data": {"perf": [0, 0, 0]}})
FRAME = "document.getElementById('frame').contentWindow"

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + RUNNER)
    pg.wait_for_timeout(300)
    check('标题', '手势运行器' in pg.title(), pg.title())
    check('空状态可见', pg.is_visible('#empty'))
    pg.screenshot(path=os.path.join(OUT, 'runner_0_empty.png'))

    # 提示词
    check('提示词带默认玩法', '举着手蓄力，推掌发射，握拳护盾' in pg.input_value('#promptView'))

    # 示例游戏 + 测试按钮
    pg.click('#btnDemo')
    pg.wait_for_timeout(500)
    check('示例已载入', pg.evaluate(f'() => !!{FRAME}.__demo'))
    pg.evaluate(f"() => {{ const w = {FRAME}; w.__msgs = []; w.addEventListener('message', e => w.__msgs.push(e.data)); }}")
    pg.click('#tRelease')
    pg.wait_for_timeout(100)
    pops = pg.evaluate(f'() => {FRAME}.__demo.pops.map(p => p.txt)')
    check('没蓄力时推掌有提示', any('先举手' in x for x in pops), pops)
    check('推掌发出一条消息', pg.evaluate(f"() => {FRAME}.__msgs.filter(m => m.name === 'release').length") == 1)

    pg.dispatch_event('#tCharge', 'pointerdown')
    pg.wait_for_timeout(1700)
    st = pg.evaluate(f'() => {{ const S = {FRAME}.__demo; return {{ power: S.power, charge: S.charge }} }}')
    check('按住举手 1.7 秒蓄满', st['charge'] and st['power'] > 0.95, st)
    pg.dispatch_event('#tCharge', 'pointerup')
    pg.wait_for_timeout(150)
    check('松开举手后停止蓄力', not pg.evaluate(f'() => {FRAME}.__demo.charge'))

    pg.dispatch_event('#tCharge', 'pointerdown')
    pg.wait_for_timeout(700)
    pg.dispatch_event('#tCharge', 'pointerup')
    pg.click('#tRelease')
    pg.wait_for_timeout(60)
    st = pg.evaluate(f'() => {{ const S = {FRAME}.__demo; return {{ power: S.power, beams: S.beams.length }} }}')
    check('蓄力后推掌发射', st['beams'] >= 1 and st['power'] == 0, st)

    pg.dispatch_event('#tBlock', 'pointerdown')
    pg.wait_for_timeout(400)
    st = pg.evaluate(f'() => {{ const S = {FRAME}.__demo; return {{ block: S.block, shield: S.shield }} }}')
    check('按住握拳开护盾并耗能', st['block'] and st['shield'] < 90, st)
    pg.dispatch_event('#tBlock', 'pointerup')
    pg.wait_for_timeout(150)
    check('松开握拳收起护盾', not pg.evaluate(f'() => {FRAME}.__demo.block'))
    pg.dispatch_event('#tCharge', 'pointerdown')
    pg.wait_for_timeout(900)
    pg.screenshot(path=os.path.join(OUT, 'runner_1_demo.png'))
    pg.dispatch_event('#tCharge', 'pointerup')

    # 板子的真实输出（取自 12/07 真板日志里的典型几帧）
    pg.evaluate(f"() => {{ {FRAME}.__msgs = []; }}")
    pg.evaluate("""(lines) => { for (const l of lines) window.__runner.onLine(l) }""",
                [ACK, line((89, 0)), line((58, 0), (37, 1)), line((60, 1), (36, 0)), line((55, 1), (40, 0)), line((48, 1), (38, 0)), line((98, 2)), line((46, 0), (42, 1)), line((20, 0))])
    pg.wait_for_timeout(200)
    raw = pg.evaluate(f"() => {FRAME}.__msgs.map(m => m.name)")
    names = [n for i, n in enumerate(raw) if i == 0 or n != raw[i - 1]]  # 保持中的手势每 0.2 秒补发，合并连续相同的
    check('板子输出翻译成手势', names == ['charge', 'release', 'none', 'block', 'charge', 'none'], names)
    pg.evaluate(f"() => {{ {FRAME}.__msgs = []; }}")
    pg.dispatch_event('#tCharge', 'pointerdown'); pg.wait_for_timeout(520); pg.dispatch_event('#tCharge', 'pointerup'); pg.wait_for_timeout(150)
    cnt = pg.evaluate(f"() => {FRAME}.__msgs.filter(m => m.name === 'charge').length")
    check('保持中的手势每 0.1 秒补发', 4 <= cnt <= 7, cnt)
    check('消息带把握', pg.evaluate(f"() => {FRAME}.__msgs.some(m => m.name === 'charge' && m.score === 0.9)"))
    seen = pg.inner_text('#seen')
    check('顶部显示它看到什么', '没看见手' in seen, seen)

    # 粘贴代码：报错、带说明文字和代码框的片段、完整文件
    pg.fill('#codeIn', '<html><body><h1>hi</h1><script>boom()</script></body></html>')
    pg.click('#btnRun')
    pg.wait_for_timeout(400)
    check('代码出错时提示原因', pg.is_visible('#errBox') and 'boom' in pg.inner_text('#errBox'), pg.inner_text('#errBox'))
    pg.fill('#codeIn', '好的，这是代码：\n```html\n<canvas id="x"></canvas><script>document.body.dataset.ok = "1"</script>\n```\n希望你喜欢')
    pg.click('#btnRun')
    pg.wait_for_timeout(400)
    check('带说明文字的代码片段能运行', pg.evaluate(f"() => {FRAME}.document.body.dataset.ok") == '1' and not pg.is_visible('#errBox'))
    tmp = os.path.join(OUT, 'runner_file_test.html')
    open(tmp, 'w', encoding='utf-8').write('<!DOCTYPE html><html><head><title>文件打开</title></head><body><div id="a">file-ok</div></body></html>')
    pg.set_input_files('#fileIn', tmp)
    pg.wait_for_timeout(400)
    check('打开本地文件能运行', pg.evaluate(f"() => {FRAME}.document.getElementById('a').textContent") == 'file-ok')

    # AI 常见的几种写法
    common = {
        # 每收到一次消息就加一点：靠运行器稳定补发，速度才不会忽快忽慢
        'perMsg': '<canvas id="c"></canvas><script>window.n = 0; addEventListener("message", e => { if (e.data && e.data.name === "charge") window.n += 0.05 })</script>',
        # 没有 head 标签的完整文件，并且用了 localStorage
        'noHead': '<!DOCTYPE html><html lang="zh"><body><script>localStorage.setItem("k", "1"); window.v = localStorage.getItem("k")</script></body></html>',
        # 超过 0.3 秒没收到举手就当作手放下
        'timeout': '<script>window.last = 0; window.held = false; addEventListener("message", e => { if (e.data && e.data.name === "charge") { window.last = performance.now(); window.held = true } }); setInterval(() => { if (performance.now() - window.last > 300) window.held = false }, 50)</script>',
    }
    pg.fill('#codeIn', common['perMsg']); pg.click('#btnRun'); pg.wait_for_timeout(300)
    pg.dispatch_event('#tCharge', 'pointerdown'); pg.wait_for_timeout(1000); pg.dispatch_event('#tCharge', 'pointerup'); pg.wait_for_timeout(150)
    n = pg.evaluate(f'() => {FRAME}.n')
    check('按消息累加的写法速度稳定', 0.45 <= n <= 0.75, round(n, 2))
    pg.fill('#codeIn', common['noHead']); pg.click('#btnRun'); pg.wait_for_timeout(300)
    check('没有 head 的文件和 localStorage 都可用', pg.evaluate(f'() => {FRAME}.v') == '1' and not pg.is_visible('#errBox'))
    pg.fill('#codeIn', common['timeout']); pg.click('#btnRun'); pg.wait_for_timeout(300)
    pg.dispatch_event('#tCharge', 'pointerdown'); pg.wait_for_timeout(600)
    check('靠超时判断的写法在按住时保持', pg.evaluate(f'() => {FRAME}.held'))
    pg.dispatch_event('#tCharge', 'pointerup'); pg.wait_for_timeout(500)
    check('靠超时判断的写法在松开后放下', not pg.evaluate(f'() => {FRAME}.held'))
    pg.click('#btnDemo'); pg.wait_for_timeout(300)

    # 中英切换
    pg.click('#btnLang')
    pg.wait_for_timeout(100)
    check('切到英文', pg.inner_text('#btnSerial') == 'Connect board' and 'Please make' in pg.input_value('#promptView'))
    pg.screenshot(path=os.path.join(OUT, 'runner_2_en.png'))
    pg.click('#btnLang')
    pg.wait_for_timeout(100)
    check('切回中文', pg.inner_text('#btnSerial') == '连接板子')

    real = [e for e in errs if 'boom' not in e]  # boom 是上一项故意让学员游戏报的错
    check('运行器自身没有脚本报错', real == [], real)
    browser.close()

print('全部通过' if ok else '有未通过项')
raise SystemExit(0 if ok else 1)
