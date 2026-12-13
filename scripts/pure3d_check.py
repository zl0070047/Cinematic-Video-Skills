#!/usr/bin/env python3
"""Pure-3D Blender scene auditor & multi-angle clay turntable generator.

Detects 2.5D camera-projection / Emission-only shortcuts in .blend files and
optionally renders 4-angle clay geometry verification views.

Usage (standalone wrapper, auto-invokes Blender):
    python3 -B scripts/pure3d_check.py scene.blend out_dir [--clay] [--max-emission-ratio 0.25]

Usage (direct inside Blender):
    blender -b scene.blend --python scripts/pure3d_check.py -- --out out_dir [--clay]
"""

import json
import math
import os
import shutil
import subprocess
import sys


def find_blender():
    candidates = [
        os.environ.get("BLENDER_BIN", ""),
        shutil.which("blender") or "",
        "/Applications/Blender.app/Contents/MacOS/Blender",
    ]
    for path in candidates:
        if path and os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def run_wrapper():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] in ("-h", "--help"):
        print(
            "Usage: python3 -B scripts/pure3d_check.py <scene.blend> <out_dir> "
            "[--clay] [--samples N] [--max-emission-ratio 0.25]"
        )
        sys.exit(2)

    blend_path = os.path.abspath(args[0])
    out_dir = os.path.abspath(args[1])
    extra = args[2:]

    if not os.path.isfile(blend_path):
        print(f"ERROR: blend file not found: {blend_path}", file=sys.stderr)
        sys.exit(2)

    blender = find_blender()
    if not blender:
        print(
            "ERROR: Blender executable not found. Set BLENDER_BIN or install /Applications/Blender.app.",
            file=sys.stderr,
        )
        sys.exit(2)

    os.makedirs(out_dir, exist_ok=True)
    cmd = [
        blender,
        "-b",
        blend_path,
        "--python-exit-code",
        "1",
        "--python",
        os.path.abspath(__file__),
        "--",
        "--out",
        out_dir,
        *extra,
    ]
    proc = subprocess.run(cmd)
    sys.exit(proc.returncode)


def analyze_material(mat):
    """Classify a Blender material as physical BSDF, emission-only, or projection-like."""
    info = {
        "name": mat.name,
        "use_nodes": bool(mat.use_nodes),
        "has_physical_bsdf": False,
        "has_emission": False,
        "has_image_texture": False,
        "image_to_emission": False,
        "emission_only": False,
    }
    if not mat.use_nodes or not mat.node_tree:
        info["has_physical_bsdf"] = True
        return info

    nodes = mat.node_tree.nodes
    physical_types = {
        "BSDF_PRINCIPLED",
        "BSDF_DIFFUSE",
        "BSDF_GLOSSY",
        "BSDF_GLASS",
        "BSDF_REFRACTION",
        "BSDF_ANISOTROPIC",
        "BSDF_SHEEN",
        "BSDF_TOON",
        "BSDF_TRANSLUCENT",
        "SUBSURFACE_SCATTERING",
    }

    for n in nodes:
        if n.type in physical_types:
            info["has_physical_bsdf"] = True
        if n.type == "EMISSION":
            info["has_emission"] = True
        if n.type == "TEX_IMAGE":
            info["has_image_texture"] = True

    if info["has_emission"] and not info["has_physical_bsdf"]:
        info["emission_only"] = True
        if info["has_image_texture"]:
            info["image_to_emission"] = True

    return info


def has_real_world_lighting(world):
    if not world or not world.use_nodes or not world.node_tree:
        return False
    for n in world.node_tree.nodes:
        if n.type in ("TEX_ENVIRONMENT", "TEX_SKY"):
            return True
    return False


def render_clay_turntable(bpy, out_dir, mesh_objects, samples):
    from mathutils import Vector

    scene = bpy.context.scene
    # Compute combined world-space bounding box of visible mesh objects
    min_v = Vector((1e18, 1e18, 1e18))
    max_v = Vector((-1e18, -1e18, -1e18))
    valid_count = 0
    for ob in mesh_objects:
        if ob.hide_render and ob.hide_viewport:
            continue
        if len(ob.data.vertices) == 0:
            continue
        for corner in ob.bound_box:
            wc = ob.matrix_world @ Vector(corner)
            min_v.x = min(min_v.x, wc.x)
            min_v.y = min(min_v.y, wc.y)
            min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x)
            max_v.y = max(max_v.y, wc.y)
            max_v.z = max(max_v.z, wc.z)
        valid_count += 1

    if valid_count == 0:
        return []

    center = (min_v + max_v) * 0.5
    extent = max_v - min_v
    radius = max(extent.length * 0.5, 1.0)
    dist = radius * 2.1

    # Neutral clay material override
    clay_mat = bpy.data.materials.new("__Pure3D_Clay__")
    clay_mat.use_nodes = True
    bsdf = clay_mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.58, 0.59, 0.61, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.65
        bsdf.inputs["Metallic"].default_value = 0.0

    for ob in mesh_objects:
        ob.hide_render = False
        ob.data.materials.clear()
        ob.data.materials.append(clay_mat)

    # Clean clay studio light
    light_data = bpy.data.lights.new("__Pure3D_Sun__", type="SUN")
    light_data.energy = 3.5
    light_obj = bpy.data.objects.new("__Pure3D_Sun__", light_data)
    scene.collection.objects.link(light_obj)
    light_obj.rotation_euler = (math.radians(52), math.radians(15), math.radians(-35))

    world = bpy.data.worlds.new("__Pure3D_World__")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.18, 0.20, 0.23, 1.0)
        bg.inputs[1].default_value = 0.7
    scene.world = world

    cam_data = bpy.data.cameras.new("__Pure3D_Cam__")
    cam_data.lens = 35.0
    cam_data.clip_start = max(0.05, radius * 0.001)
    cam_data.clip_end = max(10000.0, radius * 20.0)
    cam_obj = bpy.data.objects.new("__Pure3D_Cam__", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    views = [
        ("00_front.png", 0.0, 12.0),
        ("01_left55.png", -55.0, 16.0),
        ("02_right55.png", 55.0, 16.0),
        ("03_top35.png", 25.0, 35.0),
    ]
    rendered = []
    for fname, az_deg, el_deg in views:
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        offset = Vector(
            (
                dist * math.cos(el) * math.sin(az),
                -dist * math.cos(el) * math.cos(az),
                dist * math.sin(el),
            )
        )
        cam_obj.location = center + offset
        direction = center - cam_obj.location
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        out_path = os.path.join(out_dir, fname)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        rendered.append(out_path)
    return rendered


def run_in_blender():
    import bpy

    argv = sys.argv
    extra = argv[argv.index("--") + 1 :] if "--" in argv else []

    out_dir = None
    do_clay = False
    max_emission_ratio = 0.25
    clay_samples = 16

    i = 0
    while i < len(extra):
        tok = extra[i]
        if tok == "--out" and i + 1 < len(extra):
            out_dir = os.path.abspath(extra[i + 1])
            i += 2
        elif tok == "--clay":
            do_clay = True
            i += 1
        elif tok == "--max-emission-ratio" and i + 1 < len(extra):
            max_emission_ratio = float(extra[i + 1])
            i += 2
        elif tok == "--samples" and i + 1 < len(extra):
            clay_samples = int(extra[i + 1])
            i += 2
        else:
            i += 1

    if not out_dir:
        print("ERROR: --out <dir> is required", file=sys.stderr)
        sys.exit(2)
    os.makedirs(out_dir, exist_ok=True)

    scene = bpy.context.scene
    mesh_objects = [ob for ob in bpy.data.objects if ob.type == "MESH"]
    light_objects = [ob for ob in bpy.data.objects if ob.type == "LIGHT"]

    total_verts = sum(len(ob.data.vertices) for ob in mesh_objects)
    total_polys = sum(len(ob.data.polygons) for ob in mesh_objects)

    # Collect materials actively assigned to mesh objects
    used_mats = {}
    for ob in mesh_objects:
        for slot in ob.material_slots:
            if slot.material:
                used_mats[slot.material.name] = slot.material

    mat_reports = [analyze_material(m) for m in used_mats.values()]
    emission_only_mats = [m["name"] for m in mat_reports if m["emission_only"]]
    projection_mats = [m["name"] for m in mat_reports if m["image_to_emission"]]
    physical_mats = [m["name"] for m in mat_reports if m["has_physical_bsdf"]]

    mat_count = len(mat_reports)
    emission_ratio = (len(emission_only_mats) / mat_count) if mat_count > 0 else 0.0
    world_lit = has_real_world_lighting(scene.world)

    violations = []
    if len(mesh_objects) == 0 or total_polys < 100:
        violations.append(
            f"Insufficient 3D geometry: {len(mesh_objects)} mesh objects, {total_polys} polygons."
        )
    if projection_mats:
        violations.append(
            f"Detected 2.5D image-to-emission projection materials ({len(projection_mats)}): "
            + ", ".join(projection_mats[:8])
        )
    if mat_count > 0 and emission_ratio > max_emission_ratio:
        violations.append(
            f"Emission-only materials ratio {emission_ratio:.2f} exceeds threshold {max_emission_ratio:.2f} "
            f"({len(emission_only_mats)}/{mat_count})."
        )
    if len(physical_mats) == 0 and mat_count > 0:
        violations.append("No physical BSDF materials found on mesh objects.")
    if len(light_objects) == 0 and not world_lit:
        violations.append(
            "No real scene lights (LIGHT objects) and no Sky/Environment Texture world lighting found."
        )

    clay_renders = []
    if do_clay and len(mesh_objects) > 0:
        clay_renders = render_clay_turntable(bpy, out_dir, mesh_objects, clay_samples)

    report = {
        "blend_file": bpy.data.filepath,
        "status": "PASS" if not violations else "FAIL",
        "metrics": {
            "mesh_object_count": len(mesh_objects),
            "total_vertices": total_verts,
            "total_polygons": total_polys,
            "light_object_count": len(light_objects),
            "world_physical_lighting": world_lit,
            "used_material_count": mat_count,
            "physical_bsdf_material_count": len(physical_mats),
            "emission_only_material_count": len(emission_only_mats),
            "image_to_emission_material_count": len(projection_mats),
            "emission_only_ratio": round(emission_ratio, 4),
        },
        "violations": violations,
        "clay_renders": clay_renders,
        "materials": mat_reports,
    }

    report_path = os.path.join(out_dir, "report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(json.dumps({"status": report["status"], "violations": violations, "report": report_path}, ensure_ascii=False))
    sys.exit(0 if report["status"] == "PASS" else 1)


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401
        in_blender = True
    except ImportError:
        in_blender = False

    if in_blender:
        run_in_blender()
    else:
        run_wrapper()
