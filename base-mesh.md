# 标准人体基础网格 · G02

先通过 [身份与参考阶段](human.md) 的 brief。此处只锁定可追溯、可拟合、可变形的中性网格。无须发白模的解剖塑造留给 clay。仅做选型或诊断时止于相应步骤，禁止预填通过。全程保留输入母版。

## 选型决策

把最近景别、目标动作极值、头部或全身范围、引擎与绑定要求写入 source.md。先查已有获准使用的模板。按同一需求比较可用候选，保留选择及淘汰理由。没有满足硬条件的来源就记录缺口，继续整理参考，不自动购买、上传角色数据或调用生成任务。

|使用要求|优先核验的候选|淘汰或回退条件|
|---|---|---|
|脸部特写、表情和口型|有眼口同心环、眼睑厚度、口腔内衬、颌颈连续的标准头颈模板|口鼻靠纹理表达、没有可闭合的眼口、极点集中在折痕|
|全身动作、手部特写、握持|中性 A/T 姿独立手指的全身模板，检查拇指对掌、指蹼、腕肘肩和足部|手指或道具融合，关节缺少弯曲余量，头身接缝不能匹配|
|沿用既有表情库或骨架|优先同一发布版本、相同细分级别与索引的自有母版。需要时比较 MetaHuman、Character Creator 等现有授权导出样本|缺失依赖，导出后形态键、骨架、顶点或权重不兼容|
|缺标准模板但有扫描或 Tripo|只用作体块、侧影与身份参考，手工重拓扑为独立中性模板后另立母版|原三角汤、焊死须发、衣物粘连，不得直接入库|

在 source.md 登记候选名称、作者或供应方、实际来源路径、原始发行版本、许可凭证位置、允许的项目用途与交付边界、复核人和日期。按项目核查是否涉及改造、商用、交付可编辑源文件和再分发。凭证不足时保留 HOLD。不得仅凭产品名称、价格、面数或软件默认导出宣称合格。不要把受限母版放进公开交付包。

## 隔离导入与母版保护

在项目 source/角色/资产版本/ 保留只读原件及外部依赖，记录主文件及纹理、BIN、MTL 等相对路径与各自 SHA-256。import.json 只对主文件及导入快照计算摘要。按来源检查 LOD、绑定姿态、单位和轴向。优先可保留原始拓扑的原生文件。交换格式先验证往返是否改变拆点、三角化、骨架、UV 和形态键。与原件不符时回源重导。

从套件根目录执行以下命令。用本机 Blender 可执行文件和实际路径替换变量。以 --disable-autoexec 打开可信来源。通用资产预览的最长边缩放、居中和额外父级不适用于人体母版。

```sh
P=/path/to/project
B=/Applications/Blender.app/Contents/MacOS/Blender
D="$P/humans/official/base"
python3 -B scripts/human_gate.py init "$P" official
python3 -B scripts/human_gate.py check "$P" official brief
"$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/base_mesh.py -- import "$D" "$P/source/official/v001/body.blend"
cp -n "$D/base.template.json" "$D/base.json"
cp -n "$D/imported.blend" "$D/base.blend"
```

逐条检查退出状态，失败即先排查。导入支持 BLEND、OBJ、FBX、GLB、glTF。保留 imported.blend 和 import.json 不动，只编辑 base.blend。检查名称、数量、层级、父子关系、缺失贴图、骨架 Rest Pose、变换、UV、形态键、顶点组和权重。对链接资产先在授权副本中本地化。记录原轴向、单位换算、角色朝向、原点和脚底基准。约定场景以米计、Z 向上、正脸朝 −Y、左右按角色自身。源文件另有要求则保留母版，连同骨架和部件在工作副本一起校正。禁止盲目应用变换或自动合并顶点。

## 比例拟合

填写 base.json，由模板复制。asset 和 source_version 标识来源，revision 标识角色工作版。填写 rights_evidence、selection、orientation、changes 和 visual_checks，核实授权后才将 rights_confirmed 设为 true。meshes 只保留所有参与变形的皮肤笼网格，按实际对象名填写。记下排除眼球、牙齿、衣服和辅助网格的理由。明示预计开口边数 boundary_edges，非零需在 reason 写明部位和用途，禁止照抄异常检测值。

先校对同姿态正、侧面参考及透视，区分测量、设计设定和视觉推估。没有绝对尺度时记录角色设定及其依据，不用通用身材比例代替人物身份。锁定头顶、颏下、左右颧点、肩峰、足底、腕横纹和中指尖对应的笼网格顶点。只测中性基础几何。姿态、形态键值、细分和修改器结果不计入该测量。若造型仅存在于驱动或形态键，另制同拓扑中性测量副本并复核兼容性，禁止破坏原绑定。

|字段|参考点与测量方式|
|---|---|
|head_height|颅顶至颏下，Z 差，不计发冠|
|face_width|左右颧点，X 差，不含耳朵|
|stature|头顶至足底，Z 差，赤足站立|
|shoulder_width|左右肩峰，X 差，不计衣甲|
|hand_length|腕横纹中点至中指尖，手指伸直时空间距离|

颧宽和颅宽分开记录。要改颅宽时新增 cranial_width，取左右颅侧最宽处的 X 差，不能用 face_width 替代。head 范围仅保留前两项也可。full 需全部五项。按镜头补充眼距、鼻底至颏、肩肘腕、腿长或左右手。a 和 b 分别填对象名与从零开始的顶点索引，axis 支持 X、Y、Z 或 distance。target_mm、tolerance_mm 使用毫米，basis 写明参考版本、标志点、容差来源。以下仅演示字段，禁止套用数值。

```json
{"head_height":{"a":["Body",123],"b":["Body",456],"axis":"Z","target_mm":230,"tolerance_mm":3,"basis":"角色设定图第2版，颅顶至颏下，容差来自标点误差"}}
```

先消除单位错误，以目标身高除以实测身高得到整体倍率，头部任务用头高。统一缩放相关对象，复测后再调骨性标志、胸廓骨盆、四肢和软组织。保持索引，用编辑笼、比例编辑或经验证的同拓扑形变。勿逐轴拉伸整头或强制镜像自然不对称。复查骨骼枢轴、键形和手指活动。输出 proportions.png，按统一视角叠合参考与调整前后轮廓，展示实际偏差。

## 拓扑与变形复核

保存工作副本后执行，未保存的界面改动不计。检查失败保留 topology.json，移入独立试验轮次目录再复测。更改 base.json 或任一底模文件须重新审计。

```sh
"$B" -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/base_mesh.py -- audit "$D"
python3 -B scripts/human_gate.py packet "$P" official base
```

自动比较导入和拟合的世界空间尺寸、顶点数与有序面索引摘要、UV 层名、形态键名、骨架名及开口数量。退回意外拓扑变化、负或奇异变换、松散元素、重复面、零面积面、非流形连接、相邻面绕序冲突和比例超差。统计四边面、三角面和多边面，不能以单一占比判定质量。

人工逐区检查正背、左右侧和关节线框、眼口闭环、鼻翼口角、耳颈接缝、手指根部、肩髋及膝肘布线。检查重叠顶点、自交、全局内翻、UV 拉伸、极点、硬边、权重和骨骼层级。摘要相同不保证语义索引或 UV 坐标完全相同。用临时形变或原有测试骨架试闭眼、张嘴、屈肘、抬肩、握拳及对掌，观察折痕与体积。无相关部位记录不适用。将观察结果写入 visual_checks 和 source.md，远景整体线框存 wire.png，眼口与关节局部对照存 topology.png。先完成记录再审计。结构缺陷回到母版修复或重新选型，重拓扑另设母版，重建索引映射、UV、键形与权重，禁止沿用旧绑定通过记录。

## 发布、返修与回滚

按 [双人独立验收](human.md) 提交同一摘要，审阅者分别核对标志点与身份、拓扑与变形。都要看实际图。任一未通过仅归档试验，不冻结。双评通过后执行下列命令。

```sh
python3 -B scripts/human_gate.py check "$P" official base
python3 -B scripts/human_gate.py freeze "$P" official base
```

首版使用 v001，parent 和 parent_sha256 为 null。freeze 复制证据与两份评语至角色目录 history/v001/base，核对副本摘要并输出 base.blend 的 SHA-256。归档目录不得覆盖。进入 clay 前会逐文件比对当前底模和快照。不能把文件名改成旧版本来绕过复核。

返修时保留已冻结版本，把活动目录移至独立工作备份，再建空 base 目录。沿用母版可复制上版 imported.blend、import.json、base.blend、base.json 和 source.md，换母版则重新导入。revision 使用未占用的递增编号，如 v002，parent 指向起点 v001，parent_sha256 填起点 base.blend 的摘要。在 changes 记录责任人、日期、调整原因、受影响镜头及复测项。重新出图、审计、双评和冻结，旧下游摘要自动失效。回滚时从目标快照开新版本，保留被替换版的历史，不复制通过结论。旧项目缺基线时回源补建，无法恢复则 HOLD。

冻结后从已核对的 base.blend 另存 clay/head.blend，只留待评头颈及必要眼球占位，避免其他隐藏几何改变白模取景。不得在归档上编辑。按 human.md 重做四视角审计、平视与局部对照及双评。
