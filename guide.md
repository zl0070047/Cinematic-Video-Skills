# 自动化视频制作｜17 个 Skills 执行手册

先执行[目标验收与止损](quality.md)。纯三维合规与用户指定的视觉目标须同时满足。用户否决、任一评审退回、证据不足或负责人判断未达标时暂停放行，回退并复测。正式视频先验难帧，再验动态短段，批量生产和交付前分别执行 quality_gate.py batch 与 release。技术 PASS 不代表成片通过。

逐镜或逐件识别主体。写实人物（含未标风格的人物、头部、手及旧模返修）先读[写实人物流程](human.md)，以标准人体基础网格重建解剖，逐阶段双人看图验收。Tripo 人物仅供参考。明确风格化人物、动物和植物沿用[Tripo 流程](tripo.md)。

适用范围为分镜管理、分工、预渲染素材拼接和审片。套件可在解压目录运行，不依赖全局安装。17 份 SKILL.md 是给执行者或编码助手的工作指令。Python 自动生成任务卡、检查文件和合片，未接入 Blender、Remotion、生成模型或配音服务的 API。生成任务卡不代表完成创作。

## 01.5.2 连续画面验收

沿用 17 个工种和已有接口。读取 [动态验收规范](skills/blender-automation/references/temporal-review.md)，按 [样例配置](example/ark-motion.json) 修改镜头边界与局部窗口。执行 `python3 scripts/motion_check.py 成片.mp4 窗口.json 新输出目录`。保留报告、局部原尺寸截图、旧版和新版本的 CSV，再记录原速复核及独立意见。该工具只读影片，不会修片。通用脚本 run.py 仍负责分工和技术验收，具体 Blender 工作由独立脚本与工程完成。

## 01.5.3 纯 3D 建模硬验收（禁 2.5D 投影）

用户要求纯 3D 建模或自由绕飞时，读取 [纯 3D 建模硬验收规范](skills/blender-automation/references/pure-3d-gate.md)。先执行 `python3 -B scripts/pure3d_check.py 场景.blend 输出目录 --clay`，核验 `.blend` 内无 `TexImage -> Emission` 2.5D 投影作弊、具备真实光源/HDRI 与物理 BSDF 材质，并生成 4 视角白模图（`00_front` / `01_left55` / `02_right55` / `03_top35`）先过几何评审，再进入 PBR 材质与最终渲染。

## 先跑一次

在解压后的套件根目录打开终端。计划阶段只需 Python 3.9 或以上。媒体阶段需能在 PATH 找到 ffmpeg 和 ffprobe，样例还需 lavfi、PNG 和 PCM 支持。若本机已安装 VideoFusion 且命令行未找到这两个程序，可在当前终端先执行 `export PATH="/Applications/VideoFusion-macOS.app/Contents/Resources:$PATH"`。

```bash
python3 -B scripts/demo.py test-run
```

使用尚不存在的目录。结尾出现 DEMO PASS 表示正向流程和五个故障测试结果均符合预期。中间五条 FAIL 是主动注入的错误。打开 test-run/build/review.mov 会看到深蓝、橙、深蓝三段色块和低音量测试音，分别代表待机、展开、复位。此片仅验证流水线。测试规格为 320×180、24 fps、72 帧。

## 目录与责任边界

| 路径 | 谁写入 | 谁使用 |
|---|---|---|
| skills/技能名/SKILL.md | 流程维护者 | 执行者按镜头选择，保留整个套件以调用公共脚本 |
| skills.json | 流程维护者 | run.py 读取职责、产物、验收标准 |
| example/project.json | 分镜示例 | 复制为每个项目的 project.json |
| scripts/run.py | 流程维护者 | plan、check、render 共用的命令入口 |
| scripts/demo.py | 流程维护者 | 生成测试媒体，在临时目录注入错误 |
| 项目/brief.md、look.md、identity.md | 导演与美术 | 制作时引用，脚本不核验正文 |
| 项目/shots/S06/ | 对应制作人 | 保存参考帧、工程、生成记录、版本与中间输出 |
| 项目/media/S06.mov | 合成或调色 | 每镜一条定版无声视频，按镜号精确匹配 |
| 项目/mix.wav | 声音制作 | 可选的全片混音 |
| 项目/build/timeline.json、jobs/ | plan | 每镜帧段、每项技能的 assigned 数组 |
| 项目/build/report.json | 最近一次命令 | 查看 mode、status、故障与成功合片的 SHA-256 |
| 项目/build/review.mov | render | 审片用母版，保留最近一次成功版本 |
| 项目/review.md | 审片人 | 记录审片版本、证据和返工结果 |

## 拿真实项目运行

```bash
mkdir handle-v01 && mkdir handle-v01/media handle-v01/shots
cp example/project.json handle-v01/project.json
cp review-template.md handle-v01/review.md
python3 scripts/run.py plan handle-v01
```

先根据原稿确定 order 和 total，再填 shots。order 是独立核对基准，修改分镜时不要用 shots 自动反写。所有镜号以 S 开头，如 S06 或 SC13。fps 是正整数，width、height 为交付像素，total 为总帧数。全片只用一种固定帧率。mix 填 mix.wav 或 null。每镜 id 唯一，frames 为正整数，action 写动作，subject 写主体及参考版本，end 写可见的结束状态，skills 选择矩阵里的英文名。全片任务可在各相关镜头重复登记。示例只指派三种技能，其余卡片的 assigned 为空，按需启用。生成时间线使用左闭右开区间，S07 的 [24,48) 对应第 24 至 47 帧。

示范调用语句可直接交给编码助手使用。

> 在套件根目录读取 skills/cinematic-camera/SKILL.md 和 handle-v01/build/jobs/cinematic-camera.json。只处理 assigned 中的镜头。按 timeline.json 给出逐镜相机关键帧，保存到各镜头目录的 camera.csv。缺少模型尺度时注明假设，输出核对结果。

按下表执行制作。可绕过不需要的环节。模型镜头可选 Blender，UI 可选 Remotion，粒子可选 Three.js。每条分支在合成后交付统一编码的 MOV。跨镜转场在源工程内做完，裁回规定帧数。混音用 48 kHz WAV，起点与第零帧对齐。

| Skill | 输入 | 输出 | 操作 | 人工验收 |
|---|---|---|---|---|
| 创意导演 `creative-director` | 需求、受众、依据 | `brief.md` | 提炼一个主张，按观众疑问安排证据和收尾。每项卖点注明来源，假设单列 | 删除无依据的性能数字，核对结尾行动 |
| 电影分镜 `cinematic-storyboard` | brief.md、总帧数 | `project.json` | 先按脚本锁定 order，再逐镜填写动作、帧数和交接姿态。时间从第零帧累加 | 逐句对照原稿，重置和片尾分别核对 |
| 视觉美术 `visual-art-direction` | 分镜、品牌参考 | `look.md` | 写明主色、材质、光向、焦段与禁用元素。选一张基准帧记录路径 | 对照基准帧检查肤色、标识与背景 |
| 主体一致性 `character-consistency` | 人物四视图或产品图、look.md | `identity.md` | 登记每个主体的参考版本、服装、轮廓和允许变化。跨镜复用同一参考 | 并排检查脸型、手部、服饰或零件孔位 |
| 虚拟摄影 `cinematic-camera` | 分镜、场景尺度 | `camera.csv` | 逐镜记录帧号、位置、目标点、焦距和插值。先出低清预演 | 检查视轴、穿模和相邻镜头速度 |
| 三维渲染 `blender-automation` | 模型、camera.csv | `scene.blend` | 统一单位和原点，绑定机构，先检查首中尾，再验证难帧与原速短段，批量放行后才输出完整序列。保留相机与材质 | 检查轴心、运动极限和材质缺失 |
| 程序动画 `procedural-animation` | 分镜、路径、随机种子 | `motion.json` | 把粒子或路径进度写成帧号函数。记录种子、采样密度及每帧参数 | 重复计算首尾帧，确认无随机跳动 |
| 着色器特效 `shader-effects` | 几何体、帧进度 | `effect.glsl` | 将扫描位置、边缘宽度和颜色暴露为 uniform。用局部坐标绑定表面 | 检查首尾覆盖、闪烁和高光截断 |
| 数字孪生展示 `digital-twin` | 模型、零件编号、状态表 | `parts.csv` | 将零件编号映射到场景对象、透明度和高亮帧区间。单列示意效果 | 核对对象、运动方向、遮挡和真实结构 |
| 生成镜头指导 `ai-video-direction` | 参考帧、主体规范、运镜 | `prompt.md` | 分开描述主体动作、相机动作、场景和终帧。记录参考版本、生成设置与选中素材 | 逐帧排查中途变形、方向逆转及文字漂移 |
| 数据可视化 `data-visualization` | 原始数据与单位 | `series.json` | 保留来源、单位、坐标范围和采样点。标记插值及模拟值 | 回查原始最大值、最小值及末值 |
| 动态图形 `motion-graphics` | 文案、series.json、分镜 | `overlay.svg` | 文字单独排版，按帧登记出现与消失。技术标注绑定对应部件 | 按交付尺寸检查错字、遮挡和停留时间 |
| 镜头衔接 `seamless-transition` | 前镜尾帧、后镜首帧 | `cuts.csv` | 逐切点记录主体中心、速度、遮罩与持续帧。将效果烘焙进镜头内部 | 逐帧检查切点前后各六帧，防止重帧 |
| 分层合成 `video-compositing` | 底片、遮罩、图形 | `comp.mov` | 按底片、特效、文字顺序合成。固定色彩空间与透明度解释，保留无字版 | 检查黑边、跟踪滑动及帧数 |
| 调色 `color-grading` | comp.mov、look.md | `media/ID.mov` | 统一输入转换，先平衡曝光再匹配相邻镜头。输出同规格无声镜头 | 对比示波器、品牌色与暗部细节 |
| 声音设计 `sound-design` | 旁白、音乐、事件帧 | `mix.wav` | 按事件帧同步音效，对白期间压低音乐。导出全长 48 kHz 混音 | 耳听对白、爆音、切点和末尾余音 |
| 渲染验收 `render-and-qc` | 镜头表、无声镜头、可选混音 | `build/review.mov` | 执行计划、媒体预检、拼接和解码检查。将预览交给审片人，保留报告 | 核对原稿、末帧、音画同步及所有未决问题 |

## 从检查到交付

```bash
python3 scripts/run.py check handle-v01
python3 scripts/run.py render handle-v01
```

**计划检查**核对清单顺序、镜号唯一性、总帧数、必填描述、技能名。plan 会重建任务卡，制作笔记另存。若原稿和清单一起漏写结局，程序无法发现，必须回查原稿。

**素材检查**逐镜解码计帧，核对画幅、平均帧率、时长、轨道、编码、像素格式、时间基、profile 和色彩空间标记。用相同预设输出恒定帧率素材。混音长度误差不超过一帧。平均帧率校验不能保证逐帧间隔恒定。

**合片检查**先重复上述检查，按 order 拼接并直接复制视频流，混音转 PCM。核验轨道、总帧数和时长，完整解码通过后才更新 review.mov。任何失败返回非零退出码，修复首个报错后重跑。失败时旧版可能仍在，禁止把旧版当作本次成果。保存每版 report.json，避免下一条命令覆盖。

**内容审片**用 review-template.md 对照原稿和参考图逐镜审查。首、中、尾帧用于比对主体，切点前后各六帧检查跳切，全速播放检查节奏与声音。镜头装错文件、人物漂移、关节穿模、字幕错误、黑帧和音频失真均需另查。返工后检查该镜及前后相邻镜头。最终交付需同时保留技术结果和人工结论。

如需平台 MP4，以下是额外导出示例，要求本机 FFmpeg 支持 libx264 和 AAC、宽高为偶数。当前验证只覆盖 MOV。转码后重新核对帧数、画幅、音画同步与色彩。

```bash
ffmpeg -n -i handle-v01/build/review.mov -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart handle-v01/delivery.mp4
ffprobe -v error -count_frames -show_streams handle-v01/delivery.mp4
```

单轴三维动画已有独立执行入口，详见 [Blender 接口](blender.md)。

模型导入与 01 接口联调见 [资产导入](assets.md)。

产品摄影机轨迹与实拍参数见 [运镜预演](camera.md)。

产品材质与灯光见 [01.3 执行手册](studio.md)。

齿轮、曲柄滑块及自动复位见 [01.4 执行手册](mechanism.md)。

01.4 机构的扫描与透明标注见 [01.5 说明](twin.md)。
