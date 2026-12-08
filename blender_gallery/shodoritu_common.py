"""Shared Bengal River-Ghat Pavilion stage, folk instruments, and render helpers for Shodoritu (6 Seasons)."""

from __future__ import annotations

import fcntl
import json
import math
import os
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Any

import bmesh
import bpy
import mathutils
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_gallery import common, program_scroll  # noqa: E402
from blender_gallery.instruments import (  # noqa: E402
    harmonic_clock_53edo,
    harp_53edo,
    piano_bosanquet,
    sitar_shruti_53edo,
    viol_53edo,
    winds_brass_53edo,
)

SCORE_PATH = REPO_ROOT / "scores" / "shodoritu_6min.json"
FULL_WAV_PATH = REPO_ROOT / "output" / "shodoritu_6min.wav"
OUT_DIR = REPO_ROOT / "output" / "showcase_3d"
FORMA_OUT_DIR = REPO_ROOT / "forma_assets" / "out"
RENDER_LOCK_PATH = Path("/tmp/shodoritu_blender_render.lock")

STAGE_TOP_Z = 0.09
WATER_Z = -0.52

CLOCK_ANCHOR = (4.05, 2.30, 0.92)
CLOCK_SCALE = 1.15
CLOCK_ROT_Z_DEG = -24.0

SEASON_WINDOWS: dict[str, tuple[float, float]] = {
    "grishmo": (41.5, 3.0),
    "borsha": (82.0, 3.0),
    "shorot": (137.0, 3.0),
    "hemonto": (188.0, 3.0),
    "sheet": (250.0, 3.0),
    "boshonto": (318.0, 3.0),
}

DEFAULT_SEASON_PALETTES: dict[str, dict[str, Any]] = {
    "grishmo": {
        "season_key": "grishmo",
        "start_s": 41.5,
        "dur_s": 3.0,
        "sky_horizon_color": (0.76, 0.30, 0.08),
        "sky_zenith_color": (0.05, 0.04, 0.14),
        "sky_strength": 1.15,
        "sun_color": (1.00, 0.64, 0.28),
        "sun_energy": 2.6,
        "sun_elevation_deg": 18.0,
        "sun_azimuth_deg": -52.0,
        "fill_color": (0.85, 0.72, 0.62),
        "fill_energy": 780.0,
        "rim_color": (1.00, 0.58, 0.22),
        "rim_energy": 850.0,
        "water_color": (0.03, 0.06, 0.10),
        "water_roughness": 0.24,
        "water_wave_scale": 5.2,
        "water_wave_strength": 0.42,
        "floor_wetness": 0.18,
        "terracotta_tint": (0.42, 0.12, 0.05),
        "prodip_energy": 65.0,
        "exposure": -0.28,
    },
    "borsha": {
        "season_key": "borsha",
        "start_s": 82.0,
        "dur_s": 3.0,
        "sky_horizon_color": (0.16, 0.22, 0.34),
        "sky_zenith_color": (0.03, 0.05, 0.12),
        "sky_strength": 1.10,
        "sun_color": (0.68, 0.80, 1.00),
        "sun_energy": 1.9,
        "sun_elevation_deg": 32.0,
        "sun_azimuth_deg": 38.0,
        "fill_color": (0.68, 0.80, 1.00),
        "fill_energy": 820.0,
        "rim_color": (0.58, 0.76, 1.00),
        "rim_energy": 780.0,
        "water_color": (0.02, 0.06, 0.12),
        "water_roughness": 0.12,
        "water_wave_scale": 4.4,
        "water_wave_strength": 0.32,
        "floor_wetness": 0.94,
        "terracotta_tint": (0.36, 0.10, 0.045),
        "prodip_energy": 95.0,
        "exposure": -0.26,
    },
    "shorot": {
        "season_key": "shorot",
        "start_s": 137.0,
        "dur_s": 3.0,
        "sky_horizon_color": (0.48, 0.78, 0.98),
        "sky_zenith_color": (0.06, 0.28, 0.74),
        "sky_strength": 1.25,
        "sun_color": (1.00, 0.96, 0.86),
        "sun_energy": 3.6,
        "sun_elevation_deg": 44.0,
        "sun_azimuth_deg": 42.0,
        "fill_color": (0.82, 0.92, 1.00),
        "fill_energy": 740.0,
        "rim_color": (0.98, 0.94, 0.84),
        "rim_energy": 720.0,
        "water_color": (0.04, 0.22, 0.28),
        "water_roughness": 0.08,
        "water_wave_scale": 2.4,
        "water_wave_strength": 0.14,
        "floor_wetness": 0.05,
        "terracotta_tint": (0.45, 0.13, 0.055),
        "prodip_energy": 28.0,
        "exposure": -0.32,
    },
    "hemonto": {
        "season_key": "hemonto",
        "start_s": 188.0,
        "dur_s": 3.0,
        "sky_horizon_color": (0.96, 0.48, 0.12),
        "sky_zenith_color": (0.16, 0.12, 0.30),
        "sky_strength": 1.20,
        "sun_color": (1.00, 0.70, 0.28),
        "sun_energy": 3.4,
        "sun_elevation_deg": 14.0,
        "sun_azimuth_deg": -58.0,
        "fill_color": (1.00, 0.82, 0.58),
        "fill_energy": 780.0,
        "rim_color": (1.00, 0.68, 0.26),
        "rim_energy": 880.0,
        "water_color": (0.10, 0.08, 0.04),
        "water_roughness": 0.09,
        "water_wave_scale": 2.0,
        "water_wave_strength": 0.10,
        "floor_wetness": 0.08,
        "terracotta_tint": (0.44, 0.13, 0.05),
        "prodip_energy": 80.0,
        "exposure": -0.28,
    },
    "sheet": {
        "season_key": "sheet",
        "start_s": 250.0,
        "dur_s": 3.0,
        "sky_horizon_color": (0.50, 0.64, 0.82),
        "sky_zenith_color": (0.09, 0.16, 0.34),
        "sky_strength": 1.15,
        "sun_color": (0.82, 0.90, 1.00),
        "sun_energy": 2.5,
        "sun_elevation_deg": 20.0,
        "sun_azimuth_deg": 28.0,
        "fill_color": (0.80, 0.88, 1.00),
        "fill_energy": 920.0,
        "rim_color": (0.74, 0.86, 1.00),
        "rim_energy": 900.0,
        "water_color": (0.06, 0.13, 0.20),
        "water_roughness": 0.03,
        "water_wave_scale": 1.3,
        "water_wave_strength": 0.04,
        "floor_wetness": 0.25,
        "terracotta_tint": (0.38, 0.13, 0.07),
        "prodip_energy": 60.0,
        "exposure": -0.24,
    },
    "boshonto": {
        "season_key": "boshonto",
        "start_s": 318.0,
        "dur_s": 3.0,
        "sky_horizon_color": (0.98, 0.48, 0.36),
        "sky_zenith_color": (0.18, 0.24, 0.56),
        "sky_strength": 1.22,
        "sun_color": (1.00, 0.80, 0.62),
        "sun_energy": 3.4,
        "sun_elevation_deg": 22.0,
        "sun_azimuth_deg": 32.0,
        "fill_color": (1.00, 0.86, 0.78),
        "fill_energy": 800.0,
        "rim_color": (1.00, 0.72, 0.52),
        "rim_energy": 860.0,
        "water_color": (0.06, 0.14, 0.20),
        "water_roughness": 0.07,
        "water_wave_scale": 2.2,
        "water_wave_strength": 0.12,
        "floor_wetness": 0.10,
        "terracotta_tint": (0.46, 0.13, 0.055),
        "prodip_energy": 50.0,
        "exposure": -0.30,
    },
}

_ACTIVE_CLIP_WINDOW: tuple[float, float] = (0.0, 3.0)
_CACHED_FULL_TIMELINE: dict[str, Any] | None = None


def get_season_palette(season_key: str, **overrides: Any) -> dict[str, Any]:
    """Return a copy of the default season palette dict with optional overrides."""
    key = season_key.strip().lower()
    if key not in DEFAULT_SEASON_PALETTES:
        raise ValueError(f"Unknown season_key {season_key!r}; expected one of {sorted(DEFAULT_SEASON_PALETTES)}")
    pal = dict(DEFAULT_SEASON_PALETTES[key])
    pal.update(overrides)
    return pal


def _load_cached_full_timeline(fps: int = 24) -> dict[str, Any]:
    """Parse shodoritu_6min.json once using wave header duration without mutating scene.frame_end."""
    global _CACHED_FULL_TIMELINE
    if _CACHED_FULL_TIMELINE is not None and int(_CACHED_FULL_TIMELINE.get("fps", 24)) == fps:
        return _CACHED_FULL_TIMELINE

    prev_end = bpy.context.scene.frame_end if bpy.context.scene else 72
    tl = common.load_score_timeline(SCORE_PATH, FULL_WAV_PATH, fps=fps)
    if bpy.context.scene:
        bpy.context.scene.frame_end = prev_end
    _CACHED_FULL_TIMELINE = tl
    return tl


def slice_score_timeline(
    *,
    season_key: str | None = None,
    start_s: float | None = None,
    dur_s: float | None = None,
    track_ids: set[str] | None = None,
    instrument_names: set[str] | None = None,
    fps: int = 24,
) -> dict[str, Any]:
    """Slice shodoritu_6min.json for a clip window and optional track/instrument filter."""
    if start_s is None or dur_s is None:
        if season_key and season_key.lower() in SEASON_WINDOWS:
            w_s, w_d = SEASON_WINDOWS[season_key.lower()]
            s0 = float(w_s if start_s is None else start_s)
            d0 = float(w_d if dur_s is None else dur_s)
        else:
            s0 = float(_ACTIVE_CLIP_WINDOW[0] if start_s is None else start_s)
            d0 = float(_ACTIVE_CLIP_WINDOW[1] if dur_s is None else dur_s)
    else:
        s0 = float(start_s)
        d0 = float(dur_s)

    full_tl = _load_cached_full_timeline(fps=fps)
    return common.slice_timeline(
        full_tl,
        s0,
        d0,
        track_ids=track_ids,
        instrument_names=instrument_names,
    )


def extract_audio_excerpt(start_s: float, dur_s: float, out_wav: Path | str) -> Path:
    """Slice an exact stereo 48kHz PCM WAV excerpt from output/shodoritu_6min.wav using ffmpeg."""
    if not FULL_WAV_PATH.exists():
        raise FileNotFoundError(f"Master audio not found: {FULL_WAV_PATH}")
    dst = Path(out_wav)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{float(start_s):.6f}",
        "-t",
        f"{float(dur_s):.6f}",
        "-i",
        str(FULL_WAV_PATH),
        "-c:a",
        "pcm_s16le",
        "-ar",
        "48000",
        "-ac",
        "2",
        str(dst),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return dst


def _normalize_loc(loc: tuple[float, ...] | Vector, default_z: float = 0.0) -> tuple[float, float, float]:
    if len(loc) == 2:
        return (float(loc[0]), float(loc[1]), float(default_z))
    if len(loc) >= 3:
        return (float(loc[0]), float(loc[1]), float(loc[2]))
    raise ValueError(f"Expected 2D or 3D loc, got {loc!r}")


def _link_exclusively(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def compute_world_bounds(objs: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    """Compute exact world-space AABB (min_v, max_v) across all MESH objects in `objs`."""
    bpy.context.view_layer.update()
    pts: list[Vector] = []
    for o in objs:
        if o.type != "MESH":
            continue
        mw = o.matrix_world
        for corner in o.bound_box:
            pts.append(mw @ Vector(corner))
    if not pts:
        return Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))
    min_v = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    max_v = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return min_v, max_v


def import_glb_asset(
    glb_path: Path | str,
    col: bpy.types.Collection,
    *,
    name_prefix: str = "GlbAsset",
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_z_deg: float = 0.0,
    scale: float = 1.0,
    align_bottom_z: bool = True,
    recenter_xy: bool = False,
    material_map: dict[str, bpy.types.Material] | None = None,
    shadow_caster: bool = True,
) -> dict[str, Any]:
    """Import a glTF/GLB asset into `col`, align it under a clean pivot, and map materials.

    Returns ``{"pivot": pivot, "objects": imported, "meshes": meshes, "bounds": (min_v, max_v)}``.
    """
    path = Path(glb_path)
    if not path.exists():
        raise FileNotFoundError(f"GLB asset not found: {path}")

    before_objs = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = [o for o in bpy.data.objects if o not in before_objs]
    if not imported:
        raise RuntimeError(f"glTF import produced zero objects for {path}")

    roots = [o for o in imported if o.parent is None or o.parent not in imported]
    meshes = [o for o in imported if o.type == "MESH"]

    for o in imported:
        _link_exclusively(o, col)
        o.name = f"{name_prefix}_{o.name}"
        if o.type == "MESH":
            o.visible_shadow = shadow_caster
            if material_map:
                for slot in o.material_slots:
                    orig_name = slot.material.name if slot.material else ""
                    orig_lower = orig_name.lower()
                    matched: bpy.types.Material | None = None
                    if orig_name in material_map:
                        matched = material_map[orig_name]
                    else:
                        for key, mat in material_map.items():
                            if key.lower() in orig_lower:
                                matched = mat
                                break
                    if matched is not None:
                        slot.material = matched

    pivot = bpy.data.objects.new(f"{name_prefix}_Pivot", None)
    pivot.location = (0.0, 0.0, 0.0)
    pivot.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))
    pivot.scale = (scale, scale, scale)
    col.objects.link(pivot)
    for r in roots:
        r.parent = pivot

    min_v, max_v = compute_world_bounds(meshes)
    dx = -0.5 * (min_v.x + max_v.x) if recenter_xy else 0.0
    dy = -0.5 * (min_v.y + max_v.y) if recenter_xy else 0.0
    dz = -min_v.z if align_bottom_z else 0.0
    if abs(dx) > 1e-6 or abs(dy) > 1e-6 or abs(dz) > 1e-6:
        inv_s = 1.0 / max(1e-6, scale)
        ca, sa = math.cos(-math.radians(rot_z_deg)), math.sin(-math.radians(rot_z_deg))
        ldx = (dx * ca - dy * sa) * inv_s
        ldy = (dx * sa + dy * ca) * inv_s
        ldz = dz * inv_s
        for r in roots:
            r.location = (r.location.x + ldx, r.location.y + ldy, r.location.z + ldz)

    pivot.location = location
    min_v, max_v = compute_world_bounds(meshes)
    return {
        "pivot": pivot,
        "objects": imported,
        "meshes": meshes,
        "bounds": (min_v, max_v),
    }


def _new_mesh_obj(
    col: bpy.types.Collection,
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    *,
    smooth: bool = True,
    bevel_w: float = 0.0,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    for m in mats:
        obj.data.materials.append(m)
    col.objects.link(obj)
    if bevel_w > 0.0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
    return obj


def _loft_rings(
    bm: bmesh.types.BMesh,
    rings: list[list[bmesh.types.BMVert]],
    cap_start: bool = True,
    cap_end: bool = True,
) -> None:
    n_seg = len(rings[0])
    for r_i in range(len(rings) - 1):
        r0 = rings[r_i]
        r1 = rings[r_i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    if cap_start:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end:
        bm.faces.new(rings[-1])


def _add_cylinder_between(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float,
    n_sides: int = 16,
    mat_idx: int = 0,
) -> None:
    vec = p1 - p0
    length = vec.length
    if length < 1e-6:
        return
    rot = vec.normalized().to_track_quat("Z", "X").to_matrix().to_4x4()
    mid = 0.5 * (p0 + p1)
    ret = bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=n_sides,
        radius1=r0,
        radius2=r1,
        depth=length,
        matrix=Matrix.Translation(mid) @ rot,
    )
    if mat_idx != 0:
        for v in ret["verts"]:
            for f in v.link_faces:
                f.material_index = mat_idx


def _add_standing_wave_envelope_key(
    obj: bpy.types.Object,
    t_norms: list[float],
    n_seg: int,
    expand_factor: float = 1.8,
) -> bpy.types.ShapeKey:
    """Create Basis + StandingWaveEnvelope shape key with sinusoidal spindle (0 at endpoints)."""
    if not obj.data.shape_keys:
        obj.shape_key_add(name="Basis", from_mix=False)
    kb = obj.shape_key_add(name="StandingWaveEnvelope", from_mix=False)
    n_rings = len(t_norms)
    for r_i in range(n_rings):
        t = t_norms[r_i]
        env = math.sin(math.pi * t)
        verts = [obj.data.vertices[r_i * n_seg + j] for j in range(n_seg)]
        cx = sum(v.co.x for v in verts) / float(n_seg)
        cy = sum(v.co.y for v in verts) / float(n_seg)
        cz = sum(v.co.z for v in verts) / float(n_seg)
        for j, v in enumerate(verts):
            idx = r_i * n_seg + j
            dx, dy, dz = v.co.x - cx, v.co.y - cy, v.co.z - cz
            scale = 1.0 + expand_factor * env
            kb.data[idx].co = (cx + dx * scale, cy + dy * scale, cz + dz * scale)
    return kb


def _clamp_shape_key_handles(obj: bpy.types.Object) -> None:
    sk = obj.data.shape_keys
    if sk and sk.animation_data and sk.animation_data.action:
        for fc in sk.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"


def _make_procedural_terracotta(
    name: str,
    base_rgb: tuple[float, float, float],
    *,
    dark_factor: float = 0.68,
    wetness: float = 0.0,
    rough_base: float = 0.56,
    noise_scale: float = 3.2,
    bump_dist: float = 0.008,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    wet = max(0.0, min(1.0, float(wetness)))
    bsdf.inputs["Specular IOR Level"].default_value = 0.42 + 0.25 * wet
    bsdf.inputs["Coat Weight"].default_value = 0.85 * wet
    bsdf.inputs["Coat Roughness"].default_value = 0.05 + 0.08 * (1.0 - wet)

    tc = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.62
    links.new(tc.outputs["Object"], noise.inputs["Vector"])

    cr = nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.28
    cr.color_ramp.elements[0].color = (
        base_rgb[0] * dark_factor * (1.0 - 0.22 * wet),
        base_rgb[1] * dark_factor * (1.0 - 0.22 * wet),
        base_rgb[2] * dark_factor * (1.0 - 0.22 * wet),
        1.0,
    )
    cr.color_ramp.elements[1].position = 0.74
    cr.color_ramp.elements[1].color = (
        base_rgb[0] * (1.0 - 0.16 * wet),
        base_rgb[1] * (1.0 - 0.16 * wet),
        base_rgb[2] * (1.0 - 0.16 * wet),
        1.0,
    )
    links.new(noise.outputs["Fac"], cr.inputs["Fac"])
    links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])

    mr = nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = max(0.08, rough_base * (1.0 - 0.72 * wet))
    mr.inputs["To Max"].default_value = max(0.16, (rough_base + 0.16) * (1.0 - 0.68 * wet))
    links.new(noise.outputs["Fac"], mr.inputs["Value"])
    links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22 * (1.0 - 0.55 * wet)
    bump.inputs["Distance"].default_value = bump_dist
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_animated_water_material(
    palette: dict[str, Any],
    total_frames: int,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name="BengalRiverWater")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    w_col = palette.get("water_color", (0.04, 0.14, 0.20))
    bsdf.inputs["Base Color"].default_value = (*w_col, 1.0)
    bsdf.inputs["Roughness"].default_value = float(palette.get("water_roughness", 0.10))
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Specular IOR Level"].default_value = 0.85
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Coat Weight"].default_value = 0.55
    bsdf.inputs["Coat Roughness"].default_value = 0.04
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    noise_a = nodes.new("ShaderNodeTexNoise")
    noise_a.inputs["Scale"].default_value = float(palette.get("water_wave_scale", 2.8))
    noise_a.inputs["Detail"].default_value = 5.0
    noise_a.inputs["Roughness"].default_value = 0.55
    links.new(mapping.outputs["Vector"], noise_a.inputs["Vector"])

    noise_b = nodes.new("ShaderNodeTexNoise")
    noise_b.inputs["Scale"].default_value = float(palette.get("water_wave_scale", 2.8)) * 2.3
    noise_b.inputs["Detail"].default_value = 4.0
    noise_b.inputs["Roughness"].default_value = 0.50
    links.new(mapping.outputs["Vector"], noise_b.inputs["Vector"])

    mix_h = nodes.new("ShaderNodeMix")
    mix_h.data_type = "FLOAT"
    mix_h.inputs["Factor"].default_value = 0.42
    links.new(noise_a.outputs["Fac"], mix_h.inputs["A"])
    links.new(noise_b.outputs["Fac"], mix_h.inputs["B"])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = float(palette.get("water_wave_strength", 0.16))
    bump.inputs["Distance"].default_value = 0.06
    links.new(mix_h.outputs["Result"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Animate smooth river current & ripple drift over the clip duration
    mapping.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
    mapping.inputs["Location"].default_value = (1.6, 0.85, 0.25)
    mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=max(2, total_frames))
    if nt.animation_data and nt.animation_data.action:
        for fc in nt.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    return mat


def _setup_bengal_sky_world(scene: bpy.types.Scene, palette: dict[str, Any]) -> None:
    world = bpy.data.worlds.new("BengalSkyWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = float(palette.get("sky_strength", 1.4))
    links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Subtle atmospheric horizon-to-zenith gradient + soft cloud texture
    mr = nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.50
    mr.inputs["From Max"].default_value = 0.68
    links.new(sep.outputs["Z"], mr.inputs["Value"])

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.58
    links.new(tc.outputs["Generated"], noise.inputs["Vector"])

    mix_grad = nodes.new("ShaderNodeMix")
    mix_grad.data_type = "FLOAT"
    mix_grad.inputs["Factor"].default_value = 0.14
    links.new(mr.outputs["Result"], mix_grad.inputs["A"])
    links.new(noise.outputs["Fac"], mix_grad.inputs["B"])

    h_col = palette.get("sky_horizon_color", (0.72, 0.42, 0.24))
    z_col = palette.get("sky_zenith_color", (0.10, 0.14, 0.28))

    cr = nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.08
    cr.color_ramp.elements[0].color = (*h_col, 1.0)
    cr.color_ramp.elements[1].position = 0.86
    cr.color_ramp.elements[1].color = (*z_col, 1.0)
    links.new(mix_grad.outputs["Result"], cr.inputs["Fac"])
    links.new(cr.outputs["Color"], bg.inputs["Color"])


def _build_pavilion_materials(palette: dict[str, Any], total_frames: int) -> dict[str, bpy.types.Material]:
    mats = common.create_studio_materials()
    for node in mats["LuminousElement"].node_tree.nodes:
        if node.type == "MATH" and node.operation == "MULTIPLY":
            node.inputs[1].default_value = 6.4

    wet = float(palette.get("floor_wetness", 0.0))
    tc_tint = palette.get("terracotta_tint", (0.58, 0.22, 0.12))

    mats["TerracottaCarved"] = _make_procedural_terracotta(
        "TerracottaCarved",
        tc_tint,
        dark_factor=0.66,
        wetness=wet * 0.45,
        rough_base=0.52,
        noise_scale=3.8,
        bump_dist=0.010,
    )
    mats["TerracottaBrick"] = _make_procedural_terracotta(
        "TerracottaBrick",
        (tc_tint[0] * 0.78, tc_tint[1] * 0.72, tc_tint[2] * 0.70),
        dark_factor=0.62,
        wetness=wet * 0.55,
        rough_base=0.58,
        noise_scale=5.2,
        bump_dist=0.012,
    )
    mats["SandstoneGhat"] = _make_procedural_terracotta(
        "SandstoneGhat",
        (0.68, 0.58, 0.44),
        dark_factor=0.76,
        wetness=wet * 0.80,
        rough_base=0.46,
        noise_scale=2.6,
        bump_dist=0.006,
    )
    mats["CourtyardSlate"] = _make_procedural_terracotta(
        "CourtyardSlate",
        (0.055, 0.058, 0.075),
        dark_factor=0.64,
        wetness=wet,
        rough_base=0.38,
        noise_scale=2.2,
        bump_dist=0.004,
    )
    mats["LotusInlayGold"] = _make_procedural_terracotta(
        "LotusInlayGold",
        (0.76, 0.56, 0.24),
        dark_factor=0.80,
        wetness=wet * 0.65,
        rough_base=0.30,
        noise_scale=4.0,
        bump_dist=0.003,
    )
    mats["RiverWater"] = _make_animated_water_material(palette, total_frames)
    mats["DistantShore"] = _make_procedural_terracotta(
        "DistantShore",
        (0.08, 0.12, 0.08),
        dark_factor=0.60,
        wetness=0.0,
        rough_base=0.85,
        noise_scale=1.2,
        bump_dist=0.02,
    )

    flame_mat = bpy.data.materials.new("ProdipFlame")
    flame_mat.use_nodes = True
    f_nodes = flame_mat.node_tree.nodes
    f_links = flame_mat.node_tree.links
    f_nodes.clear()
    f_out = f_nodes.new("ShaderNodeOutputMaterial")
    f_emit = f_nodes.new("ShaderNodeEmission")
    f_emit.inputs["Color"].default_value = (1.0, 0.62, 0.16, 1.0)
    f_emit.inputs["Strength"].default_value = 11.5
    f_links.new(f_emit.outputs["Emission"], f_out.inputs["Surface"])
    mats["ProdipFlame"] = flame_mat

    mats["BambooWood"] = _make_procedural_terracotta(
        "BambooWood",
        (0.64, 0.46, 0.22),
        dark_factor=0.78,
        wetness=0.0,
        rough_base=0.34,
        noise_scale=6.0,
        bump_dist=0.002,
    )
    mats["GourdAmber"] = _make_procedural_terracotta(
        "GourdAmber",
        (0.42, 0.18, 0.06),
        dark_factor=0.72,
        wetness=0.0,
        rough_base=0.24,
        noise_scale=4.5,
        bump_dist=0.003,
    )
    mats["JackfruitWood"] = _make_procedural_terracotta(
        "JackfruitWood",
        (0.50, 0.24, 0.07),
        dark_factor=0.74,
        wetness=0.0,
        rough_base=0.26,
        noise_scale=5.0,
        bump_dist=0.003,
    )
    return mats


def _build_courtyard_and_ghat(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Build terracotta mosaic courtyard floor (top z=0.09), lotus/alpona inlay, puddle basins & river ghat."""
    # 1) Main Courtyard Terrace Slab (top at z=STAGE_TOP_Z=0.09, with central cutaway at Y=+2.65 for visible ghat steps)
    bm_deck = bmesh.new()
    # Front-to-mid main terrace (X=-5.4..+5.4, Y=-3.80..+2.65)
    bmesh.ops.create_cube(
        bm_deck,
        size=1.0,
        matrix=Matrix.Translation((0.0, -0.575, (STAGE_TOP_Z - 0.65) * 0.5))
        @ Matrix.Diagonal((10.80, 6.45, STAGE_TOP_Z + 0.65, 1.0)),
    )
    # Rear left & right pavilion wings flanking the descending river ghat (Y=+2.65..+3.60)
    for wing_cx in (-3.875, 3.875):
        bmesh.ops.create_cube(
            bm_deck,
            size=1.0,
            matrix=Matrix.Translation((wing_cx, 3.125, (STAGE_TOP_Z - 0.65) * 0.5))
            @ Matrix.Diagonal((3.05, 0.95, STAGE_TOP_Z + 0.65, 1.0)),
        )
    floor_obj = _new_mesh_obj(
        col,
        "BengalCourtyardDeck",
        bm_deck,
        [mats["CourtyardSlate"]],
        smooth=False,
        bevel_w=0.015,
    )

    # 2) Raised Terracotta Border Coping & Perimeter Apron
    bm_trim = bmesh.new()
    for cx, cy, sx, sy, sz in (
        (0.0, -3.72, 10.90, 0.22, 0.024),
        (5.32, -0.10, 0.22, 7.46, 0.024),
        (-5.32, -0.10, 0.22, 7.46, 0.024),
        (-3.95, 3.52, 2.95, 0.22, 0.024),
        (3.95, 3.52, 2.95, 0.22, 0.024),
    ):
        bmesh.ops.create_cube(
            bm_trim,
            size=1.0,
            matrix=Matrix.Translation((cx, cy, STAGE_TOP_Z + sz * 0.5 - 0.004)) @ Matrix.Diagonal((sx, sy, sz, 1.0)),
        )

    # 3) Central Lotus Mandala & Geometric Alpona Courtyard Inlay (flush at z=0.090..0.094)
    bm_sand = bmesh.new()
    bm_gold = bmesh.new()
    bm_terra = bmesh.new()
    inlay_c = Vector((0.0, -0.35, STAGE_TOP_Z))

    # Concentric sandstone & brass rings
    for r_in, r_out, bm_target, dz in (
        (0.0, 0.48, bm_terra, 0.003),
        (0.48, 0.58, bm_gold, 0.004),
        (1.30, 1.42, bm_sand, 0.003),
        (1.42, 1.50, bm_gold, 0.004),
        (2.22, 2.40, bm_terra, 0.003),
        (2.40, 2.49, bm_sand, 0.004),
        (2.76, 2.84, bm_gold, 0.004),
    ):
        n_seg = 64
        if r_in <= 0.001:
            bmesh.ops.create_cone(
                bm_target,
                cap_ends=True,
                cap_tris=False,
                segments=n_seg,
                radius1=r_out,
                radius2=r_out,
                depth=dz,
                matrix=Matrix.Translation((inlay_c.x, inlay_c.y, STAGE_TOP_Z + dz * 0.5)),
            )
        else:
            ring_b_in, ring_b_out, ring_t_in, ring_t_out = [], [], [], []
            for k in range(n_seg):
                ang = 2.0 * math.pi * k / n_seg
                ca, sa = math.cos(ang), math.sin(ang)
                ring_b_in.append(bm_target.verts.new((inlay_c.x + r_in * ca, inlay_c.y + r_in * sa, STAGE_TOP_Z)))
                ring_b_out.append(bm_target.verts.new((inlay_c.x + r_out * ca, inlay_c.y + r_out * sa, STAGE_TOP_Z)))
                ring_t_in.append(bm_target.verts.new((inlay_c.x + r_in * ca, inlay_c.y + r_in * sa, STAGE_TOP_Z + dz)))
                ring_t_out.append(bm_target.verts.new((inlay_c.x + r_out * ca, inlay_c.y + r_out * sa, STAGE_TOP_Z + dz)))
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                bm_target.faces.new((ring_t_in[k], ring_t_out[k], ring_t_out[kn], ring_t_in[kn]))
                bm_target.faces.new((ring_b_out[k], ring_t_out[k], ring_t_out[kn], ring_b_out[kn]))
                bm_target.faces.new((ring_b_in[kn], ring_t_in[kn], ring_t_in[k], ring_b_in[k]))

    # 16-Petal Lotus Inlay (inner r=0.60..1.28, outer r=1.52..2.20)
    for n_petals, r0, r1, half_w, bm_p in (
        (16, 0.60, 1.28, 0.12, bm_sand),
        (16, 1.52, 2.20, 0.15, bm_gold),
    ):
        phase = math.pi / n_petals if r0 > 1.0 else 0.0
        for p in range(n_petals):
            a = 2.0 * math.pi * p / n_petals + phase
            u = Vector((math.cos(a), math.sin(a), 0.0))
            v = Vector((-math.sin(a), math.cos(a), 0.0))
            p_base = inlay_c + u * r0
            p_l = inlay_c + u * (0.52 * r0 + 0.48 * r1) + v * half_w
            p_r = inlay_c + u * (0.52 * r0 + 0.48 * r1) - v * half_w
            p_tip = inlay_c + u * r1
            z_b, z_t = STAGE_TOP_Z, STAGE_TOP_Z + 0.0038
            vb = [bm_p.verts.new((pt.x, pt.y, z_b)) for pt in (p_base, p_l, p_tip, p_r)]
            vt = [bm_p.verts.new((pt.x, pt.y, z_t)) for pt in (p_base, p_l, p_tip, p_r)]
            bm_p.faces.new((vt[0], vt[1], vt[2], vt[3]))
            for k in range(4):
                kn = (k + 1) % 4
                bm_p.faces.new((vb[k], vb[kn], vt[kn], vt[k]))

    # Geometric Alpona Corner Diamonds & Radial Tiles
    for cx_m, cy_m in ((-3.55, 2.15), (3.55, 2.15), (-3.85, -2.55), (3.85, -2.55)):
        for r_d, dz_d, bm_d in ((0.52, 0.003, bm_terra), (0.32, 0.004, bm_sand), (0.14, 0.005, bm_gold)):
            pts = [
                (cx_m + r_d, cy_m),
                (cx_m, cy_m + r_d),
                (cx_m - r_d, cy_m),
                (cx_m, cy_m - r_d),
            ]
            vb = [bm_d.verts.new((px, py, STAGE_TOP_Z)) for px, py in pts]
            vt = [bm_d.verts.new((px, py, STAGE_TOP_Z + dz_d)) for px, py in pts]
            bm_d.faces.new((vt[0], vt[1], vt[2], vt[3]))
            for k in range(4):
                kn = (k + 1) % 4
                bm_d.faces.new((vb[k], vb[kn], vt[kn], vt[k]))

    # 4) Two Recessed Courtyard Puddle / Lotus Basins (left-front & right-front)
    puddle_objs: list[bpy.types.Object] = []
    for idx, (px, py, pr) in enumerate(((-2.85, -1.75, 0.68), (2.75, -1.85, 0.64))):
        bm_rim = bmesh.new()
        n_seg = 40
        r_in, r_out = pr, pr + 0.09
        r_bi, r_bo, r_ti, r_to = [], [], [], []
        for k in range(n_seg):
            ang = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(ang), math.sin(ang)
            r_bi.append(bm_rim.verts.new((px + r_in * ca, py + r_in * sa, STAGE_TOP_Z)))
            r_bo.append(bm_rim.verts.new((px + r_out * ca, py + r_out * sa, STAGE_TOP_Z)))
            r_ti.append(bm_rim.verts.new((px + r_in * ca, py + r_in * sa, STAGE_TOP_Z + 0.022)))
            r_to.append(bm_rim.verts.new((px + r_out * ca, py + r_out * sa, STAGE_TOP_Z + 0.022)))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm_rim.faces.new((r_ti[k], r_to[k], r_to[kn], r_ti[kn]))
            bm_rim.faces.new((r_bo[k], r_to[k], r_to[kn], r_bo[kn]))
            bm_rim.faces.new((r_bi[kn], r_ti[kn], r_ti[k], r_bi[k]))
        bmesh.ops.recalc_face_normals(bm_rim, faces=bm_rim.faces)
        _new_mesh_obj(col, f"CourtyardBasinRim_{idx}", bm_rim, [mats["TerracottaBrick"]], smooth=True)

        bm_pud = bmesh.new()
        bmesh.ops.create_cone(
            bm_pud,
            cap_ends=True,
            cap_tris=False,
            segments=40,
            radius1=pr - 0.005,
            radius2=pr - 0.005,
            depth=0.012,
            matrix=Matrix.Translation((px, py, STAGE_TOP_Z + 0.004)),
        )
        p_obj = _new_mesh_obj(col, f"CourtyardPuddleSurface_{idx}", bm_pud, [mats["RiverWater"]], smooth=True)
        puddle_objs.append(p_obj)

    # 5) Stepped River Ghat Descending North (Y=+2.65 -> +4.81, Z=0.09 -> -0.78) & West (X=-5.4 -> -6.8)
    n_steps = 6
    step_depth = 0.36
    step_drop = 0.145
    for s in range(n_steps):
        z_top = STAGE_TOP_Z - (s + 1) * step_drop
        z_bot = -0.95
        y_center = 2.65 + (s + 0.5) * step_depth
        bm_step = bm_sand if s % 2 == 0 else bm_terra
        bmesh.ops.create_cube(
            bm_step,
            size=1.0,
            matrix=Matrix.Translation((0.0, y_center, 0.5 * (z_top + z_bot)))
            @ Matrix.Diagonal((4.68, step_depth + 0.02, z_top - z_bot, 1.0)),
        )
        # Left side river ghat descending west (X=-5.4 -> -6.8)
        if s < 5:
            x_center = -5.40 - (s + 0.5) * step_depth
            bmesh.ops.create_cube(
                bm_step,
                size=1.0,
                matrix=Matrix.Translation((x_center, -0.10, 0.5 * (z_top + z_bot)))
                @ Matrix.Diagonal((step_depth + 0.02, 7.20, z_top - z_bot, 1.0)),
            )

    # Ghat cheek walls & brass-crowned stone bollards flanking central stairs
    for sx in (-2.42, 2.42):
        bmesh.ops.create_cube(
            bm_terra,
            size=1.0,
            matrix=Matrix.Translation((sx, 3.68, -0.04)) @ Matrix.Diagonal((0.30, 2.25, 0.92, 1.0)),
        )
        for by in (2.72, 4.55):
            bz = STAGE_TOP_Z + 0.02 if by < 3.2 else -0.22
            bmesh.ops.create_cone(
                bm_terra,
                cap_ends=True,
                cap_tris=False,
                segments=16,
                radius1=0.14,
                radius2=0.11,
                depth=0.38,
                matrix=Matrix.Translation((sx, by, bz + 0.19)),
            )
            bmesh.ops.create_icosphere(
                bm_gold,
                subdivisions=2,
                radius=0.075,
                matrix=Matrix.Translation((sx, by, bz + 0.40)),
            )

    for bm_cur in (bm_trim, bm_sand, bm_gold, bm_terra):
        bmesh.ops.recalc_face_normals(bm_cur, faces=bm_cur.faces)

    _new_mesh_obj(col, "PavilionBorderTrim", bm_trim, [mats["TerracottaBrick"]], smooth=False, bevel_w=0.008)
    _new_mesh_obj(col, "GhatSandstoneInlay", bm_sand, [mats["SandstoneGhat"]], smooth=False)
    _new_mesh_obj(col, "LotusBrassInlay", bm_gold, [mats["BrushedGold"]], smooth=True)
    _new_mesh_obj(col, "TerracottaGhatSteps", bm_terra, [mats["TerracottaCarved"]], smooth=False)
    return floor_obj, puddle_objs


def _add_carved_terracotta_column(
    bm_clay: bmesh.types.BMesh,
    bm_trim: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z_base: float,
    height: float = 3.10,
    radius: float = 0.21,
) -> Vector:
    """Build a carved Bengal terracotta pillar with octagonal plinth, banded shaft & lotus capital."""
    # Stepped octagonal plinth (z_base .. z_base + 0.34)
    bmesh.ops.create_cone(
        bm_trim,
        cap_ends=True,
        cap_tris=False,
        segments=8,
        radius1=radius * 1.65,
        radius2=radius * 1.52,
        depth=0.18,
        matrix=Matrix.Translation((cx, cy, z_base + 0.09)),
    )
    bmesh.ops.create_cone(
        bm_clay,
        cap_ends=True,
        cap_tris=False,
        segments=8,
        radius1=radius * 1.42,
        radius2=radius * 1.24,
        depth=0.16,
        matrix=Matrix.Translation((cx, cy, z_base + 0.26)),
    )

    # Carved banded octagonal/fluted shaft
    shaft_z0 = z_base + 0.34
    shaft_h = height - 0.68
    bmesh.ops.create_cone(
        bm_clay,
        cap_ends=True,
        cap_tris=False,
        segments=12,
        radius1=radius,
        radius2=radius * 0.88,
        depth=shaft_h,
        matrix=Matrix.Translation((cx, cy, shaft_z0 + shaft_h * 0.5)),
    )
    # Decorative carved terracotta collar rings along shaft
    for frac in (0.18, 0.50, 0.82):
        rz = shaft_z0 + shaft_h * frac
        r_ring = radius * (1.08 - 0.08 * frac)
        bmesh.ops.create_cone(
            bm_trim,
            cap_ends=True,
            cap_tris=False,
            segments=16,
            radius1=r_ring * 1.06,
            radius2=r_ring * 1.06,
            depth=0.07,
            matrix=Matrix.Translation((cx, cy, rz)),
        )

    # Lotus capital + abacus block
    cap_z0 = shaft_z0 + shaft_h
    bmesh.ops.create_cone(
        bm_clay,
        cap_ends=True,
        cap_tris=False,
        segments=16,
        radius1=radius * 0.88,
        radius2=radius * 1.42,
        depth=0.22,
        matrix=Matrix.Translation((cx, cy, cap_z0 + 0.11)),
    )
    bmesh.ops.create_cube(
        bm_trim,
        size=1.0,
        matrix=Matrix.Translation((cx, cy, cap_z0 + 0.28)) @ Matrix.Diagonal((radius * 2.9, radius * 2.9, 0.12, 1.0)),
    )
    return Vector((cx, cy, z_base + height))


def _add_cusped_bengal_arch(
    bm_arch: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    z_spring: float,
    z_top: float,
    thickness: float = 0.34,
    n_cusps: int = 5,
) -> None:
    """Build a multi-foil scalloped Bengal terracotta khilan arch spanning between p0 and p1."""
    span_vec = Vector((p1.x - p0.x, p1.y - p0.y, 0.0))
    span_len = span_vec.length
    if span_len < 0.2:
        return
    u_dir = span_vec.normalized()
    n_dir = Vector((-u_dir.y, u_dir.x, 0.0)) * (thickness * 0.5)
    p_mid = 0.5 * (Vector((p0.x, p0.y, 0.0)) + Vector((p1.x, p1.y, 0.0)))

    clear_half = max(0.3, span_len * 0.5 - 0.18)
    arch_rise = max(0.45, (z_top - z_spring) - 0.32)

    n_seg = 36
    v_f_in, v_b_in, v_f_top, v_b_top = [], [], [], []
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        ang = math.pi * (1.0 - t)  # pi .. 0
        x_off = clear_half * math.cos(ang)
        # Multi-foil cusped intrados modulation
        scallop = 0.065 * abs(math.sin(n_cusps * math.pi * t))
        z_in = z_spring + arch_rise * (math.sin(ang) ** 0.85) - scallop
        base_pt = p_mid + u_dir * x_off
        pf = base_pt + n_dir
        pb = base_pt - n_dir
        v_f_in.append(bm_arch.verts.new((pf.x, pf.y, z_in)))
        v_b_in.append(bm_arch.verts.new((pb.x, pb.y, z_in)))
        v_f_top.append(bm_arch.verts.new((pf.x, pf.y, z_top)))
        v_b_top.append(bm_arch.verts.new((pb.x, pb.y, z_top)))

    for i in range(n_seg):
        bm_arch.faces.new((v_f_in[i], v_f_in[i + 1], v_f_top[i + 1], v_f_top[i]))
        bm_arch.faces.new((v_b_in[i + 1], v_b_in[i], v_b_top[i], v_b_top[i + 1]))
        bm_arch.faces.new((v_b_in[i], v_b_in[i + 1], v_f_in[i + 1], v_f_in[i]))
        bm_arch.faces.new((v_f_top[i], v_f_top[i + 1], v_b_top[i + 1], v_b_top[i]))
    bm_arch.faces.new((v_b_in[0], v_f_in[0], v_f_top[0], v_b_top[0]))
    bm_arch.faces.new((v_f_in[-1], v_b_in[-1], v_b_top[-1], v_f_top[-1]))


def _build_pavilion_arches_and_columns(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> list[tuple[float, float, float]]:
    """Load forma bengal_pavilion.glb flush on STAGE_TOP_Z (fallback to procedural columns/arches)."""
    arch_centers = [
        (-3.75, 3.12, 4.20),
        (0.0, 3.12, 4.55),
        (3.75, 3.12, 4.20),
        (-4.72, 1.92, 4.20),
        (-4.72, -0.48, 4.20),
        (4.72, 1.92, 4.20),
        (4.72, -0.48, 4.20),
    ]
    pavilion_glb = FORMA_OUT_DIR / "bengal_pavilion.glb"
    if pavilion_glb.exists():
        res = import_glb_asset(
            pavilion_glb,
            col,
            name_prefix="BengalPavilion",
            location=(0.0, 0.0, STAGE_TOP_Z),
            rot_z_deg=0.0,
            scale=1.0,
            align_bottom_z=True,
            recenter_xy=False,
            material_map={
                "TerracottaCarved": mats["TerracottaCarved"],
                "TerracottaTrim": mats["TerracottaBrick"],
            },
            shadow_caster=True,
        )
        pmin, pmax = res["bounds"]
        print(
            f"[shodoritu_common] Loaded {pavilion_glb.name}: "
            f"X=[{pmin.x:.3f},{pmax.x:.3f}], Y=[{pmin.y:.3f},{pmax.y:.3f}], Z=[{pmin.z:.3f},{pmax.z:.3f}]"
        )
        return arch_centers

    bm_clay = bmesh.new()
    bm_trim = bmesh.new()

    # Column grid: open central river vista between (-2.55, 3.25) and (2.55, 3.25)
    col_specs = [
        # Rear arcade left & right of central ghat opening
        (-4.95, 3.25, 3.10),
        (-2.55, 3.25, 3.10),
        (2.55, 3.25, 3.10),
        (4.95, 3.25, 3.10),
        # Side colonnade returns (keeping left/right front open for wide camera sightlines)
        (-4.95, 0.75, 3.10),
        (-4.95, -1.75, 3.10),
        (4.95, 0.75, 3.10),
        (4.95, -1.75, 3.10),
    ]

    cap_tops: list[Vector] = []
    for cx, cy, ch in col_specs:
        cap_tops.append(_add_carved_terracotta_column(bm_clay, bm_trim, cx, cy, STAGE_TOP_Z, height=ch, radius=0.20))

    # Cusped terracotta arches spanning bays (z_spring=3.19, z_top=4.35 for wings; high z_top=4.65 for central ghat!)
    arch_bays = [
        (0, 1, 3.16, 4.35, 5),  # Rear left wing
        (1, 2, 3.28, 4.68, 7),  # Grand high central ghat portal (frames river & sky!)
        (2, 3, 3.16, 4.35, 5),  # Rear right wing
        (0, 4, 3.16, 4.35, 5),  # Left rear-mid wing
        (4, 5, 3.16, 4.35, 5),  # Left mid-front wing
        (3, 6, 3.16, 4.35, 5),  # Right rear-mid wing
        (6, 7, 3.16, 4.35, 5),  # Right mid-front wing
    ]
    arch_centers: list[tuple[float, float, float]] = []
    for i0, i1, z_sp, z_tp, n_cusp in arch_bays:
        p0 = Vector((col_specs[i0][0], col_specs[i0][1], 0.0))
        p1 = Vector((col_specs[i1][0], col_specs[i1][1], 0.0))
        _add_cusped_bengal_arch(bm_clay, p0, p1, z_sp, z_tp, thickness=0.34, n_cusps=n_cusp)
        arch_centers.append((0.5 * (p0.x + p1.x), 0.5 * (p0.y + p1.y), z_tp - 0.15))

    # Curved Bengal Chala cornice beam crowning left, rear, and right wings
    for (x0, y0, x1, y1, z_c, w_beam) in (
        (-5.25, 3.25, -2.45, 3.25, 4.46, 0.50),
        (2.45, 3.25, 5.25, 3.25, 4.46, 0.50),
        (-2.55, 3.25, 2.55, 3.25, 4.78, 0.52),
        (-4.95, -2.05, -4.95, 3.45, 4.46, 0.50),
        (4.95, -2.05, 4.95, 3.45, 4.46, 0.50),
    ):
        vx, vy = x1 - x0, y1 - y0
        length = math.hypot(vx, vy)
        ang = math.atan2(vy, vx)
        # Gentle traditional Bengal curved eave droop at outer corners
        n_seg = 12
        for k in range(n_seg):
            u0 = k / float(n_seg)
            u1 = (k + 1) / float(n_seg)
            um = 0.5 * (u0 + u1)
            sag = -0.10 * ((2.0 * um - 1.0) ** 2)
            mx = x0 + vx * um
            my = y0 + vy * um
            bmesh.ops.create_cube(
                bm_trim,
                size=1.0,
                matrix=Matrix.Translation((mx, my, z_c + sag))
                @ Matrix.Rotation(ang, 4, "Z")
                @ Matrix.Diagonal((length / n_seg + 0.03, w_beam, 0.22, 1.0)),
            )

    bmesh.ops.recalc_face_normals(bm_clay, faces=bm_clay.faces)
    bmesh.ops.recalc_face_normals(bm_trim, faces=bm_trim.faces)
    _new_mesh_obj(col, "PavilionTerracottaArches", bm_clay, [mats["TerracottaCarved"]], smooth=False)
    _new_mesh_obj(col, "PavilionTerracottaCornice", bm_trim, [mats["TerracottaBrick"]], smooth=False, bevel_w=0.008)
    return arch_centers


def _build_river_and_distant_shore(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Build animated river plane around rear/left ghat + distant Bengal delta horizon shore."""
    bm_water = bmesh.new()
    # Grid river plane (X=-46..+46, Y=-10..+66) at WATER_Z=-0.52 so EEVEE reflections & bumps stay crisp
    nx, ny = 36, 32
    x0, x1 = -46.0, 46.0
    y0, y1 = -10.0, 66.0
    grid: list[list[bmesh.types.BMVert]] = []
    for j in range(ny + 1):
        vy = y0 + (y1 - y0) * (j / float(ny))
        row = []
        for i in range(nx + 1):
            vx = x0 + (x1 - x0) * (i / float(nx))
            row.append(bm_water.verts.new((vx, vy, WATER_Z)))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm_water.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm_water, faces=bm_water.faces)
    water_obj = _new_mesh_obj(col, "BengalRiverWaterPlane", bm_water, [mats["RiverWater"]], smooth=True)

    # Distant soft Bengal delta riverbank across far horizon (Y=32..52)
    bm_shore = bmesh.new()
    n_s = 48
    v_near, v_far = [], []
    for i in range(n_s + 1):
        u = i / float(n_s)
        sx = -44.0 + 88.0 * u
        sy_near = 29.0 + 3.5 * math.sin(u * 4.5 + 0.4)
        sy_far = 52.0
        ridge_z = -0.05 + 0.55 * (0.5 + 0.5 * math.sin(u * 9.0)) + 0.30 * math.cos(u * 17.0)
        v_near.append(bm_shore.verts.new((sx, sy_near, WATER_Z - 0.10)))
        v_far.append(bm_shore.verts.new((sx, sy_far, ridge_z)))
    for i in range(n_s):
        bm_shore.faces.new((v_near[i], v_near[i + 1], v_far[i + 1], v_far[i]))
    bmesh.ops.recalc_face_normals(bm_shore, faces=bm_shore.faces)
    _new_mesh_obj(col, "DistantRiverbankShore", bm_shore, [mats["DistantShore"]], smooth=True)
    return water_obj


def _build_right_astrolabe_clock(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    clock_timeline: dict[str, Any],
) -> bpy.types.Object:
    """Mount the 53-EDO Harmonic Astrolabe on a carved terracotta & brass pedestal column on the right."""
    anchor_clock = harmonic_clock_53edo.build_instrument(
        mats,
        clock_timeline,
        collection_name="HarmonicClock53EDO",
        anchor_location=CLOCK_ANCHOR,
        anchor_rotation_z_deg=CLOCK_ROT_Z_DEG,
        anchor_scale=CLOCK_SCALE,
        include_stand=False,
        orientation="vertical",
    )

    bm_col = bmesh.new()
    bm_brass = bmesh.new()
    cx, cy, _ = CLOCK_ANCHOR
    rot_rad = math.radians(CLOCK_ROT_Z_DEG)
    mat_rot = Matrix.Rotation(rot_rad, 4, "Z")

    def to_w(lx: float, ly: float, lz: float) -> Vector:
        v = mat_rot @ Vector((lx, ly, 0.0))
        return Vector((cx + v.x, cy + v.y, lz))

    # Carved terracotta pedestal column from z=STAGE_TOP_Z to z=1.18m
    bmesh.ops.create_cone(
        bm_col,
        cap_ends=True,
        cap_tris=False,
        segments=8,
        radius1=0.34,
        radius2=0.30,
        depth=0.14,
        matrix=Matrix.Translation((cx, cy, STAGE_TOP_Z + 0.07)) @ mat_rot,
    )
    bmesh.ops.create_cone(
        bm_col,
        cap_ends=True,
        cap_tris=False,
        segments=12,
        radius1=0.18,
        radius2=0.15,
        depth=0.92,
        matrix=Matrix.Translation((cx, cy, STAGE_TOP_Z + 0.60)) @ mat_rot,
    )
    bmesh.ops.create_cone(
        bm_brass,
        cap_ends=True,
        cap_tris=False,
        segments=16,
        radius1=0.22,
        radius2=0.24,
        depth=0.08,
        matrix=Matrix.Translation((cx, cy, STAGE_TOP_Z + 1.08)) @ mat_rot,
    )

    # Rear brass yoke cradle gripping the Astrolabe dial cleanly from behind
    dial_cz = CLOCK_ANCHOR[2] + harmonic_clock_53edo.DIAL_CENTER_Z * CLOCK_SCALE
    cradle_r = (harmonic_clock_53edo.BEZEL_RADIUS + 0.12) * CLOCK_SCALE
    bezel_r = harmonic_clock_53edo.BEZEL_RADIUS * CLOCK_SCALE
    y_back = 0.14

    neck_pts = [
        to_w(0.0, 0.0, STAGE_TOP_Z + 1.10),
        to_w(0.0, 0.08, STAGE_TOP_Z + 1.24),
        to_w(0.0, y_back, dial_cz - cradle_r),
    ]
    for i in range(len(neck_pts) - 1):
        _add_cylinder_between(bm_brass, neck_pts[i], neck_pts[i + 1], 0.048 - i * 0.008, 0.040 - i * 0.006, n_sides=14)

    n_arc, n_tube = 24, 10
    arc_rings = []
    for i in range(n_arc + 1):
        ang = math.radians(-144.0 + i * (108.0 / n_arc))
        lx = cradle_r * math.cos(ang)
        lz = dial_cz + cradle_r * math.sin(ang)
        cpt = to_w(lx, y_back, lz)
        rad_dir = (mat_rot @ Vector((math.cos(ang), 0.0, math.sin(ang)))).normalized()
        y_dir = (mat_rot @ Vector((0.0, 1.0, 0.0))).normalized()
        ring = [
            bm_brass.verts.new(cpt + rad_dir * (0.022 * math.cos(2.0 * math.pi * j / n_tube)) + y_dir * (0.022 * math.sin(2.0 * math.pi * j / n_tube)))
            for j in range(n_tube)
        ]
        arc_rings.append(ring)
    _loft_rings(bm_brass, arc_rings, cap_start=True, cap_end=True)

    for deg in (-144.0, -36.0):
        ang = math.radians(deg)
        p_out = to_w(cradle_r * math.cos(ang), y_back, dial_cz + cradle_r * math.sin(ang))
        p_bez = to_w(bezel_r * math.cos(ang), 0.0, dial_cz + bezel_r * math.sin(ang))
        _add_cylinder_between(bm_brass, p_out, p_bez, 0.020, 0.018, n_sides=10)

    bmesh.ops.recalc_face_normals(bm_col, faces=bm_col.faces)
    bmesh.ops.recalc_face_normals(bm_brass, faces=bm_brass.faces)
    _new_mesh_obj(col, "AstrolabeTerracottaColumn", bm_col, [mats["TerracottaCarved"]], smooth=False)
    _new_mesh_obj(col, "AstrolabeBrassYoke", bm_brass, [mats["BrushedGold"]], smooth=True)
    return anchor_clock


def _build_prodip_oil_lamps(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    energy: float,
    total_frames: int,
) -> tuple[list[bpy.types.Object], list[bpy.types.Object]]:
    """Build 6 traditional Bengal brass prodip oil lamps on low pedestals with warm flickering flames."""
    lamp_positions = [
        (-2.15, 2.48, STAGE_TOP_Z, 0.22),
        (2.15, 2.48, STAGE_TOP_Z, 0.22),
        (-4.35, 1.05, STAGE_TOP_Z, 0.28),
        (4.35, 1.05, STAGE_TOP_Z, 0.28),
        (-3.65, -2.05, STAGE_TOP_Z, 0.16),
        (3.55, -2.05, STAGE_TOP_Z, 0.16),
    ]
    bm_brass = bmesh.new()
    bm_terra = bmesh.new()
    flame_objs: list[bpy.types.Object] = []
    light_objs: list[bpy.types.Object] = []

    for idx, (lx, ly, lz, ped_h) in enumerate(lamp_positions):
        # Terracotta/stone low lamp pedestal
        bmesh.ops.create_cone(
            bm_terra,
            cap_ends=True,
            cap_tris=False,
            segments=12,
            radius1=0.115,
            radius2=0.092,
            depth=ped_h,
            matrix=Matrix.Translation((lx, ly, lz + ped_h * 0.5)),
        )
        dish_z = lz + ped_h + 0.025
        # Brass prodip saucer & pinched oil bowl
        bmesh.ops.create_cone(
            bm_brass,
            cap_ends=True,
            cap_tris=False,
            segments=20,
            radius1=0.048,
            radius2=0.095,
            depth=0.036,
            matrix=Matrix.Translation((lx, ly, dish_z)),
        )
        # Wick spout extending slightly forward (-Y)
        bmesh.ops.create_cone(
            bm_brass,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.024,
            radius2=0.008,
            depth=0.065,
            matrix=Matrix.Translation((lx, ly - 0.088, dish_z + 0.012)) @ Matrix.Rotation(math.radians(78.0), 4, "X"),
        )

        # Glowing teardrop flame
        bm_f = bmesh.new()
        bmesh.ops.create_cone(
            bm_f,
            cap_ends=True,
            cap_tris=False,
            segments=12,
            radius1=0.016,
            radius2=0.002,
            depth=0.052,
            matrix=Matrix.Translation((0.0, 0.0, 0.024)),
        )
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        f_obj = _new_mesh_obj(col, f"ProdipFlame_{idx}", bm_f, [mats["ProdipFlame"]], smooth=True)
        f_obj.location = (lx, ly - 0.096, dish_z + 0.016)
        flame_objs.append(f_obj)

        # Subtle organic flame flicker
        for fnum in range(1, total_frames + 1, 4):
            flick = 0.88 + 0.20 * math.sin(fnum * 0.48 + idx * 1.3) + 0.08 * math.cos(fnum * 1.1 + idx)
            f_obj.scale = (1.0, 1.0, flick)
            f_obj.keyframe_insert(data_path="scale", frame=fnum)

        # Warm point light
        ldata = bpy.data.lights.new(name=f"ProdipLight_{idx}", type="POINT")
        ldata.energy = float(energy)
        ldata.color = (1.0, 0.66, 0.24)
        ldata.shadow_soft_size = 0.14
        lobj = bpy.data.objects.new(name=f"ProdipLight_{idx}", object_data=ldata)
        lobj.location = (lx, ly - 0.096, dish_z + 0.08)
        col.objects.link(lobj)
        light_objs.append(lobj)

    bmesh.ops.recalc_face_normals(bm_brass, faces=bm_brass.faces)
    bmesh.ops.recalc_face_normals(bm_terra, faces=bm_terra.faces)
    _new_mesh_obj(col, "ProdipBrassLamps", bm_brass, [mats["PolishedBrass"]], smooth=True)
    _new_mesh_obj(col, "ProdipPedestals", bm_terra, [mats["TerracottaBrick"]], smooth=False)
    return light_objs, flame_objs


def _setup_pavilion_lights_and_camera(
    col: bpy.types.Collection,
    palette: dict[str, Any],
    total_frames: int,
) -> dict[str, Any]:
    """Configure directional Sun, Courtyard Fill, River Rim, and elevated camera above bottom scroll."""
    # Directional Sun/Moon key light
    sun_data = bpy.data.lights.new(name="BengalSunLight", type="SUN")
    sun_data.energy = float(palette.get("sun_energy", 2.8))
    sun_data.color = palette.get("sun_color", (1.0, 0.88, 0.72))
    sun_data.angle = math.radians(3.5)
    sun_obj = bpy.data.objects.new(name="BengalSunLight", object_data=sun_data)
    elev = math.radians(float(palette.get("sun_elevation_deg", 26.0)))
    azim = math.radians(float(palette.get("sun_azimuth_deg", -40.0)))
    sun_dir = Vector((math.sin(azim) * math.cos(elev), math.cos(azim) * math.cos(elev), math.sin(elev)))
    sun_obj.location = sun_dir * 18.0
    sun_obj.rotation_euler = (-sun_dir).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(sun_obj)

    target = (0.0, 0.4, 0.90)
    fill_obj = common._add_area_light(
        col,
        "CourtyardFillLight",
        (-1.4, -6.2, 4.8),
        target,
        energy=float(palette.get("fill_energy", 950.0)),
        color=palette.get("fill_color", (0.88, 0.92, 1.0)),
        size=5.4,
    )
    rim_obj = common._add_area_light(
        col,
        "RiverRimLight",
        (0.6, 6.4, 3.8),
        target,
        energy=float(palette.get("rim_energy", 850.0)),
        color=palette.get("rim_color", (1.0, 0.80, 0.56)),
        size=4.8,
    )
    common._add_area_light(
        col,
        "StageFrontKey",
        (2.8, -5.8, 3.4),
        (0.0, 0.2, 0.85),
        energy=float(palette.get("fill_energy", 950.0)) * 0.55,
        color=palette.get("sun_color", (1.0, 0.90, 0.78)),
        size=3.6,
    )

    # Camera framed cleanly above the bottom ~15% gilded scroll bar
    cam_target = tuple(palette.get("camera_target", (0.15, 0.85, 1.12)))
    az0, az1 = palette.get("camera_orbit_az_deg", (-6.0, 6.0))
    dist = float(palette.get("camera_dist", 10.6))
    cz0, cz1 = palette.get("camera_z", (3.24, 3.44))
    lens_mm = float(palette.get("camera_lens_mm", 29.0))

    def _polar(az_deg: float, d: float, z: float) -> tuple[float, float, float]:
        r = math.radians(az_deg)
        return (cam_target[0] + d * math.sin(r), cam_target[1] - d * math.cos(r), z)

    mid_f = max(2, total_frames // 2)
    az_mid = 0.5 * (az0 + az1)
    cz_mid = 0.5 * (cz0 + cz1)
    cam_kfs = [
        (1, _polar(az0, dist, cz0)),
        (mid_f, _polar(az_mid, dist - 0.15, cz_mid)),
        (max(2, total_frames), _polar(az1, dist, cz1)),
    ]
    cam_obj = common.setup_orbit_camera(cam_target, cam_kfs, lens_mm=lens_mm, dof_fstop=8.0)

    return {
        "sun_light": sun_obj,
        "fill_light": fill_obj,
        "rim_light": rim_obj,
        "camera": cam_obj,
    }


def build_bengal_pavilion_base(
    season_palette: dict[str, Any] | None = None,
    *,
    timeline: dict[str, Any] | None = None,
    start_s: float | None = None,
    dur_s: float | None = None,
    fps: int = 24,
    width: int = 1280,
    height: int = 720,
    samples: int = 20,
    reset: bool = True,
) -> dict[str, Any]:
    """Build the terracotta Bengal river-ghat pavilion, Astrolabe clock, prodip lamps, water & camera."""
    global _ACTIVE_CLIP_WINDOW
    pal = dict(season_palette or {})
    s_key = str(pal.get("season_key", "")).strip().lower()
    if s_key in DEFAULT_SEASON_PALETTES:
        merged = dict(DEFAULT_SEASON_PALETTES[s_key])
        merged.update(pal)
        pal = merged

    if start_s is None:
        start_s = float(pal.get("start_s", SEASON_WINDOWS.get(s_key, (0.0, 3.0))[0]))
    if dur_s is None:
        dur_s = float(pal.get("dur_s", SEASON_WINDOWS.get(s_key, (0.0, 3.0))[1]))
    _ACTIVE_CLIP_WINDOW = (float(start_s), float(dur_s))

    total_frames = max(1, math.ceil(float(dur_s) * fps))
    if reset:
        scene = common.reset_scene(fps=fps, res_x=width, res_y=height, taa_samples=samples)
    else:
        scene = bpy.context.scene
        scene.render.fps = fps
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.eevee.taa_render_samples = samples
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.view_settings.exposure = float(pal.get("exposure", -0.22))

    _setup_bengal_sky_world(scene, pal)
    mats = _build_pavilion_materials(pal, total_frames)

    col = bpy.data.collections.new("BengalPavilionBase")
    scene.collection.children.link(col)

    floor_obj, puddle_objs = _build_courtyard_and_ghat(col, mats)
    arch_centers = _build_pavilion_arches_and_columns(col, mats)
    water_obj = _build_river_and_distant_shore(col, mats)

    clock_tl = timeline if timeline is not None else slice_score_timeline(start_s=start_s, dur_s=dur_s, fps=fps)
    clock_anchor = _build_right_astrolabe_clock(col, mats, clock_tl)
    prodip_lights, prodip_flames = _build_prodip_oil_lamps(
        col,
        mats,
        energy=float(pal.get("prodip_energy", 50.0)),
        total_frames=total_frames,
    )
    rig_objs = _setup_pavilion_lights_and_camera(col, pal, total_frames)

    return {
        "collection": col,
        "mats": mats,
        "palette": pal,
        "start_s": float(start_s),
        "dur_s": float(dur_s),
        "fps": fps,
        "total_frames": total_frames,
        "floor_obj": floor_obj,
        "puddle_objs": puddle_objs,
        "water_obj": water_obj,
        "arch_centers": arch_centers,
        "clock_anchor": clock_anchor,
        "prodip_lights": prodip_lights,
        "prodip_flames": prodip_flames,
        **rig_objs,
    }


# ---------------------------------------------------------------------------
# Procedural Bengal Folk Instrument Builders (Ektara, Dotara, Bansuri Flute, Celesta)
# ---------------------------------------------------------------------------

def _animate_glow_string(
    str_obj: bpy.types.Object,
    kb: bpy.types.ShapeKey,
    notes: list[dict[str, Any]],
    idle_rgb: tuple[float, float, float],
    fps: int,
    total_frames: int,
    *,
    drone_pulse: bool = False,
) -> None:
    """Animate string luminous glow + StandingWaveEnvelope vibration from score notes or gentle drone."""
    if not notes and not drone_pulse:
        return
    if not notes and drone_pulse:
        # Gentle sympathetic Baul drone vibration across clip
        for fnum in range(1, total_frames + 1, 3):
            ph = 0.5 + 0.5 * math.sin(fnum * 0.45)
            str_obj.color = (*idle_rgb, 0.14 + 0.48 * ph)
            str_obj.keyframe_insert(data_path="color", frame=fnum)
            kb.value = 0.25 + 0.55 * ph
            kb.keyframe_insert(data_path="value", frame=fnum)
        _clamp_shape_key_handles(str_obj)
        return

    const_frames: set[int] = {1}
    str_obj.color = (*idle_rgb, 0.08)
    str_obj.keyframe_insert(data_path="color", frame=1)
    kb.value = 0.0
    kb.keyframe_insert(data_path="value", frame=1)

    for ev in notes:
        f0 = common.sec_to_frame(float(ev["start_s"]), fps)
        f1 = max(f0 + 2, common.sec_to_frame(float(ev["end_s"]), fps))
        if f0 > total_frames:
            continue
        col_rgb = common.vivid_53edo_color(int(ev["step"]))
        vel = max(0.35, min(1.0, float(ev.get("vel", 0.8))))
        f_pre = max(1, f0 - 1)
        const_frames.add(f_pre)
        str_obj.color = (*col_rgb, 0.08)
        str_obj.keyframe_insert(data_path="color", frame=f_pre)
        str_obj.color = (*col_rgb, 0.35 + 0.60 * vel)
        str_obj.keyframe_insert(data_path="color", frame=f0)
        kb.value = 0.0
        kb.keyframe_insert(data_path="value", frame=f_pre)
        kb.value = 0.55 + 0.45 * vel
        kb.keyframe_insert(data_path="value", frame=min(total_frames, f0 + 2))
        f_end = min(total_frames, f1)
        str_obj.color = (*idle_rgb, 0.10)
        str_obj.keyframe_insert(data_path="color", frame=f_end)
        kb.value = 0.0
        kb.keyframe_insert(data_path="value", frame=f_end)

    for idx_ch in range(3):
        common.set_constant_segment(str_obj, "color", idx_ch, const_frames)
    _clamp_shape_key_handles(str_obj)


def build_ektara(
    loc: tuple[float, ...],
    rot_z: float = 0.0,
    *,
    scale: float = 1.0,
    timeline: dict[str, Any] | None = None,
    mats: dict[str, bpy.types.Material] | None = None,
    glow: bool = True,
    collection_name: str = "EktaraBengal",
) -> bpy.types.Object:
    """Build a detailed Bengal Gourd Ektara on a carved stand seated flush on STAGE_TOP_Z=0.09."""
    lx, ly, lz_off = _normalize_loc(loc, 0.0)
    mats = mats or common.create_studio_materials()
    gourd_mat = mats.get("GourdAmber", mats["WarmMahogany"])
    bamboo_mat = mats.get("BambooWood", mats["AntiqueSpruce"])

    col = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(col)

    # Stand ring flush at z = STAGE_TOP_Z (0.09)
    bm_stand = bmesh.new()
    bmesh.ops.create_cone(
        bm_stand,
        cap_ends=True,
        cap_tris=False,
        segments=24,
        radius1=0.135,
        radius2=0.115,
        depth=0.026,
        matrix=Matrix.Translation((0.0, 0.0, STAGE_TOP_Z + 0.013)),
    )
    _new_mesh_obj(col, f"{collection_name}_Stand", bm_stand, [mats["DarkRosewood"]], smooth=True)

    # Gourd resonator body
    gourd_cz = STAGE_TOP_Z + 0.13
    bm_gourd = bmesh.new()
    n_u, n_seg = 16, 24
    g_rings = []
    for i in range(n_u):
        t = i / float(n_u - 1)
        zg = gourd_cz - 0.105 + t * 0.21
        rad = 0.044 + 0.105 * math.sin(math.pi * (0.12 + 0.76 * t))
        if i == n_u - 1:
            rad = 0.102
        g_rings.append(
            [
                bm_gourd.verts.new((rad * math.cos(2.0 * math.pi * k / n_seg), rad * math.sin(2.0 * math.pi * k / n_seg), zg))
                for k in range(n_seg)
            ]
        )
    _loft_rings(bm_gourd, g_rings, cap_start=True, cap_end=False)
    _new_mesh_obj(col, f"{collection_name}_GourdBody", bm_gourd, [gourd_mat], smooth=True)

    # Calfskin drumhead + brass ring
    skin_z = gourd_cz + 0.105
    bm_skin = bmesh.new()
    bmesh.ops.create_cone(
        bm_skin,
        cap_ends=True,
        cap_tris=False,
        segments=24,
        radius1=0.104,
        radius2=0.102,
        depth=0.010,
        matrix=Matrix.Translation((0.0, 0.0, skin_z)),
    )
    _new_mesh_obj(col, f"{collection_name}_Drumhead", bm_skin, [mats["CalfskinHead"]], smooth=True)

    # Split bamboo fork arms rising to top pegbox
    bm_fork = bmesh.new()
    top_z = STAGE_TOP_Z + 0.88
    for side in (-1.0, 1.0):
        f_rings = []
        for i in range(12):
            t = i / 11.0
            zf = gourd_cz + t * (top_z - gourd_cz)
            x_off = side * (0.130 * ((1.0 - t) ** 1.15) + 0.016 * t)
            f_rings.append(
                [
                    bm_fork.verts.new((x_off + 0.010 * math.cos(2.0 * math.pi * k / 10.0), 0.014 * math.sin(2.0 * math.pi * k / 10.0), zf))
                    for k in range(10)
                ]
            )
        _loft_rings(bm_fork, f_rings, cap_start=True, cap_end=True)
    _new_mesh_obj(col, f"{collection_name}_BambooFork", bm_fork, [bamboo_mat], smooth=True)

    # Brass collar bands & kunti tuning peg + carved peghead
    bm_brass = bmesh.new()
    bmesh.ops.create_cone(
        bm_brass,
        cap_ends=True,
        cap_tris=False,
        segments=24,
        radius1=0.108,
        radius2=0.106,
        depth=0.014,
        matrix=Matrix.Translation((0.0, 0.0, skin_z - 0.004)),
    )
    for zb in (top_z - 0.055, top_z - 0.006):
        bmesh.ops.create_cone(
            bm_brass,
            cap_ends=True,
            cap_tris=False,
            segments=16,
            radius1=0.030,
            radius2=0.028,
            depth=0.016,
            matrix=Matrix.Translation((0.0, 0.0, zb)),
        )
    bmesh.ops.create_cone(
        bm_brass,
        cap_ends=True,
        cap_tris=False,
        segments=12,
        radius1=0.0055,
        radius2=0.009,
        depth=0.11,
        matrix=Matrix.Translation((0.028, 0.0, top_z + 0.026)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    _new_mesh_obj(col, f"{collection_name}_BrassHardware", bm_brass, [mats["PolishedBrass"]], smooth=True)

    bm_cap = bmesh.new()
    bmesh.ops.create_cone(
        bm_cap,
        cap_ends=True,
        cap_tris=False,
        segments=8,
        radius1=0.034,
        radius2=0.022,
        depth=0.085,
        matrix=Matrix.Translation((0.0, 0.0, top_z + 0.030)),
    )
    _new_mesh_obj(col, f"{collection_name}_Pegbox", bm_cap, [mats["DarkRosewood"]], smooth=False)

    # Monochord string
    bm_str = bmesh.new()
    p_bot = Vector((0.0, 0.0, skin_z + 0.006))
    p_top = Vector((0.0, 0.0, top_z + 0.022))
    s_rings, ts_e = [], []
    for r_i in range(18):
        t = r_i / 17.0
        pt = p_bot.lerp(p_top, t)
        s_rings.append(
            [
                bm_str.verts.new((pt.x + 0.0022 * math.cos(2.0 * math.pi * k / 8.0), pt.y + 0.0022 * math.sin(2.0 * math.pi * k / 8.0), pt.z))
                for k in range(8)
            ]
        )
        ts_e.append(t)
    _loft_rings(bm_str, s_rings, cap_start=True, cap_end=True)

    str_mat = mats["LuminousElement"] if glow else mats["CopperString"]
    str_obj = _new_mesh_obj(col, f"{collection_name}_String", bm_str, [str_mat], smooth=True)
    idle_rgb = (1.0, 0.64, 0.16)
    str_obj.color = (*idle_rgb, 0.18 if glow else 0.0)
    kb = _add_standing_wave_envelope_key(str_obj, ts_e, 8, expand_factor=2.0)

    if glow:
        tl = timeline if timeline is not None else slice_score_timeline(track_ids={"ektara"})
        fps = int(tl.get("fps", 24))
        total_frames = int(tl.get("total_frames", bpy.context.scene.frame_end))
        _animate_glow_string(str_obj, kb, tl.get("notes", []), idle_rgb, fps, total_frames, drone_pulse=True)

    return common.parent_collection_to_anchor(
        col,
        f"{collection_name}_Anchor",
        location=(lx, ly, lz_off),
        rotation_z_deg=rot_z,
        scale=scale,
    )


def build_dotara(
    loc: tuple[float, ...],
    rot_z: float = 0.0,
    *,
    scale: float = 1.0,
    timeline: dict[str, Any] | None = None,
    mats: dict[str, bpy.types.Material] | None = None,
    glow: bool = True,
    collection_name: str = "DotaraBengal",
) -> bpy.types.Object:
    """Build a traditional Bengal 4-string Dotara lute on an angled wooden display cradle."""
    lx, ly, lz_off = _normalize_loc(loc, 0.0)
    mats = mats or common.create_studio_materials()
    wood_mat = mats.get("JackfruitWood", mats["WarmMahogany"])

    col = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(col)

    # Grounded wooden cradle at z=STAGE_TOP_Z (0.09)
    bm_stand = bmesh.new()
    bmesh.ops.create_cone(
        bm_stand,
        cap_ends=True,
        cap_tris=False,
        segments=24,
        radius1=0.18,
        radius2=0.15,
        depth=0.028,
        matrix=Matrix.Translation((0.0, 0.0, STAGE_TOP_Z + 0.014)),
    )
    _add_cylinder_between(bm_stand, Vector((0.0, 0.04, STAGE_TOP_Z + 0.026)), Vector((0.0, 0.14, STAGE_TOP_Z + 0.44)), 0.018, 0.014)
    _add_cylinder_between(bm_stand, Vector((-0.09, -0.02, STAGE_TOP_Z + 0.19)), Vector((0.09, -0.02, STAGE_TOP_Z + 0.19)), 0.012, 0.012)
    _new_mesh_obj(col, f"{collection_name}_Cradle", bm_stand, [mats["DarkRosewood"]], smooth=True)

    # Local tilted frame for the Dotara body & neck (leaning gracefully back ~32 deg, facing -Y camera)
    body_pivot = bpy.data.objects.new(f"{collection_name}_TiltPivot", None)
    body_pivot.location = (0.0, -0.02, STAGE_TOP_Z + 0.22)
    body_pivot.rotation_euler = (math.radians(-30.0), 0.0, math.radians(-12.0))
    col.objects.link(body_pivot)

    # Sculpted teardrop jackfruit-wood resonator bowl (z_local = -0.14 .. +0.26)
    bm_body = bmesh.new()
    n_u, n_seg = 18, 24
    b_rings = []
    for i in range(n_u):
        t = i / float(n_u - 1)
        zl = -0.14 + t * 0.40
        # Teardrop profile: rounded belly at t=0.35, narrowing cleanly into neck at t=1.0
        rx = 0.016 + 0.118 * (math.sin(math.pi * (t ** 0.72)) ** 0.88)
        ry_back = 0.014 + 0.095 * (math.sin(math.pi * (t ** 0.72)) ** 0.90)
        ring = []
        for k in range(n_seg):
            ang = 2.0 * math.pi * k / n_seg
            px = rx * math.cos(ang)
            py = (ry_back * math.sin(ang)) if math.sin(ang) >= 0.0 else (0.018 * math.sin(ang))
            ring.append(bm_body.verts.new((px, py, zl)))
        b_rings.append(ring)
    _loft_rings(bm_body, b_rings, cap_start=True, cap_end=True)

    # Tapered neck (z_local = 0.24 .. 0.74)
    _add_cylinder_between(bm_body, Vector((0.0, 0.015, 0.24)), Vector((0.0, 0.008, 0.74)), 0.032, 0.020, n_sides=14)

    # Curved Bengal Mayur/scroll pegbox (z_local = 0.74 .. 0.92)
    peg_pts = [
        Vector((0.0, 0.006, 0.74)),
        Vector((0.0, 0.018, 0.80)),
        Vector((0.0, 0.038, 0.87)),
        Vector((0.0, 0.012, 0.92)),
        Vector((0.0, -0.022, 0.90)),
    ]
    for i in range(len(peg_pts) - 1):
        _add_cylinder_between(bm_body, peg_pts[i], peg_pts[i + 1], 0.020 - i * 0.002, 0.018 - i * 0.002, n_sides=12)

    body_obj = _new_mesh_obj(col, f"{collection_name}_BodyAndNeck", bm_body, [wood_mat], smooth=True)
    body_obj.parent = body_pivot

    # Calfskin parchment belly soundboard + fretless fingerboard plate
    bm_skin = bmesh.new()
    s_verts_f = []
    for i in range(14):
        t = i / 13.0
        zl = -0.10 + t * 0.34
        rx = 0.020 + 0.095 * math.sin(math.pi * (t ** 0.72))
        s_verts_f.append((bm_skin.verts.new((-rx, -0.017, zl)), bm_skin.verts.new((rx, -0.017, zl))))
    for i in range(len(s_verts_f) - 1):
        bm_skin.faces.new((s_verts_f[i][0], s_verts_f[i][1], s_verts_f[i + 1][1], s_verts_f[i + 1][0]))
    bmesh.ops.recalc_face_normals(bm_skin, faces=bm_skin.faces)
    skin_obj = _new_mesh_obj(col, f"{collection_name}_SkinBelly", bm_skin, [mats["CalfskinHead"]], smooth=True)
    skin_obj.parent = body_pivot

    # Brass fingerboard plate, bridge & 4 lateral tuning pegs
    bm_brass = bmesh.new()
    bmesh.ops.create_cube(
        bm_brass,
        size=1.0,
        matrix=Matrix.Translation((0.0, -0.014, 0.49)) @ Matrix.Diagonal((0.036, 0.006, 0.46, 1.0)),
    )
    bmesh.ops.create_cube(
        bm_brass,
        size=1.0,
        matrix=Matrix.Translation((0.0, -0.024, 0.02)) @ Matrix.Diagonal((0.056, 0.016, 0.014, 1.0)),
    )
    for p_i in range(4):
        side = -1.0 if p_i % 2 == 0 else 1.0
        pz = 0.76 + p_i * 0.032
        _add_cylinder_between(bm_brass, Vector((0.0, 0.012, pz)), Vector((side * 0.068, 0.012, pz)), 0.005, 0.009, n_sides=10)
    brass_obj = _new_mesh_obj(col, f"{collection_name}_HardwareAndPegs", bm_brass, [mats["PolishedBrass"]], smooth=True)
    brass_obj.parent = body_pivot

    # 4 luminous strings
    tl = timeline if timeline is not None else slice_score_timeline(track_ids={"dotara"})
    fps = int(tl.get("fps", 24))
    total_frames = int(tl.get("total_frames", bpy.context.scene.frame_end))
    notes_by_str: list[list[dict[str, Any]]] = [[] for _ in range(4)]
    for idx_n, ev in enumerate(tl.get("notes", [])):
        notes_by_str[idx_n % 4].append(ev)

    str_mat = mats["LuminousElement"] if glow else mats["CopperString"]
    idle_rgb = (1.0, 0.78, 0.24)
    for s_idx in range(4):
        sx = (-0.015 + s_idx * 0.010)
        p_bot = Vector((sx, -0.031, 0.02))
        p_top = Vector((sx * 0.75, -0.018, 0.73))
        bm_s = bmesh.new()
        s_rings, ts_s = [], []
        for r_i in range(14):
            t = r_i / 13.0
            pt = p_bot.lerp(p_top, t)
            s_rings.append(
                [
                    bm_s.verts.new((pt.x + 0.0014 * math.cos(2.0 * math.pi * k / 6.0), pt.y + 0.0014 * math.sin(2.0 * math.pi * k / 6.0), pt.z))
                    for k in range(6)
                ]
            )
            ts_s.append(t)
        _loft_rings(bm_s, s_rings, cap_start=True, cap_end=True)
        sobj = _new_mesh_obj(col, f"{collection_name}_String_{s_idx}", bm_s, [str_mat], smooth=True)
        sobj.parent = body_pivot
        sobj.color = (*idle_rgb, 0.14 if glow else 0.0)
        kb = _add_standing_wave_envelope_key(sobj, ts_s, 6, expand_factor=1.8)
        if glow:
            _animate_glow_string(sobj, kb, notes_by_str[s_idx], idle_rgb, fps, total_frames, drone_pulse=(s_idx == 0 and not tl.get("notes")))

    return common.parent_collection_to_anchor(
        col,
        f"{collection_name}_Anchor",
        location=(lx, ly, lz_off),
        rotation_z_deg=rot_z,
        scale=scale,
    )


def build_flute(
    loc: tuple[float, ...],
    rot_z: float = 0.0,
    *,
    scale: float = 1.0,
    timeline: dict[str, Any] | None = None,
    mats: dict[str, bpy.types.Material] | None = None,
    glow: bool = True,
    style: str = "bansuri",
    collection_name: str = "BansuriFluteBengal",
) -> bpy.types.Object:
    """Build a horizontal Bamboo Bansuri or Silver Concert Flute on a sculpted stand at z=STAGE_TOP_Z."""
    lx, ly, lz_off = _normalize_loc(loc, 0.0)
    mats = mats or common.create_studio_materials()
    tube_mat = mats["SilverMetal"] if style == "silver" else mats.get("BambooWood", mats["AntiqueSpruce"])

    col = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(col)

    # Twin-post rosewood/brass museum stand flush at STAGE_TOP_Z=0.09
    bm_st = bmesh.new()
    bmesh.ops.create_cone(
        bm_st,
        cap_ends=True,
        cap_tris=False,
        segments=24,
        radius1=0.16,
        radius2=0.14,
        depth=0.024,
        matrix=Matrix.Translation((0.0, 0.0, STAGE_TOP_Z + 0.012)),
    )
    for sx in (-0.18, 0.18):
        _add_cylinder_between(bm_st, Vector((sx * 0.45, 0.0, STAGE_TOP_Z + 0.022)), Vector((sx, 0.0, STAGE_TOP_Z + 0.68)), 0.012, 0.009)
        _add_cylinder_between(bm_st, Vector((sx, -0.022, STAGE_TOP_Z + 0.69)), Vector((sx, 0.022, STAGE_TOP_Z + 0.69)), 0.007, 0.007)
    _new_mesh_obj(col, f"{collection_name}_Stand", bm_st, [mats["DarkRosewood"]], smooth=True)

    # Tilted flute tube (0.68m long, slightly angled for graceful camera silhouette)
    fl_z = STAGE_TOP_Z + 0.70
    p_l = Vector((-0.34, -0.02, fl_z - 0.04))
    p_r = Vector((0.34, 0.02, fl_z + 0.05))
    bm_fl = bmesh.new()
    _add_cylinder_between(bm_fl, p_l, p_r, 0.016, 0.014, n_sides=24)
    _new_mesh_obj(col, f"{collection_name}_Body", bm_fl, [tube_mat], smooth=True)

    bm_rings = bmesh.new()
    for t_b in (0.04, 0.16, 0.88, 0.96):
        pa = p_l.lerp(p_r, t_b)
        pb = p_l.lerp(p_r, t_b + 0.016)
        _add_cylinder_between(bm_rings, pa, pb, 0.0175, 0.0175, n_sides=20)
    _new_mesh_obj(col, f"{collection_name}_BrassBands", bm_rings, [mats["PolishedBrass"]], smooth=True)

    # 6 glowing acoustic tone-hole beads along the top of the bansuri
    tl = timeline if timeline is not None else slice_score_timeline(track_ids={"bansuri", "flute"})
    fps = int(tl.get("fps", 24))
    total_frames = int(tl.get("total_frames", bpy.context.scene.frame_end))
    notes = tl.get("notes", [])

    hole_objs: list[bpy.types.Object] = []
    for h_i in range(6):
        u = 0.28 + h_i * 0.088
        hp = p_l.lerp(p_r, u) + Vector((0.0, -0.006, 0.015))
        bm_h = bmesh.new()
        bmesh.ops.create_icosphere(bm_h, subdivisions=2, radius=0.009)
        h_obj = _new_mesh_obj(col, f"{collection_name}_ToneHole_{h_i}", bm_h, [mats["LuminousElement"]], smooth=True)
        h_obj.location = hp
        h_obj.color = (0.35, 0.86, 1.0, 0.18 if glow else 0.0)
        hole_objs.append(h_obj)

    if glow and hole_objs:
        for ev in notes:
            f0 = common.sec_to_frame(float(ev["start_s"]), fps)
            f1 = max(f0 + 2, common.sec_to_frame(float(ev["end_s"]), fps))
            if f0 > total_frames:
                continue
            target_h = hole_objs[int(ev["step"]) % len(hole_objs)]
            rgb = common.vivid_53edo_color(int(ev["step"]))
            target_h.color = (*rgb, 0.18)
            target_h.keyframe_insert(data_path="color", frame=max(1, f0 - 1))
            target_h.color = (*rgb, 0.92)
            target_h.keyframe_insert(data_path="color", frame=f0)
            target_h.color = (0.35, 0.86, 1.0, 0.18)
            target_h.keyframe_insert(data_path="color", frame=min(total_frames, f1))

    return common.parent_collection_to_anchor(
        col,
        f"{collection_name}_Anchor",
        location=(lx, ly, lz_off),
        rotation_z_deg=rot_z,
        scale=scale,
    )


def build_celesta(
    loc: tuple[float, ...],
    rot_z: float = 0.0,
    *,
    scale: float = 1.0,
    timeline: dict[str, Any] | None = None,
    mats: dict[str, bpy.types.Material] | None = None,
    glow: bool = True,
    collection_name: str = "CelestaBengal",
) -> bpy.types.Object:
    """Build a compact rosewood-and-brass 53-EDO Celesta cabinet seated flush on STAGE_TOP_Z=0.09."""
    lx, ly, lz_off = _normalize_loc(loc, 0.0)
    mats = mats or common.create_studio_materials()

    col = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(col)

    bm_wood = bmesh.new()
    # Base plinth & upright cabinet body
    bmesh.ops.create_cube(
        bm_wood,
        size=1.0,
        matrix=Matrix.Translation((0.0, 0.0, STAGE_TOP_Z + 0.04)) @ Matrix.Diagonal((0.92, 0.50, 0.08, 1.0)),
    )
    for sx in (-0.38, 0.38):
        for sy in (-0.18, 0.18):
            _add_cylinder_between(
                bm_wood,
                Vector((sx, sy, STAGE_TOP_Z + 0.06)),
                Vector((sx, sy, STAGE_TOP_Z + 0.56)),
                0.026,
                0.022,
                n_sides=12,
            )
    bmesh.ops.create_cube(
        bm_wood,
        size=1.0,
        matrix=Matrix.Translation((0.0, 0.06, STAGE_TOP_Z + 0.72)) @ Matrix.Diagonal((0.90, 0.36, 0.34, 1.0)),
    )
    bmesh.ops.create_cube(
        bm_wood,
        size=1.0,
        matrix=Matrix.Translation((0.0, -0.14, STAGE_TOP_Z + 0.56)) @ Matrix.Diagonal((0.90, 0.24, 0.08, 1.0)),
    )
    _new_mesh_obj(col, f"{collection_name}_Cabinet", bm_wood, [mats["DarkRosewood"]], smooth=False, bevel_w=0.005)

    # Crystal/steel resonator bars across front gallery
    tl = timeline if timeline is not None else slice_score_timeline(track_ids={"celesta"})
    fps = int(tl.get("fps", 24))
    total_frames = int(tl.get("total_frames", bpy.context.scene.frame_end))
    notes = tl.get("notes", [])

    bar_objs: list[bpy.types.Object] = []
    n_bars = 14
    for b_i in range(n_bars):
        bx = -0.36 + b_i * (0.72 / (n_bars - 1))
        bm_b = bmesh.new()
        bmesh.ops.create_cube(
            bm_b,
            size=1.0,
            matrix=Matrix.Translation((bx, -0.16, STAGE_TOP_Z + 0.615)) @ Matrix.Diagonal((0.036, 0.16, 0.018, 1.0)),
        )
        b_obj = _new_mesh_obj(col, f"{collection_name}_Key_{b_i}", bm_b, [mats["LuminousElement"]], smooth=False)
        b_obj.color = (0.72, 0.88, 1.0, 0.12 if glow else 0.0)
        bar_objs.append(b_obj)

    if glow and bar_objs:
        for ev in notes:
            f0 = common.sec_to_frame(float(ev["start_s"]), fps)
            f1 = max(f0 + 2, common.sec_to_frame(float(ev["end_s"]), fps))
            if f0 > total_frames:
                continue
            target_b = bar_objs[int(ev["step"]) % len(bar_objs)]
            rgb = common.vivid_53edo_color(int(ev["step"]))
            target_b.color = (*rgb, 0.12)
            target_b.keyframe_insert(data_path="color", frame=max(1, f0 - 1))
            target_b.color = (*rgb, 0.90)
            target_b.keyframe_insert(data_path="color", frame=f0)
            target_b.color = (0.72, 0.88, 1.0, 0.12)
            target_b.keyframe_insert(data_path="color", frame=min(total_frames, f1))

    return common.parent_collection_to_anchor(
        col,
        f"{collection_name}_Anchor",
        location=(lx, ly, lz_off),
        rotation_z_deg=rot_z,
        scale=scale,
    )


# ---------------------------------------------------------------------------
# Placement Wrappers for Existing 53-EDO Showcase Instruments
# ---------------------------------------------------------------------------

def place_sitar(
    loc: tuple[float, ...],
    rot_z: float = 0.0,
    *,
    scale: float = 1.0,
    timeline: dict[str, Any] | None = None,
    mats: dict[str, bpy.types.Material] | None = None,
    include_ektara: bool = False,
    collection_name: str = "SitarBengal",
) -> bpy.types.Object:
    """Place animated 22-Shruti Sitar (optionally with companion Ektara) seated on STAGE_TOP_Z."""
    lx, ly, lz_off = _normalize_loc(loc, 0.0)
    mats = mats or common.create_studio_materials()
    tl = timeline if timeline is not None else slice_score_timeline(track_ids={"sitar", "ektara"})
    anc = sitar_shruti_53edo.build_instrument(
        mats,
        tl,
        collection_name=collection_name,
        anchor_location=(lx, ly, lz_off),
        anchor_rotation_z_deg=rot_z,
        anchor_scale=scale,
    )
    if not include_ektara:
        col = bpy.data.collections.get(collection_name)
        if col is not None:
            for obj in col.objects:
                if obj.name.startswith("Ektara_"):
                    obj.hide_render = True
                    obj.hide_viewport = True
    return anc


def place_harp(
    loc: tuple[float, ...],
    rot_z: float = 0.0,
    *,
    scale: float = 1.0,
    timeline: dict[str, Any] | None = None,
    mats: dict[str, bpy.types.Material] | None = None,
    collection_name: str = "HarpBengal",
) -> bpy.types.Object:
    """Place animated 53-EDO Alexandrian Arch-Harp seated on STAGE_TOP_Z."""
    lx, ly, lz_off = _normalize_loc(loc, 0.0)
    mats = mats or common.create_studio_materials()
    tl = timeline if timeline is not None else slice_score_timeline(track_ids={"harp"})
    return harp_53edo.build_instrument(
        mats,
        tl,
        collection_name=collection_name,
        anchor_location=(lx, ly, lz_off),
        anchor_rotation_z_deg=rot_z,
        anchor_scale=scale,
    )


def place_piano(
    loc: tuple[float, ...],
    rot_z: float = 0.0,
    *,
    scale: float = 1.0,
    timeline: dict[str, Any] | None = None,
    mats: dict[str, bpy.types.Material] | None = None,
    collection_name: str = "PianoBengal",
) -> bpy.types.Object:
    """Place animated 53-EDO Bosanquet Concert Grand Piano seated on STAGE_TOP_Z."""
    lx, ly, lz_off = _normalize_loc(loc, 0.0)
    mats = mats or common.create_studio_materials()
    tl = timeline if timeline is not None else slice_score_timeline(track_ids={"piano"})
    return piano_bosanquet.build_instrument(
        mats,
        tl,
        collection_name=collection_name,
        anchor_location=(lx, ly, lz_off),
        anchor_rotation_z_deg=rot_z,
        anchor_scale=scale,
    )


def place_viol(
    loc: tuple[float, ...],
    rot_z: float = 0.0,
    *,
    mode: str = "duo",
    scale: float = 1.0,
    timeline: dict[str, Any] | None = None,
    mats: dict[str, bpy.types.Material] | None = None,
    collection_name: str = "ViolBengal",
) -> bpy.types.Object:
    """Place animated 53-EDO Viol (`mode` in {'duo', 'cello', 'viola', 'violin'}) seated on STAGE_TOP_Z."""
    lx, ly, lz_off = _normalize_loc(loc, 0.0)
    mats = mats or common.create_studio_materials()
    tl = timeline if timeline is not None else slice_score_timeline(
        track_ids={"cello", "viola", "violin", "slow_strings", "string_ensemble", "tremolo_strings"}
    )
    m_low = mode.strip().lower()
    eff_scale = scale * (0.88 if m_low == "violin" else 1.0)
    anc = viol_53edo.build_instrument(
        mats,
        tl,
        collection_name=collection_name,
        anchor_location=(lx, ly, lz_off),
        anchor_rotation_z_deg=rot_z,
        anchor_scale=eff_scale,
    )
    col = bpy.data.collections.get(collection_name)
    if col is not None and m_low in {"cello", "viola", "violin"}:
        hide_prefix = "Viola" if m_low == "cello" else ("Cello", "Bow")
        for obj in col.objects:
            if isinstance(hide_prefix, tuple):
                if any(obj.name.startswith(p) for p in hide_prefix):
                    obj.hide_render = True
                    obj.hide_viewport = True
            else:
                if obj.name.startswith(hide_prefix):
                    obj.hide_render = True
                    obj.hide_viewport = True
    return anc


def place_winds(
    loc: tuple[float, ...],
    rot_z: float = 0.0,
    *,
    show: tuple[str, ...] = ("clarinet", "horn", "trombone"),
    scale: float = 1.0,
    timeline: dict[str, Any] | None = None,
    mats: dict[str, bpy.types.Material] | None = None,
    collection_name: str = "WindsBengal",
) -> bpy.types.Object:
    """Place animated 53-EDO Winds/Brass (`show` subset of {'clarinet', 'horn', 'trombone'}) seated on STAGE_TOP_Z."""
    lx, ly, lz_off = _normalize_loc(loc, 0.0)
    mats = mats or common.create_studio_materials()
    tl = timeline if timeline is not None else slice_score_timeline(
        track_ids={"flute", "bansuri", "english_horn", "french_horn", "trombone"}
    )
    anc = winds_brass_53edo.build_instrument(
        mats,
        tl,
        collection_name=collection_name,
        anchor_location=(lx, ly, lz_off),
        anchor_rotation_z_deg=rot_z,
        anchor_scale=scale,
    )
    show_set = {s.strip().lower() for s in show}
    col = bpy.data.collections.get(collection_name)
    if col is not None:
        prefix_map = {
            "clarinet": "Clarinet",
            "horn": "FrenchHorn",
            "trombone": "Trombone",
        }
        for key, pref in prefix_map.items():
            if key not in show_set:
                for obj in col.objects:
                    if obj.name.startswith(pref):
                        obj.hide_render = True
                        obj.hide_viewport = True
    return anc


# ---------------------------------------------------------------------------
# Serialized Headless EEVEE Next Rendering + Scroll + Poster PNG
# ---------------------------------------------------------------------------

def render_season_clip(
    season_key: str,
    start_s: float,
    dur_s: float,
    out_webm: Path | str,
    poster_png: Path | str,
    scroll_spec: dict[str, Any] | bool | None = None,
    fps: int = 24,
    width: int = 1280,
    height: int = 720,
    samples: int = 20,
) -> Path:
    """Acquire exclusive render lock, slice WAV, render EEVEE Next frames, burn scroll & poster_png."""
    t_start = time.time()
    key = season_key.strip().lower()
    webm_path = Path(out_webm)
    poster_path = Path(poster_png)
    webm_path.parent.mkdir(parents=True, exist_ok=True)
    poster_path.parent.mkdir(parents=True, exist_ok=True)

    total_frames = max(1, math.ceil(float(dur_s) * fps))
    tmp_dir = Path(f"/tmp/shodoritu_frames_{key}_{os.getpid()}")
    tmp_wav = Path(f"/tmp/shodoritu_audio_{key}_{os.getpid()}.wav")

    eff_scroll: dict[str, Any] | None
    if scroll_spec is False:
        eff_scroll = None
    elif scroll_spec is None:
        eff_scroll = program_scroll.build_shodoritu_scroll_spec(key, start_s, dur_s)
    else:
        eff_scroll = scroll_spec

    lock_fd = os.open(str(RENDER_LOCK_PATH), os.O_CREAT | os.O_RDWR, 0o666)
    try:
        try:
            os.chmod(str(RENDER_LOCK_PATH), 0o666)
        except OSError:
            pass
        print(f"[shodoritu_common] Waiting for render lock {RENDER_LOCK_PATH} ({key})...")
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        t_lock = time.time()
        print(f"[shodoritu_common] Acquired render lock for {key}; rendering {total_frames} frames @ {width}x{height}, samples={samples}")

        scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE_NEXT"
        scene.eevee.taa_render_samples = int(samples)
        scene.render.resolution_x = int(width)
        scene.render.resolution_y = int(height)
        scene.render.resolution_percentage = 100
        scene.render.fps = int(fps)
        scene.render.fps_base = 1.0
        scene.frame_start = 1
        scene.frame_end = total_frames

        extract_audio_excerpt(start_s, dur_s, tmp_wav)

        common.render_video(
            out_webm=webm_path,
            wav_path=tmp_wav,
            total_frames=total_frames,
            tmp_frames_dir=tmp_dir,
            fps=fps,
            keep_frames=True,
            resume=False,
            poster_frac=0.50,
            scroll_spec=eff_scroll,
        )

        # Export lossless mid-clip poster_png (with scroll overlay burned in if enabled)
        digits = 5 if total_frames >= 10000 else 4
        rep_idx = max(1, min(total_frames, int(round(total_frames * 0.50))))
        rep_frame = tmp_dir / f"frame_{rep_idx:0{digits}d}.jpg"
        if not rep_frame.exists():
            jpgs = sorted(tmp_dir.glob("frame_*.jpg"))
            rep_frame = jpgs[len(jpgs) // 2] if jpgs else rep_frame

        scroll_png = tmp_dir / "_scroll_frame.png"
        scroll_ass = tmp_dir / "_scroll.ass"
        if eff_scroll is not None and scroll_png.exists() and scroll_ass.exists():
            ass_escaped = str(scroll_ass).replace("\\", "/").replace(":", "\\:")
            poster_rel_s = max(0.0, (rep_idx - 1) / float(fps))
            vf = (
                f"[0:v][1:v]overlay=0:0:format=auto,"
                f"setpts=PTS+{poster_rel_s:.3f}/TB,"
                f"ass='{ass_escaped}'[vout]"
            )
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(rep_frame),
                    "-i",
                    str(scroll_png),
                    "-filter_complex",
                    vf,
                    "-map",
                    "[vout]",
                    "-frames:v",
                    "1",
                    str(poster_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
        else:
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(rep_frame), "-frames:v", "1", str(poster_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )

        elapsed_render = time.time() - t_lock
        elapsed_total = time.time() - t_start
        print(
            f"[shodoritu_common] Rendered {key}: frames={total_frames}, "
            f"render_elapsed={elapsed_render:.2f}s ({elapsed_render / total_frames:.2f}s/frame), "
            f"total_elapsed={elapsed_total:.2f}s -> {webm_path} + {poster_path}"
        )
    finally:
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)
        if tmp_wav.exists():
            tmp_wav.unlink(missing_ok=True)
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)

    return webm_path
