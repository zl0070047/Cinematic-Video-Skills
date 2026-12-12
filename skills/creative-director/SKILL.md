---
name: creative-director
description: 自动化视频制作案例复盘、微信与 X 图文。视频制作中的创意导演。需要根据需求、受众、依据制作或核验 brief.md 时使用。
---
# 创意导演

## Blender 写实项目默认规则

先主动检索文献、实拍照片、写实作品与视频，记录出处及其对原创场景的影响。 任务开始时读取[写实场景制作规范](../blender-automation/references/realism.md)。用户指定参数优先，局部任务和预演按其原范围执行。


读取项目中的需求、受众、依据。提炼一个主张，按观众疑问安排证据和收尾。每项卖点注明来源，假设单列。将成果保存到项目内的 `brief.md`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，删除无依据的性能数字，核对结尾行动。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/creative-director.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

把镜头目标、最新指令和未过验收的旧反馈写进 brief。案例文章以实际版本和成片证据说明改进过程，注明能力边界。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
