"""Unified 6-minute (360.124s) Shodoritu 6-Season 3D Concert & Weather Cycle — Blender 4.2 EEVEE Next."""

from __future__ import annotations

import argparse
import math
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_gallery import common, program_scroll, shodoritu_common  # noqa: E402

TOTAL_DUR_S = 360.124
OUT_1FPS_WEBM = shodoritu_common.OUT_DIR / "shodoritu_transitions_1fps.webm"
OUT_1FPS_MP4 = shodoritu_common.OUT_DIR / "shodoritu_transitions_1fps.mp4"
OUT_1FPS_POSTER = shodoritu_common.OUT_DIR / "shodoritu_transitions_1fps_poster.png"
OUT_12MIN_MP4 = shodoritu_common.OUT_DIR / "shodoritu_transitions_12min_1fps.mp4"
LOOP_12MIN_WAV = REPO_ROOT / "output" / "shodoritu_12min_loop.wav"

# Exact score section timestamps (seconds) in scores/shodoritu_6min.json:
# 0.00 Grishmo | 68.51 Borsha | 125.89 Shorot | 185.42 Hemonto | 245.29 Sheet | 302.51 Boshonto | 360.124 End

_ENV_KEYFRAMES: list[tuple[float, dict[str, Any]]] = [
    # (time_s, environment state) — t=0.0 and t=360.124 are IDENTICAL for seamless loop!
    (
        0.0,
        {
            "sky_horizon": (0.64, 0.30, 0.16),
            "sky_zenith": (0.07, 0.07, 0.18),
            "sky_strength": 1.15,
            "sun_color": (1.00, 0.72, 0.40),
            "sun_energy": 2.3,
            "sun_elev": 18.0,
            "sun_azim": -48.0,
            "fill_color": (0.88, 0.76, 0.66),
            "fill_energy": 780.0,
            "rim_color": (1.00, 0.64, 0.30),
            "rim_energy": 780.0,
            "water_color": (0.04, 0.09, 0.14),
            "water_rough": 0.10,
            "water_bump": 0.12,
            "wetness": 0.10,
            "prodip": 60.0,
        },
    ),
    (
        22.0,
        {
            "sky_horizon": (0.66, 0.28, 0.12),
            "sky_zenith": (0.06, 0.06, 0.16),
            "sky_strength": 1.12,
            "sun_color": (1.00, 0.66, 0.32),
            "sun_energy": 2.1,
            "sun_elev": 16.0,
            "sun_azim": -52.0,
            "fill_color": (0.86, 0.74, 0.64),
            "fill_energy": 760.0,
            "rim_color": (1.00, 0.60, 0.26),
            "rim_energy": 800.0,
            "water_color": (0.035, 0.075, 0.12),
            "water_rough": 0.15,
            "water_bump": 0.18,
            "wetness": 0.12,
            "prodip": 64.0,
        },
    ),
    (
        33.0,
        {
            "sky_horizon": (0.58, 0.20, 0.06),
            "sky_zenith": (0.03, 0.03, 0.11),
            "sky_strength": 0.95,
            "sun_color": (0.98, 0.56, 0.22),
            "sun_energy": 1.7,
            "sun_elev": 14.0,
            "sun_azim": -58.0,
            "fill_color": (0.78, 0.68, 0.76),
            "fill_energy": 720.0,
            "rim_color": (0.96, 0.52, 0.24),
            "rim_energy": 840.0,
            "water_color": (0.022, 0.050, 0.090),
            "water_rough": 0.26,
            "water_bump": 0.42,
            "wetness": 0.20,
            "prodip": 74.0,
        },
    ),
    (
        52.0,
        {
            "sky_horizon": (0.52, 0.18, 0.08),
            "sky_zenith": (0.03, 0.03, 0.11),
            "sky_strength": 0.95,
            "sun_color": (0.96, 0.58, 0.26),
            "sun_energy": 1.6,
            "sun_elev": 16.0,
            "sun_azim": -54.0,
            "fill_color": (0.76, 0.70, 0.80),
            "fill_energy": 720.0,
            "rim_color": (0.90, 0.55, 0.30),
            "rim_energy": 820.0,
            "water_color": (0.022, 0.052, 0.095),
            "water_rough": 0.25,
            "water_bump": 0.40,
            "wetness": 0.30,
            "prodip": 76.0,
        },
    ),
    (
        68.5,
        {
            "sky_horizon": (0.14, 0.20, 0.32),
            "sky_zenith": (0.025, 0.04, 0.11),
            "sky_strength": 1.02,
            "sun_color": (0.68, 0.80, 1.00),
            "sun_energy": 1.45,
            "sun_elev": 26.0,
            "sun_azim": 24.0,
            "fill_color": (0.68, 0.80, 0.98),
            "fill_energy": 720.0,
            "rim_color": (0.60, 0.76, 1.00),
            "rim_energy": 740.0,
            "water_color": (0.020, 0.055, 0.115),
            "water_rough": 0.14,
            "water_bump": 0.30,
            "wetness": 0.88,
            "prodip": 82.0,
        },
    ),
    (
        96.0,
        {
            "sky_horizon": (0.11, 0.16, 0.26),
            "sky_zenith": (0.020, 0.035, 0.10),
            "sky_strength": 1.00,
            "sun_color": (0.64, 0.78, 1.00),
            "sun_energy": 1.40,
            "sun_elev": 30.0,
            "sun_azim": 38.0,
            "fill_color": (0.66, 0.78, 0.98),
            "fill_energy": 700.0,
            "rim_color": (0.58, 0.74, 1.00),
            "rim_energy": 720.0,
            "water_color": (0.018, 0.052, 0.110),
            "water_rough": 0.11,
            "water_bump": 0.28,
            "wetness": 0.94,
            "prodip": 84.0,
        },
    ),
    (
        125.9,
        {
            "sky_horizon": (0.28, 0.62, 0.92),
            "sky_zenith": (0.03, 0.18, 0.62),
            "sky_strength": 1.15,
            "sun_color": (0.98, 0.94, 0.84),
            "sun_energy": 3.0,
            "sun_elev": 40.0,
            "sun_azim": 42.0,
            "fill_color": (0.80, 0.90, 1.00),
            "fill_energy": 740.0,
            "rim_color": (0.94, 0.92, 0.84),
            "rim_energy": 720.0,
            "water_color": (0.02, 0.20, 0.28),
            "water_rough": 0.07,
            "water_bump": 0.16,
            "wetness": 0.16,
            "prodip": 34.0,
        },
    ),
    (
        156.0,
        {
            "sky_horizon": (0.24, 0.64, 0.96),
            "sky_zenith": (0.02, 0.16, 0.64),
            "sky_strength": 1.18,
            "sun_color": (1.00, 0.96, 0.86),
            "sun_energy": 3.4,
            "sun_elev": 44.0,
            "sun_azim": 42.0,
            "fill_color": (0.84, 0.92, 1.00),
            "fill_energy": 740.0,
            "rim_color": (0.98, 0.94, 0.84),
            "rim_energy": 720.0,
            "water_color": (0.015, 0.25, 0.32),
            "water_rough": 0.06,
            "water_bump": 0.14,
            "wetness": 0.04,
            "prodip": 28.0,
        },
    ),
    (
        185.4,
        {
            "sky_horizon": (0.92, 0.38, 0.08),
            "sky_zenith": (0.10, 0.09, 0.24),
            "sky_strength": 1.02,
            "sun_color": (1.00, 0.68, 0.26),
            "sun_energy": 3.0,
            "sun_elev": 18.0,
            "sun_azim": -52.0,
            "fill_color": (0.98, 0.82, 0.58),
            "fill_energy": 740.0,
            "rim_color": (1.00, 0.66, 0.24),
            "rim_energy": 840.0,
            "water_color": (0.12, 0.07, 0.02),
            "water_rough": 0.08,
            "water_bump": 0.10,
            "wetness": 0.06,
            "prodip": 74.0,
        },
    ),
    (
        216.0,
        {
            "sky_horizon": (0.95, 0.32, 0.04),
            "sky_zenith": (0.09, 0.07, 0.22),
            "sky_strength": 0.96,
            "sun_color": (1.00, 0.66, 0.22),
            "sun_energy": 3.2,
            "sun_elev": 14.0,
            "sun_azim": -58.0,
            "fill_color": (1.00, 0.80, 0.54),
            "fill_energy": 740.0,
            "rim_color": (1.00, 0.64, 0.20),
            "rim_energy": 860.0,
            "water_color": (0.15, 0.07, 0.018),
            "water_rough": 0.07,
            "water_bump": 0.09,
            "wetness": 0.08,
            "prodip": 80.0,
        },
    ),
    (
        245.3,
        {
            "sky_horizon": (0.30, 0.44, 0.64),
            "sky_zenith": (0.03, 0.06, 0.18),
            "sky_strength": 1.02,
            "sun_color": (0.78, 0.88, 1.00),
            "sun_energy": 1.8,
            "sun_elev": 18.0,
            "sun_azim": 24.0,
            "fill_color": (0.78, 0.86, 1.00),
            "fill_energy": 840.0,
            "rim_color": (0.72, 0.84, 1.00),
            "rim_energy": 840.0,
            "water_color": (0.05, 0.11, 0.18),
            "water_rough": 0.035,
            "water_bump": 0.045,
            "wetness": 0.22,
            "prodip": 62.0,
        },
    ),
    (
        274.0,
        {
            "sky_horizon": (0.26, 0.40, 0.60),
            "sky_zenith": (0.02, 0.05, 0.16),
            "sky_strength": 1.00,
            "sun_color": (0.76, 0.88, 1.00),
            "sun_energy": 1.6,
            "sun_elev": 18.0,
            "sun_azim": 28.0,
            "fill_color": (0.78, 0.88, 1.00),
            "fill_energy": 860.0,
            "rim_color": (0.72, 0.86, 1.00),
            "rim_energy": 860.0,
            "water_color": (0.04, 0.10, 0.18),
            "water_rough": 0.025,
            "water_bump": 0.035,
            "wetness": 0.25,
            "prodip": 60.0,
        },
    ),
    (
        302.5,
        {
            "sky_horizon": (0.92, 0.42, 0.34),
            "sky_zenith": (0.12, 0.20, 0.52),
            "sky_strength": 1.15,
            "sun_color": (1.00, 0.74, 0.46),
            "sun_energy": 2.4,
            "sun_elev": 19.0,
            "sun_azim": 22.0,
            "fill_color": (0.98, 0.86, 0.78),
            "fill_energy": 780.0,
            "rim_color": (1.00, 0.64, 0.38),
            "rim_energy": 820.0,
            "water_color": (0.045, 0.10, 0.20),
            "water_rough": 0.055,
            "water_bump": 0.09,
            "wetness": 0.14,
            "prodip": 52.0,
        },
    ),
    (
        334.0,
        {
            "sky_horizon": (0.98, 0.44, 0.32),
            "sky_zenith": (0.14, 0.24, 0.60),
            "sky_strength": 1.20,
            "sun_color": (1.00, 0.76, 0.46),
            "sun_energy": 2.6,
            "sun_elev": 20.0,
            "sun_azim": 20.0,
            "fill_color": (1.00, 0.86, 0.78),
            "fill_energy": 780.0,
            "rim_color": (1.00, 0.62, 0.36),
            "rim_energy": 840.0,
            "water_color": (0.045, 0.105, 0.20),
            "water_rough": 0.06,
            "water_bump": 0.11,
            "wetness": 0.12,
            "prodip": 50.0,
        },
    ),
    (
        352.0,
        {
            "sky_horizon": (0.78, 0.36, 0.22),
            "sky_zenith": (0.09, 0.11, 0.28),
            "sky_strength": 1.16,
            "sun_color": (1.00, 0.72, 0.42),
            "sun_energy": 2.4,
            "sun_elev": 18.0,
            "sun_azim": -24.0,
            "fill_color": (0.92, 0.80, 0.70),
            "fill_energy": 780.0,
            "rim_color": (1.00, 0.64, 0.32),
            "rim_energy": 800.0,
            "water_color": (0.04, 0.095, 0.16),
            "water_rough": 0.08,
            "water_bump": 0.11,
            "wetness": 0.10,
            "prodip": 56.0,
        },
    ),
    (
        TOTAL_DUR_S,
        {
            "sky_horizon": (0.64, 0.30, 0.16),
            "sky_zenith": (0.07, 0.07, 0.18),
            "sky_strength": 1.15,
            "sun_color": (1.00, 0.72, 0.40),
            "sun_energy": 2.3,
            "sun_elev": 18.0,
            "sun_azim": -48.0,
            "fill_color": (0.88, 0.76, 0.66),
            "fill_energy": 780.0,
            "rim_color": (1.00, 0.64, 0.30),
            "rim_energy": 780.0,
            "water_color": (0.04, 0.09, 0.14),
            "water_rough": 0.10,
            "water_bump": 0.12,
            "wetness": 0.10,
            "prodip": 60.0,
        },
    ),
]


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 0.5 * (1.0 - math.cos(math.pi * u))


def _lerp(a: float, b: float, w: float) -> float:
    return a + (b - a) * w


def _lerp3(a: tuple[float, float, float], b: tuple[float, float, float], w: float) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w, a[2] + (b[2] - a[2]) * w)


def _eval_env_at(t_s: float) -> dict[str, Any]:
    t = max(0.0, min(TOTAL_DUR_S, float(t_s)))
    for i in range(len(_ENV_KEYFRAMES) - 1):
        t0, s0 = _ENV_KEYFRAMES[i]
        t1, s1 = _ENV_KEYFRAMES[i + 1]
        if t <= t1 + 1e-6:
            w = _smoothstep((t - t0) / max(1e-6, t1 - t0))
            out: dict[str, Any] = {}
            for k, v0 in s0.items():
                v1 = s1[k]
                out[k] = _lerp3(v0, v1, w) if isinstance(v0, tuple) else _lerp(float(v0), float(v1), w)
            return out
    return dict(_ENV_KEYFRAMES[-1][1])


def _window_fade(t_s: float, in0: float, in1: float, out0: float, out1: float) -> float:
    """Smooth cosine envelope 0 -> 1 -> 0 over [in0..in1] and [out0..out1]."""
    if t_s <= in0 or t_s >= out1:
        return 0.0
    if t_s < in1:
        return _smoothstep((t_s - in0) / max(1e-6, in1 - in0))
    if t_s <= out0:
        return 1.0
    return 1.0 - _smoothstep((t_s - out0) / max(1e-6, out1 - out0))


def storm_intensity_fn(t_sec: float) -> float:
    """Continuous periodic Kalboishakhi wind intensity [0.0..1.0] wrapping smoothly at 360.124s."""
    t = float(t_sec) % TOTAL_DUR_S
    # 0:00-0:22 calm breeze (0.08) -> ramp 0:22-0:31 -> full gale 0:31-0:52 (1.0) -> subside to monsoon gust (0.30) -> calm (0.08..0.14)
    if t < 22.0:
        return 0.08 + 0.03 * math.sin(2.0 * math.pi * t / 22.0)
    if t < 31.0:
        return _lerp(0.08, 1.0, _smoothstep((t - 22.0) / 9.0))
    if t < 52.0:
        return 1.0
    if t < 68.5:
        return _lerp(1.0, 0.32, _smoothstep((t - 52.0) / 16.5))
    if t < 120.0:
        return 0.30 + 0.04 * math.sin(0.35 * t)
    if t < 132.0:
        return _lerp(0.30, 0.12, _smoothstep((t - 120.0) / 12.0))
    if t < 348.0:
        return 0.11 + 0.03 * math.sin(0.18 * t)
    return _lerp(0.11, 0.08, _smoothstep((t - 348.0) / (TOTAL_DUR_S - 348.0)))


def _set_hide_render_keyframes(obj: bpy.types.Object, active_frames: list[tuple[int, bool]]) -> None:
    for fnum, hide_flag in active_frames:
        obj.hide_render = hide_flag
        obj.keyframe_insert(data_path="hide_render", frame=fnum)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if fc.data_path == "hide_render":
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _sample_frames_for_window(fps: int, total_frames: int, t0: float, t1: float, step_s: float = 1.0) -> list[int]:
    f_start = max(1, common.sec_to_frame(t0, fps) - 1)
    f_end = min(total_frames, common.sec_to_frame(t1, fps) + 1)
    step_f = max(1, int(round(step_s * fps)))
    frames = list(range(f_start, f_end + 1, step_f))
    if frames[-1] != f_end:
        frames.append(f_end)
    return frames


def _animate_environment(
    rig: dict[str, Any],
    fps: int,
    total_frames: int,
) -> None:
    """Keyframe continuous sky, lighting, water, wetness & prodip warmth across all 360.124s."""
    scene = bpy.context.scene
    mats = rig["mats"]

    # World sky nodes (tighten horizon-to-zenith gradient across camera arch vista)
    wnodes = scene.world.node_tree.nodes
    bg_node = next((n for n in wnodes if n.type == "BACKGROUND"), None)
    sky_cr = next((n for n in wnodes if n.type == "VALTORGB"), None)
    sky_mr = next((n for n in wnodes if n.type == "MAP_RANGE"), None)
    if sky_mr is not None:
        sky_mr.inputs["From Min"].default_value = 0.495
        sky_mr.inputs["From Max"].default_value = 0.605

    # Water nodes
    water_mat = mats["RiverWater"]
    w_bsdf = next((n for n in water_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    w_bump = next((n for n in water_mat.node_tree.nodes if n.type == "BUMP"), None)

    # Wetness-sensitive pavilion materials
    wet_mats = []
    for mname in ("CourtyardSlate", "SandstoneGhat", "TerracottaCarved", "TerracottaBrick"):
        m = mats.get(mname)
        if m and m.use_nodes:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                wet_mats.append((mname, bsdf))

    sun_obj = rig["sun_light"]
    fill_obj = rig["fill_light"]
    rim_obj = rig["rim_light"]
    prodip_lights = rig["prodip_lights"]

    # Sample every 3 seconds (or every 1s at 1fps) + exact boundary frames 1 and total_frames
    step_f = max(1, int(round(3.0 * fps))) if fps > 2 else 2
    sample_fs = sorted(set([1, total_frames] + list(range(1, total_frames + 1, step_f))))
    # Also ensure key transition seconds are sampled accurately
    for kt, _ in _ENV_KEYFRAMES:
        sample_fs.append(max(1, min(total_frames, common.sec_to_frame(kt, fps))))
    sample_fs = sorted(set(sample_fs))

    for fnum in sample_fs:
        t_s = TOTAL_DUR_S * ((fnum - 1) / float(max(1, total_frames - 1)))
        env = _eval_env_at(t_s)

        if bg_node is not None:
            bg_node.inputs["Strength"].default_value = env["sky_strength"]
            bg_node.inputs["Strength"].keyframe_insert(data_path="default_value", frame=fnum)
        if sky_cr is not None:
            sky_cr.color_ramp.elements[0].color = (*env["sky_horizon"], 1.0)
            sky_cr.color_ramp.elements[1].color = (*env["sky_zenith"], 1.0)
            sky_cr.color_ramp.elements[0].keyframe_insert(data_path="color", frame=fnum)
            sky_cr.color_ramp.elements[1].keyframe_insert(data_path="color", frame=fnum)

        if w_bsdf is not None:
            w_bsdf.inputs["Base Color"].default_value = (*env["water_color"], 1.0)
            w_bsdf.inputs["Base Color"].keyframe_insert(data_path="default_value", frame=fnum)
            w_bsdf.inputs["Roughness"].default_value = env["water_rough"]
            w_bsdf.inputs["Roughness"].keyframe_insert(data_path="default_value", frame=fnum)
        if w_bump is not None:
            w_bump.inputs["Strength"].default_value = env["water_bump"]
            w_bump.inputs["Strength"].keyframe_insert(data_path="default_value", frame=fnum)

        wet = env["wetness"]
        for mname, bsdf in wet_mats:
            scale_c = 0.85 if mname == "CourtyardSlate" else 0.55
            bsdf.inputs["Coat Weight"].default_value = scale_c * wet
            bsdf.inputs["Coat Weight"].keyframe_insert(data_path="default_value", frame=fnum)

        sun_obj.data.energy = env["sun_energy"]
        sun_obj.data.keyframe_insert(data_path="energy", frame=fnum)
        sun_obj.data.color = env["sun_color"]
        sun_obj.data.keyframe_insert(data_path="color", frame=fnum)
        elev = math.radians(env["sun_elev"])
        azim = math.radians(env["sun_azim"])
        sdir = Vector((math.sin(azim) * math.cos(elev), math.cos(azim) * math.cos(elev), math.sin(elev)))
        sun_obj.rotation_euler = (-sdir).to_track_quat("-Z", "Y").to_euler()
        sun_obj.keyframe_insert(data_path="rotation_euler", frame=fnum)

        fill_obj.data.energy = env["fill_energy"]
        fill_obj.data.keyframe_insert(data_path="energy", frame=fnum)
        fill_obj.data.color = env["fill_color"]
        fill_obj.data.keyframe_insert(data_path="color", frame=fnum)

        rim_obj.data.energy = env["rim_energy"]
        rim_obj.data.keyframe_insert(data_path="energy", frame=fnum)
        rim_obj.data.color = env["rim_color"]
        rim_obj.data.keyframe_insert(data_path="color", frame=fnum)

        for pl in prodip_lights:
            pl.data.energy = env["prodip"]
            pl.data.keyframe_insert(data_path="energy", frame=fnum)


def _animate_seamless_camera(cam_obj: bpy.types.Object, total_frames: int) -> None:
    """Gentle continuous camera breathing that returns to identical start pose at t=360.124s."""
    target = Vector((0.15, 0.85, 1.12))
    # Clear existing location fcurves and replace with seamless periodic orbit
    if cam_obj.animation_data and cam_obj.animation_data.action:
        cam_obj.animation_data_clear()
    step_f = max(1, total_frames // 24)
    frames = sorted(set([1, total_frames] + list(range(1, total_frames + 1, step_f))))
    for fnum in frames:
        u = (fnum - 1) / float(max(1, total_frames - 1))
        az = math.radians(5.5 * math.sin(2.0 * math.pi * u))
        dist = 10.65 - 0.25 * math.cos(2.0 * math.pi * u)
        cz = 3.30 + 0.12 * math.sin(2.0 * math.pi * u)
        cam_obj.location = (target.x + dist * math.sin(az), target.y - dist * math.cos(az), cz)
        cam_obj.keyframe_insert(data_path="location", frame=fnum)


def _make_feathered_beam_material(
    name: str,
    rgb: tuple[float, float, float],
    emit_strength: float,
    max_alpha: float,
) -> tuple[bpy.types.Material, bpy.types.NodeSocket]:
    """Soft edge-feathered additive sunbeam shader (zero hard cone edges)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    tr = nodes.new("ShaderNodeBsdfTransparent")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = emit_strength
    mix_sh = nodes.new("ShaderNodeMixShader")
    links.new(tr.outputs["BSDF"], mix_sh.inputs[1])
    links.new(em.outputs["Emission"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Soft silhouette falloff via Layer Weight Facing (squared so edges fade completely to 0)
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.55
    inv = nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    links.new(lw.outputs["Facing"], inv.inputs[1])

    sq = nodes.new("ShaderNodeMath")
    sq.operation = "POWER"
    sq.inputs[1].default_value = 2.0
    links.new(inv.outputs["Value"], sq.inputs[0])

    # Vertical end-cap fade via Generated.Z so cone ends never show hard circles
    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    mr_z = nodes.new("ShaderNodeMapRange")
    mr_z.clamp = True
    mr_z.inputs["From Min"].default_value = 0.05
    mr_z.inputs["From Max"].default_value = 0.45
    links.new(sep.outputs["Z"], mr_z.inputs["Value"])

    mr_top = nodes.new("ShaderNodeMapRange")
    mr_top.clamp = True
    mr_top.inputs["From Min"].default_value = 0.65
    mr_top.inputs["From Max"].default_value = 0.98
    mr_top.inputs["To Min"].default_value = 1.0
    mr_top.inputs["To Max"].default_value = 0.0
    links.new(sep.outputs["Z"], mr_top.inputs["Value"])

    mul_z = nodes.new("ShaderNodeMath")
    mul_z.operation = "MULTIPLY"
    links.new(mr_z.outputs["Result"], mul_z.inputs[0])
    links.new(mr_top.outputs["Result"], mul_z.inputs[1])

    mul_profile = nodes.new("ShaderNodeMath")
    mul_profile.operation = "MULTIPLY"
    links.new(sq.outputs["Value"], mul_profile.inputs[0])
    links.new(mul_z.outputs["Value"], mul_profile.inputs[1])

    mul_alpha = nodes.new("ShaderNodeMath")
    mul_alpha.operation = "MULTIPLY"
    mul_alpha.inputs[1].default_value = max_alpha
    links.new(mul_profile.outputs["Value"], mul_alpha.inputs[0])

    fade_mul = nodes.new("ShaderNodeMath")
    fade_mul.operation = "MULTIPLY"
    fade_mul.inputs[1].default_value = 0.0
    links.new(mul_alpha.outputs["Value"], fade_mul.inputs[0])
    links.new(fade_mul.outputs["Value"], mix_sh.inputs["Fac"])
    return mat, fade_mul.inputs[1]


def _make_feathered_mist_material(
    name: str,
    rgb: tuple[float, float, float],
    emit_strength: float,
    max_alpha: float,
    noise_scale: float = 2.4,
) -> tuple[bpy.types.Material, bpy.types.NodeSocket]:
    """Create a UV-feathered EEVEE Next BLENDED mist shader with zero rectangular borders."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    tr = nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emit_strength

    mix_sh = nodes.new("ShaderNodeMixShader")
    links.new(tr.outputs["BSDF"], mix_sh.inputs[1])
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    tc = nodes.new("ShaderNodeTexCoord")
    map_uv = nodes.new("ShaderNodeMapping")
    map_uv.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    map_uv.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    links.new(tc.outputs["UV"], map_uv.inputs["Vector"])
    grad = nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    links.new(map_uv.outputs["Vector"], grad.inputs["Vector"])

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.65
    links.new(tc.outputs["UV"], noise.inputs["Vector"])

    cr = nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.22
    cr.color_ramp.elements[0].color = (0.10, 0.10, 0.10, 1.0)
    cr.color_ramp.elements[1].position = 0.68
    cr.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(noise.outputs["Fac"], cr.inputs["Fac"])

    mul_1 = nodes.new("ShaderNodeMath")
    mul_1.operation = "MULTIPLY"
    links.new(grad.outputs["Fac"], mul_1.inputs[0])
    links.new(cr.outputs["Color"], mul_1.inputs[1])

    mul_max = nodes.new("ShaderNodeMath")
    mul_max.operation = "MULTIPLY"
    mul_max.inputs[1].default_value = max_alpha
    links.new(mul_1.outputs["Value"], mul_max.inputs[0])

    fade_mul = nodes.new("ShaderNodeMath")
    fade_mul.operation = "MULTIPLY"
    fade_mul.inputs[1].default_value = 0.0
    links.new(mul_max.outputs["Value"], fade_mul.inputs[0])
    links.new(fade_mul.outputs["Value"], mix_sh.inputs["Fac"])
    return mat, fade_mul.inputs[1]


def _make_blended_fade_material(
    name: str,
    rgb: tuple[float, float, float],
    emit_rgb: tuple[float, float, float],
    emit_strength: float,
    max_alpha: float,
    *,
    noise_scale: float = 0.0,
) -> tuple[bpy.types.Material, bpy.types.NodeSocket]:
    """Create a BLENDED shader with a single keyframeable opacity multiplier socket."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    tr = nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emit_strength

    mix_sh = nodes.new("ShaderNodeMixShader")
    links.new(tr.outputs["BSDF"], mix_sh.inputs[1])
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    fade_mul = nodes.new("ShaderNodeMath")
    fade_mul.operation = "MULTIPLY"
    fade_mul.inputs[0].default_value = max_alpha
    fade_mul.inputs[1].default_value = 0.0

    if noise_scale > 0.0:
        tc = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 4.0
        links.new(tc.outputs["Object"], noise.inputs["Vector"])
        cr = nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position = 0.25
        cr.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        cr.color_ramp.elements[1].position = 0.72
        cr.color_ramp.elements[1].color = (max_alpha, max_alpha, max_alpha, 1.0)
        links.new(noise.outputs["Fac"], cr.inputs["Fac"])
        links.new(cr.outputs["Color"], fade_mul.inputs[0])

    links.new(fade_mul.outputs["Value"], mix_sh.inputs["Fac"])
    return mat, fade_mul.inputs[1]


# ---------------------------------------------------------------------------
# Seasonal Visual Subsystems (all smoothly transitioned, zero hard pops)
# ---------------------------------------------------------------------------

def _build_grishmo_storm_fx(col: bpy.types.Collection, fps: int, total_frames: int) -> None:
    """Grishmo Kalboishakhi storm clouds, forked lightning bolts & flying palm leaves (active ~0:22..1:04)."""
    cloud_mat, cloud_fade = _make_blended_fade_material(
        "StageGrishmoStormClouds",
        rgb=(0.06, 0.05, 0.12),
        emit_rgb=(0.14, 0.08, 0.16),
        emit_strength=0.25,
        max_alpha=0.82,
        noise_scale=1.6,
    )
    bm_c = bmesh.new()
    for cx, cy, cz, sx, sy, sz in (
        (-11.0, 21.0, 5.4, 5.5, 2.8, 1.4),
        (-3.5, 22.5, 6.2, 6.2, 3.0, 1.6),
        (4.2, 22.0, 5.8, 5.8, 2.8, 1.5),
        (11.5, 20.5, 5.5, 5.2, 2.6, 1.4),
    ):
        bmesh.ops.create_icosphere(
            bm_c, subdivisions=2, radius=1.0,
            matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)),
        )
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    c_obj = shodoritu_common._new_mesh_obj(col, "StageGrishmoClouds", bm_c, [cloud_mat], smooth=True)
    c_obj.visible_shadow = False

    # Forked multi-branch lightning bolt + storm flash light
    bolt_mat = bpy.data.materials.new("StageLightningMat")
    bolt_mat.use_nodes = True
    nt = bolt_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.82, 0.90, 1.00, 1.0)
    em.inputs["Strength"].default_value = 0.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    bm_b = bmesh.new()
    main_pts = [
        Vector((-6.5, 20.5, 9.2)),
        Vector((-7.2, 20.2, 7.2)),
        Vector((-6.0, 19.9, 5.3)),
        Vector((-6.9, 19.6, 3.5)),
        Vector((-6.1, 19.4, 1.4)),
    ]
    fork_pts = [
        Vector((-6.0, 19.9, 5.3)),
        Vector((-4.9, 19.7, 4.0)),
        Vector((-5.2, 19.5, 2.6)),
    ]
    for pts_list, r_base in ((main_pts, 0.085), (fork_pts, 0.052)):
        for i in range(len(pts_list) - 1):
            shodoritu_common._add_cylinder_between(bm_b, pts_list[i], pts_list[i + 1], r_base, r_base * 0.72, n_sides=6)
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    bolt_obj = shodoritu_common._new_mesh_obj(col, "StageGrishmoLightningBolt", bm_b, [bolt_mat], smooth=True)
    bolt_obj.visible_shadow = False

    ldata = bpy.data.lights.new("StageLightningFlash", type="POINT")
    ldata.energy = 0.0
    ldata.color = (0.78, 0.88, 1.0)
    ldata.shadow_soft_size = 2.5
    flash_obj = bpy.data.objects.new("StageLightningFlash", ldata)
    flash_obj.location = (-5.5, 13.0, 6.4)
    col.objects.link(flash_obj)

    for fnum in _sample_frames_for_window(fps, total_frames, 20.0, 66.0, step_s=1.0):
        t_s = TOTAL_DUR_S * ((fnum - 1) / float(max(1, total_frames - 1)))
        w = _window_fade(t_s, 21.0, 31.0, 52.0, 65.0)
        cloud_fade.default_value = w
        cloud_fade.keyframe_insert(data_path="default_value", frame=fnum)
        c_obj.location = (-1.2 + 2.4 * ((t_s - 20.0) / 46.0), 0.0, 0.0)
        c_obj.keyframe_insert(data_path="location", frame=fnum)

    # Lightning flashes during gale: crisp 1-frame hits at 1fps, realistic 0.15s bolt + 3-frame decay at >=12fps
    if fps >= 12:
        strike_secs = (34.0, 41.2, 42.15, 49.0)
        em.inputs["Strength"].default_value = 0.0
        em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=1)
        ldata.energy = 0.0
        ldata.keyframe_insert(data_path="energy", frame=1)
        bolt_obj.hide_render = True
        bolt_obj.keyframe_insert(data_path="hide_render", frame=1)
        for ts in strike_secs:
            fs = max(2, min(total_frames - 6, common.sec_to_frame(ts, fps)))
            for f_off, em_v, en_v, hide_v in (
                (-1, 0.0, 0.0, True),
                (0, 38.0, 20000.0, False),
                (1, 36.0, 19000.0, False),
                (2, 32.0, 16000.0, False),
                (3, 14.0, 6500.0, False),
                (4, 4.0, 1800.0, False),
                (5, 0.0, 0.0, True),
            ):
                fn = fs + f_off
                em.inputs["Strength"].default_value = em_v
                em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=fn)
                ldata.energy = en_v
                ldata.keyframe_insert(data_path="energy", frame=fn)
                bolt_obj.hide_render = hide_v
                bolt_obj.keyframe_insert(data_path="hide_render", frame=fn)
        if bolt_obj.animation_data and bolt_obj.animation_data.action:
            for fc in bolt_obj.animation_data.action.fcurves:
                if fc.data_path == "hide_render":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"
    else:
        flash_times = {34, 41, 42, 49}
        for fnum in _sample_frames_for_window(fps, total_frames, 30.0, 54.0, step_s=1.0):
            t_i = int(round(TOTAL_DUR_S * ((fnum - 1) / float(max(1, total_frames - 1)))))
            is_hit = t_i in flash_times
            em.inputs["Strength"].default_value = 34.0 if is_hit else 0.0
            em.inputs["Strength"].keyframe_insert(data_path="default_value", frame=fnum)
            ldata.energy = 18000.0 if is_hit else 0.0
            ldata.keyframe_insert(data_path="energy", frame=fnum)
            bolt_obj.hide_render = not is_hit
            bolt_obj.keyframe_insert(data_path="hide_render", frame=fnum)

    _set_hide_render_keyframes(
        c_obj,
        [
            (1, True),
            (max(1, common.sec_to_frame(20.5, fps)), False),
            (min(total_frames, common.sec_to_frame(66.0, fps)), True),
        ],
    )
    if fps < 12:
        bolt_obj.hide_render = True
        bolt_obj.keyframe_insert(data_path="hide_render", frame=1)
        bolt_obj.keyframe_insert(data_path="hide_render", frame=min(total_frames, common.sec_to_frame(55.0, fps)))


def _build_borsha_monsoon_fx(col: bpy.types.Collection, fps: int, total_frames: int) -> None:
    """Borsha continuous downward silver rain curtains & expanding ripples (smooth at both 1fps & 24fps)."""
    rain_mat_a, rain_fade_a = _make_blended_fade_material(
        "StageBorshaRainA",
        rgb=(0.76, 0.86, 1.0),
        emit_rgb=(0.72, 0.84, 1.0),
        emit_strength=1.15,
        max_alpha=0.52,
    )
    rain_mat_b, rain_fade_b = _make_blended_fade_material(
        "StageBorshaRainB",
        rgb=(0.76, 0.86, 1.0),
        emit_rgb=(0.72, 0.84, 1.0),
        emit_strength=1.15,
        max_alpha=0.52,
    )
    rng = random.Random(8201)
    streak_dir = Vector((-0.85, 0.0, -6.0)).normalized()
    quat = streak_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()

    rain_objs: list[tuple[bpy.types.Object, bpy.types.NodeSocket, float]] = []
    for tag, mat_r, phase_off in (("A", rain_mat_a, 0.0), ("B", rain_mat_b, 0.5)):
        bm_rain = bmesh.new()
        for _ in range(180):
            rx = rng.uniform(-9.5, 9.5)
            ry = rng.uniform(-4.5, 14.0)
            rz = rng.uniform(0.2, 6.4)
            r_len = rng.uniform(0.38, 0.68)
            r_rad = rng.uniform(0.004, 0.007)
            bmesh.ops.create_cone(
                bm_rain, cap_ends=False, cap_tris=False, segments=5,
                radius1=r_rad * 0.4, radius2=r_rad, depth=r_len,
                matrix=Matrix.Translation((rx, ry, rz)) @ quat,
            )
        bmesh.ops.recalc_face_normals(bm_rain, faces=bm_rain.faces)
        ro_curtain = shodoritu_common._new_mesh_obj(col, f"StageBorshaRainStreaks_{tag}", bm_rain, [mat_r], smooth=True)
        ro_curtain.visible_shadow = False
        rain_objs.append((ro_curtain, rain_fade_a if tag == "A" else rain_fade_b, phase_off))

    # Concentric ripple rings split across 4 phase-staggered shaders (strictly outward expansion)
    rip_groups = [
        _make_blended_fade_material(
            f"StageBorshaRipples_{g}",
            rgb=(0.76, 0.90, 1.0),
            emit_rgb=(0.76, 0.90, 1.0),
            emit_strength=1.8,
            max_alpha=0.68,
        )
        for g in range(4)
    ]
    ripple_sites = [
        (-2.85, -1.75, shodoritu_common.STAGE_TOP_Z + 0.012, 0.62),
        (2.75, -1.85, shodoritu_common.STAGE_TOP_Z + 0.012, 0.58),
        (-1.1, 6.2, shodoritu_common.WATER_Z + 0.02, 1.10),
        (1.2, 6.8, shodoritu_common.WATER_Z + 0.02, 1.15),
        (-3.6, 7.6, shodoritu_common.WATER_Z + 0.02, 1.25),
        (3.2, 8.0, shodoritu_common.WATER_Z + 0.02, 1.15),
        (-7.6, 5.5, shodoritu_common.WATER_Z + 0.02, 1.30),
        (0.2, 9.5, shodoritu_common.WATER_Z + 0.02, 1.35),
    ]
    rip_objs: list[tuple[bpy.types.Object, float, int]] = []
    for idx, (cx, cy, cz, max_r) in enumerate(ripple_sites):
        bm_r = bmesh.new()
        n_seg = 36
        r_in, r_out = 0.93, 1.0
        v_bi, v_bo, v_ti, v_to = [], [], [], []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            ca, sa = math.cos(a), math.sin(a)
            v_bi.append(bm_r.verts.new((r_in * ca, r_in * sa, 0.0)))
            v_bo.append(bm_r.verts.new((r_out * ca, r_out * sa, 0.0)))
            v_ti.append(bm_r.verts.new((r_in * ca, r_in * sa, 0.008)))
            v_to.append(bm_r.verts.new((r_out * ca, r_out * sa, 0.008)))
        for k in range(n_seg):
            kn = (k + 1) % n_seg
            bm_r.faces.new((v_ti[k], v_to[k], v_to[kn], v_ti[kn]))
            bm_r.faces.new((v_bo[k], v_to[k], v_to[kn], v_bo[kn]))
            bm_r.faces.new((v_bi[kn], v_ti[kn], v_ti[k], v_bi[k]))
        bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
        grp = idx % 4
        ro = shodoritu_common._new_mesh_obj(col, f"StageBorshaRipple_{idx}", bm_r, [rip_groups[grp][0]], smooth=True)
        ro.location = (cx, cy, cz)
        ro.visible_shadow = False
        rip_objs.append((ro, max_r, grp))

    f_in = max(1, common.sec_to_frame(60.0, fps))
    f_out = min(total_frames, common.sec_to_frame(130.0, fps))
    # Keyframe every rendered frame inside Borsha so falling rain and expanding ripples never wrap backward
    t_rain_cycle = 0.90
    t_rip_cycle = 1.60
    for fnum in range(f_in, f_out + 1):
        t_s = TOTAL_DUR_S * ((fnum - 1) / float(max(1, total_frames - 1)))
        w = _window_fade(t_s, 61.0, 70.0, 118.0, 129.0)

        for r_obj, r_fade, phase_off in rain_objs:
            ph = ((t_s - 60.0) / t_rain_cycle + phase_off) % 1.0
            drop_disp = streak_dir * (1.20 - 2.60 * ph)
            r_obj.location = (drop_disp.x, drop_disp.y, drop_disp.z)
            r_obj.keyframe_insert(data_path="location", frame=fnum)
            # Smooth fade in/out near reset boundaries so reset happens at alpha=0
            r_fade.default_value = w * (math.sin(math.pi * ph) ** 0.55)
            r_fade.keyframe_insert(data_path="default_value", frame=fnum)

        for grp, (_, r_fade_sock) in enumerate(rip_groups):
            ph_r = ((t_s - 60.0) / t_rip_cycle + grp * 0.25) % 1.0
            r_fade_sock.default_value = w * (math.sin(math.pi * ph_r) ** 0.65)
            r_fade_sock.keyframe_insert(data_path="default_value", frame=fnum)

        for ro, max_r, grp in rip_objs:
            ph_r = ((t_s - 60.0) / t_rip_cycle + grp * 0.25) % 1.0
            rad = max_r * (0.18 + 0.82 * ph_r)
            ro.scale = (rad, rad, 1.0)
            ro.keyframe_insert(data_path="scale", frame=fnum)

    for obj in [r[0] for r in rain_objs] + [r[0] for r in rip_objs]:
        _set_hide_render_keyframes(obj, [(1, True), (f_in, False), (f_out, True)])


def _dist_point_to_segment_2d(
    px: float, py: float, ax: float, ay: float, bx: float, by: float
) -> float:
    """Euclidean 2D distance from point (px, py) to segment AB."""
    abx, aby = bx - ax, by - ay
    ab_len2 = abx * abx + aby * aby
    if ab_len2 < 1e-9:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / ab_len2))
    cx, cy = ax + t * abx, ay + t * aby
    return math.hypot(px - cx, py - cy)


def _boat_pose_at(t_s: float) -> tuple[float, float, float]:
    """Open-water S-curve inside Y=10.0..13.5 returning (x, y, heading_rad)."""
    u = max(0.0, min(1.0, (t_s - 112.0) / 67.0))

    def _xy(uu: float) -> tuple[float, float]:
        ux = 0.35 * uu + 0.65 * math.sin(0.5 * math.pi * uu)
        bx = 8.6 - 12.0 * ux
        by = 11.45 + 1.10 * math.sin(2.0 * math.pi * uu) + 0.45 * math.cos(math.pi * uu)
        return bx, by

    bx, by = _xy(u)
    du = 0.005
    x0, y0 = _xy(max(0.0, u - du))
    x1, y1 = _xy(min(1.0, u + du))
    # Since x1 - x0 < 0 always, anchor around +pi so heading stays continuous without +-pi branch jumps
    heading = math.pi + math.atan2(-(y1 - y0), -(x1 - x0))
    return bx, by, heading


def _assert_boat_clearance(
    kashful_sites: list[tuple[float, float, float, float]],
    rice_sites: list[tuple[float, float, float, float]],
    min_clearance: float = 1.50,
) -> None:
    """Verify boat centerline stays inside Y=10.0..13.5 and >= min_clearance from all land/mounds."""
    worst = 1e9
    for step_i in range(135):
        t_s = 112.0 + 67.0 * (step_i / 134.0)
        bx, by, _ = _boat_pose_at(t_s)
        if not (10.0 <= by <= 13.5):
            raise AssertionError(f"Boat Y={by:.3f} outside open channel [10.0, 13.5] at t={t_s:.2f}s")
        # Left palm peninsula (-13.5, 4.2)->(-6.0, 17.5), half_w=3.2
        d_pen = _dist_point_to_segment_2d(bx, by, -13.5, 4.2, -6.0, 17.5) - 3.2
        # Far delta island (-6.8, 15.6)->(3.4, 22.0), half_w=2.6
        d_isl = _dist_point_to_segment_2d(bx, by, -6.8, 15.6, 3.4, 22.0) - 2.6
        # Pavilion courtyard & submerged ghat steps X in [-5.6, 5.6], Y in [-4.0, 5.0]
        dx_ghat = max(0.0, abs(bx) - 5.6)
        dy_ghat = max(0.0, by - 5.0, -4.0 - by)
        d_ghat = math.hypot(dx_ghat, dy_ghat)
        d_kash = min((math.hypot(bx - kx, by - ky) - 0.78) for kx, ky, _, _ in kashful_sites)
        d_rice = min((math.hypot(bx - rx, by - ry) - 0.88) for rx, ry, _, _ in rice_sites)
        clr = min(d_pen, d_isl, d_ghat, d_kash, d_rice)
        worst = min(worst, clr)
        if clr < min_clearance:
            raise AssertionError(
                f"Boat clearance {clr:.3f}m < {min_clearance:.2f}m at t={t_s:.2f}s (pos=({bx:.2f},{by:.2f}))"
            )
    print(f"[stage_shodoritu] Boat open-water clearance verified: min={worst:.2f}m (>= {min_clearance:.2f}m)")


def _make_botanical_cycle_material(
    name: str,
    init_rgb: tuple[float, float, float],
    *,
    roughness: float = 0.48,
    noise_scale: float = 4.5,
    subsurface: float = 0.15,
) -> tuple[bpy.types.Material, bpy.types.NodeSocket, bpy.types.NodeSocket]:
    """Create BLENDED organic plant material with keyframeable RGB tint & opacity multiplier."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    tr = nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Subsurface Weight"].default_value = subsurface

    rgb_node = nodes.new("ShaderNodeRGB")
    rgb_node.outputs["Color"].default_value = (*init_rgb, 1.0)

    tc = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 4.0
    links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Subtle +/-15% organic chlorophyll/straw variegation
    map_v = nodes.new("ShaderNodeMapRange")
    map_v.inputs["From Min"].default_value = 0.25
    map_v.inputs["From Max"].default_value = 0.75
    map_v.inputs["To Min"].default_value = 0.78
    map_v.inputs["To Max"].default_value = 1.12
    links.new(noise.outputs["Fac"], map_v.inputs["Value"])

    mul_col = nodes.new("ShaderNodeVectorMath")
    mul_col.operation = "SCALE"
    links.new(rgb_node.outputs["Color"], mul_col.inputs[0])
    links.new(map_v.outputs["Result"], mul_col.inputs["Scale"])
    links.new(mul_col.outputs["Vector"], bsdf.inputs["Base Color"])

    alpha_val = nodes.new("ShaderNodeValue")
    alpha_val.outputs["Value"].default_value = 0.0

    mix_sh = nodes.new("ShaderNodeMixShader")
    links.new(alpha_val.outputs["Value"], mix_sh.inputs["Fac"])
    links.new(tr.outputs["BSDF"], mix_sh.inputs[1])
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat, rgb_node.outputs["Color"], alpha_val.outputs["Value"]


def _place_pierced_lanterns(
    col: bpy.types.Collection,
    name_prefix: str,
    sites: list[tuple[float, float]],
    *,
    shell_rgb: tuple[float, float, float],
    core_rgb: tuple[float, float, float],
    emit_strength: float,
    scale: float = 0.92,
) -> tuple[list[bpy.types.Object], bpy.types.NodeSocket, bpy.types.NodeSocket]:
    """Place carved pierced_lantern.glb (or clean fallback) flush on STAGE_TOP_Z with animated flame core."""
    shell_mat, shell_fade_sock = _make_blended_fade_material(
        f"{name_prefix}ShellMat",
        rgb=shell_rgb,
        emit_rgb=(shell_rgb[0] * 0.35, shell_rgb[1] * 0.35, shell_rgb[2] * 0.35),
        emit_strength=0.18,
        max_alpha=1.0,
    )
    core_mat, core_fade_sock = _make_blended_fade_material(
        f"{name_prefix}CoreMat",
        rgb=core_rgb,
        emit_rgb=core_rgb,
        emit_strength=emit_strength,
        max_alpha=1.0,
    )

    lantern_glb = shodoritu_common.FORMA_OUT_DIR / "pierced_lantern.glb"
    objs: list[bpy.types.Object] = []
    bz = shodoritu_common.STAGE_TOP_Z
    for idx, (lx, ly) in enumerate(sites):
        if lantern_glb.exists():
            res = shodoritu_common.import_glb_asset(
                lantern_glb,
                col,
                name_prefix=f"{name_prefix}_{idx}",
                location=(lx, ly, bz),
                rot_z_deg=22.5 * idx,
                scale=scale,
                align_bottom_z=True,
                recenter_xy=True,
                material_map={
                    "LanternCore": core_mat,
                    "core": core_mat,
                    "flame": core_mat,
                    "TerracottaCarved": shell_mat,
                    "BrassTrim": shell_mat,
                    "terracotta": shell_mat,
                    "brass": shell_mat,
                    "stone": shell_mat,
                },
                shadow_caster=True,
            )
            objs.extend(res["meshes"])
        else:
            bm_s = bmesh.new()
            bmesh.ops.create_cone(
                bm_s, cap_ends=True, cap_tris=False, segments=8, radius1=0.14 * scale, radius2=0.09 * scale, depth=0.68 * scale,
                matrix=Matrix.Translation((lx, ly, bz + 0.34 * scale)),
            )
            bmesh.ops.create_cone(
                bm_s, cap_ends=True, cap_tris=False, segments=8, radius1=0.20 * scale, radius2=0.05 * scale, depth=0.14 * scale,
                matrix=Matrix.Translation((lx, ly, bz + 0.94 * scale)),
            )
            bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
            s_obj = shodoritu_common._new_mesh_obj(col, f"{name_prefix}Shell_{idx}", bm_s, [shell_mat], smooth=False)
            bm_c = bmesh.new()
            bmesh.ops.create_cone(
                bm_c, cap_ends=True, cap_tris=False, segments=8, radius1=0.06 * scale, radius2=0.05 * scale, depth=0.18 * scale,
                matrix=Matrix.Translation((lx, ly, bz + 0.78 * scale)),
            )
            bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
            c_obj = shodoritu_common._new_mesh_obj(col, f"{name_prefix}Core_{idx}", bm_c, [core_mat], smooth=True)
            c_obj.visible_shadow = False
            objs.extend([s_obj, c_obj])

    return objs, shell_fade_sock, core_fade_sock


_KASHFUL_SITES: list[tuple[float, float, float, float]] = [
    (-2.85, 6.2, -0.20, 1.55),
    (-3.65, 7.3, -0.15, 1.70),
    (-4.55, 8.2, -0.12, 1.75),
    (2.85, 6.3, -0.20, 1.55),
    (3.65, 7.4, -0.15, 1.70),
    (4.55, 8.3, -0.12, 1.75),
]

_RICE_SITES: list[tuple[float, float, float, float]] = [
    # Outer left flank riverbank terrace (outside courtyard X<-5.4, clear of Piano)
    (-6.25, 0.1, -0.14, 1.28),
    (-6.25, 2.2, -0.14, 1.32),
    (-5.95, 4.0, -0.14, 1.30),
    # Outer right flank terrace (outside courtyard X>+5.4, clear of Harp/Astrolabe)
    (6.25, 0.4, -0.14, 1.28),
    (6.25, 2.4, -0.14, 1.32),
    # Rear left & right riverbanks tucked beside rear pavilion wings (clear of central ghat)
    (-4.65, 4.35, -0.14, 1.34),
    (4.65, 4.35, -0.14, 1.34),
]


def _build_shorot_kashful_and_boat(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    fps: int,
    total_frames: int,
) -> None:
    """Shorot cumulus clouds, ground-rooted Kashful growth & open-water Bhatiali boat (~1:55..3:02)."""
    cloud_mat, cloud_fade = _make_blended_fade_material(
        "StageShorotCumulus",
        rgb=(0.98, 0.98, 0.96),
        emit_rgb=(0.92, 0.96, 1.0),
        emit_strength=0.65,
        max_alpha=0.92,
    )
    bm_c = bmesh.new()
    rng = random.Random(3031)
    for cx, cy, cz, sc in ((-1.2, 26.5, 4.4, 1.4), (3.5, 28.0, 4.9, 1.25), (-8.4, 24.5, 4.2, 1.45), (8.4, 24.8, 4.3, 1.4)):
        for p_i in range(10):
            u = (p_i / 9.0) * 2.0 - 1.0
            px = cx + u * 1.85 * sc
            py = cy + rng.uniform(-0.4, 0.4) * sc
            pz = cz + 0.35 * max(0.2, 1.0 - 0.7 * u * u) * sc
            r_p = (0.48 + 0.36 * (1.0 - 0.5 * abs(u))) * sc
            bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=r_p, matrix=Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((1.25, 0.85, 0.75, 1.0)))
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    c_obj = shodoritu_common._new_mesh_obj(col, "StageShorotClouds", bm_c, [cloud_mat], smooth=True)
    c_obj.visible_shadow = False

    # Permanent static riverbank soil mounds (never animated/moving!)
    bm_kb = bmesh.new()
    clump_roots: list[tuple[float, float, float, float]] = []
    for cx, cy, cz, h in _KASHFUL_SITES:
        bmesh.ops.create_cone(
            bm_kb, cap_ends=True, cap_tris=False, segments=16, radius1=0.98, radius2=0.62, depth=0.38,
            matrix=Matrix.Translation((cx, cy, cz - 0.18)),
        )
        # 2 independent ground-root clumps seated directly on top of each static mound
        for sub_dx, sub_dy in ((-0.20, -0.12), (0.20, 0.14)):
            clump_roots.append((cx + sub_dx, cy + sub_dy, cz + 0.01, h * rng.uniform(0.92, 1.06)))
    bmesh.ops.recalc_face_normals(bm_kb, faces=bm_kb.faces)
    shodoritu_common._new_mesh_obj(col, "StageKashfulRiverbanks", bm_kb, [mats["DistantShore"]], smooth=True)

    stem_mat, stem_rgb_sock, stem_alpha_sock = _make_botanical_cycle_material(
        "StageKashfulStem", (0.22, 0.44, 0.14), roughness=0.54, noise_scale=5.0, subsurface=0.18
    )
    plume_mat, plume_rgb_sock, plume_alpha_sock = _make_botanical_cycle_material(
        "StageKashfulPlume", (0.97, 0.96, 0.92), roughness=0.65, noise_scale=7.5, subsurface=0.35
    )

    kashful_pivots: list[tuple[bpy.types.Object, bpy.types.Object, float]] = []
    kashful_meshes: list[bpy.types.Object] = []
    for idx, (rx, ry, rz, h) in enumerate(clump_roots):
        pivot = bpy.data.objects.new(f"StageKashfulClumpPivot_{idx}", None)
        pivot.location = (rx, ry, rz)
        col.objects.link(pivot)

        bm_ks = bmesh.new()
        bm_kp = bmesh.new()
        for _ in range(7):
            bx = rng.uniform(-0.20, 0.20)
            by = rng.uniform(-0.18, 0.18)
            p0 = Vector((bx, by, 0.0))
            dx_bend = rng.uniform(-0.24, 0.24)
            dy_bend = rng.uniform(-0.20, 0.20)
            p_mid = p0 + Vector((dx_bend * 0.45, dy_bend * 0.45, h * 0.56))
            p1 = p0 + Vector((dx_bend, dy_bend, h))
            shodoritu_common._add_cylinder_between(bm_ks, p0, p_mid, 0.011, 0.008, n_sides=5)
            shodoritu_common._add_cylinder_between(bm_ks, p_mid, p1, 0.008, 0.004, n_sides=5)
            # Feathery arching plume made of 3 delicate outward-swept tufts
            arch_dir = Vector((dx_bend, dy_bend, 0.0))
            if arch_dir.length < 0.05:
                arch_dir = Vector((0.12, 0.08, 0.0))
            arch_dir.normalize()
            for wisp_i in range(3):
                w_off = Vector((rng.uniform(-0.07, 0.07), rng.uniform(-0.07, 0.07), 0.0))
                w_start = p1.lerp(p_mid, 0.16 + 0.06 * wisp_i)
                w_tip = p1 + arch_dir * (0.14 + 0.08 * wisp_i) + w_off + Vector((0.0, 0.0, 0.26 - 0.05 * wisp_i))
                shodoritu_common._add_cylinder_between(bm_kp, w_start, w_tip, 0.026, 0.003, n_sides=6)
        bmesh.ops.recalc_face_normals(bm_ks, faces=bm_ks.faces)
        bmesh.ops.recalc_face_normals(bm_kp, faces=bm_kp.faces)

        ks_obj = shodoritu_common._new_mesh_obj(col, f"StageKashfulStems_{idx}", bm_ks, [stem_mat], smooth=True)
        kp_obj = shodoritu_common._new_mesh_obj(col, f"StageKashfulPlumes_{idx}", bm_kp, [plume_mat], smooth=True)
        ks_obj.parent = pivot
        kp_obj.parent = pivot
        kashful_pivots.append((pivot, kp_obj, float(idx) * 0.73))
        kashful_meshes.extend([ks_obj, kp_obj])

    # Bhatiali Boat (forma GLB when built, clean procedural hull fallback)
    _assert_boat_clearance(_KASHFUL_SITES, _RICE_SITES, min_clearance=1.50)
    boat_glb = shodoritu_common.FORMA_OUT_DIR / "bhatiali_boat.glb"
    boat_meshes: list[bpy.types.Object] = []
    boat_yaw_offset = 0.0
    if boat_glb.exists():
        hull_mat = shodoritu_common._make_procedural_terracotta("StageNoukaHull", (0.36, 0.15, 0.05), wetness=0.2, rough_base=0.36)
        res = shodoritu_common.import_glb_asset(
            boat_glb,
            col,
            name_prefix="StageBhatialiBoat",
            location=(9.8, 12.0, shodoritu_common.WATER_Z),
            rot_z_deg=0.0,
            scale=1.0,
            align_bottom_z=False,
            recenter_xy=True,
            material_map={
                "NoukaWood": hull_mat,
                "BambooChhoi": mats["BambooWood"],
                "BrassTrim": mats["LotusInlayGold"],
                "hull": hull_mat,
                "wood": hull_mat,
                "bamboo": mats["BambooWood"],
            },
            shadow_caster=True,
        )
        boat_pivot = res["pivot"]
        boat_meshes.extend(res["meshes"])
        b_min, b_max = res["bounds"]
        if (b_max.y - b_min.y) > (b_max.x - b_min.x) * 1.15:
            boat_yaw_offset = -math.pi * 0.5
        print(
            f"[stage_shodoritu] Loaded {boat_glb.name}: "
            f"X=[{b_min.x:.3f},{b_max.x:.3f}], Y=[{b_min.y:.3f},{b_max.y:.3f}], Z=[{b_min.z:.3f},{b_max.z:.3f}]"
        )
    else:
        boat_pivot = bpy.data.objects.new("StageBhatialiBoat_Pivot", None)
        col.objects.link(boat_pivot)
        hull_mat = shodoritu_common._make_procedural_terracotta("StageNoukaHull", (0.36, 0.15, 0.05), wetness=0.2, rough_base=0.36)
        bm_hull = bmesh.new()
        n_u, n_p = 20, 8
        rings = []
        for i in range(n_u):
            s = 2.0 * (i / float(n_u - 1)) - 1.0
            lx = 1.85 * s
            kz = -0.14 + 0.54 * (abs(s) ** 2.3)
            sz = 0.22 + 0.50 * (abs(s) ** 2.4)
            hb = max(0.012, 0.44 * (math.cos(0.5 * math.pi * s) ** 0.72))
            rings.append([bm_hull.verts.new((lx, -hb * math.cos(math.pi * k / (n_p - 1)), sz - (sz - kz) * math.sin(math.pi * k / (n_p - 1)))) for k in range(n_p)])
        for i in range(n_u - 1):
            for k in range(n_p - 1):
                bm_hull.faces.new((rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k]))
        bmesh.ops.recalc_face_normals(bm_hull, faces=bm_hull.faces)
        hull_obj = shodoritu_common._new_mesh_obj(col, "StageBhatialiBoat", bm_hull, [hull_mat], smooth=True)
        hull_obj.parent = boat_pivot
        bm_chhoi = bmesh.new()
        bmesh.ops.create_cone(
            bm_chhoi, cap_ends=True, cap_tris=False, segments=12, radius1=0.40, radius2=0.40, depth=1.00,
            matrix=Matrix.Translation((0.0, 0.0, 0.34)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y") @ Matrix.Diagonal((1.0, 0.85, 1.0, 1.0)),
        )
        bmesh.ops.recalc_face_normals(bm_chhoi, faces=bm_chhoi.faces)
        ch_obj = shodoritu_common._new_mesh_obj(col, "StageBhatialiChhoi", bm_chhoi, [mats["BambooWood"]], smooth=True)
        ch_obj.parent = boat_pivot
        boat_meshes.extend([hull_obj, ch_obj])

    f_in_kash = max(1, common.sec_to_frame(114.0, fps))
    f_out_kash = min(total_frames, common.sec_to_frame(182.0, fps))
    f_in_boat = max(1, common.sec_to_frame(112.0, fps))
    f_out_boat = min(total_frames, common.sec_to_frame(180.5, fps))

    for fnum in _sample_frames_for_window(fps, total_frames, 112.0, 182.5, step_s=1.0):
        t_s = TOTAL_DUR_S * ((fnum - 1) / float(max(1, total_frames - 1)))
        w_cloud = _window_fade(t_s, 118.0, 128.0, 170.0, 180.0)
        cloud_fade.default_value = w_cloud
        cloud_fade.keyframe_insert(data_path="default_value", frame=fnum)
        c_obj.location = (-1.6 + 3.2 * max(0.0, min(1.0, (t_s - 118.0) / 63.0)), 0.0, 0.0)
        c_obj.keyframe_insert(data_path="location", frame=fnum)

        # Botanical Kashful cycle: sprout stems 115..132s -> unfurl plumes 128..142s -> senesce by 180s
        grow_u = max(0.03, min(1.0, (t_s - 115.0) / 17.0))
        sen_u = max(0.0, min(1.0, (t_s - 170.0) / 10.0))
        stem_h = grow_u * (1.0 - 0.65 * sen_u)
        stem_alpha = max(0.0, min(1.0, (t_s - 115.0) / 4.0)) * (1.0 - max(0.0, min(1.0, (t_s - 173.0) / 7.0)))
        plume_alpha = max(0.0, min(1.0, (t_s - 128.0) / 10.0)) * (1.0 - max(0.0, min(1.0, (t_s - 169.0) / 8.0)))
        plume_scale = 0.25 + 0.75 * max(0.0, min(1.0, (t_s - 128.0) / 12.0))

        stem_rgb = (0.22 + 0.24 * sen_u, 0.44 - 0.14 * sen_u, 0.14 - 0.02 * sen_u, 1.0)
        stem_rgb_sock.default_value = stem_rgb
        stem_rgb_sock.keyframe_insert(data_path="default_value", frame=fnum)
        stem_alpha_sock.default_value = stem_alpha
        stem_alpha_sock.keyframe_insert(data_path="default_value", frame=fnum)

        plume_rgb_sock.default_value = (0.97 - 0.14 * sen_u, 0.96 - 0.18 * sen_u, 0.92 - 0.24 * sen_u, 1.0)
        plume_rgb_sock.keyframe_insert(data_path="default_value", frame=fnum)
        plume_alpha_sock.default_value = plume_alpha
        plume_alpha_sock.keyframe_insert(data_path="default_value", frame=fnum)

        for pivot, kp_obj, ph in kashful_pivots:
            pivot.scale = (1.0, 1.0, max(0.02, stem_h))
            pivot.rotation_euler = (
                math.radians(3.8 * math.sin(t_s * 0.85 + ph)),
                math.radians(4.4 * math.cos(t_s * 0.72 + ph)),
                0.0,
            )
            pivot.keyframe_insert(data_path="scale", frame=fnum)
            pivot.keyframe_insert(data_path="rotation_euler", frame=fnum)
            kp_obj.scale = (plume_scale, plume_scale, 1.0)
            kp_obj.keyframe_insert(data_path="scale", frame=fnum)

        # Open-water S-curve boat with tangent heading (bhatiali_boat.glb waterline at local Z=0.0)
        bx, by, yaw = _boat_pose_at(t_s)
        bob_z = shodoritu_common.WATER_Z + 0.015 + 0.025 * math.sin(t_s * 1.35)
        boat_pivot.location = (bx, by, bob_z)
        boat_pivot.rotation_euler = (
            math.radians(1.8 * math.sin(t_s * 1.15)),
            math.radians(1.5 * math.cos(t_s * 1.05)),
            yaw + boat_yaw_offset,
        )
        boat_pivot.keyframe_insert(data_path="location", frame=fnum)
        boat_pivot.keyframe_insert(data_path="rotation_euler", frame=fnum)

    _set_hide_render_keyframes(c_obj, [(1, True), (f_in_boat, False), (f_out_boat, True)])
    for obj in kashful_meshes:
        _set_hide_render_keyframes(obj, [(1, True), (f_in_kash, False), (f_out_kash, True)])
    for obj in boat_meshes:
        _set_hide_render_keyframes(obj, [(1, True), (f_in_boat, False), (f_out_boat, True)])


def _build_rice_paddy_cycle(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    fps: int,
    total_frames: int,
) -> None:
    """Botanical paddy cycle anchored per clump on static earth terraces: Borsha sprout -> Shorot green -> Hemonto gold -> Sheet stubble."""
    bm_pe = bmesh.new()
    clump_roots: list[tuple[float, float, float, float]] = []
    rng = random.Random(4041)
    for cx, cy, cz, h in _RICE_SITES:
        bmesh.ops.create_cone(
            bm_pe, cap_ends=True, cap_tris=False, segments=16, radius1=1.06, radius2=0.68, depth=0.38,
            matrix=Matrix.Translation((cx, cy, cz - 0.18)),
        )
        # 2 independent ground-root clumps per terrace mound
        for sub_dx, sub_dy in ((-0.26, -0.18), (0.26, 0.20)):
            clump_roots.append((cx + sub_dx, cy + sub_dy, cz + 0.01, h * rng.uniform(0.94, 1.06)))
    bmesh.ops.recalc_face_normals(bm_pe, faces=bm_pe.faces)
    # Permanent static riverbank terrace mounds (never animated!)
    shodoritu_common._new_mesh_obj(col, "StageRiceTerraces", bm_pe, [mats["DistantShore"]], smooth=True)

    blade_mat, blade_rgb_sock, blade_alpha_sock = _make_botanical_cycle_material(
        "StageRiceBladeMat", (0.14, 0.56, 0.12), roughness=0.48, noise_scale=5.5, subsurface=0.18
    )
    grain_mat, grain_rgb_sock, grain_alpha_sock = _make_botanical_cycle_material(
        "StageRiceGrainMat", (0.48, 0.64, 0.12), roughness=0.42, noise_scale=6.5, subsurface=0.12
    )

    rice_pivots: list[tuple[bpy.types.Object, bpy.types.Object, float]] = []
    rice_meshes: list[bpy.types.Object] = []
    for idx, (rx, ry, rz, h) in enumerate(clump_roots):
        pivot = bpy.data.objects.new(f"StageRiceClumpPivot_{idx}", None)
        pivot.location = (rx, ry, rz)
        col.objects.link(pivot)

        bm_ps = bmesh.new()
        bm_pg = bmesh.new()
        for _ in range(11):
            ox = rng.uniform(-0.24, 0.24)
            oy = rng.uniform(-0.24, 0.24)
            p0 = Vector((ox, oy, 0.0))
            lean_x = rng.uniform(0.06, 0.22) * (1.0 if rx >= 0.0 else -1.0)
            p1 = p0 + Vector((lean_x, rng.uniform(-0.14, 0.14), h))
            shodoritu_common._add_cylinder_between(bm_ps, p0, p1, 0.012, 0.005, n_sides=5)
            p2 = p1 + Vector((lean_x * 1.15, rng.uniform(-0.09, 0.09), -0.18))
            shodoritu_common._add_cylinder_between(bm_pg, p1, p2, 0.033, 0.013, n_sides=6)
        bmesh.ops.recalc_face_normals(bm_ps, faces=bm_ps.faces)
        bmesh.ops.recalc_face_normals(bm_pg, faces=bm_pg.faces)

        ps_obj = shodoritu_common._new_mesh_obj(col, f"StageRiceStalks_{idx}", bm_ps, [blade_mat], smooth=True)
        pg_obj = shodoritu_common._new_mesh_obj(col, f"StageRiceGrains_{idx}", bm_pg, [grain_mat], smooth=True)
        ps_obj.parent = pivot
        pg_obj.parent = pivot
        rice_pivots.append((pivot, pg_obj, float(idx) * 0.61))
        rice_meshes.extend([ps_obj, pg_obj])

    f_in = max(1, common.sec_to_frame(89.0, fps))
    f_out = min(total_frames, common.sec_to_frame(269.0, fps))

    def _lerp3(a: tuple[float, float, float], b: tuple[float, float, float], u: float) -> tuple[float, float, float]:
        uu = max(0.0, min(1.0, u))
        return (a[0] + (b[0] - a[0]) * uu, a[1] + (b[1] - a[1]) * uu, a[2] + (b[2] - a[2]) * uu)

    for fnum in _sample_frames_for_window(fps, total_frames, 89.0, 269.5, step_s=1.0):
        t_s = TOTAL_DUR_S * ((fnum - 1) / float(max(1, total_frames - 1)))

        if t_s < 124.0:
            # Late Borsha seedlings (90..124s)
            u = max(0.0, min(1.0, (t_s - 90.0) / 34.0))
            sz = 0.04 + 0.40 * u
            sxy = 0.55 + 0.27 * u
            blade_rgb = _lerp3((0.12, 0.54, 0.12), (0.18, 0.56, 0.10), u)
            grain_rgb = (0.28, 0.58, 0.12)
            g_scale = 0.02
            g_alpha = 0.0
        elif t_s < 183.0:
            # Shorot lush green upward growth (124..183s)
            u = (t_s - 124.0) / 59.0
            sz = 0.44 + 0.52 * u
            sxy = 0.82 + 0.22 * u
            blade_rgb = _lerp3((0.18, 0.56, 0.10), (0.44, 0.62, 0.10), max(0.0, (u - 0.35) / 0.65))
            grain_rgb = _lerp3((0.36, 0.60, 0.12), (0.76, 0.60, 0.08), max(0.0, (t_s - 165.0) / 18.0))
            g_u = max(0.0, min(1.0, (t_s - 162.0) / 21.0))
            g_scale = 0.10 + 0.62 * g_u
            g_alpha = g_u
        elif t_s < 242.0:
            # Hemonto ripening & heavy drooping golden harvest (183..242s)
            u = (t_s - 183.0) / 59.0
            sz = 0.96 + 0.08 * math.sin(min(1.0, u * 1.4) * math.pi * 0.5)
            sxy = 1.04 + 0.11 * min(1.0, u * 1.5)
            blade_rgb = _lerp3((0.44, 0.62, 0.10), (0.86, 0.56, 0.08), min(1.0, u * 1.25))
            grain_rgb = _lerp3((0.76, 0.60, 0.08), (0.96, 0.62, 0.06), min(1.0, u * 1.2))
            g_scale = 0.72 + 0.42 * min(1.0, u * 1.2)
            g_alpha = 1.0
        else:
            # Sheet winter stubble settle & clean fade (242..268s)
            u = max(0.0, min(1.0, (t_s - 242.0) / 23.0))
            sz = 1.02 * (1.0 - 0.80 * u)
            sxy = 1.15 * (1.0 - 0.25 * u)
            blade_rgb = _lerp3((0.84, 0.55, 0.08), (0.48, 0.36, 0.18), min(1.0, u * 1.3))
            grain_rgb = (0.72, 0.50, 0.14)
            g_scale = max(0.05, 1.10 * (1.0 - max(0.0, min(1.0, (t_s - 242.0) / 10.0))))
            g_alpha = max(0.0, 1.0 - max(0.0, min(1.0, (t_s - 242.0) / 9.0)))

        blade_alpha = max(0.0, min(1.0, (t_s - 90.0) / 6.0)) * (1.0 - max(0.0, min(1.0, (t_s - 257.0) / 10.0)))
        blade_rgb_sock.default_value = (*blade_rgb, 1.0)
        blade_rgb_sock.keyframe_insert(data_path="default_value", frame=fnum)
        blade_alpha_sock.default_value = blade_alpha
        blade_alpha_sock.keyframe_insert(data_path="default_value", frame=fnum)

        grain_rgb_sock.default_value = (*grain_rgb, 1.0)
        grain_rgb_sock.keyframe_insert(data_path="default_value", frame=fnum)
        grain_alpha_sock.default_value = g_alpha * blade_alpha
        grain_alpha_sock.keyframe_insert(data_path="default_value", frame=fnum)

        for pivot, pg_obj, ph in rice_pivots:
            pivot.scale = (sxy, sxy, max(0.02, sz))
            pivot.rotation_euler = (
                math.radians(3.4 * math.sin(t_s * 0.72 + ph)),
                math.radians(4.2 * math.cos(t_s * 0.64 + ph)),
                0.0,
            )
            pivot.keyframe_insert(data_path="scale", frame=fnum)
            pivot.keyframe_insert(data_path="rotation_euler", frame=fnum)
            pg_obj.scale = (g_scale, g_scale, g_scale)
            pg_obj.keyframe_insert(data_path="scale", frame=fnum)

    for obj in rice_meshes:
        _set_hide_render_keyframes(obj, [(1, True), (f_in, False), (f_out, True)])


def _build_hemonto_harvest_fx(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    fps: int,
    total_frames: int,
) -> None:
    """Hemonto golden-hour sun orb, diagonal amber sunbeams & warm pierced lanterns (~2:58..4:04)."""
    sun_mat, sun_fade = _make_blended_fade_material(
        "StageHemontoSun", rgb=(1.0, 0.50, 0.08), emit_rgb=(1.0, 0.50, 0.08), emit_strength=3.6, max_alpha=0.95
    )
    bm_s = bmesh.new()
    bmesh.ops.create_uvsphere(bm_s, u_segments=20, v_segments=12, radius=1.55)
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    sun_orb = shodoritu_common._new_mesh_obj(col, "StageHemontoSunsetOrb", bm_s, [sun_mat], smooth=True)
    sun_orb.visible_shadow = False

    beam_mat, beam_fade = _make_feathered_beam_material(
        "StageHemontoBeams", rgb=(1.0, 0.58, 0.14), emit_strength=1.5, max_alpha=0.16
    )
    bm_b = bmesh.new()
    for bx, by, bz in ((-2.2, 2.5, 2.6), (0.0, 2.8, 2.7), (1.8, 2.9, 2.6)):
        bmesh.ops.create_cone(
            bm_b, cap_ends=False, cap_tris=False, segments=20, radius1=1.45, radius2=0.65, depth=8.6,
            matrix=Matrix.Translation((bx, by, bz)) @ Euler((math.radians(54.0), math.radians(-34.0), 0.0)).to_matrix().to_4x4(),
        )
    bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
    beam_obj = shodoritu_common._new_mesh_obj(col, "StageHemontoSunbeams", bm_b, [beam_mat], smooth=True)
    beam_obj.visible_shadow = False

    lantern_objs, l_shell_fade, l_core_fade = _place_pierced_lanterns(
        col,
        "StageHemontoLantern",
        [(-3.20, 2.55), (3.20, 2.55), (-4.25, -0.50), (4.25, -0.50)],
        shell_rgb=(0.56, 0.26, 0.10),
        core_rgb=(1.0, 0.62, 0.18),
        emit_strength=7.2,
        scale=1.55,
    )

    f_in = max(1, common.sec_to_frame(182.0, fps))
    f_out = min(total_frames, common.sec_to_frame(244.5, fps))
    f_out_sun = min(total_frames, common.sec_to_frame(240.5, fps))
    for fnum in _sample_frames_for_window(fps, total_frames, 182.0, 245.0, step_s=1.0):
        t_s = TOTAL_DUR_S * ((fnum - 1) / float(max(1, total_frames - 1)))
        w = _window_fade(t_s, 182.5, 192.0, 234.0, 244.0)
        w_sun = _window_fade(t_s, 182.5, 192.0, 230.0, 240.0)
        sun_fade.default_value = w_sun
        sun_fade.keyframe_insert(data_path="default_value", frame=fnum)
        beam_fade.default_value = w
        beam_fade.keyframe_insert(data_path="default_value", frame=fnum)
        l_shell_fade.default_value = w
        l_shell_fade.keyframe_insert(data_path="default_value", frame=fnum)
        l_core_fade.default_value = w
        l_core_fade.keyframe_insert(data_path="default_value", frame=fnum)
        sun_orb.location = (-13.0, 35.0, -2.0 + 7.1 * w_sun)
        sun_orb.keyframe_insert(data_path="location", frame=fnum)

    _set_hide_render_keyframes(sun_orb, [(1, True), (f_in, False), (f_out_sun, True)])
    for obj in [beam_obj] + lantern_objs:
        _set_hide_render_keyframes(obj, [(1, True), (f_in, False), (f_out, True)])


def _build_sheet_winter_mist_fx(col: bpy.types.Collection, fps: int, total_frames: int) -> None:
    """Sheet silver winter moon, drifting translucent mist sheets, frosted lanterns & dew motes (~3:58..5:04)."""
    moon_mat, moon_fade = _make_blended_fade_material(
        "StageSheetMoon", rgb=(0.82, 0.92, 1.0), emit_rgb=(0.82, 0.92, 1.0), emit_strength=3.4, max_alpha=0.95
    )
    bm_m = bmesh.new()
    bmesh.ops.create_uvsphere(bm_m, u_segments=20, v_segments=12, radius=1.15)
    bmesh.ops.recalc_face_normals(bm_m, faces=bm_m.faces)
    moon_obj = shodoritu_common._new_mesh_obj(col, "StageSheetWinterMoon", bm_m, [moon_mat], smooth=True)
    moon_obj.visible_shadow = False

    mist_mat, mist_fade = _make_feathered_mist_material(
        "StageSheetMist", rgb=(0.82, 0.92, 1.0), emit_strength=1.40, max_alpha=0.58, noise_scale=2.4
    )
    mist_objs: list[tuple[bpy.types.Object, tuple[float, float, float], float]] = []
    for idx, (lx, ly, lz, w_m, h_m, dx) in enumerate((
        (0.0, 5.2, 0.30, 14.0, 2.0, 0.8),
        (0.4, 8.2, 0.60, 19.0, 2.6, -0.9),
        (-0.4, 12.5, 1.00, 25.0, 3.2, 0.9),
        (-8.6, 2.0, 0.40, 11.0, 2.1, 0.6),
    )):
        bm_p = bmesh.new()
        uv_l = bm_p.loops.layers.uv.new("UVMap")
        v0 = bm_p.verts.new((-w_m * 0.5, 0.0, -h_m * 0.5))
        v1 = bm_p.verts.new((w_m * 0.5, 0.0, -h_m * 0.5))
        v2 = bm_p.verts.new((w_m * 0.5, 0.0, h_m * 0.5))
        v3 = bm_p.verts.new((-w_m * 0.5, 0.0, h_m * 0.5))
        f = bm_p.faces.new((v0, v1, v2, v3))
        for loop, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            loop[uv_l].uv = uv
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
        mo = shodoritu_common._new_mesh_obj(col, f"StageSheetMist_{idx}", bm_p, [mist_mat], smooth=True)
        if idx == 3:
            mo.rotation_euler = (0.0, 0.0, math.radians(72.0))
        mo.visible_shadow = False
        mist_objs.append((mo, (lx, ly, lz), dx))

    # Pierced/frosted stone lanterns seated flush at z=STAGE_TOP_Z=0.09
    lantern_objs, stone_fade, core_fade = _place_pierced_lanterns(
        col,
        "StageSheetLantern",
        [(-3.20, 2.55), (3.20, 2.55), (-4.25, -0.50), (4.25, -0.50)],
        shell_rgb=(0.36, 0.44, 0.56),
        core_rgb=(1.0, 0.74, 0.32),
        emit_strength=7.5,
        scale=1.55,
    )

    # Shimmering frost-dew motes consolidated in 2 drifting clusters
    mote_mat, mote_fade = _make_blended_fade_material(
        "StageSheetDewMotes", rgb=(0.24, 0.78, 1.0), emit_rgb=(0.24, 0.78, 1.0), emit_strength=2.8, max_alpha=0.88
    )
    rng = random.Random(2505)
    bm_dm = bmesh.new()
    for _ in range(48):
        mx = rng.uniform(-2.6, 2.6)
        my = rng.uniform(-1.5, 2.2)
        mz = rng.uniform(0.35, 1.85)
        bmesh.ops.create_icosphere(bm_dm, subdivisions=1, radius=rng.uniform(0.016, 0.028), matrix=Matrix.Translation((mx, my, mz)))
    bmesh.ops.recalc_face_normals(bm_dm, faces=bm_dm.faces)
    dm_obj = shodoritu_common._new_mesh_obj(col, "StageSheetFrostDewMotes", bm_dm, [mote_mat], smooth=True)
    dm_obj.visible_shadow = False

    f_in = max(1, common.sec_to_frame(240.0, fps))
    f_out = min(total_frames, common.sec_to_frame(304.0, fps))
    f_in_moon = max(1, common.sec_to_frame(243.0, fps))
    f_out_moon = min(total_frames, common.sec_to_frame(297.5, fps))
    for fnum in _sample_frames_for_window(fps, total_frames, 240.0, 304.0, step_s=1.0):
        t_s = TOTAL_DUR_S * ((fnum - 1) / float(max(1, total_frames - 1)))
        w = _window_fade(t_s, 240.5, 250.0, 293.0, 303.5)
        w_moon = _window_fade(t_s, 243.0, 252.0, 288.0, 297.0)
        moon_fade.default_value = w_moon
        moon_fade.keyframe_insert(data_path="default_value", frame=fnum)
        mist_fade.default_value = w
        mist_fade.keyframe_insert(data_path="default_value", frame=fnum)
        stone_fade.default_value = w
        stone_fade.keyframe_insert(data_path="default_value", frame=fnum)
        core_fade.default_value = w
        core_fade.keyframe_insert(data_path="default_value", frame=fnum)
        mote_fade.default_value = w
        mote_fade.keyframe_insert(data_path="default_value", frame=fnum)

        moon_obj.location = (-0.2, 34.0, -1.8 + 6.8 * w_moon)
        moon_obj.keyframe_insert(data_path="location", frame=fnum)
        dm_obj.location = (0.14 * math.sin(t_s * 0.6), 0.08 * math.cos(t_s * 0.5), 0.12 * math.sin(t_s * 0.8))
        dm_obj.keyframe_insert(data_path="location", frame=fnum)

        for mo, loc0, dx in mist_objs:
            mo.location = (loc0[0] + dx * math.sin(t_s * 0.25), loc0[1], loc0[2])
            mo.keyframe_insert(data_path="location", frame=fnum)

    _set_hide_render_keyframes(moon_obj, [(1, True), (f_in_moon, False), (f_out_moon, True)])
    for obj in [dm_obj] + lantern_objs + [m[0] for m in mist_objs]:
        _set_hide_render_keyframes(obj, [(1, True), (f_in, False), (f_out, True)])


def _load_glb_mesh_template(
    glb_path: Path,
    template_name: str,
    material_map: dict[str, bpy.types.Material],
) -> bpy.types.Mesh:
    """Import a single-mesh GLB once, map its material slots, and return its Mesh datablock."""
    if not glb_path.exists():
        raise FileNotFoundError(f"GLB template not found: {glb_path}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No MESH object found in {glb_path}")
    mesh_data = meshes[0].data
    mesh_data.name = template_name
    for idx, mat in enumerate(mesh_data.materials):
        orig = mat.name if mat else ""
        orig_l = orig.lower()
        matched: bpy.types.Material | None = material_map.get(orig)
        if matched is None:
            for k, m in material_map.items():
                if k.lower() in orig_l:
                    matched = m
                    break
        if matched is not None:
            mesh_data.materials[idx] = matched
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)
    return mesh_data


def _add_curved_petal_to_bmesh(
    bm: bmesh.types.BMesh,
    center: Vector,
    rot_m: Matrix,
    length: float = 0.085,
    width: float = 0.048,
    mat_idx: int = 0,
) -> None:
    """Create a crisp cupped 6-vert diamond/claw flower petal (never an icosphere ball!)."""
    pts_local = [
        Vector((-0.45 * length, 0.0, 0.0)),                   # stem claw
        Vector((-0.05 * length, 0.50 * width, 0.008)),        # left waist
        Vector((0.25 * length, 0.42 * width, 0.012)),         # left shoulder
        Vector((0.55 * length, 0.0, -0.006)),                 # cupped tip
        Vector((0.25 * length, -0.42 * width, 0.012)),        # right shoulder
        Vector((-0.05 * length, -0.50 * width, 0.008)),       # right waist
    ]
    verts = [bm.verts.new(center + (rot_m @ p)) for p in pts_local]
    f = bm.faces.new(verts)
    f.material_index = mat_idx


def _smoothstep01(x: float) -> float:
    u = max(0.0, min(1.0, x))
    return u * u * (3.0 - 2.0 * u)


def _build_boshonto_bloom_fx(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    fps: int,
    total_frames: int,
) -> None:
    """Boshonto sunrise, permanent column-anchored Krishnachura boughs & staggered 3D sprig/blossom bloom."""
    sun_mat, sun_fade = _make_blended_fade_material(
        "StageBoshontoSunrise", rgb=(1.0, 0.62, 0.30), emit_rgb=(1.0, 0.62, 0.30), emit_strength=4.5, max_alpha=0.95
    )
    bm_su = bmesh.new()
    bmesh.ops.create_uvsphere(bm_su, u_segments=20, v_segments=12, radius=1.75)
    bmesh.ops.recalc_face_normals(bm_su, faces=bm_su.faces)
    sun_obj = shodoritu_common._new_mesh_obj(col, "StageBoshontoSunriseOrb", bm_su, [sun_mat], smooth=True)
    sun_obj.visible_shadow = False

    beam_mat, beam_fade = _make_feathered_beam_material(
        "StageBoshontoBeams", rgb=(1.0, 0.68, 0.36), emit_strength=1.6, max_alpha=0.16
    )
    bm_bm = bmesh.new()
    for bx, by, bz in ((-1.8, 2.0, 2.3), (0.2, 2.2, 2.4), (2.1, 2.0, 2.25)):
        bmesh.ops.create_cone(
            bm_bm, cap_ends=False, cap_tris=False, segments=20, radius1=1.35, radius2=0.65, depth=6.6,
            matrix=Matrix.Translation((bx, by, bz)) @ Euler((math.radians(55.0), math.radians(15.0), math.radians(-14.0))).to_matrix().to_4x4(),
        )
    bmesh.ops.recalc_face_normals(bm_bm, faces=bm_bm.faces)
    beam_obj = shodoritu_common._new_mesh_obj(col, "StageBoshontoSunbeams", bm_bm, [beam_mat], smooth=True)
    beam_obj.visible_shadow = False

    # Procedural botanical materials
    bark_mat = shodoritu_common._make_procedural_terracotta("StageKrishnachuraBark", (0.11, 0.055, 0.032), rough_base=0.82)
    leaf_mat = shodoritu_common._make_procedural_terracotta("StageKrishnachuraLeaf", (0.055, 0.27, 0.032), rough_base=0.46)
    gold_mat = shodoritu_common._make_procedural_terracotta("StageKrishnachuraGold", (0.96, 0.44, 0.025), rough_base=0.38)
    crimson_mat = bpy.data.materials.new("StageKrishnachuraPetalCrimson")
    crimson_mat.use_nodes = True
    nt_c = crimson_mat.node_tree
    nt_c.nodes.clear()
    out_c = nt_c.nodes.new("ShaderNodeOutputMaterial")
    bsdf_c = nt_c.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_c.inputs["Roughness"].default_value = 0.40
    bsdf_c.inputs["Subsurface Weight"].default_value = 0.24
    tc_c = nt_c.nodes.new("ShaderNodeTexCoord")
    ns_c = nt_c.nodes.new("ShaderNodeTexNoise")
    ns_c.inputs["Scale"].default_value = 6.5
    ns_c.inputs["Detail"].default_value = 4.0
    cr_c = nt_c.nodes.new("ShaderNodeValToRGB")
    cr_c.color_ramp.elements[0].position = 0.30
    cr_c.color_ramp.elements[0].color = (0.56, 0.012, 0.008, 1.0)
    cr_c.color_ramp.elements[1].position = 0.72
    cr_c.color_ramp.elements[1].color = (0.88, 0.068, 0.008, 1.0)
    nt_c.links.new(tc_c.outputs["Object"], ns_c.inputs["Vector"])
    nt_c.links.new(ns_c.outputs["Fac"], cr_c.inputs["Fac"])
    nt_c.links.new(cr_c.outputs["Color"], bsdf_c.inputs["Base Color"])
    nt_c.links.new(bsdf_c.outputs["BSDF"], out_c.inputs["Surface"])

    for mat_sub, sub_w in ((leaf_mat, 0.16), (gold_mat, 0.22)):
        bs = next((n for n in mat_sub.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is not None:
            bs.inputs["Subsurface Weight"].default_value = sub_w

    # 1) Permanent column-anchored climbing boughs & upper arch spandrel limbs (visible 0:00 -> 6:00!)
    # Column centers match bengal_pavilion.glb: (-4.72, 3.12), (-2.78, 3.12), (2.78, 3.12), (4.72, 3.12),
    # (-4.72, 0.72), (-4.72, -1.68), (4.72, 0.72), (4.72, -1.68)
    z0 = shodoritu_common.STAGE_TOP_Z
    col_limbs: list[tuple[tuple[float, float], tuple[float, float], list[list[Vector]]]] = [
        # (column_xy, base_wrap_dir_xy, [canopy_limb_polylines routed cleanly along courtyard-side spandrels])
        ((-4.72, 3.12), (-0.18, -0.15), [
            [Vector((-4.72, 3.12, 3.16)), Vector((-4.22, 2.88, 3.74)), Vector((-3.55, 2.86, 4.10)), Vector((-2.92, 2.90, 3.90))],
            [Vector((-4.72, 3.12, 3.16)), Vector((-4.52, 2.52, 3.68)), Vector((-4.48, 1.85, 4.02)), Vector((-4.48, 1.20, 3.90))],
        ]),
        ((-2.78, 3.12), (-0.17, -0.15), [
            [Vector((-2.78, 3.12, 3.22)), Vector((-2.32, 2.88, 3.92)), Vector((-1.62, 2.85, 4.34)), Vector((-0.88, 2.88, 4.44))],
            [Vector((-2.78, 3.12, 3.22)), Vector((-3.15, 2.86, 3.85)), Vector((-3.72, 2.85, 4.10))],
        ]),
        ((2.78, 3.12), (0.17, -0.15), [
            [Vector((2.78, 3.12, 3.22)), Vector((2.32, 2.88, 3.92)), Vector((1.62, 2.85, 4.34)), Vector((0.88, 2.88, 4.44))],
            [Vector((2.78, 3.12, 3.22)), Vector((3.15, 2.86, 3.85)), Vector((3.72, 2.85, 4.10))],
        ]),
        ((4.72, 3.12), (0.18, -0.15), [
            [Vector((4.72, 3.12, 3.16)), Vector((4.22, 2.88, 3.74)), Vector((3.55, 2.86, 4.10)), Vector((2.92, 2.90, 3.90))],
            [Vector((4.72, 3.12, 3.16)), Vector((4.52, 2.52, 3.68)), Vector((4.48, 1.85, 4.02)), Vector((4.48, 1.20, 3.90))],
        ]),
        ((-4.72, 0.72), (-0.21, 0.06), [
            [Vector((-4.72, 0.72, 3.16)), Vector((-4.50, 0.12, 3.68)), Vector((-4.46, -0.52, 4.02)), Vector((-4.46, -1.12, 3.88))],
        ]),
        ((-4.72, -1.68), (-0.21, -0.06), [
            [Vector((-4.72, -1.68, 3.16)), Vector((-4.46, -1.25, 3.68)), Vector((-4.15, -0.82, 3.96))],
        ]),
        ((4.72, 0.72), (0.21, 0.06), [
            [Vector((4.72, 0.72, 3.16)), Vector((4.50, 0.12, 3.68)), Vector((4.46, -0.52, 4.02)), Vector((4.46, -1.12, 3.88))],
        ]),
        ((4.72, -1.68), (0.21, -0.06), [
            [Vector((4.72, -1.68, 3.16)), Vector((4.46, -1.25, 3.68)), Vector((4.15, -0.82, 3.96))],
        ]),
    ]

    bm_bk = bmesh.new()
    rng = random.Random(6318)
    # List of (anchor_pos, tangent_dir, u_progression, phase_offset)
    node_anchors: list[tuple[Vector, Vector, float, float]] = []

    for (cx, cy), (ox, oy), limbs in col_limbs:
        # Climbing vine trunk anchored flush on terrace z=0.09 spiraling smoothly up column shaft to capital
        base_angle = math.atan2(oy, ox)
        n_trunk_steps = 10
        trunk_pts: list[Vector] = []
        for k in range(n_trunk_steps + 1):
            tk = k / float(n_trunk_steps)
            ang = base_angle + 1.85 * tk * (1.0 if cx < 0.0 else -1.0)
            r_wrap = 0.215 - 0.045 * tk
            pz = z0 + (3.16 - z0) * tk
            trunk_pts.append(Vector((cx + r_wrap * math.cos(ang), cy + r_wrap * math.sin(ang), pz)))
        for k in range(n_trunk_steps):
            r0 = 0.048 * (1.0 - 0.22 * (k / float(n_trunk_steps)))
            r1 = 0.048 * (1.0 - 0.22 * ((k + 1) / float(n_trunk_steps)))
            shodoritu_common._add_cylinder_between(bm_bk, trunk_pts[k], trunk_pts[k + 1], r0, r1, n_sides=7)

        # Arch spandrel limbs & sub-twigs carrying staggered botanical attachment nodes (u: 0 -> 1)
        for limb in limbs:
            # Connect smoothly from top of climbing trunk
            full_limb = [trunk_pts[-1]] + limb[1:]
            n_seg = len(full_limb) - 1
            for i in range(n_seg):
                u0 = i / float(n_seg)
                u1 = (i + 1) / float(n_seg)
                r0 = 0.052 * (0.74 ** i)
                r1 = 0.052 * (0.74 ** (i + 1))
                p0, p1 = full_limb[i], full_limb[i + 1]
                shodoritu_common._add_cylinder_between(bm_bk, p0, p1, r0, r1, n_sides=7)

                # Attach 5 staggered botanical nodes along each limb segment
                seg_dir = (p1 - p0).normalized()
                for sub_i in range(5):
                    frac = (sub_i + 0.35 + rng.uniform(-0.18, 0.18)) / 5.0
                    frac = max(0.05, min(0.95, frac))
                    u_prog = max(0.0, min(1.0, u0 + (u1 - u0) * frac))
                    pt = p0.lerp(p1, frac)
                    # Add short woody lateral twig stub
                    side_v = Vector((-seg_dir.y, seg_dir.x, 0.0))
                    if side_v.length < 1e-4:
                        side_v = Vector((0.0, 1.0, 0.0))
                    side_v.normalize()
                    sign = 1.0 if ((sub_i % 2 == 0) ^ (cx > 0.0)) else -1.0
                    inward_bias = Vector((-0.28 * (1.0 if cx > 0.0 else -1.0) if abs(cx) > 4.0 else 0.0, -0.35 if cy > 2.4 else 0.0, 0.0))
                    out_dir = (
                        seg_dir * rng.uniform(0.55, 0.90)
                        + side_v * (sign * rng.uniform(0.28, 0.62))
                        + inward_bias
                        + Vector((0.0, 0.0, rng.uniform(-0.32, 0.22)))
                    ).normalized()
                    twig_end = pt + out_dir * rng.uniform(0.10, 0.18)
                    shodoritu_common._add_cylinder_between(bm_bk, pt, twig_end, 0.015, 0.008, n_sides=5)
                    node_anchors.append((twig_end, out_dir, u_prog, rng.uniform(0.0, 6.28)))

    bmesh.ops.recalc_face_normals(bm_bk, faces=bm_bk.faces)
    # Permanent anchored boughs (NEVER scaled or hidden!)
    shodoritu_common._new_mesh_obj(col, "StageKrishnachuraBoughs", bm_bk, [bark_mat], smooth=True)

    # 2) Import modular forma .glb templates ONCE & share mesh datablocks across all ~60 nodes
    sprig_glb = shodoritu_common.FORMA_OUT_DIR / "krishnachura_sprig.glb"
    blossom_glb = shodoritu_common.FORMA_OUT_DIR / "krishnachura_blossom.glb"
    sprig_mesh = _load_glb_mesh_template(
        sprig_glb,
        "KrishnachuraSprigSharedMesh",
        {"KrishnachuraStem": bark_mat, "KrishnachuraLeaf": leaf_mat},
    )
    blossom_mesh = _load_glb_mesh_template(
        blossom_glb,
        "KrishnachuraBlossomSharedMesh",
        {
            "KrishnachuraStem": bark_mat,
            "KrishnachuraPetalCrimson": crimson_mat,
            "KrishnachuraPetalGold": gold_mat,
        },
    )

    sprig_nodes: list[tuple[bpy.types.Object, Euler, float, float, float]] = []
    blossom_nodes: list[tuple[bpy.types.Object, Euler, float, float, float]] = []
    for idx, (anc_pt, out_dir, u_prog, ph) in enumerate(node_anchors):
        # Align local +X of .glb sprig/blossom along outward branch direction
        quat_x = out_dir.to_track_quat("X", "Z")
        base_euler = (quat_x.to_matrix().to_4x4() @ Matrix.Rotation(rng.uniform(-0.35, 0.35), 4, "X")).to_euler()
        s_scale_max = rng.uniform(0.88, 1.12)
        u_jitter = max(0.0, min(1.0, u_prog + rng.uniform(-0.08, 0.08)))

        sp_obj = bpy.data.objects.new(f"StageKrishnachuraSprig_{idx}", sprig_mesh)
        sp_obj.location = anc_pt
        sp_obj.rotation_euler = base_euler
        sp_obj.scale = (0.38 * s_scale_max, 0.38 * s_scale_max, 0.38 * s_scale_max)
        col.objects.link(sp_obj)
        sprig_nodes.append((sp_obj, base_euler, u_jitter, s_scale_max, ph))

        # Slightly upward-cupped orientation for 5-petal star blossom corymbs
        bl_dir = (out_dir * 0.78 + Vector((0.0, 0.0, 0.42))).normalized()
        bl_euler = (bl_dir.to_track_quat("X", "Z").to_matrix().to_4x4() @ Matrix.Rotation(rng.uniform(-0.45, 0.45), 4, "X")).to_euler()
        b_scale_max = rng.uniform(1.06, 1.38)
        bl_obj = bpy.data.objects.new(f"StageKrishnachuraBlossom_{idx}", blossom_mesh)
        bl_obj.location = anc_pt + out_dir * 0.04
        bl_obj.rotation_euler = bl_euler
        bl_obj.scale = (0.001, 0.001, 0.001)
        col.objects.link(bl_obj)
        blossom_nodes.append((bl_obj, bl_euler, u_jitter, b_scale_max, ph))

    # 3) Swirling crisp thin angled petals (zero icosphere marbles!)
    petal_mat, petal_fade = _make_blended_fade_material(
        "StageBoshontoPetals", rgb=(0.90, 0.10, 0.025), emit_rgb=(0.95, 0.22, 0.04), emit_strength=0.38, max_alpha=0.92
    )
    petal_gold_mat, petal_gold_fade = _make_blended_fade_material(
        "StageBoshontoPetalsGold", rgb=(0.96, 0.48, 0.03), emit_rgb=(0.98, 0.56, 0.08), emit_strength=0.40, max_alpha=0.92
    )
    bm_pt = bmesh.new()
    for p_i in range(95):
        px = rng.uniform(-4.1, 3.7)
        py = rng.uniform(-1.5, 2.8)
        pz = rng.uniform(0.45, 3.55)
        rot_m = Matrix.Rotation(rng.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rng.uniform(-0.85, 0.85), 3, "X") @ Matrix.Rotation(rng.uniform(-0.6, 0.6), 3, "Y")
        _add_curved_petal_to_bmesh(
            bm_pt,
            Vector((px, py, pz)),
            rot_m,
            length=rng.uniform(0.068, 0.105),
            width=rng.uniform(0.038, 0.058),
            mat_idx=1 if (p_i % 5 == 0) else 0,
        )
    bmesh.ops.recalc_face_normals(bm_pt, faces=bm_pt.faces)
    pt_obj = shodoritu_common._new_mesh_obj(col, "StageBoshontoPetals", bm_pt, [petal_mat, petal_gold_mat], smooth=True)
    pt_obj.visible_shadow = False

    # 4) Keyframe staggered uniform 3D growth/shedding cleanly across full 0..360.124s cycle
    # Dense 1s sampling in winter-shed/spring-bloom windows (238..252s & 290..360.124s) + sparse 8s checks in 0..238s
    sample_fs = set([1, total_frames])
    for ts in range(0, 238, 8):
        sample_fs.add(max(1, min(total_frames, common.sec_to_frame(float(ts), fps))))
    for ts in range(238, 255):
        sample_fs.add(max(1, min(total_frames, common.sec_to_frame(float(ts), fps))))
    for ts in range(256, 290, 6):
        sample_fs.add(max(1, min(total_frames, common.sec_to_frame(float(ts), fps))))
    for ts in range(290, 362):
        sample_fs.add(max(1, min(total_frames, common.sec_to_frame(float(ts), fps))))

    for fnum in sorted(sample_fs):
        t_s = TOTAL_DUR_S * ((fnum - 1) / float(max(1, total_frames - 1)))

        # Leaf sprig uniform 3D scale profile (exact 0:00 == 6:00 at ~0.38!)
        for sp_obj, base_e, u_eff, s_max, ph in sprig_nodes:
            if t_s < 238.0:
                s_leaf = 0.38 * s_max
            elif t_s < 252.0:
                # Thin out smoothly into bare winter branches for Sheet
                s_leaf = (0.38 * (1.0 - _smoothstep01((t_s - 238.0) / 13.0))) * s_max
            elif t_s < 290.0:
                s_leaf = 0.0
            elif t_s < 342.0:
                # Progressive outward sprout from columns (u=0 -> u=1) in 4:51..5:10
                t_start = 291.0 + 11.0 * u_eff
                s_leaf = _smoothstep01((t_s - t_start) / 8.5) * s_max
            else:
                # Ease back from lush 1.0 -> exact 0:00 summer vine scale 0.38 at 360.124s
                t_ease_start = 344.0 + 3.0 * (1.0 - u_eff)
                u_back = _smoothstep01((t_s - t_ease_start) / (TOTAL_DUR_S - t_ease_start))
                s_leaf = (1.0 - 0.62 * u_back) * s_max

            s_clamped = max(0.001, s_leaf)
            sp_obj.scale = (s_clamped, s_clamped, s_clamped)
            sp_obj.keyframe_insert(data_path="scale", frame=fnum)

            # Periodic gentle breeze sway (zero delta at t=0 and t=360.124s)
            cyc = 2.0 * math.pi * (t_s / TOTAL_DUR_S)
            sway_p = math.radians(2.8 * math.sin(14.0 * cyc + ph))
            sway_y = math.radians(2.4 * math.cos(11.0 * cyc + ph))
            sp_obj.rotation_euler = (base_e.x + sway_p, base_e.y, base_e.z + sway_y)
            sp_obj.keyframe_insert(data_path="rotation_euler", frame=fnum)

        # Star blossom uniform 3D scale profile (5:00..5:59, zero at 0:00 & 6:00)
        if fnum == 1 or t_s >= 298.0:
            for bl_obj, bl_e, u_eff, b_max, ph in blossom_nodes:
                if t_s < 298.0:
                    s_bl = 0.0
                elif t_s < 340.0:
                    t_b0 = 300.0 + 12.0 * u_eff
                    s_bl = _smoothstep01((t_s - t_b0) / 10.0) * b_max
                else:
                    t_bs = 342.0 + 7.5 * (1.0 - u_eff)
                    s_bl = (1.0 - _smoothstep01((t_s - t_bs) / 9.5)) * b_max
                sc_b = max(0.001, s_bl)
                bl_obj.scale = (sc_b, sc_b, sc_b)
                bl_obj.keyframe_insert(data_path="scale", frame=fnum)

                cyc = 2.0 * math.pi * (t_s / TOTAL_DUR_S)
                bl_obj.rotation_euler = (
                    bl_e.x + math.radians(2.2 * math.sin(14.0 * cyc + ph)),
                    bl_e.y,
                    bl_e.z + math.radians(2.0 * math.cos(11.0 * cyc + ph)),
                )
                bl_obj.keyframe_insert(data_path="rotation_euler", frame=fnum)

    # Sunrise orb, sunbeams & swirling petals in Boshonto window (298..359s)
    f_in_sun = max(1, common.sec_to_frame(302.0, fps))
    f_out_sun = min(total_frames, common.sec_to_frame(357.5, fps))
    f_in_fx = max(1, common.sec_to_frame(298.0, fps))
    f_out_fx = min(total_frames, common.sec_to_frame(358.5, fps))
    for fnum in _sample_frames_for_window(fps, total_frames, 298.0, 359.5, step_s=1.0):
        t_s = TOTAL_DUR_S * ((fnum - 1) / float(max(1, total_frames - 1)))
        w = _window_fade(t_s, 299.0, 311.0, 347.0, 358.0)
        w_sun = _window_fade(t_s, 302.0, 312.0, 346.0, 357.0)
        w_petal = _window_fade(t_s, 305.0, 318.0, 349.0, 358.0)
        sun_fade.default_value = w_sun
        sun_fade.keyframe_insert(data_path="default_value", frame=fnum)
        beam_fade.default_value = w
        beam_fade.keyframe_insert(data_path="default_value", frame=fnum)
        petal_fade.default_value = w_petal
        petal_fade.keyframe_insert(data_path="default_value", frame=fnum)
        petal_gold_fade.default_value = w_petal
        petal_gold_fade.keyframe_insert(data_path="default_value", frame=fnum)

        sun_obj.location = (0.4, 34.0, -2.0 + 6.4 * w_sun)
        sun_obj.keyframe_insert(data_path="location", frame=fnum)
        pt_obj.location = (0.55 * math.sin(t_s * 0.85), 0.30 * math.cos(t_s * 0.65), -0.30 * math.sin(t_s * 0.55))
        pt_obj.keyframe_insert(data_path="location", frame=fnum)

    # Visibility windows: sprigs hidden only in bare Sheet (252..290s); blossoms hidden outside 299..359.5s
    f_sheet_off = max(1, common.sec_to_frame(251.5, fps))
    f_sprout_on = max(1, common.sec_to_frame(290.5, fps))
    for sp_obj, _, _, _, _ in sprig_nodes:
        _set_hide_render_keyframes(sp_obj, [(1, False), (f_sheet_off, True), (f_sprout_on, False)])

    f_bl_on = max(1, common.sec_to_frame(299.5, fps))
    f_bl_off = min(total_frames, common.sec_to_frame(359.5, fps))
    for bl_obj, _, _, _, _ in blossom_nodes:
        _set_hide_render_keyframes(bl_obj, [(1, True), (f_bl_on, False), (f_bl_off, True)])

    _set_hide_render_keyframes(sun_obj, [(1, True), (f_in_sun, False), (f_out_sun, True)])
    for obj in (beam_obj, pt_obj):
        _set_hide_render_keyframes(obj, [(1, True), (f_in_fx, False), (f_out_fx, True)])


def build_scene(
    *,
    fps: int = 1,
    width: int = 1280,
    height: int = 720,
    samples: int = 12,
) -> dict[str, Any]:
    """Assemble the complete continuous 6-minute (360.124s) Shodoritu stage."""
    pal = shodoritu_common.get_season_palette(
        "grishmo",
        start_s=0.0,
        dur_s=TOTAL_DUR_S,
        exposure=-0.30,
        terracotta_tint=(0.40, 0.11, 0.045),
    )
    rig = shodoritu_common.build_bengal_pavilion_base(
        pal,
        timeline=shodoritu_common.slice_score_timeline(start_s=0.0, dur_s=TOTAL_DUR_S, fps=fps),
        start_s=0.0,
        dur_s=TOTAL_DUR_S,
        fps=fps,
        width=width,
        height=height,
        samples=samples,
    )
    col = rig["collection"]
    mats = rig["mats"]
    total_frames = int(rig["total_frames"])

    # Continuous Stage Ensembles (seated flush on z=0.09, wide spacing, clear river vista)
    shodoritu_common.place_sitar((-2.62, -0.78), rot_z=30.0, scale=1.02,
                                 timeline=shodoritu_common.slice_score_timeline(start_s=0.0, dur_s=TOTAL_DUR_S, track_ids={"sitar"}, fps=fps),
                                 mats=mats, include_ektara=False)
    shodoritu_common.place_viol((-1.10, -1.25), rot_z=14.0, mode="duo", scale=1.04,
                                timeline=shodoritu_common.slice_score_timeline(start_s=0.0, dur_s=TOTAL_DUR_S, track_ids={"cello", "viola", "violin", "slow_strings", "string_ensemble", "tremolo_strings"}, fps=fps),
                                mats=mats)
    shodoritu_common.build_ektara((-0.15, -1.45), rot_z=6.0, scale=1.05,
                                  timeline=shodoritu_common.slice_score_timeline(start_s=0.0, dur_s=TOTAL_DUR_S, track_ids={"ektara"}, fps=fps),
                                  mats=mats)
    shodoritu_common.build_dotara((0.68, -1.35), rot_z=-8.0, scale=1.05,
                                  timeline=shodoritu_common.slice_score_timeline(start_s=0.0, dur_s=TOTAL_DUR_S, track_ids={"dotara"}, fps=fps),
                                  mats=mats)
    shodoritu_common.build_flute((0.25, -0.50), rot_z=-4.0, scale=1.05,
                                 timeline=shodoritu_common.slice_score_timeline(start_s=0.0, dur_s=TOTAL_DUR_S, track_ids={"bansuri", "flute"}, fps=fps),
                                 mats=mats, style="bansuri")
    shodoritu_common.build_celesta((1.88, -0.85), rot_z=-20.0, scale=1.0,
                                   timeline=shodoritu_common.slice_score_timeline(start_s=0.0, dur_s=TOTAL_DUR_S, track_ids={"celesta"}, fps=fps),
                                   mats=mats)
    shodoritu_common.place_harp((2.85, 0.45), rot_z=-34.0, scale=0.96,
                                timeline=shodoritu_common.slice_score_timeline(start_s=0.0, dur_s=TOTAL_DUR_S, track_ids={"harp"}, fps=fps),
                                mats=mats)
    shodoritu_common.place_piano((-3.55, 1.15), rot_z=32.0, scale=0.76,
                                 timeline=shodoritu_common.slice_score_timeline(start_s=0.0, dur_s=TOTAL_DUR_S, track_ids={"piano"}, fps=fps),
                                 mats=mats)
    shodoritu_common.place_winds((-2.15, 2.05), rot_z=22.0, show=("clarinet", "horn", "trombone"), scale=0.88,
                                 timeline=shodoritu_common.slice_score_timeline(start_s=0.0, dur_s=TOTAL_DUR_S, track_ids={"english_horn", "french_horn", "trombone", "flute"}, fps=fps),
                                 mats=mats)

    # Bengal Palm Grove along left & far riverbanks driven continuously by storm_intensity_fn
    # At high FPS (e.g. 24fps), build palm keyframes at 5fps (0.20s resolution) then scale X to full FPS
    # to avoid Blender's O(N^2) keyframe_insert cost across 8,643 frames * ~400 palm fcurves.
    try:
        from blender_gallery import shodoritu_grishmo
        if hasattr(shodoritu_grishmo, "build_palm_grove"):
            actions_before = set(bpy.data.actions)
            palm_fps = 4 if fps > 4 else fps
            palm_frames = max(1, math.ceil(TOTAL_DUR_S * palm_fps)) if fps > 4 else total_frames
            shodoritu_grishmo.build_palm_grove(
                col,
                storm_intensity_fn=storm_intensity_fn,
                total_frames=palm_frames,
                fps=palm_fps,
                start_s=0.0,
            )
            if fps > 4 and palm_frames > 1:
                scale_x = (total_frames - 1) / float(palm_frames - 1)
                for act in bpy.data.actions:
                    if act in actions_before:
                        continue
                    for fc in act.fcurves:
                        for kp in fc.keyframe_points:
                            kp.co.x = 1.0 + (kp.co.x - 1.0) * scale_x
                            kp.handle_left.x = 1.0 + (kp.handle_left.x - 1.0) * scale_x
                            kp.handle_right.x = 1.0 + (kp.handle_right.x - 1.0) * scale_x
                        fc.update()
        else:
            print("[stage_shodoritu] WARNING: shodoritu_grishmo.build_palm_grove not yet present")
    except Exception as exc:
        print(f"[stage_shodoritu] WARNING: build_palm_grove import/call failed: {exc}")

    # Animate continuous environment, camera, and all 6 smooth seasonal effects
    _animate_environment(rig, fps, total_frames)
    _animate_seamless_camera(rig["camera"], total_frames)
    _build_grishmo_storm_fx(col, fps, total_frames)
    _build_borsha_monsoon_fx(col, fps, total_frames)
    _build_shorot_kashful_and_boat(col, mats, fps, total_frames)
    _build_rice_paddy_cycle(col, mats, fps, total_frames)
    _build_hemonto_harvest_fx(col, mats, fps, total_frames)
    _build_sheet_winter_mist_fx(col, fps, total_frames)
    _build_boshonto_bloom_fx(col, mats, fps, total_frames)

    return rig


def _mux_12min_loop(src_mp4: Path, out_12min_mp4: Path) -> Path:
    """Concatenate 2 cycles of the 6-minute video with output/shodoritu_12min_loop.wav."""
    if not LOOP_12MIN_WAV.exists():
        raise FileNotFoundError(f"12-min loop WAV not found: {LOOP_12MIN_WAV}")
    out_12min_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(src_mp4),
        "-i",
        str(src_mp4),
        "-i",
        str(LOOP_12MIN_WAV),
        "-filter_complex",
        "[0:v][1:v]concat=n=2:v=1:a=0[v]",
        "-map",
        "[v]",
        "-map",
        "2:a",
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-level",
        "4.1",
        "-crf",
        "20",
        "-preset",
        "medium",
        "-pix_fmt",
        "yuv420p",
        "-color_range",
        "tv",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        str(out_12min_mp4),
    ]
    subprocess.run(cmd, check=True)
    return out_12min_mp4


def _generate_4k_scroll_assets(tmp_dir: Path) -> tuple[Path, Path]:
    """Generate native 3840x2160 scroll PNG and synchronized 12-minute ASS script."""
    tmp_dir.mkdir(parents=True, exist_ok=True)
    scroll_png = program_scroll.generate_scroll_frame_png(
        tmp_dir / "_scroll_frame_4k.png", width=3840, height=2160
    )
    scroll_spec = program_scroll.build_shodoritu_12min_scroll_spec(
        shodoritu_common.SCORE_PATH, cycle_dur_s=TOTAL_DUR_S
    )
    scroll_ass = program_scroll.write_scroll_ass(
        scroll_spec, tmp_dir / "shodoritu_12min_scroll.ass", width=3840, height=2160
    )
    return scroll_png, scroll_ass


def _configure_4k_eevee(scene: bpy.types.Scene) -> None:
    """Tune EEVEE Next GPU shadow/SSS/volumetric passes for fast crisp 3840x2160 renders."""
    scene.eevee.shadow_resolution_scale = 0.5
    scene.eevee.shadow_step_count = 4
    scene.eevee.sss_samples = 3
    scene.eevee.use_volumetric_lights = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 1


def _run_benchmark_4k(samples: int) -> None:
    """Benchmark 5 representative 4K @ 24fps frames + composite 3840x2160 scroll check."""
    import fcntl
    import os
    import shutil

    rig = build_scene(fps=24, width=3840, height=2160, samples=samples)
    total_frames = int(rig["total_frames"])
    scene = bpy.context.scene
    _configure_4k_eevee(scene)

    bench_dir = Path("/tmp/shodoritu_bench_4k")
    if bench_dir.exists():
        shutil.rmtree(bench_dir)
    bench_dir.mkdir(parents=True, exist_ok=True)

    bench_specs = [
        ("01_storm", 42.0),
        ("02_rain", 83.0),
        ("03_boat", 150.0),
        ("04_harvest", 200.0),
        ("05_spring", 328.0),
    ]
    timings: list[tuple[str, float, float]] = []
    spring_png: Path | None = None

    lock_fd = os.open(str(shodoritu_common.RENDER_LOCK_PATH), os.O_CREAT | os.O_RDWR, 0o666)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        for tag, ts in bench_specs:
            fnum = max(1, min(total_frames, common.sec_to_frame(ts, 24)))
            dst = bench_dir / f"{tag}.png"
            t_f0 = time.time()
            scene.frame_set(fnum)
            scene.render.filepath = str(dst)
            bpy.ops.render.render(write_still=True)
            dt = time.time() - t_f0
            timings.append((tag, ts, dt))
            print(f"[benchmark-4k] {tag} (t={ts:.1f}s, frame={fnum}, samples={samples}): {dt:.2f}s")
            if tag == "05_spring":
                spring_png = dst
    finally:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)

    scroll_png, scroll_ass = _generate_4k_scroll_assets(bench_dir)
    diag_out = shodoritu_common.OUT_DIR / "diag_4k_scroll_check.png"
    diag_out.parent.mkdir(parents=True, exist_ok=True)
    ass_escaped = str(scroll_ass).replace("\\", "/").replace(":", "\\:")
    vf = f"[0:v][1:v]overlay=0:0:format=auto,setpts=PTS+328.000/TB,ass='{ass_escaped}'[vout]"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(spring_png),
            "-i",
            str(scroll_png),
            "-filter_complex",
            vf,
            "-map",
            "[vout]",
            "-frames:v",
            "1",
            str(diag_out),
        ],
        check=True,
    )
    shutil.rmtree(bench_dir, ignore_errors=True)

    mean_s = sum(t[2] for t in timings) / max(1, len(timings))
    eta_h = (total_frames * mean_s) / 3600.0
    print(
        f"[benchmark-4k] MEAN={mean_s:.3f}s/frame at 3840x2160 samples={samples} | "
        f"ETA for {total_frames} frames: {eta_h:.2f}h ({total_frames * mean_s / 60.0:.1f} min) | "
        f"Scroll check -> {diag_out}"
    )


def _run_yt_4k_12min(samples: int, resume: bool) -> None:
    """Render 1 cycle (8,643 frames @ 3840x2160, 24fps) to NVMe, loop 2x with 12-min scroll + WAV."""
    import fcntl
    import os
    import shutil

    if not LOOP_12MIN_WAV.exists():
        raise FileNotFoundError(f"12-min loop WAV not found: {LOOP_12MIN_WAV}")

    t0 = time.time()
    rig = build_scene(fps=24, width=3840, height=2160, samples=samples)
    total_frames = int(rig["total_frames"])
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = total_frames
    _configure_4k_eevee(scene)

    blend_path = shodoritu_common.OUT_DIR / "shodoritu_4k.blend"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[yt-4k-12min] Saved scene -> {blend_path}")

    frames_dir = shodoritu_common.OUT_DIR / "_tmp_frames_shodoritu_4k"
    if resume:
        frames_dir.mkdir(parents=True, exist_ok=True)
        valid_pngs: list[Path] = []
        for p in sorted(frames_dir.glob("frame_*.png")):
            try:
                if p.stat().st_size < 1024:
                    p.unlink()
                else:
                    valid_pngs.append(p)
            except OSError:
                pass
        if 0 < len(valid_pngs) < total_frames:
            # Drop the highest-numbered PNG on resume in case a prior kill interrupted its write
            valid_pngs[-1].unlink(missing_ok=True)
            print(f"[yt-4k-12min] Resuming from {len(valid_pngs) - 1}/{total_frames} existing PNG frames")
        elif len(valid_pngs) >= total_frames:
            print(f"[yt-4k-12min] All {total_frames} PNG frames already present; skipping Blender render")
        scene.render.use_overwrite = False
        scene.render.use_placeholder = True
    else:
        if frames_dir.exists():
            shutil.rmtree(frames_dir)
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.use_overwrite = True
        scene.render.use_placeholder = False

    existing_count = len(list(frames_dir.glob("frame_*.png")))
    if existing_count < total_frames:
        lock_fd = os.open(str(shodoritu_common.RENDER_LOCK_PATH), os.O_CREAT | os.O_RDWR, 0o666)
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX)
            scene.render.filepath = str(frames_dir / "frame_#####")
            bpy.ops.render.render(animation=True)
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)

    final_count = len(list(frames_dir.glob("frame_*.png")))
    if final_count < total_frames:
        raise RuntimeError(f"Expected {total_frames} PNG frames in {frames_dir}, found {final_count}")

    scroll_png, scroll_ass = _generate_4k_scroll_assets(frames_dir)
    ass_escaped = str(scroll_ass).replace("\\", "/").replace(":", "\\:")
    seq_pattern = str(frames_dir / "frame_%05d.png")
    out_mp4 = shodoritu_common.OUT_DIR / "shodoritu_12min_4k_yt.mp4"
    out_thumb = shodoritu_common.OUT_DIR / "shodoritu_12min_4k_yt_thumb.jpg"

    fc = (
        f"[0:v][1:v]concat=n=2:v=1:a=0[vseq];"
        f"[vseq][2:v]overlay=0:0:format=auto,"
        f"ass='{ass_escaped}',"
        f"scale=in_range=full:out_range=limited,format=yuv420p[vout]"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        "24",
        "-i",
        seq_pattern,
        "-framerate",
        "24",
        "-i",
        seq_pattern,
        "-i",
        str(scroll_png),
        "-i",
        str(LOOP_12MIN_WAV),
        "-filter_complex",
        fc,
        "-map",
        "[vout]",
        "-map",
        "3:a",
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-level",
        "5.1",
        "-crf",
        "17",
        "-preset",
        "medium",
        "-color_range",
        "tv",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-ar",
        "48000",
        "-shortest",
        str(out_mp4),
    ]
    print(f"[yt-4k-12min] Assembling 12-min 4K YouTube master -> {out_mp4}")
    subprocess.run(cmd, check=True)

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            "328.0",
            "-i",
            str(out_mp4),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(out_thumb),
        ],
        check=True,
    )
    print(f"[yt-4k-12min] Done in {time.time() - t0:.1f}s -> {out_mp4} + {out_thumb} (kept {frames_dir})")


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description="Render full 6-minute Shodoritu 6-season cycle or 12-min 4K master.")
    p.add_argument("--fps", type=int, default=1, help="Frames per second (default 1 for transition preview)")
    p.add_argument("--samples", type=int, default=None, help="EEVEE Next TAA samples (default 12 for 1fps, 5 for 4K)")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--full", action="store_true", help="Full 24fps production preset")
    p.add_argument("--benchmark-4k", action="store_true", help="Benchmark 5 4K 24fps frames + diag_4k_scroll_check.png")
    p.add_argument("--yt-4k-12min", action="store_true", help="Render 8,643 4K frames once & assemble 12-min 4K YouTube MP4")
    p.add_argument("--resume", action="store_true", help="Resume interrupted frame render")
    p.add_argument("--stills-only", action="store_true", help="Render diagnostic transition stills only")
    return p.parse_args(argv)


def main() -> None:
    args = _parse_args()
    if args.benchmark_4k:
        samples = 5 if args.samples is None else int(args.samples)
        _run_benchmark_4k(samples=samples)
        return
    if args.yt_4k_12min:
        samples = 5 if args.samples is None else int(args.samples)
        _run_yt_4k_12min(samples=samples, resume=args.resume)
        return

    fps = 24 if args.full else int(args.fps)
    samples = (16 if args.full else 12) if args.samples is None else int(args.samples)

    t0 = time.time()
    rig = build_scene(fps=fps, width=args.width, height=args.height, samples=samples)
    total_frames = int(rig["total_frames"])

    if args.stills_only:
        diag_times = [
            ("00_dusk", 10.0),
            ("01_gale", 42.0),
            ("02_borsha", 82.0),
            ("03_shorot", 137.0),
            ("04_hemonto", 188.0),
            ("05_sheet", 250.0),
            ("06_boshonto", 318.0),
            ("07_loop_end", 359.0),
        ]
        specs = [(tag, max(1, min(total_frames, common.sec_to_frame(ts, fps)))) for tag, ts in diag_times]
        stills = common.render_diagnostic_stills(specs, shodoritu_common.OUT_DIR, "diag_shodoritu_trans")
        print(f"[stage_shodoritu] Stills complete in {time.time() - t0:.2f}s: {stills}")
        return

    out_webm = shodoritu_common.OUT_DIR / ("shodoritu_full_24fps.webm" if args.full else "shodoritu_transitions_1fps.webm")
    out_poster = out_webm.with_suffix(".png")
    scroll_spec = program_scroll.build_shodoritu_full_scroll_spec(
        shodoritu_common.SCORE_PATH, start_s=0.0, dur_s=TOTAL_DUR_S
    )

    tmp_dir = Path(f"/tmp/shodoritu_stage_{fps}fps")
    # Use common.render_video directly so --resume works cleanly across restarts!
    import fcntl, os
    lock_fd = os.open(str(shodoritu_common.RENDER_LOCK_PATH), os.O_CREAT | os.O_RDWR, 0o666)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        common.render_video(
            out_webm=out_webm,
            wav_path=shodoritu_common.FULL_WAV_PATH,
            total_frames=total_frames,
            tmp_frames_dir=tmp_dir,
            fps=fps,
            keep_frames=False,
            resume=args.resume,
            poster_frac=0.50,
            scroll_spec=scroll_spec,
        )
    finally:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)

    if not args.full:
        _mux_12min_loop(out_webm.with_suffix(".mp4"), OUT_12MIN_MP4)
        print(f"[stage_shodoritu] Muxed 12-min loop MP4 -> {OUT_12MIN_MP4}")

    print(f"[stage_shodoritu] Done in {time.time() - t0:.2f}s -> {out_webm}")


if __name__ == "__main__":
    main()
