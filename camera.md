# 01.2 ｜ 产品运镜预演

在含 scripts 的目录运行。需要 Python 3.9+、Blender（实测 5.3.1）、FFmpeg 与 FFprobe。macOS 的 --labels 还需要 Swift 和 AppKit。无 Swift 时省略该选项。

请先按 [资产说明](assets.md) 生成示例并运行导入。

```bash
python3 -B scripts/camera.py library-v01/grip-glb camera-demo/camera.json shots-v01 --labels
```

使用新目录。若渲染完成但合片中断，沿用原命令并追加 --finish-only，读取已有帧和输出目录中的配置，覆盖同名合片。自备资产先通过 assets.md 的 01.1 导入，再将第一个参数换成对应资产目录。输入必须为 01.1 的静态摄影棚场景，使用其中的资产摘要、尺寸和根节点。摄影机按最大边比例定位。预设按横向把手调校，其他模型应重新审片。渲染在本地 CPU 执行，PNG 序列和无损 MOV 较大。

## 修改拍摄计划

camera.json 的 shots 决定镜头顺序，可只保留一种。frames 为每镜帧数，fps 为帧率，samples 为 Cycles 采样数。16:9 示例每镜 18 帧、12 fps。需要更流畅时把 fps 改成 24，frames 同步改成 36 保持时长。调整轨迹可编辑 camera.blend 或 scripts/camera_scene.py 的 pose 函数。每镜独立，使用硬切。CSV 的帧号从 1 开始，位置、目标和对焦距离用米，镜头焦距用毫米，画框坐标归一化。dof 为 0 时 focus_m 仅记录目标距离，标签用横线。

| 预设 | 实现与验收 |
|---|---|
| dolly_in / dolly_out | 固定焦距沿目标视线推近或拉远 |
| orbit | 约 88° 水平弧线，观察侧面与端部 |
| truck / pedestal | 横移或升降，镜头同时调整朝向以保留主体 |
| crane | 从斜侧低位上升并靠近俯拍角度 |
| tracking | 带动资产根节点平移，摄影机一同移动并改变相对角度 |
| fpv | 沿斜线快速接近局部，模拟俯冲，不含完整飞行物理 |
| macro | 沿把手右侧指示条移动，78 mm、f/11 |
| rack_focus | 保持机位，55 mm、f/1.8，改变对焦距离 |
| dolly_zoom | 相机后移同步增加焦距，保持目标平面放大率，观察深度变化 |
| bezier | 四个控制点定义三次空间曲线，时间缓入缓出 |

## 验收

camera.py 负责资产校验、启动后台进程和合片，camera_scene.py 将运动逐帧写成 Blender 关键帧，captions.swift 生成独立参数条。frames.mov 是干净画面，labels.mov 为可选对比版。camera.blend 内有时间线标记。inspection.json 用各网格包围盒估计可能超框的帧，包含保守误报。qc.json 记录合片计帧和完整解码结果。自动校验包含变焦补偿比例、焦点变化和每帧镜头编号。重点查看微距、俯冲、拉焦的首中尾帧，人工判断裁切、虚焦和运动速度。近景只针对样件位置，其他产品需调整目标点。
