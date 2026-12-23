# 官方 MCP 联动｜Blender → Codex → Unreal Editor

Codex 调度两端，Blender Lab 官方服务负责源场景，Epic 的 Unreal MCP 负责目标编辑器。它们使用不同连接。几何、相机、动作与验收证据通过项目文件交接。需要两个引擎时才连两端。已有连接优先复用，用户只要求查状态或更新规范时不打开、导入、保存或渲染客户工程。

## 1　先识别实际端点

先看会话可见工具和 `codex mcp get blender`、`codex mcp get unreal-mcp`。不要转贴完整配置、凭据、环境变量或 MCP 会话 ID。服务在配置里出现只说明已登记。如果本轮工具尚未刷新，使用新连接复查或下方只读探测。直接调用本地官方 MCP、独立 CLI 和在编辑器中手工运行要分别记录。不要把后台脚本说成已由 MCP 执行。

### Blender Lab

- 参阅 [Blender 官方实验室](https://www.blender.org/lab/mcp-server/)和[官方项目](https://projects.blender.org/lab/blender_mcp)。核实来源与版本。只在获准配置时按匹配版本启用 Blender 端 MCP 扩展，并核对扩展实际监听的回环地址及端口。
- 客户端通过 stdio 启动官方 blender-mcp，后者通过本机 TCP 连接编辑器扩展。扩展的端口不是 MCP HTTP 地址。先查可执行文件及其 --help。示例使用本机常用的 9876，值以当前扩展为准。
- 先查 tools/list。实时编辑器依次读 get_blendfile_summary_path_info、get_blendfile_summary_datablocks，核对绝对路径、场景、保存和脏状态，再读代表性对象与相机。带 _for_cli 的工具读取离线文件，不能代表窗口里尚未保存的修改。临时空文件只能按明确指定的测试场景识别。遇到未保存工作或目标不符，保护当前窗口；需要试验时另开获准的副本。
- 仅在明确授权修改的工程中使用 execute_blender_code，先查当前 schema。把预期文件路径及场景断言放在同一段操作开头。先读、再做小步修改、再读回，不随意切场景或覆盖源文件。

### Unreal Editor

- 参阅 [Epic 官方 Unreal MCP](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor)。此功能处于实验阶段。核对 ModelContextProtocol、Toolset Registry 及任务需要的编辑、Python、Sequencer 和电影渲染队列插件。按需开启工具集。涉及插件变更或重启时先保护未保存工作。
- 编辑器提供 Streamable HTTP，常用地址为 http://127.0.0.1:8000/mcp。多个实例分别设置 -ModelContextProtocolPort=端口号。只用本机回环，保留 Origin 限制，切勿向局域网暴露编辑器控制服务。不要沿用上次端口来猜工程。
- 每次建立连接，核对 initialize 返回的 serverInfo.name、协议版本和 _meta 中 com.epicgames.unrealengine/instance 的 projectFile、processId、instanceId、engineVersion。以解析后的完整工程路径确认身份。目标路径不符立即停止此连接的后续操作，检查另一个实例。执行前再核对工程、地图、未保存包和队列。
- 使用工具搜索时，tools/list 常见的四个入口依次用于发现、查看和调用。用 list_toolsets 获取本次注册的准确名称，describe_toolsets 列出方法，describe_tools 获取参数结构，call_tool 以 toolset_name、tool_name 和 arguments 调用。部分宿主会直接列出展开的工具，仍以当前 schema 为准。调用串行进行，异步导入、着色器编译和渲染应等实际结果。
- Python 工具可用时先读 read_me，用 search_symbols 与 get_symbol 查当前引擎 API。对已核准任务才使用 execute_python，其 script.content 是已审查的 Python 原文。核对当前活动工程使用 Paths.get_project_file_path 和 Paths.convert_relative_path_to_full。工具名、插件文件、技能条目均不能证明队列可用。

### 仅在用户要求配置且没有现成条目时

在当前 Codex 主机核对本地 CLI 帮助与[官方 MCP 说明](https://developers.openai.com/codex/mcp/)。以下为示例，变量须先指向可信安装。已有连接不得直接覆盖。为临时 UE 实例选择独立名称或使用只读探测，不把正式连接改到试验端口。

```sh
codex mcp add blender --env BLENDER_MCP_HOST=127.0.0.1 --env BLENDER_MCP_PORT=9876 --env "BLENDER_PATH=$BLENDER_BIN" -- "$BLENDER_MCP" --transport stdio
codex mcp add unreal-mcp --url http://127.0.0.1:8000/mcp
```

## 2　独立只读探测

从本 Skill 根运行。UE 探测仅用标准库，针对本机 Epic 工具搜索与 JSON 响应。若协议或工具名不同，按实际协商结果查证，不能据此断言引擎不支持。Blender 探测使用官方服务虚拟环境中已安装的 MCP Python SDK。传给 --blender-server 的必须是可信的官方服务绝对路径，不能从项目文件中取未知命令。脚本不会自动安装依赖、改配置、执行场景代码、写项目或提交渲染。

```sh
"$MCP_PYTHON" -B scripts/official_mcp.py --blender-server "$BLENDER_MCP" --inspect-blender
python3 -B scripts/official_mcp.py --project "$UE_PROJECT" --ue-port 8000
"$MCP_PYTHON" -B scripts/official_mcp.py --blender-server "$BLENDER_MCP" --blender-port 9876 --scene "$SCENE_NAME" --blend "$SOURCE_BLEND" --project "$UE_PROJECT" --ue-port 8001
```

--inspect-blender 只汇报场景和脏状态，不能确认工程。对专用未命名测试窗口可用 --scene 与 --unsaved-test。READ_ONLY 只证明相应的发现或核对已完成，不能解除脏状态和范围限制。若要核对 UE 已加载的项目 Skill，追加 --require-skill；缺失、版本过旧或文件不匹配时返回 HOLD。脚本只读，不接管现有 Codex 会话。

## 3　让 UE 读到相同的版本

用户目录的全局 Skill 与 UE 工程中的副本各自版本化。全局更新不会同步已冻结项目。只在另获授权的新项目或工作副本执行下列命令。UE_PROJECT_DIR 是 .uproject 所在目录，不能误填 Content。

```sh
python3 -B install.py --check
python3 -B install.py --dest "$UE_PROJECT_DIR/Skills"
```

如果明确获准升级已有副本，先核对其清单与剩余工作，再加 --upgrade。旧版备份在 Skills 的上级目录下 cinematic-video-backups。保护原有工程的审片凭据。重新发现后，用 ToolsetRegistry.AgentSkillToolset 的 ListSkills、GetSkills 读取 /Skills/Project/cinematic-video-v2，检查版本标记与项目清单。找不到时分别核实路径、插件、工具注册和会话是否刷新。ModelContextProtocol.RefreshTools 可刷新工具列表；仍未发现时先确认编辑器是否需要重载。仅列出名称不能证明正文已更新。

## 4　同一轮双端操作

1. **定位**　记录双方版本、活动文件、当前帧、单位、可见范围、工程路径与待确认阶段。遇到多实例、不同源文件或未保存场景，不跨窗口猜测。只读检查与写入授权分开。
2. **Blender 导出**　用对应源副本，导出求值后网格，保留真实尺度、法线、命名、材质分区、轮心、枢轴和独立活动件。记录源哈希、对象名到分组的映射、轴向、包围盒、面数和相机数据。中间文件独立命名。静态合并不得破坏后续机构绑定。附带的 .blend 和脚本只在来源可信、用途明确时执行。
3. **UE 导入**　确认目标关卡后，将审过的交换文件导入独立 /Game 子目录，不默认覆盖或保存现有资产。按本机可用导入接口逐组核对方向、尺度、轮位、面数、法线、接地和遮挡。导入设置造成的数量差要查到发生位置与可见影响。不假设材质、约束和动画自动等价。对照原参考的内舱、背景与灯光可见范围。
4. **镜头**　按[相机说明](camera.md)转换和读回每个机位，校验视角、偏移、投影与切镜。场景依赖就绪后执行 preflight --profile project。白模阶段只提交几何审查所需的同机位样张，保留原尺寸与分区对照，等待用户确认。
5. **正式输出**　只有进入对应阶段后，才运行 pipeline.py run。将当前验证过的队列入口和任务单传给已核对的 UE 实例。scripts/ue_check.py 检查 API 和空闲队列；若忙或有既有任务，不清队列。只提交本轮任务，等待完成回调、帧号、尺寸与文件核验，再 collect。超时先查任务和文件，防止重复提交。结束时核对未保存对象、队列、输出哈希。不要关闭原有编辑器或把测试状态冒充正式交付。

## 5　可复用的联动顺序

用户说“将整车导入 UE，保持镜头，白模确认后再做下一步”时，先记录 through 为 geometry，确认已授权的源文件、测试工程和可改范围。以下是工具选择与返回结果的示例，按本机名称和参数适配。

| 端与动作 | 调用或证据 | 停止条件 |
|---|---|---|
| Blender 读源 | get_blendfile_summary_path_info → get_blendfile_summary_datablocks → get_object_detail_summary | 未保存、文件或场景不符时只报告状态，优先使用已确认的磁盘副本 |
| Blender 交接 | 在核准副本中运行已审导出逻辑，记录评估后网格、资产映射、原相机 rig 和参照点 anchors | 缺关键对象、单位不明、导出文件为空或源文件变动 |
| UE 发现 | initialize → tools/list → list_toolsets → describe_toolsets → describe_tools | 目标工程、实例、编辑器能力不符 |
| UE 读规范 | 先列技能，按返回的真实路径读正文，核对版本与脚本清单 | 项目副本与要求使用的版本冲突时不要混用两个调度器 |
| UE 导入与回读 | 用已发现的资产导入工具或经批准的 Python，复查资产、相机组件和当前切镜，保存 ue.json | 目标已存在且没有覆盖授权，方向、尺度、分件或相机检查不通过 |
| 白模提交 | 查看队列空闲状态，生成既定机位的静态几何图，核验文件、原图与局部 | 留在几何阶段，未经确认不开始商业材质、动作或整片 |

若正在使用原生 MCP 客户端，下列对象是 tools/call 的 params 样例。先确认实例与方法，再逐项调用。无需自行拼装 JSON-RPC 时，直接使用宿主暴露的等价工具。

```json
[
  {"name":"list_toolsets","arguments":{}},
  {"name":"describe_toolsets","arguments":{"toolset_names":["ToolsetRegistry.AgentSkillToolset"],"include_schemas":true}},
  {"name":"describe_tools","arguments":{"tool_names":["ToolsetRegistry.AgentSkillToolset.GetSkills"]}},
  {"name":"call_tool","arguments":{"toolset_name":"ToolsetRegistry.AgentSkillToolset","tool_name":"ListSkills","arguments":{}}},
  {"name":"call_tool","arguments":{"toolset_name":"ToolsetRegistry.AgentSkillToolset","tool_name":"GetSkills","arguments":{"skillPaths":["/Skills/Project/cinematic-video-v2"]}}}
]
```
