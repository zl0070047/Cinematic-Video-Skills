# Cinematic Video Skills

先执行[目标验收与止损](quality.md)。纯三维合规与用户指定的视觉目标须同时满足。用户否决、任一评审退回、证据不足或负责人判断未达标时暂停放行，回退并复测。正式视频先验难帧，再验动态短段，批量生产和交付前分别执行 quality_gate.py batch 与 release。技术 PASS 不代表成片通过。

**17 个视频制作 Skill · Blender Cycles · FFmpeg · 双人独立审片**

把一条视频拆成能分工、能返工、能复测的镜头。适合用 Codex 等编码助手组织本地视频项目，也可以独立运行 Python 工具。当前版本为 01.6.2。

逐镜或逐件识别主体。写实人物（含未标风格的人物、头部、手及旧模返修）先读[写实人物流程](human.md)，以标准人体基础网格重建解剖，逐阶段双人看图验收。Tripo 人物仅供参考。明确风格化人物、动物和植物沿用[Tripo 流程](tripo.md)。 分镜计划可输出 build/tripo-plan.json，生成操作由可用的 Tripo 入口执行。

写实人物进入 base 阶段前读取[标准人体基础网格流程](base-mesh.md)。保留导入基线，核对比例与拓扑，双评通过后执行 freeze，再送审解剖白模。

## 三分钟跑通合片测试

需要 Python 3.9+、FFmpeg 和 FFprobe。进入仓库根目录，指定一个尚不存在的输出目录。

```bash
git clone https://github.com/zl0070047/Cinematic-Video-Skills.git
cd Cinematic-Video-Skills
python3 -B scripts/demo.py test-run
```

看到 `DEMO PASS` 后打开 `test-run/build/review.mov`。这是带测试音的三秒色块样片。中间五条 FAIL 来自故意注入的错序、缺失和重复等故障。测试不需要 Blender 或模型 API 密钥。

## 让编码助手接手一个镜头

用 Codex 打开仓库目录，先读 [AGENTS.md](AGENTS.md) 和 [执行手册](guide.md)，再按 [任务清单](skills.json) 选择需要的 [Skill](skills)。可以从下面这条需求开始。

> 用 example/project.json 建立新的测试项目。先检查镜头顺序、时长和输入，生成各工种的任务卡。告诉我哪些素材缺失，保留上一版，等素材就绪后再合片。

| 工作 | 入口 | 产出 |
| --- | --- | --- |
| 分镜与分工 | [执行手册](guide.md) | 逐镜任务卡与时间线 |
| 资产与摄影 | [Blender](blender.md) · [导入](assets.md) · [运镜](camera.md) | 场景、预览与摄影机轨迹 |
| 灯光与动画 | [材质](studio.md) · [机构](mechanism.md) · [数字展示](twin.md) | 逐帧画面与运动记录 |
| 审片与返工 | [双人复审](skills/blender-automation/references/temporal-review.md) · [纯 3D 门禁](skills/blender-automation/references/pure-3d-gate.md) · [记录模板](review-template.md) | 问题帧、四视角白模、修改范围及复测结论 |

Blender 示例使用 5.3.1 测试。部分标注与拼图工具使用 macOS Swift 和 AppKit。测试模型可按资产说明从源码生成。通用调度脚本不会自动调用生成模型、启动两位评审或生成完整影片。

## 一次十秒短片带来的改动

《皇家方舟号》从七张静帧预演改到逐帧渲染，随后加入两位独立评审。两人分别看相同的抽样画面，指出海浪重复、脚步滑动等问题。通过抽样之后，原尺寸回看又发现静物局部变形。这促使我们把技术解码、原速回看和局部复测分开记录。

为自己的影片复制并修改 [检测窗口配置](example/ark-motion.json)，按实际分辨率、镜头边界和要检查的物体重新选框。示例片源和私人项目不随仓库发布。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -B scripts/test_motion.py
python3 -B scripts/motion_check.py input.mp4 example/ark-motion.json review-new
```

检查输出的报告、CSV 和原尺寸局部。真实运动也可能产生高残差，分数低不能证明画面真实。复查时把未标注的同一段画面分别交给两位评审，保留各自结论，修正后按原范围复测。

## 纯 3D 建模硬验收（01.5.3 新增）

当任务要求**纯 3D 建模或自由绕飞**时，模型在“像实拍”盲测压力下容易偷偷改用 2D 生成图相机投影 + `Emission` 自发光糊弄过关。01.5.3 新增 [纯 3D 建模硬验收规范](skills/blender-automation/references/pure-3d-gate.md) 与自动化审计脚本，在正式渲染前强制拦截 2.5D 投影作弊，并先出 4 视角灰白模（主视角、左偏 55°、右偏 55°、高俯视 35°）过审几何结构：

```bash
python3 -B scripts/pure3d_check.py scene.blend pure3d-audit --clay
```

脚本直接检查 `.blend` 内的三维网格、`TexImage -> Emission` 投影特征、纯自发光占比及真实光源/HDRI，`report.json` 返回 `PASS` 且四视角白模通过后，再进入 PBR 材质与最终序列渲染。

## 许可

[MIT License](LICENSE) 适用于本仓库代码和文档。自带素材与外部软件遵循各自许可。
