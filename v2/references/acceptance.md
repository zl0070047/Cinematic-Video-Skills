# 工程、商业视觉与最终验收

同一成片出现两张通过票，仍可能缺零件、局部破面或声音不同步。两人核对同一版本，分别使用不同的证据和方法。负责人独立复核。任何适用项目未验证均为 HOLD。

## 准备依据

product、mechanism 和 mixed 镜头默认按产品审查。正式 environment 镜头必须声明 contains_product，含产品时为 true。不要通过修改分类、改成预演或挪到背景来规避。产品镜头在 project.json 中指定 cad 和 motion_reference，分别指向项目内原始 CAD 装配和运动依据。保留源装配的外链零件、BOM、约束说明等文件，在 dependencies 中逐个列出。记录原始版本和来源。不能读取原件、无法判断装配是否齐全或没有运动依据时停止，不能拿效果图替代。

hard 是镜头内从零计的难帧偏移。risk_frames 填入额外高风险偏移，例如接触瞬间、行程极限或高光扫过曲面的帧。动态样段未覆盖风险时补做对应的短段。最终成片按剪辑顺序换算全片帧号，对每个产品镜头的 hard 及全部 risk_frames 取图。

| 责任人 | 实际查看的材料 | 必须写下的证据 |
| --- | --- | --- |
| A 工程 | 原始 CAD、装配清单、运动动画和受审画面。先按零件与装配关系核对，再慢放并原速复看 | 在 results 的对应镜头写明零件或装配编号、对照版本、起止与极限帧、约束和接触判断。检查漏件、穿模、悬空、装配、运动约束。缺源材料不能签字 |
| B 商业视觉 | 先看完整画面和原速运动，再检查每镜的原尺寸分区，最后回到整帧检查分区边界与相邻切点 | 按镜号、画面区域和时刻记录材质、反射、曲面、轮廓、破面、连续性与字幕信息。指出具体可见特征。缩略图和拼图只作导航 |
| 最终负责人 | 独立从头到尾以 1 倍速在原交付文件上看画面并听声音。随后逐镜核对工程依据和视觉区域，重看历史退回位置 | 每镜写清复核了哪一处工程与画面风险。核实字幕、声画同步、漏音、切点、首尾和问题闭环。两票通过后仍有权退回 |

## 实际操作

从 v2 目录运行。几何阶段适用于纯三维检查，核查四视角结构。难帧、运动短段、最终成片分别使用 still、motion、final。每阶段只收自己的材料。批量输出完成后先 assemble 再发起 final。

```sh
python3 -B scripts/reviews.py prepare film final
# 两人分别完成 A.json、B.json 后执行
python3 -B scripts/reviews.py merge film final
# 负责人独立复核并填写 reviews/final.json 后执行
python3 -B scripts/pipeline.py release film
```

prepare 给出本地目录。分别提供 A.json 和 B.json 及各自列出的材料，隐藏对方意见。request.files 和 assignment 中的相对路径都以项目根为起点。仅分配所需文件。原始 CAD 不随公开安装包发布。脚本不自动发送材料或召集评审。

两人保留 slot、assignment 和 request。分别填写 reviewer、evidence、native、full_speed、verdict 和 blockers。逐镜填写 results 中的 checks 和 observation。检查通过的单项填 true。无把握时保留 null 或 PENDING，不得默认通过。退回使用 REJECT 并填写具体 blockers。动态短段及最终成片还要完整原速观看，确认后填写 full_speed。

### B 的分区图

仍帧取自对应 PNG，动态短段和最终成片直接从受审 MOV 解码。每个取帧点无缩放分成左上 TL、右上 TR、左下 BL 和右下 BR 四个 PNG。rect 按左上角横坐标、纵坐标、宽、高记录原图像素。文件位于清单旁的 native/镜号/帧号/。静图帧号为 0，短段相对片段，最终成片相对全片。

每个区域先按图像像素与显示像素 1:1 查看，再放大检查。逐区填写 native_1to1、实际 zoom_percent（须大于 100）、具体 observation 与 passed。四区都要查，不能用完整画面缩略图、整张拼图或单个最优局部代替。示例记录可写成“第 15 帧右上，镀铬条高光跨过分型线时连续，200% 下无缺口”。这只是表达格式，实际判断必须来自原图。四区是一帧的空间覆盖，不能替代运动检查。

### 负责人如何签字

merge 仅汇总两份意见并记录原件哈希。中间阶段负责人复核后才设置 owner_pass。最终阶段还要在 reviews/final.json 的 owner 填入独立姓名、实际审看的文件 SHA-256、观看帧数 frames_viewed、播放速度 speed、全片观察 observation 和 shots 中的每镜复核结果。姓名不能与 A 或 B 相同。file_sha256 可用 shasum -a 256 或 Get-FileHash 核对 runs/final/review.mov。全片帧数等于所有镜头 frames 之和。工程、视觉、完整画面、字幕信息和问题关闭均要确认。

有混音时，只有听完整片并确认同步才能填写 HEARD_AND_SYNCED。只有需求明确约定无声、项目起初即声明 intentional_silence 为 true 且实际无音轨时，才可填写 SILENCE_VERIFIED。漏音必须退回。完成以上检查后再将 owner_pass 改为 true 并执行 release。文件变化或重新编码后必须对实际交付文件重新验收。

## 升级影响

旧手工汇总、旧版 token 和双人同表不能直接放行。保留旧记录，按新流程重新提交。不复用旧结论。系统核验文件、内容哈希、角色、覆盖范围与记录一致性，无法证明一个人真的观看过视频、理解了 CAD 或使用真实身份。负责人须查看原始材料与观察记录，不能代填。

## 带分镜的项目

按[分镜与飞行预演](story.md)复查新增任务。A 查载体、变体、就位状态及真实路径净空。B 查主体动作与结果可读性、POV 遮挡、FPV 地平线和穿越节奏。负责人原速确认进出方向与体验是否连贯。静态代理检查不能代替真实场景审查。
