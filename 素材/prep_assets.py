"""把生成的原始图裁边、缩放到游戏里用的尺寸。原始图在 素材/原始/，产物在 素材/。"""
import json, os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '原始')
OUT = HERE

# 文件名 → (目标高度像素, 是否角色)
SPRITES = {
    'mage_idle': 240, 'mage_charge': 240, 'mage_release': 240, 'mage_hurt': 240,
    'gargoyle': 160, 'wraith': 180, 'horned': 210, 'boss': 320,
}

info = {}
for name, h in SPRITES.items():
    im = Image.open(os.path.join(RAW, name + '.png')).convert('RGBA')
    alpha = im.split()[3].point(lambda a: 255 if a > 12 else 0)
    box = alpha.getbbox()
    im = im.crop((max(0, box[0] - 6), max(0, box[1] - 6), min(im.width, box[2] + 6), min(im.height, box[3] + 6)))
    w = round(im.width * h / im.height)
    im = im.resize((w, h), Image.LANCZOS)
    im.save(os.path.join(OUT, name + '.png'), optimize=True)
    info[name] = {'w': w, 'h': h, 'kb': os.path.getsize(os.path.join(OUT, name + '.png')) // 1024}
    print(name, w, h, info[name]['kb'], 'KB')

bg = Image.open(os.path.join(RAW, 'bg.png')).convert('RGB').resize((1280, 720), Image.LANCZOS)
bg.save(os.path.join(OUT, 'bg.jpg'), quality=88, optimize=True)
print('bg', os.path.getsize(os.path.join(OUT, 'bg.jpg')) // 1024, 'KB')
json.dump(info, open(os.path.join(OUT, 'sprites.json'), 'w'), ensure_ascii=False, indent=1)
