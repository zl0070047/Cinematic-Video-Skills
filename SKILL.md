---
name: cinematic-video-skills
description: 17 modular skills for AI-assisted local video production with Blender Cycles, FFmpeg assembly, dual independent shot review, and local deformation detection.
---

# Cinematic Video Skills (v01.5.2)

Break a video project into assignable, reworkable, and re-testable shots using 17 modular skills, Blender Cycles, FFmpeg, and a dual independent QA loop.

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

## Operational Constraints
- Blender examples are tested against Blender 5.3.1 (Cycles).
- Selected annotation and contact-sheet tools require macOS (Swift / AppKit).
- Do not assume scripts will auto-call external generative video APIs, auto-spawn reviewers, or render an unsupervised full movie.
