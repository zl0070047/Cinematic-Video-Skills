---
name: motion-graphics
description: 视频制作中的动态图形。需要根据文案、series.json、分镜制作或核验 overlay.svg 时使用。
---
# 动态图形

读取项目中的文案、series.json、分镜。文字单独排版，按帧登记出现与消失。技术标注绑定对应部件。将成果保存到项目内的 `overlay.svg`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，按交付尺寸检查错字、遮挡和停留时间。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/motion-graphics.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

中英文标注版与无字版分开验收，不能用标注掩盖穿帮。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
