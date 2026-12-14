---
name: visual-art-direction
description: 视频制作中的视觉美术。需要根据分镜、品牌参考制作或核验 look.md 时使用。
---
# 视觉美术

逐镜或逐件识别主体。写实人物（含未标风格的人物、头部、手及旧模返修）先读[写实人物流程](../../human.md)，以标准人体基础网格重建解剖，逐阶段双人看图验收。Tripo 人物仅供参考。明确风格化人物、动物和植物沿用[Tripo 流程](../../tripo.md)。

## Blender 写实项目默认规则

依据照片和文献核对真实尺度、空间与生活痕迹，比较不同时段电影布光及材质响应。 任务开始时读取[写实场景制作规范](../blender-automation/references/realism.md)。用户指定参数优先，局部任务和预演按其原范围执行。


读取项目中的分镜、品牌参考。写明主色、材质、光向、焦段与禁用元素。选一张基准帧记录路径。将成果保存到项目内的 `look.md`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，对照基准帧检查肤色、标识与背景。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/visual-art-direction.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

分别保存几何证据、气氛参考和美术推演，注明源图像素。实拍感盲评与动态连续性分别判定。纯 3D 建模项目改按 3D CG 几何层次与 PBR 材质光照响应评审，禁止以“像实拍照片”为由用 2D 投影图替代三维建模。需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)与[纯 3D 建模硬验收规范](../blender-automation/references/pure-3d-gate.md)执行。
