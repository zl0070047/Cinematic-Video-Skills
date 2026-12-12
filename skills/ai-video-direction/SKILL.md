---
name: ai-video-direction
description: 视频制作中的生成镜头指导。需要根据参考帧、主体规范、运镜制作或核验 prompt.md 时使用。
---
# 生成镜头指导

读取项目中的参考帧、主体规范、运镜。分开描述主体动作、相机动作、场景和终帧。记录参考版本、生成设置与选中素材。将成果保存到项目内的 `prompt.md`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，逐帧排查中途变形、方向逆转及文字漂移。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/ai-video-direction.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

一组参考不能证明轨迹正确。标明静帧、生成素材、真实几何和推演部分，按原速检查局部漂移。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
