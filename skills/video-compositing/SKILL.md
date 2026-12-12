---
name: video-compositing
description: 视频制作中的分层合成。需要根据底片、遮罩、图形制作或核验 comp.mov 时使用。
---
# 分层合成

读取项目中的底片、遮罩、图形。按底片、特效、文字顺序合成。固定色彩空间与透明度解释，保留无字版。将成果保存到项目内的 `comp.mov`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，检查黑边、跟踪滑动及帧数。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/video-compositing.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

用相同机位和时间码补渲，核对补片覆盖范围、软边及阴影。新全幅采用新目录，防止旧补片被重复叠加。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
