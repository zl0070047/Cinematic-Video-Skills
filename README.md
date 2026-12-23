# Cinematic Video Skills

> **首次安装 v2.0.0-alpha.7** · [下载独立 ZIP](dist/cinematic-video-v2-2.0.0-alpha.7.zip) · [SHA-256](dist/cinematic-video-v2-2.0.0-alpha.7.zip.sha256) · [部署指南](v2/references/setup.md) · [使用手册](v2/README.md)
>
> 解压并进入含 install.py 的目录。macOS / Linux 运行 `python3 -B install.py`，Windows 运行 `py -3 -B install.py`。只做镜头规划需要 Python 3.9+。请勿直接安装整个仓库。
>
> **[Blender 与 Unreal 官方 MCP 联动](v2/references/official-mcp.md)** · [相机与 FOV 校验](v2/references/camera.md) · [工业产品白模验收](v2/references/industrial.md) · 导入前核对工程和实例，按指定阶段停止。
>
> **[产品分镜与 FPV](v2/references/story.md)** · [17 秒双配置样例](v2/examples/application/project.json) · 建模前检查装配状态、可见效果、POV 和 FPV 通道。
>
> **[新版验收规则](v2/references/acceptance.md)** · A 查 CAD 与运动 · B 每镜原尺寸分区放大 · 负责人完整原速视听。旧版手工汇总不再允许外发。
>
> 已有完整旧版可用 `install.py --upgrade` 配合相应 Python 命令升级，旧目录自动备份。[双人审片与 UE 检查](v2/README.md)
>
> 安装后运行 `python3 -B start.py`（Windows 用 `py -3 -B start.py`）按需检查。包内自带 Three.js。macOS 已验证 Chrome WebGPU 贴图、Blender CPU 六帧试渲与 FFmpeg 合片。UE 5.9 已完成独立标定帧测试，正式拍摄前仍需核验目标工程和渲染队列。下文保留 01.6.2 的使用说明与历史案例。

**01.6.2 · 17 个视频制作工种 · 双人独立审片**

**虹桥 T2 技术栈 · Three.js + WebGPU + TSL · Blender · Unreal Engine（UE）· FFmpeg**

把一条视频拆成可以分工、验证和返工的镜头。用编码助手组织制作，用 Python 检查镜头顺序、素材和审片记录。正式制作从[目标验收与止损](quality.md)开始，先用最容易穿帮的镜头验证方案。

![虹桥 T2 日出机位，东航客机、左下角地勤车与右侧廊桥同框](docs/images/r10-hero.png)

*上海虹桥 T2《过站》· R10 渲染预览 · 商业写实验收未通过。看左下角的车窗，再看驾驶舱玻璃。两处都在逆光里，能否读出玻璃背后的空间？*

[技术栈与制作流程](#技术栈与制作流程) · [快速开始](#快速开始) · [虹桥复盘](#虹桥复盘) · [正式制作](#正式制作) · [工种索引](#工种索引) · [动态复测](#动态复测) · [常见问题](#常见问题)

## 技术栈与制作流程

虹桥 T2 的 R10 工程有两条并行的制作线。Blender 负责物体的形状和运动，Three.js + WebGPU + TSL 负责生成漆面细节贴图。两条线在 Unreal Engine 中汇合，摄影机移动时看到的高光、反射与阴影由 UE 场景中的材质和灯光共同决定。

```mermaid
flowchart TD
    A["Blender 5.3<br/>建模、白模复核与动作设计"] -->|三维资产| D["Unreal Engine 5.9<br/>场景、材质与灯光"]
    B["Three.js r180 + TSL<br/>定义磨损与雨痕的分布"] --> C["WebGPU<br/>生成 2048 × 2048 贴图"]
    C -->|Finish09.png| D
    D --> E["Sequencer + Movie Render Queue<br/>编排镜头并输出 PNG 序列"]
    E --> F["FFmpeg<br/>合片、混音封装与编码"]
    F --> G["原速审片与局部复测"]
```

| 工具 | 在 R10 中做了什么 | 看画面时检查什么 |
| --- | --- | --- |
| **Blender** | 按米建立飞机、廊桥与车辆，检查白模，设计机位和动作。导入 UE 时换算为厘米并转换 Y 轴方向 | 舱门与廊桥能否对齐，车轮是否接地，换角度后轮廓是否成立 |
| **Three.js + TSL** | Three.js 组织浏览器端的渲染任务。TSL（Three.js Shading Language）用纹理坐标和不同尺度的噪声描述漆面磨损与流痕 | 近景有无重复纹样，流痕方向是否符合表面形状 |
| **WebGPU** | 在浏览器中执行着色计算，将结果写入一张多通道 PNG，供 UE 导入 | 分通道查看粗糙度与流痕，确认二者没有混用 |
| **Unreal Engine（UE）** | 组合几何与材质，完成布光、反射、镜头编排和电影渲染队列输出 | 逆光下能否看清驾驶舱层次，移动时高光是否沿曲面连续变化 |
| **FFmpeg / FFprobe** | 处理音视频并核对成片规格 | 逐镜检查帧数与顺序，原速回看切点和声画同步 |

**以页首飞机的漆面为例。** R10 用 `Finish09.png` 的红色通道控制清漆粗糙度，绿色通道控制雨水流痕引起的明度变化。蓝色通道只用于微表面测试，未接入本片法线。检查时固定机位与曝光，分别开关红、绿通道的影响。前者看高光边缘，后者看流痕明暗。车体轮廓失真时，应回到 Blender 检查几何。

这张图说明虹桥项目实际采用的流程。仓库另有 [Blender Cycles 制作路径](blender.md)，可独立使用。R10 的浏览器贴图生成器和 UE 工程随原项目保存，未包含在本仓库中。已有贴图可以直接复用，复渲时无需重新启动 WebGPU。下方的合片测试只依赖 Python 和媒体工具。

## 快速开始

**想试工具**，运行下面的色块测试。**手上已有镜头**，从[建立镜头计划](#建立镜头计划)开始。**正在接手被退回的项目**，先恢复最近一次否决、原始目标和失败记录，再决定下一个试验。

### 三分钟跑通合片

准备 Git、Python 3.9+、FFmpeg 和 FFprobe。确保终端能找到两个媒体工具。测试无需 Blender、模型账号或 API 密钥。输出目录须尚未创建。

```bash
git clone https://github.com/zl0070047/Cinematic-Video-Skills.git
cd Cinematic-Video-Skills
python3 -B scripts/demo.py test-run
```

看到 `DEMO PASS` 后，打开 `test-run/build/review.mov`。你会看到三段各一秒的色块，听到测试音。样片共 72 帧，320 × 180，24 fps，音频 48 kHz。脚本故意测试缺镜、错序、重复镜号、总帧数错误和媒体缺失。五条预期的 `FAIL` 说明错误被拦下。最终状态仍为 `NOT_RELEASED`。

### 建立镜头计划

在仓库根目录运行。下面用独立目录复制[外把手预演](example/project.json)，保留原样例。

```bash
mkdir shot-test
cp example/project.json shot-test/project.json
python3 -B scripts/run.py plan shot-test
```

打开 `shot-test/build/timeline.json`，核对 S06、S07、S08 的顺序和起止帧。每个镜头的 `subject` 标识主体，`action` 说明动作，`end` 记录切出时的状态。比如 S06 结束时把手与车身齐平，下一个镜头就要检查起始位置能否接上。

| 位置 | 用途 |
| --- | --- |
| `project.json` | 约定画幅、帧率、镜号顺序和总帧数。所有镜头的 `frames` 之和须等于 `total` |
| `build/jobs/` | 按工种分发任务。查看各文件中的 `assigned`，确认具体负责哪些镜头 |
| `build/human-plan.json` 与 `build/tripo-plan.json` | 查看人物与其他资产的制作计划。生成资产仍需相应工具 |
| `media/S06.mov` 等 | 放入逐镜无声视频，镜号与计划一致。样例另需在项目根目录放入 `mix.wav` |
| `build/review.mov` | 合片后的待审文件。改剪、换音轨或重新编码后都要重新核验 |

准备好镜头和混音后再执行以下命令。只有计划时，停在上一步即可。

```bash
python3 -B scripts/run.py check shot-test
python3 -B scripts/run.py render shot-test
```

用 Codex 打开仓库时，从 [AGENTS.md](AGENTS.md)、[总入口](SKILL.md) 和[执行手册](guide.md)开始。可以直接给出这样的任务。

> 读取 shot-test/project.json，生成任务卡并核对每个镜头的首尾状态。指出缺少的输入，保留旧版。先给出最容易暴露问题的机位、检查区域和一次最小试验。没有对应证据时不要启动整段渲染。

## 虹桥复盘

《过站》尝试在虹桥 T2 局部机坪上复现 A320 单桥靠泊场景。目标是自由移动摄影机时仍有商业广告的实拍感。下面七张图来自同一项目的不同阶段。它们记录了当时可以看见的问题，方便判断该回到哪一步。

### 廊桥怎样接到飞机上

| P3 R02 · 接机口 | P3 R02 · 行走机构 |
| --- | --- |
| ![接机口白模，可见折棚、门框和侧平台](docs/images/p3-cab.png) | ![廊桥下方白模，可见检修梯、支柱、轮组和线缆](docs/images/p3-bogie.png) |
| 沿机身一侧观察折棚、门框和平台。放回整机后，检查舱门开启范围和接触边缘。 | 从下方沿支柱看到轮组。检查承重关系、车轮接地，以及检修梯与活动件之间的余量。 |

白模能暴露悬空、穿插和厚度问题。单张局部图无法证明整座廊桥能运动。要验证靠接过程，还要检查伸缩、升降和转向时的极限位置，并把舱门与机身放在同一个尺度下复核。

### 为什么加了细节还像模型

| R10 · 驾驶舱 | R10 · 地勤车 |
| --- | --- |
| ![蓝灰白模中的机鼻曲面、风挡边框与雨刷连接件](docs/images/r10-clay0.png) | ![蓝灰白模中的厢式地勤车，驾驶室轮廓方正，车窗平整](docs/images/r10-clay1.png) |
| 暂时忽略雨刷，沿机鼻看向风挡。先对照真实机型检查转折、窗框厚度与视线高度，再看小件。 | 暂时忽略格栅和轮毂。只看驾驶室剪影、玻璃倾角和轮拱间隙，判断观众能否相信里面坐得下驾驶员。 |

![虹桥 R09 逆光画面，左下方地勤车与飞机风挡均大面积发黑](docs/images/r09.jpg)

*R09 · 与[页首 R10](docs/images/r10-hero.png)对照。两个版本构图相近，存在多处变化，只适合追踪问题，不能据此认定某一个改动带来了提升。*

R09 的地勤车驾驶室过方，车窗和飞机风挡接近黑块。R10 补了雨刷、驾驶舱内部和车轮等细节。回到整幅画面，观众能否看见这些变化？远处行驶车辆的精度和现场作业活动能否支撑真实机场的尺度？这些问题决定下一轮工作量。

| 观察到的现象 | 成本最低的验证 | 根据结果决定返工范围 |
| --- | --- | --- |
| 去掉材质仍像玩具 | 用相近焦距的实拍对齐车轮中心与车顶，比较轮廓 | 比例偏差明显就换资产或重建驾驶室，暂缓做旧和调色 |
| 有座椅，玻璃仍发黑 | 固定曝光与机位，先检查无遮挡的内舱，再只恢复玻璃 | 分清内部照明、遮挡和玻璃材质各自的影响 |
| 单帧可信，移动后像布景 | 回放车辆掠过机头的短段，逐帧看遮挡、反射和接地 | 反射粘在画面上就查材质与渲染，轮胎打滑就查运动约束 |
| 全景显得空 | 对照相似机位实拍，标出作业主体、路线与等待位置 | 先让一次有目的的作业成立，再判断是否需要增加车辆与人员 |

### 从静帧到十五秒

![十五秒短版的六行抽帧，依次为东航驾驶舱、南航机尾、发动机、国航机尾、机坪全景和东航日出](docs/images/r10-spotreview.jpg)

*R10 短版 · 每行一个镜头，从左到右看同一镜头的三个时刻。竖向看剪辑顺序。点击图片可放大。*

横看第一行，观察玻璃反射是否随视角变化。第三行要回到原速视频看风扇旋转，三张图无法判断频闪。竖看最后两行，检查全景切回机头后，太阳方向、机身亮度和地面反射是否连贯。东航、南航和国航的涂装还要按具体机型和机身左右侧逐项核对。

短版 15 秒、24 fps，共 360 帧。输出为 3840 × 1608，内部按 75% 渲染后做时域重建。这里展示的是缩略图。复查细节要回到原尺寸序列和最终编码文件。

## 正式制作

### 先确定要验收什么

把用途、原始目标、实拍参照、反例和上次退回原因写入项目记录。每类高风险镜头都选一个最容易穿帮的画面。比如机头近景看曲面和玻璃，广角全景看场地尺度和作业逻辑。以最终画幅、像素密度与计划光照试渲，标明内部分辨率。风格化项目按约定风格判断。

| 主体或任务 | 从哪里开始 |
| --- | --- |
| 写实人物、头、手及旧模返修，含未指定风格的人物 | [人物流程](human.md) → [标准基础网格](base-mesh.md)。保存导入基线，核对比例与拓扑，双人通过后执行 `freeze`，再送审解剖白模。Tripo 人物仅作参考 |
| 明确风格化的人物、动物和植物 | [Tripo 流程](tripo.md) 配合生成计划，逐件核对来源、可用角度和精度 |
| 建筑、车辆、工业产品 | [资产导入](assets.md) · [Blender](blender.md) · [机构](mechanism.md)。先校准尺度、轴向、活动范围和接触关系 |
| 灯光、摄影与展示 | [材质与灯光](studio.md) · [摄影机](camera.md) · [数字展示](twin.md)。锁定机位与曝光，保留可对照的基线 |

### 纯三维检查

要求纯 3D 或自由绕飞时，在有 Blender 的环境中用实际场景路径替换 `scene.blend`。按[纯三维规范](skills/blender-automation/references/pure-3d-gate.md)检查。

```bash
python3 -B scripts/pure3d_check.py scene.blend pure3d-audit --clay
```

查看 `report.json` 中的网格、贴图直连自发光、纯自发光占比及光源或 HDRI 检查。再分别看主视角、左偏 55°、右偏 55° 和高俯视 35° 的白模。找出侧面消失的结构、纸片厚度和背面缺失。上面的机头与车辆图只展示局部。审计通过且四视角经复核后，才能进入材质阶段。

### 什么时候可以开整段渲染

正式项目的 `project.json` 设为 `"purpose": "production"`，在 `quality_goal` 写入用户原始目标。将[待审模板](references/quality-template.json)复制为项目根目录的 `quality.json`。按[验收规则](quality.md)填入实际记录，保留历史。下面以 `film` 为项目目录，各命令在对应阶段执行。

| 已经完成的工作 | 在仓库根目录运行 | 通过后允许做什么 |
| --- | --- | --- |
| 代表性难帧按原尺寸独立复核 | `python3 -B scripts/quality_gate.py still film` | `PILOT_ONLY`，制作动态短段 |
| 最难运动窗口原速双评通过 | `python3 -B scripts/quality_gate.py batch film` | `BATCH_ONLY`，批量渲染和合片 |
| 完整成片原速双评、技术及声音复核完成 | `python3 -B scripts/quality_gate.py release film --file build/review.mov` | `RELEASE`，仅交付输出哈希对应的文件 |

从项目根目录用 `shasum -a 256 project.json` 及同一命令核对受审文件。两位评审各自看同一份未标注素材，独立写明镜号、帧段、可见问题和结论。使用[审片记录模板](review-template.md)保留证据。变更内容后撤销受影响的签字。不同剪辑分别记录。脚本能核对记录和文件哈希，视觉判断仍由评审和负责人承担。

**何时止损？** 用户否决、任一评审退回、负责人判断未达标或证据不足，立即暂停放行。把问题写入 `open_issues`，保留原文件。先写出预计肉眼能看到的变化，再固定镜位、尺度、曝光与帧段，只改一个主要变量。方向已证伪就当轮淘汰。同一问题沿同一路线累计两轮仍未解决，默认淘汰该路线。换版本、工具或评委都不清零。复测通过后保留 `retest` 和历史记录。

## 工种索引

按[任务清单](skills.json)选择需要的工种。点击名称可查看具体执行说明。

| 环节 | 工种 | 需要交接的内容 |
| --- | --- | --- |
| 定方向 | [创意总监](skills/creative-director/SKILL.md) · [视觉指导](skills/visual-art-direction/SKILL.md) · [视频导演](skills/ai-video-direction/SKILL.md) | 用途、参照、风格边界和不能接受的反例 |
| 拆镜头 | [分镜](skills/cinematic-storyboard/SKILL.md) · [摄影](skills/cinematic-camera/SKILL.md) · [主体一致性](skills/character-consistency/SKILL.md) | 镜号、镜头时长、机位和首尾状态 |
| 搭场景 | [Blender 自动化](skills/blender-automation/SKILL.md) · [数字孪生](skills/digital-twin/SKILL.md) · [程序动画](skills/procedural-animation/SKILL.md) | 场景尺度、装配关系、约束与动作曲线 |
| 表达信息 | [动态图形](skills/motion-graphics/SKILL.md) · [数据可视化](skills/data-visualization/SKILL.md) · [着色效果](skills/shader-effects/SKILL.md) | 数据来源、标注、材质和变化逻辑 |
| 连接镜头 | [转场](skills/seamless-transition/SKILL.md) · [合成](skills/video-compositing/SKILL.md) · [调色](skills/color-grading/SKILL.md) | 剪辑点、遮挡、曝光和色彩连续性 |
| 审片交付 | [声音设计](skills/sound-design/SKILL.md) · [渲染与质检](skills/render-and-qc/SKILL.md) | 混音、技术报告、原速复核与交付文件 |

## 动态复测

十秒短片《皇家方舟号》从七张静帧预演转为逐帧渲染后，两位评审从抽帧中发现海浪重复和脚步滑动。原尺寸回看时，又发现静物局部变形。三类问题要分别看周期、足底接触和本应静止的边缘。

先运行自测。将[检测窗口样例](example/ark-motion.json)复制到自己的项目，按实际分辨率、切点和物体位置重新选框。最后一条命令需要自行准备的 `input.mp4` 和调整后的配置。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -B scripts/test_motion.py
cp example/ark-motion.json my-motion.json
# 按实际影片修改 my-motion.json 后再运行
python3 -B scripts/motion_check.py input.mp4 my-motion.json review-new
```

结合报告、CSV 和原尺寸局部定位可疑帧。真实运动也会造成高残差。对照前后帧确认问题，修复后用同一窗口复测，再按[动态审片说明](skills/blender-automation/references/temporal-review.md)原速回放整段。

## 常见问题

**运行计划后为什么没有视频？** `plan` 生成分工和时间线。`run.py render` 使用已完成的逐镜媒体合片。调度脚本不会自动调用生成模型、创建 UE 工程或启动两位评审。

**为什么技术检查通过仍显示 HOLD？** 先核对项目用途、文件哈希、未解决问题和两份独立意见。预演项目不能通过正式交付检查。生产任务不得改成预演绕过检查。

**换成 UE 后还需要检查吗？** 需要。`scripts/blender.py` 和 `scripts/run.py render` 已接入批量检查。外部渲染队列须在提交前主动运行 `batch`，交付前对实际文件运行 `release`。

**仓库包含哪些资源？** 示例、工具、执行文档及本页图示。Blender 示例使用 5.3.1 测试，部分标注和拼图工具依赖 macOS Swift 与 AppKit。测试模型可按[资产说明](assets.md)从源码生成。虹桥完整工程、影片、外部素材库及私人项目均未随仓库发布。

## 许可

[MIT License](LICENSE) 适用于本仓库代码和文档。项目图示用于流程说明，涉及的品牌标识、外部素材和软件遵循各自的权利与许可约定。
