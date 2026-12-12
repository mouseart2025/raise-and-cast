"""拍手册里用的两张真实界面截图：游戏的设置面板、手势运行器的三步面板。
在项目目录（举手施法/）的上一级无关，直接运行：python3 源码/capture_shots.py
截图存到 ../素材/原始/，裁好以后写到 ../素材/：game_settings、runner_prompt、runner_panel。
"""
import os
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # 学员手册/
PROJ = os.path.dirname(ROOT)                      # MFSZ2026_举手施法/
RAW = os.path.join(ROOT, '素材', '原始')
OUT = os.path.join(ROOT, '素材')
GAME = os.path.join(PROJ, '举手施法_游戏_v0.4.html')
RUNNER = os.path.join(PROJ, '举手施法_手势运行器_v0.1.html')


def shot(page, selector, path, pad=0):
    loc = page.locator(selector).first
    box = loc.bounding_box()
    clip = {'x': box['x'] - pad, 'y': box['y'] - pad, 'width': box['width'] + pad * 2, 'height': box['height'] + pad * 2}
    page.screenshot(path=path, clip=clip)
    return clip


def save(name, path, max_w):
    im = Image.open(path).convert('RGB')
    if im.size[0] > max_w:
        im = im.resize((max_w, round(im.size[1] * max_w / im.size[0])), Image.LANCZOS)
    out = os.path.join(OUT, name + '.webp')
    im.save(out, 'WEBP', quality=86)
    print(name, im.size, os.path.getsize(out) // 1024, 'KB')


def main():
    os.makedirs(RAW, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1440, 'height': 900}, device_scale_factor=2)
        # 游戏：打开设置，选上 USB 串口，让「连接板子」显示出来
        page.goto('file://' + GAME)
        page.wait_for_timeout(900)
        page.click('#btnTech')
        page.check('input[name="src"][value="serial"]')
        page.wait_for_timeout(250)
        g = os.path.join(RAW, 'game_settings_raw.png')
        shot(page, '#tech', g)
        # 运行器：三张卡片
        page.goto('file://' + RUNNER)
        page.wait_for_timeout(600)
        r1 = os.path.join(RAW, 'runner_prompt_raw.png')
        r2 = os.path.join(RAW, 'runner_panel_raw.png')
        shot(page, '.side .card:nth-child(1)', r1, pad=4)
        shot(page, '.side .card:nth-child(2)', r2, pad=4)
        b2 = page.locator('.side .card:nth-child(2)').bounding_box()
        b3 = page.locator('.side .card:nth-child(3)').bounding_box()
        page.screenshot(path=r2, clip={'x': b2['x'] - 4, 'y': b2['y'] - 4, 'width': b2['width'] + 8, 'height': b3['y'] + b3['height'] - b2['y'] + 8})
        browser.close()
    save('runner_prompt', r1, 620)
    save('runner_panel', r2, 620)
    # 游戏的设置面板很长，学员只用得到最上面两块（输入来源、连接板子）：只留这一段，并给「连接板子」加红框
    g_im = Image.open(g).convert('RGB')
    g_im = g_im.crop((0, 0, g_im.size[0], int(g_im.size[1] * 0.365)))
    sx, sy = g_im.size[0] / 760.0, g_im.size[1] / 474.0
    ImageDraw.Draw(g_im).rounded_rectangle((44 * sx, 356 * sy, 194 * sx, 424 * sy), radius=14, outline=(226, 68, 52), width=max(4, int(6 * sx)))
    g_im = g_im.resize((760, round(g_im.size[1] * 760 / g_im.size[0])), Image.LANCZOS)
    g_im.save(os.path.join(OUT, 'game_settings.webp'), 'WEBP', quality=86)
    print('game_settings', g_im.size)


if __name__ == '__main__':
    main()
