# 01.1 ｜ 三维资产导入与交接

逐镜或逐件识别主体。写实人物（含未标风格的人物、头部、手及旧模返修）先读[写实人物流程](human.md)，以标准人体基础网格重建解剖，逐阶段双人看图验收。Tripo 人物仅供参考。明确风格化人物、动物和植物沿用[Tripo 流程](tripo.md)。

写实人物进入 base 阶段前读取[标准人体基础网格流程](base-mesh.md)。保留导入基线，核对比例与拓扑，双评通过后执行 freeze，再送审解剖白模。

在包含 scripts 的目录使用 Python 3.9+ 和 Blender 5.3.1（实测）。Blender 默认从 PATH 或 macOS 应用目录查找，可用 BLENDER_BIN 指定可执行文件。导入静态模型无需媒体工具。合片沿用 blender.md 中的 FFmpeg、FFprobe 配置。

## 运行自测

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/fixtures.py -- assets-demo/source
python3 -B scripts/assets.py assets-demo/assets.json library-v01
python3 -B scripts/asset_motion.py library-v01/grip-glb assets-demo/motion.json motion-v01
```

先用 Blender 在新的 assets-demo/source 中生成测试模型，已有源文件时跳过该步骤。macOS 可用 /Applications/Blender.app/Contents/MacOS/Blender 代替 blender。两个输出目录须尚未创建。第一条 Python 命令将五份模型分别导入全新场景，输出目录内的 catalog.json 为索引。第二条检查工程 SHA-256，将实际根节点名、资产 ID 和工程路径写入一份新的项目配置，调用接口 01 生成 24 帧无声往返演示。检查 motion-v01/build/report.json 的 mode 和 status。只对静态资产整体平移，行程太大时需检查构图。原始资产不被修改。

## 自备模型

把清单和源文件放在自己的项目中。路径相对于清单目录。使用可信来源，保留 glTF 的 BIN、纹理和 OBJ 的 MTL 等相对目录。清单路径检查不隔离模型内部引用。GLB 可作为 Tripo 导出的首选测试格式。示例仅覆盖 Blender 导出的样件。

```json
{"assets":[
  {"id":"body-v01","file":"source/body.glb","rotation_deg":[0,0,0],"view":[0.35,-0.75,1]},
  {"id":"part-v02","file":"source/part.stl","unit_scale":0.001}
]}
```

id 使用英文字母、数字、下划线或短横线，忽略大小写后需唯一。rotation_deg 是导入后的 XYZ 欧拉角。view 为相机相对中心的方向。unit_scale 默认 1，只有导入坐标仍按毫米计时才用 0.001。也可以单独设置 longest_m 指定旋转后包围盒最长边的米数。二者互斥。包围盒取各网格对象局部包围盒变换后的并集，未按实体曲面做精密测量。

## 输出与验收

| 路径 | 用途 |
|---|---|
| catalog.json | 按 ID 记录 PASS 或 FAIL、尺寸、网格、三角面、材质、告警与摘要 |
| ID.log | 独立 Blender 进程日志 |
| ID/request.json | 本次参数及默认值 |
| ID/source.blend | 居中模型、运动父级、正交相机与灯光 |
| ID/preview.png | 640×360 视觉抽查图 |
| ID/asset.json | 单件记录，source_sha256 仅覆盖主文件，blend_sha256 覆盖生成工程 |

scripts/assets.py 校验清单、隔离导入失败并写索引。scripts/import_scene.py 调用 Blender 原生导入器，打包已加载的文件纹理，保留层级并创建运动父级。scripts/asset_motion.py 负责单件交接。scripts/fixtures.py 用于从 01 示例工程导出五份测试数据，依赖 Carrier 节点，日常使用无需运行。

查看 catalog.json 的 warnings。若全部网格都没有材质则补中性材质。文件型贴图已注册但文件缺失会报错，导入器忽略的外部引用仍需目视检查。核对真实尺寸、正面方向、法线、贴图、部件数量和取景。材质名称和三角面数相同无法保证外观完全相同。仅测试静态样件，未验证蒙皮、骨骼动作、复杂着色网络或原生 CAD。目录已存在或 ID 重复时停止。单件失败继续处理其他资产，整批退出码为 1。
