---
name: cinematic-storyboard
description: 视频制作中的电影分镜。需要根据brief.md、总帧数制作或核验 project.json 时使用。
---
# 电影分镜

逐镜或逐件识别主体。写实人物（含未标风格的人物、头部、手及旧模返修）先读[写实人物流程](../../human.md)，以标准人体基础网格重建解剖，逐阶段双人看图验收。Tripo 人物仅供参考。明确风格化人物、动物和植物沿用[Tripo 流程](../../tripo.md)。

## Blender 写实项目默认规则

完整场景预告片默认 60 秒、24 fps、净 1440 帧，安排外景、入口、内景、生活细节及收尾。 任务开始时读取[写实场景制作规范](../blender-automation/references/realism.md)。用户指定参数优先，局部任务和预演按其原范围执行。


读取项目中的brief.md、总帧数。先按脚本锁定 order，再逐镜填写动作、帧数和交接姿态。时间从第零帧累加。将成果保存到项目内的 `project.json`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，逐句对照原稿，重置和片尾分别核对。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/cinematic-storyboard.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

分清连续穿行与剪切转场。记录净帧数、复用段和补渲范围，标出动作起止与高风险遮挡。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
