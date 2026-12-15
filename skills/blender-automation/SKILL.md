---
name: blender-automation
description: Blender 写实场景创作、内外景设计、参考研究、电影布光、Cycles 预告片和三维渲染。需要根据模型、camera.csv制作或核验 scene.blend 时使用。
---
# 三维渲染

先执行[目标验收与止损](../../quality.md)。纯三维合规与用户指定的视觉目标须同时满足。用户否决、任一评审退回、证据不足或负责人判断未达标时暂停放行，回退并复测。正式视频先验难帧，再验动态短段，批量生产和交付前分别执行 quality_gate.py batch 与 release。技术 PASS 不代表成片通过。

逐镜或逐件识别主体。写实人物（含未标风格的人物、头部、手及旧模返修）先读[写实人物流程](../../human.md)，以标准人体基础网格重建解剖，逐阶段双人看图验收。Tripo 人物仅供参考。明确风格化人物、动物和植物沿用[Tripo 流程](../../tripo.md)。

写实人物进入 base 阶段前读取[标准人体基础网格流程](../../base-mesh.md)。保留导入基线，核对比例与拓扑，双评通过后执行 freeze，再送审解剖白模。

## Blender 写实项目默认规则

写实场景须主动研究参考，按实景尺度、内外细节、电影布光和真实材质迭代。先核验设备、存储、时间预算和 GPU 竞争，再分批渲染。 任务开始时读取[写实场景制作规范](references/realism.md)。用户指定参数优先，局部任务和预演按其原范围执行。


读取项目中的模型、camera.csv。统一单位和原点，绑定机构，先检查首中尾，再验证难帧与原速短段，批量放行后才输出完整序列。保留相机与材质。将成果保存到项目内的 `scene.blend`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，检查轴心、运动极限和材质缺失。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/blender-automation.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 单轴自动渲染

需要真实 Blender 输出时读套件根目录 blender.md。单轴连续项目在根目录执行 `python3 -B scripts/blender.py 项目目录`。成功标准是 build/report.json 中 mode=render 且 status=PASS，再核对首中尾帧。此模式的运动由 project.json 中 motion 定义，使用内置相机或源工程相机，无需 camera.csv。

## 资产导入
当输入是 GLB、glTF、FBX、OBJ 或 STL 时，读取套件根目录 assets.md。先运行 scripts/assets.py，查看 catalog.json 和预览。只将通过检查的单件用 scripts/asset_motion.py 交给 01。

## 材质预演
对 01.1 工程切换产品材质与灯光时，读取根目录 studio.md，指定目标网格，运行 scripts/studio.py。核对 slots.json 和对照图后，将 hero 工程交给 01.2。

## 01.4 齿轮与连杆
需要预演平面齿轮驱动曲柄滑块时，读取根目录 mechanism.md。给定角度和行程后校验是否在单调段内，运行 scripts/mechanism.py，使用 scripts/verify_rig.py 复测保存的驱动与限位。区分运动预演、动力学和实物验证。

## 连续画面复核

先高风险片段试拍，再逐帧渲染。标出完整几何、限定视角投影和局部重渲，编码前核查全幅序列、依赖与日志。 需要实拍感、形变复测或案例复用时，按[动态验收规范](references/temporal-review.md)执行。

## 纯 3D 建模硬验收（禁 2.5D 投影）

用户要求纯 3D 建模或自由绕飞时，先读取[纯 3D 建模硬验收规范](references/pure-3d-gate.md)。严禁用 2D 生成图相机投影或主体纯 `Emission` 自发光冒充三维建模与光照。先出统一灰白模（Clay）的 4 个大角度视图（主视角、左偏 55°、右偏 55°、高俯视 35°）过审几何与比例，再上 `Principled BSDF` 物理材质与真实光源/HDRI。正式渲染前运行 `python3 -B scripts/pure3d_check.py scene.blend 输出目录 --clay`，`report.json` 为 `PASS` 后方可继续。
