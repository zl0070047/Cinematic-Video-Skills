---
name: cinematic-video-skills
description: Tripo-first 3D modeling for people, animals and plants (人物、动物、植物) and 17 modular skills for AI-assisted local video production with Blender Cycles, FFmpeg assembly, dual independent shot review, local deformation detection, and pure-3D clay gate auditing.
---

# Cinematic Video Skills (v01.5.4)

Break a video project into assignable, reworkable, and re-testable shots using 17 modular skills, Blender Cycles, FFmpeg, and a dual independent QA loop.

## Tripo first
新建或重建人物、动物、植物三维模型时，先读[Tripo 建模流程](tripo.md)，逐个主体先用 Tripo 生成，再导入 Blender。无法生成时记录阻塞，禁止擅自改用代码捏制主体。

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
