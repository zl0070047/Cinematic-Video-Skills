# 01.3 ｜ 材质与灯光

从项目根目录运行。使用 01.1 导出的标准资产、Python 3.9+、Blender 5.3.1。输出必须是新目录。相机预演还需 FFmpeg 与 FFprobe。请在外接盘上运行，避免同步大批中间帧。

请先按 [资产说明](assets.md) 生成示例并运行导入。

```bash
python3 -B scripts/studio.py library-v01/grip-glb studio-demo/look.json ../look-v02
swift scripts/looksheet.swift ../look-v02
python3 -B scripts/camera.py ../look-v02 studio-demo/motion.json ../orbit-v02
```

第二行是可选的 macOS 对照图，依赖 Swift 和 AppKit，按 16:9 设计。第三行是可选的 01.2 环绕。此套件已附完整样例结果，直接打开上层 renders/matrix.png 与 motion/frames.mov 即可。请勿在应用的同步文稿目录解压。

## 参数及边界

| look.json | 用法 |
|---|---|
| objects | 需要替换的网格名。该网格所有材质槽会合并为一个，原工程保留。示例仅选 Face |
| materials | 从 paint、piano、aluminium、chrome、carbon、matte 选取 |
| lights | 从 white、dark、blue、rim 选取。替换原场景灯光，按模型最长边设置灯距与功率 |
| hero | 材质、灯光组合，必须包含于上述两个数组。决定可编辑工程及下游默认资产 |
| paint_rgb | 线性 RGB，三个分量均为 0 至 1 |
| view | 从原点指向相机的方向，Z 向上，56 mm，按最长边设置相机距离 |
| width、height、samples | 图像尺寸与 Cycles 采样。示例为 800×450、12 次采样 |

仅渲染一张时将两个数组缩为单项并同步修改 hero。切换真正的灯光布置需更改配置重跑。材质节点保留于 source.blend。金属漆用有色金属底层、微小凹凸和透明清漆近似。拉丝铝使用单向噪声改变粗糙度和表面法线。碳纤维纹为交错波纹的程序化近似。纹理依据示例网格本地轴向与尺寸设计，换资产时核对缩放、朝向及地面接触。仅做外观预演，未校准实物色卡和光学参数。白棚为浅色摄影棚地面，无背景接缝。

## 校验

studio.py 检查来源工程 SHA-256、参数和输出图尺寸、材质绑定、重复文件。look_scene.py 在 Blender 中创建节点与环境，逐组合检查非目标网格材质槽是否变化。slots.json 记录每个网格的材质名，qc.json 保存输出哈希，asset.json 标记原工程和新工程摘要。自动检查不能代替实物对色或目视审片。查看高光是否遮盖纹理、饰条是否清楚、阴影是否浮空。01.2 边界检查已排除摄影棚地面。
