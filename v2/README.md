# Cinematic Video · v2.0.0-alpha.7

**首次使用请看[安装与部署](references/setup.md)**。安装包已包含离线规划示例。执行 `python3 -B install.py --check` 校验文件，执行 `python3 -B start.py` 选择用途。Windows 用 py -3 替换 python3。

**独立试验版，供已有场景的项目验证。** 本目录可单独复制，不导入上一代代码。入口为 [SKILL.md](SKILL.md)。旧版仍可单独使用。新版在同一项目内按镜头分配引擎、记录输入、检查阶段证据并合片。它不会从一句话生成完整的机场。

| 环节 | 已具备的能力 | 当前限制 |
| --- | --- | --- |
| 分工 | 按镜头类型、材质需要及显式指定的理由生成计划 | 规则分配，混合镜头需要先做对照。未自动比较画质 |
| Blender | 后台载入现有场景、指定 CPU 或枚举 Metal、绑定表面图、按帧输出 | 当前只实测 CPU。设备枚举不能证明整段实际都用了 GPU |
| Three.js r180 + WebGPU + TSL | 启动临时本地服务，在浏览器生成 2048 像素方形数据贴图 | 三个模块已内置。已在 Mac Chrome 通过 WebGPU 生成贴图并用于 Blender CPU 测试场景 |
| UE | 生成编辑器 Python 调用，复查任务，向空 MRQ 队列提交指定帧段并监听结果 | 需已建的地图、序列和材质。UE 5.9 已实测独立标定帧，当前工程仍须复核，不自动建工程或启用 Nanite、Lumen、硬件光追 |
| FFmpeg 与 FFprobe | 检查帧号及尺寸，直接封装 PNG 为 MOV，按镜头顺序合片，支持单条混音 | 审片文件可能很大。广播母版、色彩管理和多语言音轨需另行验证 |
| 审片 | 核对两份独立结论、目标、问题、预算和内容哈希 | 不自动聘请评审，不判断身份真伪或画面质量。几何审计由外部完成 |

## 逐步验收与跨引擎制作

按任务选择[阶段上限与产品复核](references/industrial.md)、[两端官方 MCP](references/official-mcp.md)和[相机投影校验](references/camera.md)。项目里的 stage-limit.json 控制调度上限。可选 camera_match 将相机证据绑定进项目输入。基础规划和 UE 只读探测用标准库，Blender 官方连接探测使用已安装的 MCP Python SDK。
 
## 产品分镜与飞行预演

运行 `python3 -B scripts/pipeline.py board examples/application`。可在无场景时检查两种安装方式、装配状态、使用者视角及 FPV 路径，输出逐帧相机位姿。参见[分镜字段与限制](references/story.md)。含叙事字段的工程在 plan 自动复查，审片准备同步分配专项问题。此版本没有自动创建引擎相机。

## 安装与自检

从本目录运行。只依赖 Python 3.9+ 标准库和所选工具。可以通过 BLENDER_BIN、UE_BIN、FFMPEG_BIN、FFPROBE_BIN 指定可执行文件。doctor 会在独立 Blender 进程中枚举设备，不保存偏好。测试使用临时目录，模拟投票只用于测试。

```sh
python3 -B scripts/pipeline.py doctor
python3 -B scripts/pipeline.py plan examples
python3 -B -m unittest discover -s tests -p 'test_*.py'
python3 -B tests/smoke_blender.py
```

最后一行会用 Blender 默认场景和 CPU 渲染一帧 64 × 64 的图。示例只提供分工计划，不含客户工程。实际使用时，在可信的独立项目目录 film 创建 [project.json](examples/project.json)。不要运行来历不明的工程或脚本。

## 项目输入

正式任务设 purpose 为 production，preview 永远不能交付。goal 保留用户目标。reference 填项目内的参考文件或包含参照哈希的清单。route 是解决核心问题的方法，不能仅用版本号。budget_seconds 为允许的整段渲染估算秒数，估算按短段耗时线性外推，无法保证实际成本。mix 可选，传入与全片等长的混音。项目输入使用相对路径。dependencies 要列出所有影响画面的外部依赖，漏填的文件无法检测变化。镜头按数组顺序剪辑。

| 镜头字段 | 填写约定 |
| --- | --- |
| id、start、hard、frames | 唯一镜号、源场景起始帧、相对起始帧的难帧偏移、总帧数。至少三帧 |
| kind | product 和 mechanism 选 Blender，environment 选 UE。mixed 必填 engine 和 reason |
| engine、reason | 可覆盖默认选择。显式填 blender 或 ue 时写明比较依据 |
| scene、device | Blender 用 .blend，明确填写 METAL 或 CPU。UE 用 .uproject，另填 map、sequence 和依赖 |
| surface、binding | 需要程序纹理时为 true。Blender 用材质名/已连线的图像节点名，UE 用已导入纹理的资产路径 |
| pure3d | 用户要求纯三维或自由绕飞时填 true，先完成几何复核 |

## 材质与结构

默认使用 vendor/three-r180.zip 中的三个模块，压缩包内保留 Three.js 作者的 MIT 许可证。无需 npm 或联网。以下命令会打开默认浏览器，服务仅在回环地址提供着色页面和三个模块。90 秒内未收到结果则停止。

```sh
python3 -B scripts/pipeline.py surface film --shot S01
```

输出 surfaces/S01.png。红通道用于粗糙度，绿通道用于流痕明度，蓝通道供细节试验。UE 需先导入为线性数据并接好材质。脚本检查导入路径及 sRGB 标记，不能证明着色接线正确。

按[制作判断](references/direction.md)完成真实结构检查。每个纯三维镜头提供 geometry/镜号/ 下的 front.png、left.png、right.png、top.png，以及含 status 与 scene_sha256 的 report.json。仅接受外部审计通过的 PASS 结果，保留原始审计证据。UE 需同时记录场景依赖。运行 context 获取项目输入标识，作为几何复核的 token。

## UE 渲染前检查

先用 `python3 -B scripts/pipeline.py preflight film --profile project`。检查项目描述、地图 .umap、序列 .uasset、依赖清单与显式禁用的插件。只支持 /Game 下的本地资源，采用 /Game/目录/资产名.资产名 格式。FILES_ONLY 表示文件级检查。verify_in_editor 列出的插件未在工程中显式启用，需要在编辑器确认。声明启用也不能证明插件实际加载。

需要验证编辑器时，可在对应 UE 工程中执行 scripts/ue_check.py。它只检查 API 和队列是否空闲，不增删任务。EDITOR_API_ONLY 仅说明当前会话中相应入口可访问。macOS 后台启动实测遇到超时和应用初始化失败，因此请在已打开的编辑器内使用上述只读检查。Windows 和 Linux 另有尚待实机验证的隔离命令 `python3 -B tests/smoke_ue.py`，在临时工程使用 NullRHI 创建并清理内存队列，不启动画面渲染。QUEUE_CONFIG_ONLY 仅说明临时队列配置成功。超时或失败保持 HOLD，不能据此判定设备不支持 UE。正式执行还需检查实际地图、序列帧率、播放范围、纹理与输出。

## 逐阶段执行

以下命令分阶段运行，每次通过后才能向下推进。run 创建新目录并执行 Blender 任务。UE 镜头会打印一行 Python，通过已核实的 UE 官方 MCP 或对应编辑器 Python 控制台逐条执行，等上一个任务完成再执行下一个。需启用 Python 和 Movie Render Queue。不要清空已有队列。collect 只接收已完成任务。

```sh
python3 -B scripts/pipeline.py context film
python3 -B scripts/pipeline.py run film --stage still
python3 -B scripts/pipeline.py collect film --stage still
```

按相同方式将 still 换为 motion，再换为 batch。still 取每镜头一张难帧。motion 覆盖难帧附近最多两秒，短镜头取约三分之一。需要其他风险窗口时拆镜。batch 之前核验前两阶段和预计成本。整段收集完毕再执行 assemble。最终复核后才能执行 release。

```sh
python3 -B scripts/pipeline.py assemble film
python3 -B scripts/pipeline.py release film
```

## 两位评审如何独立工作

完成当前阶段的收集后生成待审文件。阶段可选 geometry、still、motion、final。下例针对难帧，两个命令中间需要分别完成审片。

```sh
python3 -B scripts/reviews.py prepare film still
# 等两份独立意见都已填好，再执行下一行
python3 -B scripts/reviews.py merge film still
```

必须阅读[分角色检查与负责人签字方法](references/acceptance.md)。A 对照原始 CAD 和运动依据逐件检查。B 对照实际送审媒体逐镜检查画面。每个产品镜头的难帧自动生成四张无缩放分区图，须分别按 1:1 查看并放大记录。缩略图、拼图和未分区的整帧不能替代。两人分别填写生成的文件，禁止互看意见。

产品镜头须在 project.json 提供 cad 和 motion_reference。正式环境镜头须声明 contains_product。额外风险帧写入 risk_frames。旧手填汇总表无法放行。最终负责人须独立完成全片原速视听、每镜复核并核对文件哈希。仅勾选 owner_pass 无效。

项目有未闭环问题时填 open_issues，用户否决设 veto 为 true。退回时立即执行下方命令，方向已证伪时追加 --wrong。

```sh
python3 -B scripts/pipeline.py reject film --problem cockpit-glass
```

保留 failures.jsonl。用同一个问题标识累计次数。同路线两次失败或一次方向错误即停用。新试验在独立目录保留日志和旧版，填写上次返回的 failure_log 哈希与 retest 对照方案，重新审核。仅在完成对应修正后清除项目阻塞项。旧文件不覆盖。更改输入、着色器或脚本会使旧凭据失效。记录检查依赖如实填写，不提供防篡改的身份认证。仅 RELEASE 输出的哈希对应 runs/final/review.mov。转码后不能沿用原签字。
