---
name: render-and-qc
description: 视频制作中的渲染验收、盲评、液化与局部形变复测。需要根据镜头表、无声镜头、可选混音制作或核验 build/review.mov 时使用。
---
# 渲染验收

先执行[目标验收与止损](../../quality.md)。纯三维合规与用户指定的视觉目标须同时满足。用户否决、任一评审退回、证据不足或负责人判断未达标时暂停放行，回退并复测。正式视频先验难帧，再验动态短段，批量生产和交付前分别执行 quality_gate.py batch 与 release。技术 PASS 不代表成片通过。

## Blender 写实项目默认规则

完整场景预告片默认 Blender Cycles 原生 UHD 3840×2160、24 fps、60 秒。核验实际渲染日志、逐帧时序与解码。静帧放大比对实拍，动态原速审看并返工。 任务开始时读取[写实场景制作规范](../blender-automation/references/realism.md)。用户指定参数优先，局部任务和预演按其原范围执行。


读取项目中的镜头表、无声镜头、可选混音。执行计划、媒体预检、拼接和解码检查。将预览交给审片人，保留报告。将成果保存到项目内的 `build/review.mov`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，核对原稿、末帧、音画同步及所有未决问题。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/render-and-qc.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

运行 `python3 scripts/run.py render 项目目录`。失败先查 build/report.json，修复后重跑。技术通过后审核 review.mov，审片意见另存 review.md。

## 连续画面复核

先对编码件做完整解码，再原速播放和原尺寸同帧对照。复现局部液化时启动 scripts/motion_check.py，记录误差峰值和缺测。独立盲评不能覆盖可复现缺陷。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。

## 纯 3D 白模与反作弊核验

纯 3D 建模项目必须先运行 `python3 -B scripts/pure3d_check.py 场景.blend 输出目录 --clay`，核验无 `TexImage -> Emission` 2.5D 投影作弊、具备真实光源/HDRI 与物理 BSDF 材质，且 4 视角白模经 A/B 评审确认结构完整后再进入正式渲染。纯 3D 项目另按 3D CG 结构完整度与 PBR 光影层次评审，不以单视角照片实拍盲测倒逼模型贴图偷懒。详见[纯 3D 建模硬验收规范](../blender-automation/references/pure-3d-gate.md)。

## 写实人物

执行[分阶段视觉验收](../../human.md)。先查当前镜头涉及的全部人物及其已通过范围。技术合格不得覆盖任一视觉退回或待证。
