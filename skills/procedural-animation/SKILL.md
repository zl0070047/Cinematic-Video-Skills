---
name: procedural-animation
description: 视频制作中的程序动画。需要根据分镜、路径、随机种子制作或核验 motion.json 时使用。
---
# 程序动画

读取项目中的分镜、路径、随机种子。把粒子或路径进度写成帧号函数。记录种子、采样密度及每帧参数。将成果保存到项目内的 `motion.json`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，重复计算首尾帧，确认无随机跳动。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/procedural-animation.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

区分刚体、布面、液体与角色。局部动作不得牵动背景。用轮轴中心与触地点复核方向、脚步和复位。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
