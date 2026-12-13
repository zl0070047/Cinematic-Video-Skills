---
name: cinematic-camera
description: 视频制作中的虚拟摄影。需要根据分镜、场景尺度制作或核验 camera.csv 时使用。
---
# 虚拟摄影

## Blender 写实项目默认规则

研究同类实拍和动画的机位、转场及速度。试拍内外景衔接并检查曝光和焦点。 任务开始时读取[写实场景制作规范](../blender-automation/references/realism.md)。用户指定参数优先，局部任务和预演按其原范围执行。


读取项目中的分镜、场景尺度。逐镜记录帧号、位置、目标点、焦距和插值。先出低清预演。将成果保存到项目内的 `camera.csv`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，检查视轴、穿模和相邻镜头速度。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/cinematic-camera.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 01.2 预演
对 01.1 标准资产执行运镜时读取套件根目录 camera.md。按要求配置 shots 并运行 scripts/camera.py。检查 inspection.json 的边界帧、焦距变化和预览后交付 camera.csv 与 camera.blend。

## 连续画面复核

先验证资产能支持的视角。对投影镜头试拍极限位置，检查门框、工具和圆孔的形变。限制光心移动时写明视差代价。纯 3D 建模项目在锁定最终机位前，必须先通过 ±55° 方位角与 35° 高俯视的 4 视角白模绕飞验证，确认无背面空壳或单面幕布。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)与[纯 3D 建模硬验收规范](../blender-automation/references/pure-3d-gate.md)执行。
