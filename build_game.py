"""把 素材/ 里的图内联进 源码/game.src.html，产出可发布的单文件 举手施法_游戏_v0.4.html。
用法：python3 build_game.py
"""
import base64, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '源码', 'game.src.html')
ASSETS = os.path.join(HERE, '素材')
OUT = os.path.join(HERE, '举手施法_游戏_v0.4.html')
NAMES = ['bg', 'mage_idle', 'mage_charge', 'mage_release', 'mage_hurt', 'gargoyle', 'wraith', 'horned', 'boss']

def data_uri(name):
    ext = '.jpg' if name == 'bg' else '.png'
    path = os.path.join(ASSETS, name + ext)
    mime = 'image/jpeg' if ext == '.jpg' else 'image/png'
    return 'data:' + mime + ';base64,' + base64.b64encode(open(path, 'rb').read()).decode()

html = open(SRC, encoding='utf-8').read()
for n in NAMES:
    html = html.replace('__IMG_' + n + '__', data_uri(n))
left = [n for n in NAMES if '__IMG_' + n + '__' in html]
if left:
    sys.exit('还有占位符没替换: ' + ', '.join(left))
open(OUT, 'w', encoding='utf-8').write(html)
print('built', OUT, os.path.getsize(OUT) // 1024, 'KB')
