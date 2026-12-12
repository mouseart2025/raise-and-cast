"""把 素材/原始/ 里的图裁成手册用的素材，输出到 素材/。
用法：python3 prep_assets.py
原始图的来源：
  hands_raw.png 是三个手势图标（举手看手背、推掌掌心朝外带动势线、握拳），poses_raw.png 是同一个小孩做三个手势的半身像；
  这两张是 2026-12-08 按「举手和推掌要一眼分得清」重新生成的透明底插画，旧的一套留在 hands_raw_v1.png。
  board_illu_raw.png 是按柴火扁平矢量风格生成的插画；xiao_photo_raw.png 是 XIAO ESP32S3 Sense 的产品照片。
  scai_*.png 是 SenseCraft AI 的界面截图。scai_zh_*、scai_en_* 是 2026-12-07 登录后在训练页截的现版界面（中文、英文各一套，2 倍图）；
  scai_serial_zh_raw.png 是中文浏览器的串口选择窗口，scai_serial_prompt.png 是官方文档里的英文串口窗口（浏览器界面，不是网站的）。
  scai_zh_connected_raw.png 是用户在 Chrome 里连上板子后手动截的中文界面（「断开连接」「按住即可录制」可点；摄像头画面是黑的，预览区不要用）。
  这张图直接写像素坐标，不乘 2；其余 scai_zh_*、scai_en_* 写页面坐标，裁的时候乘 2。
  开课前要按当时的界面复核。
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '..', '素材', '原始')
OUT = os.path.join(HERE, '..', '素材')
RED = (226, 68, 52)


def save(im, name, max_w=None, q=84):
    if max_w and im.size[0] > max_w:
        im = im.resize((max_w, round(im.size[0] and im.size[1] * max_w / im.size[0])), Image.LANCZOS)
    path = os.path.join(OUT, name)
    im.save(path, 'WEBP', quality=q)
    print(name, im.size, os.path.getsize(path) // 1024, 'KB')


def frame(im, boxes, width=9):
    d = ImageDraw.Draw(im)
    for b in boxes:
        d.rounded_rectangle(b, radius=10, outline=RED, width=width)
    return im


def split3(im, cut_bottom=0):
    """把「三个主体横排」的透明图切成 3 张。按列找内容：最宽的三段是主体，窄的小段（动势线、碎点）并入最近的主体；每张按内容外接框裁好。"""
    if cut_bottom:
        im = im.crop((0, 0, im.size[0], im.size[1] - cut_bottom))
    cols = (np.array(im)[:, :, 3] > 8).sum(axis=0) > 0
    runs, start = [], None
    for x, v in enumerate(cols):
        if v and start is None:
            start = x
        if not v and start is not None:
            runs.append([start, x]); start = None
    if start is not None:
        runs.append([start, im.size[0]])
    wide = [i for i, r in enumerate(runs) if r[1] - r[0] > 0.3 * max(e - s for s, e in runs)]
    if len(wide) != 3:
        raise SystemExit('没有找到 3 个主体: %r' % (runs,))
    groups = [[runs[i]] for i in wide]
    for i, r in enumerate(runs):
        if i in wide:
            continue
        c = (r[0] + r[1]) / 2
        g = min(range(3), key=lambda k: min(abs(c - runs[wide[k]][0]), abs(c - runs[wide[k]][1])))
        groups[g].append(r)
    out = []
    for g in groups:
        x0, x1 = min(r[0] for r in g), max(r[1] for r in g)
        sub = im.crop((x0, 0, x1, im.size[1]))
        out.append(sub.crop(sub.getchannel('A').getbbox()))
    return out


def hands():
    """手势图标，从左到右：举手（看到手背）、推掌（掌心朝外，带前推的动势线）、握拳。只留手和一小截袖子。"""
    parts = split3(Image.open(os.path.join(RAW, 'hands_raw.png')).convert('RGBA'), cut_bottom=8)
    for im, name in zip(parts, ['hand_raise', 'hand_push', 'hand_fist']):
        a = np.array(im)
        red = (a[:, :, 0] > 200) & (a[:, :, 1] < 90) & (a[:, :, 2] < 90)
        cuff_end = int(np.where(red.sum(axis=1) > 15)[0].max())  # 袖口红边的最后一行（图里只有袖口是红的）
        im = im.crop((0, 0, im.size[0], min(im.size[1], cuff_end + 120)))
        im = im.crop(im.getchannel('A').getbbox())
        h = 420
        im = im.resize((round(im.size[0] * h / im.size[1]), h), Image.LANCZOS)
        save(im, name + '.webp', q=90)


def poses():
    """手势示范：同一个小孩做举手、推掌、握拳的半身像，用在 P7–P9 的手势卡里。"""
    parts = split3(Image.open(os.path.join(RAW, 'poses_raw.png')).convert('RGBA'), cut_bottom=6)
    for im, name in zip(parts, ['pose_raise', 'pose_push', 'pose_fist']):
        h = 840
        im = im.resize((round(im.size[0] * h / im.size[1]), h), Image.LANCZOS)
        save(im, name + '.webp', q=86)


def white_to_alpha(path, cut_bottom=None):
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if cut_bottom:
        img = img[:cut_bottom]
    near_white = (img.min(axis=2) >= 236).astype(np.uint8)
    n, lab = cv2.connectedComponents(near_white, connectivity=4)
    border = set(np.unique(np.concatenate([lab[0, :], lab[-1, :], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border)) if border else np.zeros_like(near_white, bool)
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    rgba = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = alpha
    im = Image.fromarray(cv2.cvtColor(rgba, cv2.COLOR_BGRA2RGBA))
    return im.crop(im.getchannel('A').point(lambda v: 255 if v > 16 else 0).getbbox())


def board():
    illu = white_to_alpha(os.path.join(RAW, 'board_illu_raw.png'), cut_bottom=1210)  # 1210 行以下是倒影，不要
    save(illu, 'board_illu.webp', max_w=560, q=88)
    photo = Image.open(os.path.join(RAW, 'xiao_photo_raw.png')).convert('RGB')
    arr = np.array(photo)
    ys, xs = np.where(arr.min(axis=2) < 225)
    m = 26
    photo = photo.crop((max(0, xs.min() - m), max(0, ys.min() - m), min(photo.size[0], xs.max() + m), min(photo.size[1], ys.max() + m)))
    save(photo, 'board_photo.webp', max_w=420)


def shots():
    zh_top = Image.open(os.path.join(RAW, 'scai_zh_top.png')).convert('RGB')
    zh_low = Image.open(os.path.join(RAW, 'scai_zh_step23.png')).convert('RGB')
    en_top = Image.open(os.path.join(RAW, 'scai_en_top.png')).convert('RGB')
    en_s2 = Image.open(os.path.join(RAW, 'scai_en_step2.png')).convert('RGB')
    en_low = Image.open(os.path.join(RAW, 'scai_en_step23.png')).convert('RGB')
    serial_en = Image.open(os.path.join(RAW, 'scai_serial_prompt.png')).convert('RGB')
    serial_zh = Image.open(os.path.join(RAW, 'scai_serial_zh_raw.png')).convert('RGBA')
    white = Image.new('RGBA', serial_zh.size, (255, 255, 255, 255))
    serial_zh = Image.alpha_composite(white, serial_zh).convert('RGB')
    zh_conn = Image.open(os.path.join(RAW, 'scai_zh_connected_raw.png')).convert('RGB')

    def cut(im, box, frames=(), width=9):
        """box 和 frames 都写页面坐标 (x0, y0, x1, y1)；原图是 2 倍图，这里乘 2。frames 是要加红框的位置。"""
        x0, y0, x1, y1 = box
        crop = im.crop((x0 * 2, y0 * 2, x1 * 2, y1 * 2))
        frame(crop, [((a - x0) * 2, (b - y0) * 2, (c - x0) * 2, (d - y0) * 2) for a, b, c, d in frames], width)
        return crop

    # 第一步右边：设备下拉框 +「连接」，红框标在按钮上。英文的「断开连接」那一屏也用这一块（不框红框）：连着板子的英文状态截不到，靠图注说明
    connect_box, connect_btn = (656, 316, 980, 432), ((668, 380, 968, 422),)
    save(cut(zh_top, connect_box, connect_btn), 'scai_connect_zh.webp', max_w=640)
    save(cut(en_top, connect_box, connect_btn), 'scai_connect.webp', max_w=640)
    # 中文的「断开连接」用连上板子后的真实截图（设备下拉框 + 红色按钮）；英文没有连上的截图，仍用「连接」那一块不框红框，靠图注说明
    save(cut(en_top, connect_box), 'scai_disconnect.webp', max_w=640)
    save(zh_conn.crop((2254, 634, 2885, 853)), 'scai_disconnect_zh.webp', max_w=640)
    # 第一步左边：两个类别卡片靠左的一段（类别名、铅笔图标、样本提示）；红框标在类别名和铅笔图标上
    collect_box, name_frames = (44, 332, 330, 576), ((62, 351, 144, 389), (62, 471, 144, 509))
    save(cut(zh_top, collect_box, name_frames), 'scai_collect_zh.webp')
    save(cut(en_top, collect_box, name_frames), 'scai_collect.webp')
    # 「添加类别」按钮
    add_box, add_btn = (40, 574, 640, 628), ((51, 578, 628, 624),)
    save(cut(zh_top, add_box, add_btn), 'scai_addclass_zh.webp')
    save(cut(en_top, add_box, add_btn), 'scai_addclass.webp')
    # 「按住即可录制」：英文那张截图时没接板子，按钮是灰的；中文用连上板子后的截图（按钮可点），红框标在按钮上。
    # 右边只留 20 像素，免得把旁边的「停止预览」带进来；上面从 1462 开始，免得带到黑色预览区的底边。
    record_box, record_btn = (660, 728, 819, 796), ((678, 742, 813, 784),)
    save(cut(en_top, record_box, record_btn), 'scai_record.webp', q=88)
    rec_zh = zh_conn.crop((2257, 1462, 2578, 1593))
    frame(rec_zh, [(2291 - 2257, 1478 - 1462, 2558 - 2257, 1561 - 1462)], width=9)
    save(rec_zh, 'scai_record_zh.webp', q=88)
    # 第二步：设备下拉框 +「开始训练」
    save(cut(zh_low, (30, 88, 396, 292), ((40, 192, 320, 234),)), 'scai_train_zh.webp', q=88)
    save(cut(en_s2, (30, 327, 396, 531), ((40, 431, 320, 473),)), 'scai_train.webp', q=88)
    # 第三步：模型下面那一排按钮里的「部署到设备」
    save(cut(zh_low, (462, 618, 812, 676), ((693, 626, 797, 668),)), 'scai_deploy_zh.webp', q=88)
    save(cut(en_low, (374, 629, 794, 683), ((638, 635, 786, 677),)), 'scai_deploy.webp', q=88)

    # 串口选择窗口（浏览器弹出的）。中文那张列表中间是空的，只留顶部和底部两段，中间用一条白边隔开
    save(serial_en.crop((55, 95, 970, 570)), 'scai_serial.webp', max_w=760)
    top, gap, bottom = serial_zh.crop((0, 0, 896, 190)), 14, serial_zh.crop((0, 756, 896, 888))
    cut_at = 756 - 190 - gap  # 底部那段在原图里比在拼图里靠下的像素数
    serial_zh = Image.new('RGB', (896, 190 + gap + bottom.height), (255, 255, 255))
    serial_zh.paste(top, (0, 0)); serial_zh.paste(bottom, (0, 190 + gap))
    frame(serial_zh, [(44, 116, 852, 172), (722, 768 - cut_at, 862, 856 - cut_at)], width=8)  # 板子那一行、「连接」按钮
    save(serial_zh, 'scai_serial_zh.webp', max_w=760)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    hands()
    poses()
    board()
    shots()
    print('done')
