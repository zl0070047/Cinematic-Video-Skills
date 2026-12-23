# 首次使用与部署

适用本地 Codex 客户端和终端。基础功能只用 Python 3.9 及以上版本的标准库。无需管理员权限、pip、API 密钥或联网安装。下载软件和附加依赖可能需要网络。此包不替你安装商业软件，不会在网页版账户或其他设备自动启用。

## 拿到压缩包之后

从认识的发布者获取 ZIP 和校验值。macOS 可用 `shasum -a 256 文件名.zip`，Linux 用 `sha256sum 文件名.zip`，Windows PowerShell 用 `Get-FileHash 文件名.zip -Algorithm SHA256`。同一来源提供的哈希只能检查文件是否一致，无法认证发布者身份。解压到普通目录，在含有 install.py 和 SKILL.md 的文件夹里打开终端。不要把安装包解压到已有版本上。

### macOS 与 Linux

```sh
python3 --version
python3 -B install.py --check
python3 -B install.py
python3 -B scripts/pipeline.py plan examples
```

### Windows PowerShell

```powershell
py -3 --version
py -3 -B install.py --check
py -3 -B install.py
py -3 -B scripts/pipeline.py plan examples
```

若 Windows 只有 python 命令，将 py -3 换成 python。缺少解释器可到 [Python 下载页](https://www.python.org/downloads/) 安装。只想试分镜可跳过安装命令，直接在解压目录运行 plan。正常结果中 S01 选择 blender，S02 选择 ue。此时没有启动渲染。

## 找到安装目录

默认复制到当前用户的 `~/.codex/skills/cinematic-video-v2`。设置 CODEX_HOME 时使用其下的 skills 文件夹。也可以运行 `python3 -B install.py --dest "/path/to/skills"` 指定父目录。终端会打印实际位置。进入**安装后的目录**，再次执行 `python3 -B install.py --check`。安装成功与客户端已经识别是两项检查。

重启本地 Codex，打开新会话，明确选择 cinematic-video-v2，发送下面的请求。若客户端找不到它，先确认实际扫描目录和用户账户，检查是否误装了包含旧版的仓库根目录。组织托管客户端可能限制本地扩展。终端功能仍可单独使用。

> 请只检查我的制作环境并运行内置分镜示例。告诉我两个镜头各自的工具分配、缺少的依赖和哪些能力尚未实测。不要运行客户项目或开始渲染。

## 首次使用向导

在解压或安装目录运行 `python3 -B start.py`。Windows 使用 `py -3 -B start.py`。直接回车只检查规划。输入 all 检查所有软件，输入 media、surface、blender 或 ue 只检查该用途。自动化调用须显式指定 --profile。缺少工具时向导显示对应官方下载页和配置命令，无需先安装全部软件。

已安装但识别不到时，在本机按实际路径运行 `python3 -B start.py --bind "ffmpeg=/path/to/ffmpeg" --bind "ffprobe=/path/to/ffprobe"`。支持 blender、ue、ffmpeg、ffprobe。写入前验证路径，补充键时备份已有配置，不覆盖冲突项。若环境变量指定了错误位置，先检查下方优先级。

### 试测本机

```sh
python3 -B start.py --benchmark CPU
python3 -B start.py --benchmark CPU --webgpu
```

选择一条即可。第二条自动打开默认浏览器，在本机生成并回传 2048 × 2048 的测试纹理。可用 --texture 加现有 PNG 路径代替 --webgpu。两条命令都需要 Blender、FFmpeg 和 FFprobe。Apple 用户显式选择 METAL 时，后台进程无法枚举该设备会停止。浏览器支持 WebGPU 与 Blender 能否使用 Metal 分别验证。

测试使用临时旋转方块，Cycles 4 采样，320 × 180，共 6 帧。报告 first_seconds 为首帧时间，median_seconds 为后五帧中位数，blender_seconds 包含启动与载入。按中位数给出的本地试样建议为 0.5 秒以内快速试样，超过 0.5 秒至 2 秒短段试样，超过 2 秒优先单帧。阈值是工作建议，不评定整机等级。DECODE_OK 表示六帧内容有变化，视频规格和解码通过。结果仅供相同测试条件下比较，不能线性外推到商业镜头。正式任务按 motion 收据中的 estimate_seconds 预算检查。

## 按用途部署

使用官方 MCP 时，先看[接入与双端检查](official-mcp.md)。无须为了规划、合片或离线校验而启动两个编辑器。

下表从安装目录执行。Windows 将 python3 换成 py -3。选择需要的一行即可。preflight 返回 DEPENDENCIES_ONLY 表示所需入口已找到，渲染效果和硬件能力仍需单独验证。缺项时返回 HOLD 和非零退出码。

| 用途 | 使用前检查 | 需要准备 |
| --- | --- | --- |
| 镜头规划 | `python3 -B scripts/pipeline.py preflight --profile plan` | Python |
| 视频检查和合片 | `python3 -B scripts/pipeline.py preflight --profile media` | [FFmpeg 与 FFprobe](https://ffmpeg.org/download.html)，需要两个可执行文件 |
| Blender 镜头 | `python3 -B scripts/pipeline.py preflight --profile blender` | [Blender](https://www.blender.org/download/) 和媒体工具。可用 `python3 -B tests/smoke_blender.py` 做一帧 CPU 测试 |
| UE 镜头 | `python3 -B scripts/pipeline.py preflight --profile ue` | [Unreal Engine](https://www.unrealengine.com/download) 和媒体工具。工程中另需启用 Python Editor Script Plugin、Movie Render Queue，准备地图和序列 |
| 表面贴图 | `python3 -B scripts/pipeline.py preflight --profile surface` | 已内置 Three.js r180，另需支持 WebGPU 的浏览器。可选 --three 指定外部 r180 包根目录 |
| 已有项目 | `python3 -B scripts/pipeline.py preflight "/path/to/film" --profile project` | 按实际镜头清单检查工具。已有缓存贴图可跳过生成依赖。此项不检查工程资产是否齐全 |

完整环境报告用 `python3 -B scripts/pipeline.py doctor`。它可能启动独立的后台 Blender 进程做设备枚举，不会启动 UE。不要直接公开包含个人路径的报告。Windows、Linux 有配置入口，当前仅在 macOS 执行过本版集成测试。Cycles 只接受显式 CPU 或 METAL，尚不调度 CUDA、OptiX 或 HIP。在 Windows 或 Linux 测试示例时按实际需要修改副本中的设备，不要改动随包样例。需要 GPU 的工作不可自行降级。

## 软件装在其他目录

优先级为环境变量、本机 JSON、系统 PATH、可识别的常见目录。多个候选版本同时存在时应明确指定。显式指定的路径错误时不会偷偷换版本。配置文件默认放在 `~/.config/cinematic-video-v2/tools.json`，也可以用 CVS_CONFIG 指向另一个本地文件。配置只填需要的键，不要放在安装包里。以下为格式示意，替换成自己的绝对路径。

```json
{
  "blender": "/absolute/path/to/blender",
  "ue": "/absolute/path/to/UnrealEditor",
  "ffmpeg": "/absolute/path/to/ffmpeg",
  "ffprobe": "/absolute/path/to/ffprobe",
  "three": "/absolute/path/to/node_modules/three"
}
```

Windows JSON 路径可以使用正斜杠，例如 `C:/Tools/ffmpeg/bin/ffmpeg.exe`。macOS 应指定 .app 内部的可执行文件。临时覆盖可设 BLENDER_BIN、UE_BIN、FFMPEG_BIN、FFPROBE_BIN 和 THREE_DIR。桌面程序可能不继承终端变量，长期使用建议写入个人配置。

## 升级、回滚与移除

默认安装保留原版本。相同内容重复安装会返回 Already installed。已安装较早的完整 Alpha 版时，先结束正在运行的任务，解压新版到旧安装目录之外，在新版目录执行 `python3 -B install.py --upgrade`。Windows 用 `py -3 -B install.py --upgrade`。自定义安装目录需沿用原来的 --dest。

升级会核对旧文件并验证新包，把旧目录整体移至 skills 同级的 cinematic-video-backups 子目录，打印备份路径，然后启用新版。替换失败且目标位置仍为空时自动恢复。若目标被其他程序占用则保留备份供手动恢复。旧版缺少清单、已修改或要求降级时会停止。此时先将安装目录完整移到扫描目录之外备份，再从新包安装。用 --check 和 plan 验证后再切换真实项目。回滚时把新版移出并将备份放回原位置。移除时只移走该名称的目录，重启客户端。工程、个人配置和其他扩展均应单独保留。

安装包中不应保存项目、密钥、缓存或个人路径。校验失败时重新取得完整包。修改执行代码后，先前的项目验收凭据会失效，制作中途请保留匹配的版本。
