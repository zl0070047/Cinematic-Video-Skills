# 相机迁移与投影校验

镜头由导演依据叙事目的选择。先定观看位置与透视，再按主体占幅选焦距。相机测试要能看清决定性的接触面、手、缝隙与固定参照。换引擎时复现原相机，保留焦距不同的个别视图。对造型比较锁定机位和镜头，创意试镜另存。以下脚本只覆盖直线透视、水平适配、方形像素、整幅无裁切和米制源坐标。

## 读取两端

在获准访问的编辑器中用 runpy.run_path 打开本目录同级 scripts/camera_readback.py。函数只返回数据，按下面的约定将返回结果保存在本轮项目内。使用真实相机名，切换帧前确认当前阶段允许。每个时刻分别记录，不把一组静态机位等同于完整动画曲线。

1. Blender 调用 `blender(camera_names, points_m)`，points_m 是全局坐标的已知特征点，至少四个，尽量分布在两轴、边缘和不同景深。按机位将返回的 rig 和 anchors 各保存成一个 JSON 对象。记录 width、height、frame 和 settings。若画幅、比例、世界单位不符，先在副本核准换算。镜头有变形、歪斜、额外裁切、垂直适配或后期畸变时，需另做矩阵和实拍标定。
2. 常用变换为 Blender 米制 (X,Y,Z) 到 UE 厘米 (100X,−100Y,100Z)。方向只变换 Y 符号。这个约定取决于导入设置，先用左右不对称特征和轮心复核。用方向和上向重建旋转，核实相机组件世界空间，避免父级叠加。水平适配下有效高为传感器宽 × 输出高 ÷ 输出宽。镜头偏移的两轴都乘传感器宽得到毫米。UE 的 Filmback、焦距和传感器偏移分别设定，逐台读回。不要靠平移相机修正偏移。
3. UE 调用 `unreal_cameras({"源机位名":"唯一的 CineCameraActor 标签"})`，将返回对象存入 ue.json。若 Sequencer 使用临时生成的相机，先核对活跃切镜、取样时刻和实际组件。读取静态 Actor 不能证明 MRQ 最终用了该镜头。

## 检验与留证

```sh
python3 -B scripts/camera_match.py rig.json ue.json anchors.json --width 1920 --height 1080 --sensor 36
```

每个文件最外层均以机位名为键。rig 中每台相机含 eye、forward、up、shift、lens、hfov、vfov。UE 记录 eye、forward、up、right、film、offset、lens、hfov、vfov。anchors 中每项是 `[[x,y,z],[u,v]]`，像素原点为左上。水平和垂直视角分别为 2 × atan(对应成像尺寸 ÷ 两倍焦距)。脚本同时检查物理参数、朝向、投影和名称集合。

默认水平适配宽 36 mm，角度容差 0.01°、投影容差 1 像素。按实际测试约定指定 --sensor、--fov-tol 和 --px-tol。跨引擎比对时可将下列字段加入 project.json，按真实路径替换。preflight --profile project 和 context 会执行校验，三份证据进入上下文哈希。只做单引擎工作时无须此字段。

```json
{"camera_match":{"rig":"source/rig.json","ue":"checks/ue-cameras.json","anchors":"source/anchors.json","sensor":36,"fov_tol":0.01,"px_tol":1}}
```

PROJECTION_ONLY 只说明读回值和坐标投影吻合。另取真实输出，比较有已知尺寸的中心和边缘标靶、轮心、车标、顶线和分缝。记录原图、分辨率、测量方法和像素误差。若计算通过而输出偏移，追查切镜、宽高比约束、超扫描、画幅裁切、动态镜头和时序。没有测图时不得给出实测像素精度。

## 两端读回示例

仅在确认目标文件、作用域与路径后执行。下列函数不保存项目。两端的 reader_file 都指向本次确定的 scripts/camera_readback.py。将返回值的 rig 和 anchors 两项分别保存，UE 端直接保存返回的映射。若 MCP 宿主返回字符串，解析为 JSON 对象后再写入证据文件。

```python
import runpy
reader = runpy.run_path(reader_file)
reference = reader["blender"](camera_names, points_m)
```

```python
import runpy
reader = runpy.run_path(reader_file)
readback = reader["unreal_cameras"](name_to_actor_label)
```

每次重新导出或导入必须重新读取对应机位。将两个工程文件、网格、序列和地图列入项目输入。三份相机 JSON 只能证明记录生成时的结果，不能检测之后尚未保存的现场修改。
