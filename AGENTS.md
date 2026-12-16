# 视频制作项目

**当前外发验收统一使用 [v2 分角色验收](v2/references/acceptance.md)。** A 对照 CAD 和运动，B 对每个产品镜头按原尺寸分区放大检查，负责人独立原速完整视听并逐镜复核。任何未验证项阻止外发。下方旧版记录仅作历史参考。

先执行[目标验收与止损](quality.md)。纯三维合规与用户指定的视觉目标须同时满足。用户否决、任一评审退回、证据不足或负责人判断未达标时暂停放行，回退并复测。正式视频先验难帧，再验动态短段，旧版批量检查仅用于历史项目诊断，外发使用 v2/scripts/pipeline.py release。技术 PASS 不代表成片通过。

逐镜或逐件识别主体。写实人物（含未标风格的人物、头部、手及旧模返修）先读[写实人物流程](human.md)，以标准人体基础网格重建解剖，逐阶段双人看图验收。Tripo 人物仅供参考。明确风格化人物、动物和植物沿用[Tripo 流程](tripo.md)。

涉及 Blender 场景创作、设计、渲染或预告片时，先读 skills/blender-automation/SKILL.md 与 skills/blender-automation/references/realism.md。只更新规则时不启动渲染。套件示例分辨率与帧率仅供预演，不能用于替代正式交付。

涉及视频连续性、液化、实拍感盲评、视频案例文章或修复时，读取 skills/blender-automation/references/temporal-review.md。把用户指出的每处缺陷写入下一轮复测窗口。原速审片、原尺寸检查与技术验收分开记录。项目迭代使用指定的新目录，沿用之前的分接口开发顺序与已确认设置。

案例文章按当前指定的作者身份、受众和主题写作。不要从无关的职业背景推断作者身份或引入跨行业案例。双人评审需留存各轮修改及复核结果，区分抽样结论和整片结论。

用户明确要求纯 3D 建模或自由绕飞时，先读 skills/blender-automation/references/pure-3d-gate.md。严禁用 2D 相机投影图或主体纯 Emission 自发光冒充三维建模与光照；正式渲染前须先运行 scripts/pure3d_check.py --clay 通过结构审计与 4 视角白模评审。
