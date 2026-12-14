# 视频制作项目

新建或重建人物、动物、植物三维模型时，先读[Tripo 建模流程](tripo.md)，逐个主体先用 Tripo 生成，再导入 Blender。无法生成时记录阻塞，禁止擅自改用代码捏制主体。

涉及 Blender 场景创作、设计、渲染或预告片时，先读 skills/blender-automation/SKILL.md 与 skills/blender-automation/references/realism.md。只更新规则时不启动渲染。套件示例分辨率与帧率仅供预演，不能用于替代正式交付。

涉及视频连续性、液化、实拍感盲评、视频案例文章或修复时，读取 skills/blender-automation/references/temporal-review.md。把用户指出的每处缺陷写入下一轮复测窗口。原速审片、原尺寸检查与技术验收分开记录。项目迭代使用指定的新目录，沿用之前的分接口开发顺序与已确认设置。

案例文章按当前指定的作者身份、受众和主题写作。不要从无关的职业背景推断作者身份或引入跨行业案例。双人评审需留存各轮修改及复核结果，区分抽样结论和整片结论。

用户明确要求纯 3D 建模或自由绕飞时，先读 skills/blender-automation/references/pure-3d-gate.md。严禁用 2D 相机投影图或主体纯 Emission 自发光冒充三维建模与光照；正式渲染前须先运行 scripts/pure3d_check.py --clay 通过结构审计与 4 视角白模评审。
