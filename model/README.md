# SGB 解剖模型与呼吸演示（2.0 更新）

本项目用于医学报告中的结构关系与气流方向演示，不用于诊断、治疗决策或生理数值验证。

## 本次更新

- 解剖底座由 24 件补齐为 **40 件**，加入面骨、颞骨、顶骨等头颈锚点；保留 FMA 编号与独立网格。
- 相机统一为人的 10 点钟方向 `DIR10=(0.866,-0.5,0)`、50mm 透视镜头，画面中人面朝左。
- 按定稿色卡重设 AgX、径向暗背景、三点面光、幽灵颅分级透明、灰紫肺、青蓝气道与暖橘消化管。
- 鼻腔与口腔管壁仅保留组织内部段，不再生成任何外露管口；只有气流箭头从体外开始。鼻口路径在咽部合流，向下共用喉与气管。
- 正常气流改为左右支气管双分支，并在每侧肺末端加入 8 方向肺泡扩散箭头。
- 全部箭头使用有厚度的拉伸几何，发光强度 6.0。工程保留 Fog Glow 节点（Threshold 1.0 / Size 0.75 / Strength 1.0）；标准图由 Blender 合成器出辉光，动画批量帧采用等效的确定性后期辉光，避免全高清多实例渲染的内存峰值。
- 1.1 仅增加膈肌红边；2.1 仅增加闭合声门红边，推镜后箭头由绿转红。SGB 中肺保持静止，气流仅在食管上段一进一出，不进肺、气管或胃。
- 1.2 与 1.3 使用同一推镜轨迹，仅进气入口不同。

## 文件入口

- `第一组标准图_鼻呼吸总览.png`：1920×1080，Cycles 32 采样并降噪。
- `第二组标准图_SGB总览.png`：1920×1080，Cycles 32 采样并降噪。
- `1.1_膈肌作用.gif`、`1.2_鼻呼吸.gif`、`1.3_口呼吸.gif`、`2.1_SGB模式.gif`：1920×1080、24fps、72 帧、3 秒、无文字、无音轨、无限循环。
- 同名 `.mp4`：H.264、1920×1080、24fps、72 帧，无音轨。
- `PNG帧序列/`：每段 72 张无损 PNG。动画采用 Cycles 1 采样与 OIDN 降噪，以缩短全高清批量渲染时间；标准图保持 32 采样。
- `SGB解剖模型_含上呼吸道.blend`：40 件解剖网格、自建上呼吸道、功能阀门、箭头、高亮、材质、相机、灯光与合成器的可编辑工程。
- `SGB解剖模型_含上呼吸道.glb`：静态解剖与上呼吸道展示模型，不含演示箭头与红色高亮。
- `animation_manifest.json`：机位、路径、肺泡扩散与语义合约。
- `源文件STL/`：40 件原始 STL，未覆盖原始文件。
- `制作脚本/`：建模、逐模式渲染、编码及验证脚本。

## 动画节奏

1. 正常呼吸一个循环为 3 秒；膈肌下压、肺容积增加与向肺箭头同相，呼气时箭头反向。
2. 1.1 固定总览，膈肌红边跟随膈肌运动。
3. 1.2 / 1.3：总览停留 0.5 秒，随后 1 秒 smoothstep 推近至上呼吸道特写，再停留至循环末尾；循环处跳切回总览。
4. 2.1：总览停留 1 秒，随后 1 秒推近胸前；到位后 0.5 秒绿转红，再停留 0.5 秒。膈肌快速收缩后复位，UES 开放、声门关闭，肺不动。

## 第三方模型来源与许可

40 件原始解剖网格来自用户提供的 `源文件STL/`，原始来源为 BodyParts3D / Anatomography 3.0，作者与版权方为 The Database Center for Life Science（DBCLS）。

**必要署名：**

```text
BodyParts3D, (c) The Database Center for Life Science licensed under CC Attribution-Share Alike 2.1 Japan
```

- 官方项目：http://lifesciencedb.jp/bp3d/
- 数据镜像与格式说明：https://github.com/Kevin-Mattheus-Moerman/BodyParts3D
- 许可说明：http://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html
- 许可证全文：https://creativecommons.org/licenses/by-sa/2.1/jp/
- 许可：Creative Commons Attribution-Share Alike 2.1 Japan（CC BY-SA 2.1 Japan）。

对 BodyParts3D 网格的修改：统一米制坐标，设置材质、平滑法线、对象原点与演示动画；未改写源 STL。上呼吸道、软腭、会厌、声门、UES、阀门、箭头和高亮为自建示意几何。包含 BodyParts3D 衍生网格的工程、GLB 与渲染成果按同一许可分享；再次分发时保留署名、许可链接及本说明。

## 重出方式

建模脚本以更新包中的 `SGB解剖模型_含上呼吸道.blend` 为底座；如需重建，请先按脚本顶部路径放置资产。逐段渲染可执行：

```bash
/usr/local/bin/3dpy 制作脚本/render_scene.py -- --mode '1.2_鼻呼吸' --start 1 --end 72
python3 制作脚本/encode_animation.py '1.2_鼻呼吸'
```

`--start` / `--end` 支持续渲；第 73 帧是循环端点验证帧，不进入成片。标准图模式为 `standard1` 和 `standard2`。
