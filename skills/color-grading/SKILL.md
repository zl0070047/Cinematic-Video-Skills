---
name: color-grading
description: 视频制作中的调色。需要根据comp.mov、look.md制作或核验 media/ID.mov 时使用。
---
# 调色

读取项目中的comp.mov、look.md。统一输入转换，先平衡曝光再匹配相邻镜头。输出同规格无声镜头。将成果保存到项目内的 `media/ID.mov`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，对比示波器、品牌色与暗部细节。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/color-grading.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

调色与降噪后检查原尺寸材质和移动边缘，保留未调色基准，避免柔焦掩盖形变。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
