---
name: data-visualization
description: 视频制作中的数据可视化。需要根据原始数据与单位制作或核验 series.json 时使用。
---
# 数据可视化

读取项目中的原始数据与单位。保留来源、单位、坐标范围和采样点。标记插值及模拟值。将成果保存到项目内的 `series.json`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，回查原始最大值、最小值及末值。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/data-visualization.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

相同帧段、采样窗口与单位下比较。保留峰值、缺测和复核口径。不把像素残差写成真实度百分比。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
