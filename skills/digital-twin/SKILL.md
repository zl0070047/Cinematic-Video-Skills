---
name: digital-twin
description: 视频制作中的数字孪生展示。需要根据模型、零件编号、状态表制作或核验 parts.csv 时使用。
---
# 数字孪生展示

读取项目中的模型、零件编号、状态表。将零件编号映射到场景对象、透明度和高亮帧区间。单列示意效果。将成果保存到项目内的 `parts.csv`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，核对对象、运动方向、遮挡和真实结构。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/digital-twin.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 01.5 动态透视
当输入是 01.4 样机时，先读套件根目录 twin.md。执行 scripts/twin.py，检查 anchors.csv、qc.json 和首尾材质。输出为离线工程可视化，不作实时遥测。

## 连续画面复核

扫描、透视、高亮及实物材质恢复前后都检查投影轮廓、标注锚点和遮挡顺序。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
