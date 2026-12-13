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
