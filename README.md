# 举手施法 · Raise & Cast

![游戏画面](docs/images/game_recognized.png)

一场两小时的手势识别工作坊。学员在带摄像头的 XIAO ESP32S3 Sense 上训练自己的三个手势，在浏览器游戏里用手势施法打怪，再让 AI 做一个接入手势的小游戏。

**English:** Raise & Cast is a two-hour hand-gesture workshop. Participants train three of their own gestures on a XIAO ESP32S3 Sense, cast spells in a browser game with those gestures, then ask an AI to build a game that uses the same gestures. The learner handbook is bilingual (中文 / English).

## 你需要准备

| 物品 | 说明 |
|---|---|
| XIAO ESP32S3 Sense | 带摄像头的入门开发板，每人一块，配 USB 数据线 |
| 电脑 | Windows 10 及以上或 macOS，装有 Chrome 或 Edge |
| SenseCraft AI 账号 | 训练和部署模型时需要登录：<https://sensecraft.seeed.cc/> |
| 网络 | 训练模型要联网；玩游戏和做自己的游戏可以用离线文件 |
| AI 助手 | 高级玩法用，例如豆包、WorkBuddy，能输出完整 HTML 的都可以 |

手机和平板连不了板子，请用电脑。

## 三个手势

| 手势 | 板子里的类别名 | 在游戏里 |
|---|---|---|
| 举手并保持 | `charge` | 蓄力。蓄到 2.8 秒会过载，炸到自己 |
| 推掌 | `release` | 释放法术 |
| 握拳 | `block` | 护盾。握紧 1.2 秒放出陨星大招，之后冷却 18 秒 |

模型存在板子上，认的是训练者自己的手。换一个人使用，识别会变差。

## 怎么用

### 在线体验

- 学员手册：<https://wcnepijankfz.doubao.link/app/app_17kh63f14hs>
- 游戏：<https://wcnepijankfz.doubao.link/app/app_17k7v2jknjf>

在线版由作者托管，地址可能变动。

### 离线使用

把下面三个文件下载到同一个文件夹，用 Chrome 或 Edge 打开手册，按屏幕编号一步步做：

- `学员手册/举手施法_学员手册_v0.1.html`：学员手册，22 屏，中英双语
- `举手施法_游戏_v0.4.html`：手势施法游戏
- `举手施法_手势运行器_v0.1.html`：把 AI 生成的游戏接上手势

手册离线打开时，「打开游戏」等按钮会自动使用同一文件夹里的文件；在线打开时，按钮指向在线版。

### 办一场工作坊

时长两小时，适合 20 人左右，学员自带电脑，现场准备 25 块板子（含 5 块备用板），讲师 1 人、助教 2 人。

| 时间 | 环节 | 学员做什么 |
|---|---|---|
| 0–10 分钟 | 开场和演示 | 看讲师用手势打一局，打开手册 |
| 10–15 分钟 | 讲师演示 | 看一遍连接、采集、训练、部署 |
| 15–55 分钟 | 训练自己的模型 | 连接板子，给三个手势各拍一组照片，训练并部署 |
| 55–70 分钟 | 初级玩法 | 连上游戏，打完一局，保存施法者卡 |
| 70–75 分钟 | 休息 | 自由试玩 |
| 75–80 分钟 | 高级玩法演示 | 看讲师现场用 AI 生成一个游戏 |
| 80–108 分钟 | 做自己的游戏 | 复制提示词交给 AI，把代码贴回运行器试玩 |
| 108–120 分钟 | 分享和收尾 | 互相试玩，合影 |

时间是估计值。物料清单、开课通知、风险与对策见 [工作坊方案](docs/举手施法_工作坊方案_v0.2.md) 的第 4、7、8、10 节。

## 仓库内容

```
举手施法_游戏_v0.4.html          游戏（单文件，可直接打开）
举手施法_手势运行器_v0.1.html    手势运行器（单文件）
build_game.py                    把素材内联进游戏源码，生成单文件游戏
源码/                            游戏源码 game.src.html、运行器回归脚本
素材/                            游戏的角色和背景图
概念图/                          三种画风的早期概念图
学员手册/                        手册成品、源码、插图和界面截图、回归脚本
docs/                            工作坊方案、游戏设计稿、README 配图
```

## 重新构建和测试

需要 Python 3。回归脚本还需要 Playwright 和 Chromium（`pip install playwright && playwright install chromium`）。

```bash
python3 build_game.py                                  # 生成 举手施法_游戏_v0.4.html
cd 学员手册
python3 源码/build_handbook.py --url <手册的在线地址>   # 生成手册；--url 决定第 22 屏二维码指向哪里
python3 源码/test_handbook.py                          # 手册回归，54 项
python3 ../源码/test_runner.py                         # 运行器回归
```

## 给自己做手势游戏

手势运行器把板子的识别结果发给你的游戏。在页面里监听 `message` 事件即可：

```js
window.addEventListener('message', (e) => {
  const g = e.data;
  if (!g || g.type !== 'gesture') return;
  // g.name 是 'charge'（举着手）、'release'（推掌）、'block'（握拳）、'none'（没看见手）
  // g.score 是 0 到 1 的把握
});
```

举着手和握拳期间会持续收到消息，请当作「现在正保持这个手势」来用。给 AI 的完整提示词模板在运行器第 1 步，点「复制提示词」即可。

## 说明

- 游戏角色、场景和手册插图由 AI 生成。仓库不含学员人像照片，也不含插图生成前的原图。
- 学员手册中英双语。游戏界面为中文，英文手册里给出了按钮名对照；手势运行器有中英文切换。
- [游戏设计稿](docs/举手施法_游戏PRD_v0.1.md) 是早期的单手势方案，其中的参数已被后来的三手势版本取代，现行参数以游戏源码和工作坊方案为准。
- XIAO、SenseCraft AI、Seeed Studio、柴火 CHAIHUO 是各自权利人的名称和商标。

作者：[@mouseart2025](https://github.com/mouseart2025)
