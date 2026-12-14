---
name: character-consistency
description: 视频制作中的主体一致性。需要根据人物四视图或产品图、look.md制作或核验 identity.md 时使用。
---
# 主体一致性

新建或重建人物、动物、植物三维模型时，先读[Tripo 建模流程](../../tripo.md)，逐个主体先用 Tripo 生成，再导入 Blender。无法生成时记录阻塞，禁止擅自改用代码捏制主体。

## Blender 写实项目默认规则

需要 NPC 时先研究真实人物、服饰和动作影像，再检查重心、触地与连续性。 任务开始时读取[写实场景制作规范](../blender-automation/references/realism.md)。用户指定参数优先，局部任务和预演按其原范围执行。


读取项目中的人物四视图或产品图、look.md。登记每个主体的参考版本、服装、轮廓和允许变化。跨镜复用同一参考。将成果保存到项目内的 `identity.md`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，并排检查脸型、手部、服饰或零件孔位。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/character-consistency.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

墙面和主角分开。检查头肩轮廓、交替落脚、握持与接触阴影，防止人物形变带歪附近直线。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
