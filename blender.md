# Blender Automation 01 ｜ 单轴运动

从解压后含 scripts 的目录运行。需要 Python 3.9+、Blender 5.3.1（实测版本）、FFmpeg 和 FFprobe。macOS 自动查找 /Applications/Blender.app 及 VideoFusion 的媒体工具。其他位置用 BLENDER_BIN 指定程序绝对路径，媒体工具加入 PATH。无需安装 Python 包。

```sh
python3 -B scripts/blender.py handle
```

handle 只提供输入。命令先校验运动和镜头表，再执行 plan，后台调用 scripts/scene.py 创建或打开场景，渲染临时 PNG 序列并编码无声 MOV，最后调用原有 render。控制台最后应显示 render PASS。运行时如果已存在 media 或 scene.blend 会停止，下一版请将输入复制到新目录。命令执行成功仅代表技术通过。

| 项目内路径 | 用途 |
|---|---|
| project.json | 分镜及运动输入，时间线从 0 开始 |
| scene.blend | 可编辑工程，Blender 从 1 开始，时间线标记对应镜头起点 |
| media/S06.mov 等 | 每镜无声 MOV，PNG 编码 |
| build/review.mov | 完整预览，用 Blender 或支持 PNG MOV 的播放器查看 |
| build/blender.log | Blender 诊断，若中断检查末尾错误 |
| build/report.json | 必须同时核对 mode 为 render 且 status 为 PASS |

## 内置示例

外把手为视觉概念模型，未引用实车 CAD。Carrier 沿 Z 轴平移 0.035 米。第 1–24 帧待机，25–48 帧展开，49–72 帧复位。相同位置复用同一张渲染帧，仅适用于固定机位、静态灯光的内置场景。修改已输出工程时，可在 Blender 中直接修改 Carrier 的关键帧。若要通过 JSON 调整，复制原输入再运行。

## 自备工程

将可信的、已打包依赖的源工程置于新项目内，例如 source.blend。确保场景有活动相机、灯光、材质。把需要一起运动的零件挂到一个无约束且无动画的空物体下。不要用本接口已打过关键帧的 scene.blend 作为输入。将 project.json 的 blender 字段改为以下结构。

```json
{"scene":"source.blend","object":"Slider","axis":"X","distance":-0.025,"samples":16}
```

object 区分大小写。axis 支持 X、Y、Z，沿对象 location 对应分量运动，存在父级时使用父空间。distance 用 Blender 场景单位，符号决定方向。samples 为每像素采样上限。统一用 Cycles CPU 渲染，逐帧写入位置关键帧，采用平滑加减速。外部工程逐帧计算，不复用。

每镜 skills 须包含 blender-automation。motion 写入归一化起止位置，例如 [0,0] 保持原位、[0,1] 全行程、[1,0] 复位。相邻位置须连续。所有镜头共用同一个场景、对象和轴。动作描述仅供人读，实际动画由 motion 控制。混音关闭时 mix 设为 null。指定 mix.wav 时另备 48 kHz 全长混音。

## 验收

检查同一主体在第 1、48、72 帧的位置，第 24/25、48/49 帧交接连续。逐帧排查穿模、光照跳动、裁切和关键动作。核对报告中的总帧数和审片版本。示例仅验证视觉运动，无法验证机构公差、干涉或实际载荷。多轴联动、CAD 导入和自动推断机构暂不支持。
