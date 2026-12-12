# 01.4 ｜ 外啮合齿轮驱动曲柄滑块

这是一个可调参数的独立机构样机。用 Blender 5.3.1、Python 3.9、FFmpeg、FFprobe 验证。只需播放时打开上层 result/cycle.gif，或用 Blender 打开 result/mechanism.blend。场景单位为毫米，每个 Blender 单位代表 1 mm。样机与 01.1 的米制资产整合前须换算。工程不含真实产品 CAD。

## 操作

从本版 kit 目录运行。输出应为新目录。macOS 的 --labels 依赖 Swift 和 AppKit，无 Swift 可去掉该参数。需要时通过 BLENDER_BIN 指定程序，媒体工具可放入 PATH。

```sh
python3 -B scripts/test_mechanism.py
python3 -B scripts/mechanism.py mechanism-demo/cycle.json ../take02 --labels
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec ../take02/mechanism.blend --python-exit-code 1 -P scripts/verify_rig.py
```

若只是编码失败，补齐依赖后在原命令追加 --finish-only，配置须相同。verify_rig.py 在内存里暂时清除控制器动画以施加越界命令，退出不保存。使用另一套样机时将配置改成 mechanism-demo/partial.json 并选择新输出路径。

## 动作与驱动

| 默认帧段（含首尾） | 控制器动作 | 验收 |
|---|---|---|
| 1–8 | 待机 | 行程 0 |
| 9–40 | 主动轴 0° 到 360° | 从动轴反转 180°，滑块向右 |
| 41–52 | 保持 | 行程 26 mm |
| 53–84 | 自动反向回零 | 起点取上一阶段末角 |
| 85–92 | 归零停留 | 角度与滑块位移回到原值 |

在大纲中找到 Command (degrees)，展开对象属性中的自定义属性 angle。这个属性已有关键帧。手动试动作时在副本上先解除其动画或修改相应帧的关键帧。只有输入指令打帧，轴、轮、销、杆、滑块依靠父子关系与简单驱动表达式联动。每个运动阶段用五次平滑曲线，端点速度和加速度为零。手动编辑后原视频与 CSV 不会同步改变。

外啮合齿轮的中心距为模数乘以齿数之和再除以二。主动轴与从动轴绕 Z 转动，默认齿数 18 和 36。输出绝对角 θ 为 180° 减去输入角乘以主动和从动齿数之比。视频显示相对起点的转角，CSV 的 actual_output_deg 保存绝对角。曲柄销随从动轴运动，坐标为 (r cosθ, r sinθ)。连杆的局部角扣除父级转角，滑块只沿 X 轴移动，选用正根 x = r cosθ + √(L² − r² sin²θ)。行程为 x − (L − r)。滑轨上限反算回输入角，再与轴上限取小值。源计划越界会拒绝渲染，Blender 内手动越界会夹紧输入，所有下游部件保持联动。

## 配置与边界

| 参数 | 规则 |
|---|---|
| teeth、module_mm | 两个 18–120 齿的外齿轮，统一正模数，20° 压力角近似渐开线 |
| radius_mm、rod_mm | 曲柄半径和杆长。要求杆长超过半径并满足示例夹具的空间条件 |
| shaft_limits_deg | 从 0 开始，上限不超过从动轴转过半圈所需输入角 |
| slide_limits_mm | 从 0 开始，上限不超过两倍曲柄半径 |
| stages | 每段指定唯一 name、正整数 frames 和绝对输入角 to_deg。运动段至少两帧 |
| reset_frames、settle_frames | 自动附加回程和静止段，保留 reset、settle 两个阶段名 |
| fps、width、height、samples | 帧率、分辨率、Cycles 采样。样片固定机位，相同姿态复用渲染帧 |

## 质检与输出

mechanism_core.py 计算解析轨迹并检查输入。mechanism_scene.py 生成模型及驱动，在渲染前逐帧测量 Blender 世界坐标。mechanism.py 复核限位、角度、齿比、杆长、横向偏移、闭合与复位，生成 frames.mov、可选 labels.mov 及 qc.json。measured.csv 的 actual 字段来自场景，closure_mm 为连杆末端与滑块轴心距离。验收容差按字段分别为 0.0001 mm 或 0.0001°，仅代表数值一致性。

模型限定在平面单自由度、无偏置、半圈单调行程内。齿轮由齿比约束，未进行接触、齿隙、应力、摩擦或载荷计算。自动复位由时间线指令触发，未模拟弹簧或失电回位。支承和装饰几何仅供演示，尚未做整机干涉检查。
