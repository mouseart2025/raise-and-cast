"""把 handbook.src.html 和 ../素材/ 打包成单文件 HTML。

用法：python3 build_handbook.py [--url 手册在线地址] [--out 输出文件名] [--allow-missing]
  --url            手册发布后的在线地址。给出时，P22 放上指向它的二维码（需要 qrcode 库）。
  --allow-missing  缺素材时先用透明图顶上。只在开发时用，交付前不要带。
素材文件名 = 源码里的 __IMG_名字__ 对应 素材/名字.webp。
"""
import argparse
import base64
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, 'handbook.src.html')
ASSETS = os.path.join(ROOT, '素材')
TRANSPARENT = 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=='


def data_uri(path, mime):
    with open(path, 'rb') as f:
        return 'data:%s;base64,%s' % (mime, base64.b64encode(f.read()).decode('ascii'))


def qr_placeholder():
    """没有在线地址时放的占位图：一个写着 QR 的空框。"""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (360, 360), '#FFF6E3')
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((12, 12, 348, 348), radius=28, outline='#211A12', width=8)
    d.rounded_rectangle((70, 70, 290, 290), radius=18, outline='#E8503A', width=8)
    d.text((150, 168), 'QR', fill='#E8503A')
    buf = io.BytesIO()
    im.save(buf, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url')
    ap.add_argument('--out', default='举手施法_学员手册_v0.1.html')
    ap.add_argument('--allow-missing', action='store_true')
    a = ap.parse_args()
    with open(SRC, encoding='utf-8') as f:
        html = f.read()

    missing = []
    for name in sorted(set(re.findall(r'__IMG_(\w+)__', html))):
        path = os.path.join(ASSETS, name + '.webp')
        if os.path.exists(path):
            html = html.replace('__IMG_%s__' % name, data_uri(path, 'image/webp'))
        else:
            missing.append(name)
            html = html.replace('__IMG_%s__' % name, TRANSPARENT)

    if '__QR__' in html:
        if a.url:
            import qrcode
            im = qrcode.make(a.url, box_size=6, border=2).convert('RGB')
            buf = io.BytesIO()
            im.save(buf, 'PNG', optimize=True)
            html = html.replace('__QR__', 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii'))
        else:
            html = html.replace('__QR__', qr_placeholder())
            print('提示：没有给 --url，P22 的二维码是占位图')

    if missing and not a.allow_missing:
        sys.exit('缺少素材: %s（先跑 python3 prep_assets.py，或把素材放进 素材/）' % '、'.join(missing))
    if missing:
        print('警告：以下素材缺失，已用透明图顶上：%s' % '、'.join(missing))
    # 源码里有一句拼占位符的 JS（'__IMG_' + name + '__'），所以这里只查完整的占位符
    left = re.findall(r'__IMG_\w+__|src="__QR__"', html)
    assert not left, '还有占位符没替换: %s' % '、'.join(sorted(set(left)))

    out = os.path.join(ROOT, a.out)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(html)
    print('%s  %d KB' % (out, os.path.getsize(out) // 1024))


if __name__ == '__main__':
    main()
