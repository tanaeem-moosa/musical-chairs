"""Ode to the Riemann Hypothesis — 53-EDO Orchestra + Herald/Oracle + Suspended Astrolabe Stage."""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path
from typing import Any

import bmesh
import bpy
import mathutils

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_gallery import common, stage_mundi
from blender_gallery.instruments import (
    guitar_53edo,
    harmonic_clock_53edo,
    harp_53edo,
    herald_oracle_ai,
    organ_timpani_53edo,
    piano_bosanquet,
    viol_53edo,
    winds_brass_53edo,
)

SCORE_PATH = REPO_ROOT / "scores" / "riemann_hypothesis_15min.json"
FULL_WAV_PATH = REPO_ROOT / "output" / "riemann_hypothesis_15min.wav"
EXCERPT_WAV_PATH = REPO_ROOT / "output" / "showcase_3d" / "riemann_10s_excerpt.wav"
BLEND_PATH = REPO_ROOT / "output" / "showcase_3d" / "riemann_10s_preview.blend"
WEBM_PATH = REPO_ROOT / "output" / "showcase_3d" / "riemann_10s_preview.webm"
STILLS_DIR = REPO_ROOT / "output" / "showcase_3d"
TMP_FRAMES_DIR = Path("/tmp/frames_riemann_10s")

RIEMANN_CAMERA_TARGET = (0.0, 1.15, 1.95)

CLOCK_ANCHOR = (0.0, 5.25, 2.85)
CLOCK_SCALE = 1.65

HERALD_ANCHOR = (0.0, -0.25, 0.0)
HERALD_SCALE = 1.12


def _collection_world_z_bounds(anchor: bpy.types.Object, col_name: str) -> tuple[float, float]:
    """Return world (min_z, max_z) for all mesh objects in col_name."""
    bpy.context.view_layer.update()
    col = bpy.data.collections.get(col_name)
    assert col is not None, f"Missing collection {col_name}"
    zs: list[float] = []
    for obj in col.objects:
        if obj is anchor or obj.type != "MESH":
            continue
        world_pts = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
        if max(p.z for p in world_pts) < 0.05:
            continue
        zs.extend(p.z for p in world_pts)
    if not zs:
        return (float(anchor.location.z), float(anchor.location.z))
    return (min(zs), max(zs))


def _add_herald_projector_column(
    anchor_herald: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Add a sleek cyan projector column visually grounding The Herald to its plinth emitter pad."""
    col = bpy.data.collections.get("HeraldOracleAI")
    if col is None:
        return
    hx, hy, _ = herald_oracle_ai.HERALD_CENTER
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=24,
        radius1=0.055,
        radius2=0.014,
        depth=0.62,
        matrix=mathutils.Matrix.Translation((hx, hy, 0.61)),
    )
    mesh = bpy.data.meshes.new("HeraldProjectorColumn")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new("HeraldProjectorColumn", mesh)
    obj.data.materials.append(mats["LuminousElement"])
    obj.color = (0.08, 0.72, 1.0, 0.16)
    obj.parent = anchor_herald
    col.objects.link(obj)


def _verify_vertical_clock_clearance(
    anchor_organ: bpy.types.Object,
    anchor_clock: bpy.types.Object,
) -> None:
    """Confirm Astrolabe Clock hangs cleanly above the Cathedral Pipe Organ crown."""
    org_min, org_max = _collection_world_z_bounds(anchor_organ, "OrganTimpani53EDO")
    clk_min, clk_max = _collection_world_z_bounds(anchor_clock, "HarmonicClock53EDO")
    gap = clk_min - org_max
    print(
        f"[stage_riemann] Vertical alignment: Organ Z=[{org_min:.2f},{org_max:.2f}], "
        f"Astrolabe Z=[{clk_min:.2f},{clk_max:.2f}], gap={gap:+.2f}m"
    )
    if gap < 0.15:
        print(f"[stage_riemann] WARNING: Astrolabe vertical gap above Organ is tight ({gap:.2f}m)")


def _setup_riemann_camera(total_frames: int) -> bpy.types.Object:
    """Frame full 8.4m stage, Herald/Oracle center-stage, and suspended Astrolabe above Organ."""
    tx, ty, _ = RIEMANN_CAMERA_TARGET

    def polar(az_deg: float, dist: float, z: float) -> tuple[float, float, float]:
        rad = math.radians(az_deg)
        return (tx + dist * math.sin(rad), ty - dist * math.cos(rad), z)

    def tf(frac: float) -> int:
        return max(1, min(total_frames, round(frac * (total_frames - 1)) + 1))

    # Gentle arc sweeping across the Triumph of the Proof transition while keeping clear horizontal lanes
    keyframes = [
        (1, polar(15.5, 15.10, 2.95)),
        (tf(0.32), polar(13.5, 15.05, 3.15)),
        (tf(0.68), polar(9.5, 15.15, 3.45)),
        (total_frames, polar(5.5, 15.25, 3.65)),
    ]

    seen: set[int] = set()
    unique_kf: list[tuple[int, tuple[float, float, float]]] = []
    for fnum, loc in keyframes:
        if fnum not in seen:
            seen.add(fnum)
            unique_kf.append((fnum, loc))

    return common.setup_orbit_camera(
        RIEMANN_CAMERA_TARGET,
        unique_kf,
        lens_mm=30.0,
        dof_fstop=8.0,
    )


def build_scene(
    *,
    start_s: float = 776.0,
    dur_s: float = 10.0,
    full: bool = False,
) -> tuple[dict[str, Any], Path]:
    """Assemble Ode to the Riemann Hypothesis stage with 7 floor sections, Herald/Oracle, and Astrolabe."""
    fps = 24
    scene = common.reset_scene(fps=fps, res_x=1920, res_y=1080, taa_samples=8)
    scene.view_settings.exposure = -0.28

    mats = common.create_studio_materials()
    stage_mundi._tune_stage_materials(mats)
    stage_mundi.build_harmonia_mundi_stage(mats)

    use_excerpt = (
        not full
        and abs(start_s - 776.0) < 1e-3
        and abs(dur_s - 10.0) < 1e-3
        and EXCERPT_WAV_PATH.exists()
    )
    wav_path = EXCERPT_WAV_PATH if use_excerpt else FULL_WAV_PATH
    ref_wav_for_load = FULL_WAV_PATH if FULL_WAV_PATH.exists() else wav_path
    full_tl = common.load_score_timeline(SCORE_PATH, ref_wav_for_load, fps=fps)

    if full:
        start_s = 0.0
        dur_s = float(full_tl["duration_s"])
        win_tl = full_tl
    else:
        win_tl = common.slice_timeline(full_tl, start_s, dur_s)

    total_frames = int(win_tl["total_frames"])
    scene.frame_start = 1
    scene.frame_end = total_frames

    # 1) Rear Center Riser: Cathedral Pipe Organ + 53-EDO Timpani (use real timpani track when active)
    organ_tl = common.slice_timeline(full_tl, start_s, dur_s, track_ids={"church_organ", "timpani"})
    has_timpani = any(n.get("track_id") == "timpani" for n in organ_tl.get("notes", []))
    if not has_timpani:
        organ_tl["notes"] = sorted(
            list(organ_tl["notes"]) + stage_mundi._synthesize_timpani_notes(organ_tl),
            key=lambda x: (x["start_s"], x["step"]),
        )
    anchor_organ = organ_timpani_53edo.build_instrument(
        mats,
        organ_tl,
        collection_name="OrganTimpani53EDO",
        anchor_location=(0.0, 5.10, 0.41),
        anchor_rotation_z_deg=0.0,
    )

    # 2) Suspended Above Organ Crown: The Astrolabe of 53 (driven by polyphonic harmonic voices)
    clock_tl = common.slice_timeline(
        full_tl,
        start_s,
        dur_s,
        track_ids={
            "church_organ",
            "piano",
            "harp",
            "french_horn",
            "trombone",
            "cello",
            "viola",
            "ai_strip",
            "ai_architect",
        },
    )
    anchor_clock = harmonic_clock_53edo.build_instrument(
        mats,
        clock_tl,
        collection_name="HarmonicClock53EDO",
        anchor_location=CLOCK_ANCHOR,
        anchor_rotation_z_deg=0.0,
        anchor_scale=CLOCK_SCALE,
        include_stand=False,
        orientation="vertical",
    )

    # 3) Center Stage Showcase: The Herald & The Oracle (AI polyhedra)
    anchor_herald = herald_oracle_ai.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids={"ai_strip", "ai_architect"}),
        collection_name="HeraldOracleAI",
        anchor_location=HERALD_ANCHOR,
        anchor_rotation_z_deg=0.0,
        anchor_scale=HERALD_SCALE,
    )
    _add_herald_projector_column(anchor_herald, mats)

    # 4) Outer Left Wing: Bosanquet 53-EDO Concert Grand Piano
    anchor_piano = piano_bosanquet.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids={"piano"}),
        collection_name="BosanquetPiano",
        anchor_location=(-4.85, -0.85, 0.0),
        anchor_rotation_z_deg=36.0,
    )

    # 5) Outer Right Wing: Alexandrian 53-EDO Arch-Harp
    anchor_harp = harp_53edo.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids={"harp"}),
        collection_name="AlexandrianArchHarp",
        anchor_location=(4.55, 0.45, 0.0),
        anchor_rotation_z_deg=-36.0,
    )

    # 6) Mid-Left Tier: Woodwind & Brass Consort (Flute, Clarinet, English Horn, Bassoon, Horns, Trombone)
    anchor_winds = winds_brass_53edo.build_instrument(
        mats,
        common.slice_timeline(
            full_tl,
            start_s,
            dur_s,
            track_ids={"flute", "clarinet", "english_horn", "bassoon", "french_horn", "trombone"},
        ),
        collection_name="WindsBrassConsort",
        anchor_location=(-3.25, 2.35, 0.0),
        anchor_rotation_z_deg=26.0,
    )

    # 7) Front-Center-Left: Concert Viol & String Ensemble
    anchor_viol = viol_53edo.build_instrument(
        mats,
        common.slice_timeline(
            full_tl,
            start_s,
            dur_s,
            track_ids={"cello", "viola", "string_ensemble", "tremolo_strings"},
        ),
        collection_name="ConcertViolDuo",
        anchor_location=(-2.10, -2.55, 0.0),
        anchor_rotation_z_deg=15.0,
    )

    # 8) Front-Center-Right: Pizzicato / 53-Fret Concert Guitar
    anchor_guitar = guitar_53edo.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids={"pizzicato"}),
        collection_name="Guitar53EDO",
        anchor_location=(2.35, -2.25, 0.0),
        anchor_rotation_z_deg=-18.0,
    )

    stage_mundi._verify_anchors_and_clearances(
        [
            ("organ", anchor_organ, "OrganTimpani53EDO"),
            ("herald", anchor_herald, "HeraldOracleAI"),
            ("piano", anchor_piano, "BosanquetPiano"),
            ("harp", anchor_harp, "AlexandrianArchHarp"),
            ("winds", anchor_winds, "WindsBrassConsort"),
            ("viol", anchor_viol, "ConcertViolDuo"),
            ("guitar", anchor_guitar, "Guitar53EDO"),
        ]
    )
    _verify_vertical_clock_clearance(anchor_organ, anchor_clock)

    _setup_riemann_camera(total_frames)
    return win_tl, wav_path


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build & render Ode to the Riemann Hypothesis 3D stage.")
    parser.add_argument("--start-sec", type=float, default=776.0, help="Excerpt start second in riemann_hypothesis_15min.json")
    parser.add_argument("--duration-sec", type=float, default=10.0, help="Excerpt duration in seconds")
    parser.add_argument("--full", action="store_true", help="Render full 15-minute score timeline")
    parser.add_argument("--stills-only", action="store_true", help="Save .blend and render 3 diagnostic PNGs")
    parser.add_argument("--render-video", action="store_true", help="Render H.264 MP4, VP9 WebM, and poster JPEG")
    return parser.parse_args(argv)


def main() -> None:
    args = _parse_args()
    timeline, wav_path = build_scene(
        start_s=args.start_sec,
        dur_s=args.duration_sec,
        full=args.full,
    )
    total_frames = int(timeline["total_frames"])
    fps = int(timeline["fps"])

    common.save_blend(BLEND_PATH)
    print(f"[stage_riemann] Saved {BLEND_PATH} (total_frames={total_frames}, fps={fps}, wav={wav_path})")

    if args.stills_only:
        frame_specs = [
            ("start", 1),
            ("triumph", common.sec_to_frame(2.8, fps)),
            ("climax", common.sec_to_frame(7.5, fps)),
        ]
        t0 = time.perf_counter()
        rendered = common.render_diagnostic_stills(frame_specs, STILLS_DIR, "diag_riemann")
        elapsed = time.perf_counter() - t0
        per_frame = elapsed / max(1, len(rendered))
        print(
            f"[stage_riemann] Rendered {len(rendered)} diagnostic stills in {elapsed:.2f}s "
            f"({per_frame:.2f}s/frame): {[str(p) for p in rendered]}"
        )
    elif args.render_video:
        common.render_video(WEBM_PATH, wav_path, total_frames, TMP_FRAMES_DIR, fps=fps)


if __name__ == "__main__":
    main()
