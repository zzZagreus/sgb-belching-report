# SGB 气流动态演示台源码

## 开发运行

```bash
npm ci
npm run dev
```

## 构建

```bash
npm run build
```

构建结果位于 `dist/`，资源使用 `./` 相对路径。仓库根目录的 `docs/` 是已构建的 Pages 版本。

## 重新生成离线 HTML

```bash
python3 scripts/build_offline.py
```

离线版将 GLB、气流路径、GIF Worker 和应用代码全部嵌入一个 HTML，可通过 `file://` 双击运行；脚本已使用仓库相对路径。

## 主要文件

- `src/scene.js`：模型加载、口鼻路径、呼吸相位、SBG、手型平移、WebM／GIF 录制。
- `index.html`：控制面板与样式。
- `public/model.glb`：管口修正版解剖模型。
- `public/manifest.json`：气流路径与机位数据。
- `scripts/build_offline.py`：单文件离线打包。
