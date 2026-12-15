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

## 按用途部署

下表从安装目录执行。Windows 将 python3 换成 py -3。选择需要的一行即可。preflight 返回 DEPENDENCIES_ONLY 表示所需入口已找到，渲染效果和硬件能力仍需单独验证。缺项时返回 HOLD 和非零退出码。

| 用途 | 使用前检查 | 需要准备 |
| --- | --- | --- |
| 镜头规划 | `python3 -B scripts/pipeline.py preflight --profile plan` | Python |
| 视频检查和合片 | `python3 -B scripts/pipeline.py preflight --profile media` | [FFmpeg 与 FFprobe](https://ffmpeg.org/download.html)，需要两个可执行文件 |
| Blender 镜头 | `python3 -B scripts/pipeline.py preflight --profile blender` | [Blender](https://www.blender.org/download/) 和媒体工具。可用 `python3 -B tests/smoke_blender.py` 做一帧 CPU 测试 |
| UE 镜头 | `python3 -B scripts/pipeline.py preflight --profile ue` | [Unreal Engine](https://www.unrealengine.com/download) 和媒体工具。工程中另需启用 Python Editor Script Plugin、Movie Render Queue，准备地图和序列 |
| 表面贴图 | `python3 -B scripts/pipeline.py preflight --profile surface --three "/path/to/three"` | 本地 [Three.js 0.180.0](https://www.npmjs.com/package/three/v/0.180.0) 包和支持 WebGPU 的浏览器。可在独立依赖目录用 npm install --ignore-scripts --save-exact three@0.180.0 获取，指定 node_modules/three |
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

安装器不覆盖已存在的版本。相同内容重复安装会返回 Already installed。版本不同或本地文件被修改时，先将安装目录完整移到扫描目录之外备份，再从新包安装。用 --check 和 plan 验证后再切换真实项目。回滚时把新版移出并将备份放回原位置。移除时只移走该名称的目录，重启客户端。工程、个人配置和其他扩展均应单独保留。

安装包中不应保存项目、密钥、缓存或个人路径。校验失败时重新取得完整包。修改执行代码后，先前的项目验收凭据会失效，制作中途请保留匹配的版本。
