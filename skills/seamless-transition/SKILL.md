---
name: seamless-transition
description: 视频制作中的镜头衔接。需要根据前镜尾帧、后镜首帧制作或核验 cuts.csv 时使用。
---
# 镜头衔接

读取项目中的前镜尾帧、后镜首帧。逐切点记录主体中心、速度、遮罩与持续帧。将效果烘焙进镜头内部。将成果保存到项目内的 `cuts.csv`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，逐帧检查切点前后各六帧，防止重帧。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/seamless-transition.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

标明硬切、叠化或连续推镜。运动检测分镜重置，单独审查交接帧。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
