---
name: cinematic-video-skills
description: 电影级视频、商业广告 CG、实拍感、止损回退和成片放行。写实人物制作、数字人重建、标准人体基础网格、解剖白模、分阶段视觉验收与返修。用于 Blender 人物建模、绑定和视频制作，也支持 Tripo 动植物、分镜、合成、双人审片及三维检查。
---

# Cinematic Video Skills (v01.6.2)

**当前外发验收统一使用 [v2 分角色验收](v2/references/acceptance.md)。** A 对照 CAD 和运动，B 对每个产品镜头按原尺寸分区放大检查，负责人独立原速完整视听并逐镜复核。任何未验证项阻止外发。下方旧版记录仅作历史参考。

先执行[目标验收与止损](quality.md)。纯三维合规与用户指定的视觉目标须同时满足。用户否决、任一评审退回、证据不足或负责人判断未达标时暂停放行，回退并复测。正式视频先验难帧，再验动态短段，旧版批量检查仅用于历史项目诊断，外发使用 v2/scripts/pipeline.py release。技术 PASS 不代表成片通过。

Break a video project into assignable, reworkable, and re-testable shots using 17 modular skills, Blender Cycles, FFmpeg, and a dual independent QA loop.

## 人物与资产分流
逐镜或逐件识别主体。写实人物（含未标风格的人物、头部、手及旧模返修）先读[写实人物流程](human.md)，以标准人体基础网格重建解剖，逐阶段双人看图验收。Tripo 人物仅供参考。明确风格化人物、动物和植物沿用[Tripo 流程](tripo.md)。

写实人物进入 base 阶段前读取[标准人体基础网格流程](base-mesh.md)。保留导入基线，核对比例与拓扑，双评通过后执行 freeze，再送审解剖白模。

写实人物先执行 human.md。单件用 scripts/human_gate.py，分镜用 scripts/run.py plan 分流。未通过当前阶段时只修复该阶段或回退，禁止凭纯三维报告、面数或动作数据进入后续制作。

## Entry Protocol
Before executing any production or review task:
1. Read `AGENTS.md` for agent operating rules and boundaries.
2. Read `guide.md` for the end-to-end execution manual (storyboarding, per-shot task cards, and timeline management).
3. Inspect `skills.json` and load the specific skill(s) required from `skills/`.

## Production Stages & Reference Docs
- **Storyboarding & Delegation:** `guide.md` (outputs per-shot task cards and timelines)
- **Assets & Cinematography:** `blender.md`, `assets.md`, `camera.md` (scenes, previews, camera trajectories)
- **Lighting, Materials & Animation:** `studio.md`, `mechanism.md`, `twin.md` (frame-by-frame renders and motion logs)
- **Dual Independent Review & Rework:** `review-template.md` (problem frames, fix scope, and re-test verdict)
- **Pure-3D Anti-Projection Gate:** `skills/blender-automation/references/pure-3d-gate.md` (ban 2.5D camera-projection shortcuts, require 4-angle clay pass)

## Worked Examples
Pull reference patterns from the included demo directories before writing new scene or pipeline code:
- `example/project.json` — sample project definition
- `example/ark-motion.json` — sample motion/deformation inspection window config
- `assets-demo/`, `camera-demo/`, `mechanism-demo/`, `studio-demo/`, `twin-demo/` — stage-specific worked examples

## Quick Verification (3-Minute Smoke Test)
Requires Python 3.9+, `ffmpeg`, and `ffprobe` (no Blender or API keys needed):
```bash
python3 -B scripts/demo.py test-run
```
Expected result: `DEMO PASS` and a generated `test-run/build/review.mov` (3-second color-bar clip with test audio). The 5 `FAIL` lines during execution are intentional fault-injection checks (misordered, missing, and duplicate inputs).

## Local Deformation & Motion QA
Copy and adapt `example/ark-motion.json` to match your video resolution, shot boundaries, and target bounding boxes, then run:
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -B scripts/test_motion.py
python3 -B scripts/motion_check.py input.mp4 example/ark-motion.json review-new
```
Review the generated report, CSV, and full-resolution local crops. Real motion can produce high residuals and low scores do not guarantee realism—always pass identical, unannotated frames separately to two independent reviewers, preserve both verdicts, and re-test fixes on the same scope.

## Pure-3D Geometry & Anti-Projection Audit (v01.5.3)
When a task requires true 3D modeling or free camera orbit, run the `.blend` auditor before lighting or batch rendering to catch `TexImage -> Emission` 2.5D projection shortcuts and generate 4-angle clay geometry checks (`00_front`, `01_left55`, `02_right55`, `03_top35`):
```bash
python3 -B scripts/pure3d_check.py scene.blend pure3d-audit --clay
```
Only proceed to PBR shading and final rendering after `report.json` reports `PASS` and the 4-angle clay renders pass review.

## Operational Constraints
- Blender examples are tested against Blender 5.3.1 (Cycles).
- Selected annotation and contact-sheet tools require macOS (Swift / AppKit).
- Do not assume scripts will auto-call external generative video APIs, auto-spawn reviewers, or render an unsupervised full movie.
