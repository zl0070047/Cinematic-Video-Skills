---
name: shader-effects
description: 视频制作中的着色器特效。需要根据几何体、帧进度制作或核验 effect.glsl 时使用。
---
# 着色器特效

读取项目中的几何体、帧进度。将扫描位置、边缘宽度和颜色暴露为 uniform。用局部坐标绑定表面。将成果保存到项目内的 `effect.glsl`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，检查首尾覆盖、闪烁和高光截断。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/shader-effects.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

动态纹理与网格位移逐层开关测试。重点查水线、反光、拉丝和边缘闪烁，保留无特效基准。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
