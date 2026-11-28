# 数据来源、修改与第三方许可

## BodyParts3D / Anatomography 3.0

- 版权方：The Database Center for Life Science（DBCLS）。
- 数据版本：BodyParts3D 3.0 / 20110915，成年男性全身 MRI 2 mm 层厚分割。
- 获取渠道：GitHub 镜像 Kevin-Mattheus-Moerman/BodyParts3D。
- 许可：Creative Commons Attribution-Share Alike 2.1 Japan（CC BY-SA 2.1 Japan）。
- 必要署名：BodyParts3D, (c) The Database Center for Life Science, licensed under CC Attribution-Share Alike 2.1 Japan。
- 项目：http://lifesciencedb.jp/bp3d/
- 许可说明：http://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html
- 许可证：https://creativecommons.org/licenses/by-sa/2.1/jp/

本仓库使用 40 件网格：气管、支气管树、右肺上／中／下叶、左肺上／下叶、膈肌、食管、胃、颈椎 C1–C7、甲状软骨，以及颅面骨锚点。完整清单见 `model/源文件STL/`。

修改包括：统一米制坐标、设置材质与平滑法线、设置演示动画和交互显示。未覆盖原始 STL。包含衍生网格的 Blender、GLB 与渲染成果按同一许可分享，再次分发须保留署名、许可链接与本说明。

## 项目自建内容

鼻腔、口腔、咽部、喉腔、软腭、会厌、声门、UES、功能阀门、气流路径、箭头、红边和交互动画为项目自建示意几何。它们不是患者个体扫描数据，也不用于生理数值验证。

## 开源软件

- Three.js：MIT License，https://github.com/mrdoob/three.js
- Vite：MIT License，https://github.com/vitejs/vite
- gif.js：MIT License，https://github.com/jnordberg/gif.js
- webm-writer：WTFPL，https://github.com/thenickdude/webm-writer-js
- OrbitControls、GLTFLoader：Three.js 随附模块，MIT License。

依赖的精确版本见 `app/package-lock.json`。交互与建模脚本为本项目制作过程文件。
