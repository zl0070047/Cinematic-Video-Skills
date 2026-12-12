---
name: sound-design
description: 视频制作中的声音设计。需要根据旁白、音乐、事件帧制作或核验 mix.wav 时使用。
---
# 声音设计

读取项目中的旁白、音乐、事件帧。按事件帧同步音效，对白期间压低音乐。导出全长 48 kHz 混音。将成果保存到项目内的 `mix.wav`。逐镜成果用实际镜号替换 ID 或置于 shots/镜号/ 下。已有成果修改前另存版本。

复核时，耳听对白、爆音、切点和末尾余音。记录镜号、证据路径、结论与待修项。工具或素材不足时标记阻塞，区分计划和已生成文件。

随套件使用时，在套件根目录运行 `python3 scripts/run.py plan 项目目录`，读取 build/jobs/sound-design.json。仅处理适用镜头。若还没有镜头表，先按 example/project.json 建立分镜或只完成当前上游任务。

## 连续画面复核

保留原声、合成音景与旁白来源，检查切镜音场、声画起止和最终导出时长。 需要实拍感、形变复测或案例复用时，按[动态验收规范](../blender-automation/references/temporal-review.md)执行。
