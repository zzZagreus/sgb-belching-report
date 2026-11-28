# 胃嗳气成因报告与 SGB 气流动态演示

本仓库包含《胃嗳气成因》配图报告、40 件真实解剖网格、Blender 建模工程、气流制作脚本，以及可交互的 Three.js 演示与录制工具。

## 交互演示

![SGB 交互演示预览](assets/interactive-preview.gif)

- **在线交互**：访问 [https://zzzagreus.github.io/sgb-belching-report/](https://zzzagreus.github.io/sgb-belching-report/)（GitHub Pages）。
- **离线交互**：下载 [`offline/SGB气流动态演示台_离线单文件.html`](offline/SGB气流动态演示台_离线单文件.html)，用新版 Chrome 或 Edge 双击打开，不需要服务器。
- **交互源码**：见 [`app/`](app/)；Pages 成品见 [`docs/`](docs/)。

### 操作

- 入口：口／鼻。
- 方向：吸气／呼气／呼吸；呼吸循环为 9 秒，单吸或单呼时膈肌保持对应状态。
- 机制：SBG 开／关，保留当前入口和方向。
- 正常气流：绿色为吸气、蓝色为呼气；SBG：红色为吸入食管、橙色为排出。
- 拖动旋转，滚轮缩放，右键平移；【手型移动】开启后左键平移。
- 支持镜头预设、纯净画面、WebM 录制及 3 秒 GIF 导出。

## 最终报告

配图报告位于 [`report/2026年胃嗳气成因与诊疗方案调研.md`](report/2026年胃嗳气成因与诊疗方案调研.md)。图 1、图 2 并排展示正常鼻／口呼吸，图 3 展示 SGB 气流模式；报告末尾已附模型来源与许可说明。

## 目录

| 路径 | 内容 |
|---|---|
| `report/` | 最终报告与三张 GIF 图注 |
| `model/` | Blender 工程、修正版 GLB、40 件 STL、标准图与制作脚本 |
| `animations/` | 四段正式 GIF 与 MP4 |
| `app/` | Three.js 交互源码、依赖清单与离线打包脚本 |
| `docs/` | 可部署到 GitHub Pages 的交互成品 |
| `offline/` | 内嵌模型与 Worker 的单文件离线应用 |
| `assets/` | README 预览素材 |

原始 PNG 帧缓存未纳入仓库；可通过 `model/制作脚本/` 与 `animations/` 中的正式成果复现。所有大型单文件均低于 GitHub 的 100 MB 单文件限制。

## 本地运行交互源码

```bash
cd app
npm ci
npm run dev
```

构建与重新生成离线单文件：

```bash
npm run build
python3 scripts/build_offline.py
```

脚本已使用仓库相对路径，可直接在本仓库目录中运行。

## 模型来源与许可

解剖网格来自 **BodyParts3D / Anatomography 3.0**，版权方为 The Database Center for Life Science（DBCLS），许可为 **CC BY-SA 2.1 Japan**。

> BodyParts3D, (c) The Database Center for Life Science, licensed under CC Attribution-Share Alike 2.1 Japan

- 项目主页：http://lifesciencedb.jp/bp3d/
- 数据镜像：https://github.com/Kevin-Mattheus-Moerman/BodyParts3D
- 许可全文：https://creativecommons.org/licenses/by-sa/2.1/jp/

原始 FMA 编号与独立网格保留在 `model/源文件STL/`。上呼吸道示意管、软腭、会厌、声门、UES、阀门和箭头为项目自建几何。模型用于结构和气流方向示意，不用于诊断、治疗决策或生理数值验证。详见 [`CREDITS.md`](CREDITS.md)。
