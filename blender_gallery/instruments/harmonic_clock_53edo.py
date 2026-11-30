"""The Astrolabe of 53 — Modular 3D 53-Step Harmonic Ratio Clock for Blender 4.2 EEVEE Next."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import bmesh
import bpy
import mathutils
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_gallery import common  # noqa: E402

SCORE_PATH = REPO_ROOT / "scores" / "showcase_3d" / "09_harmonic_clock_53edo.json"
WAV_PATH = REPO_ROOT / "output" / "showcase_3d" / "09_harmonic_clock_53edo.wav"
OUT_DIR = REPO_ROOT / "output" / "showcase_3d"
BLEND_PATH = OUT_DIR / "09_harmonic_clock_53edo.blend"
WEBM_PATH = OUT_DIR / "09_harmonic_clock_53edo.webm"
TMP_FRAMES_DIR = Path("/tmp/frames_harmonic_clock_53edo")

PEDESTAL_Z = 0.09
DIAL_CENTER_Z = 1.32
BEZEL_RADIUS = 0.80
VERNIER_RADIUS = 0.72
TIP_RADIUS = 0.635
BEAM_RADIUS = 0.605
POLY_POOL_SIZE = 18

# 11 Canonical Just-Intonation Landmarks in 53-EDO
LANDMARKS: dict[int, tuple[str, str]] = {
    0: ("1:1", "1:1 UNISON"),
    5: ("16:15", "16:15 SEMITONE"),
    9: ("9:8", "9:8 MAJ 2ND"),
    14: ("6:5", "6:5 MIN 3RD"),
    17: ("5:4", "5:4 JUST MAJ 3RD"),
    22: ("4:3", "4:3 PURE FOURTH"),
    24: ("11:8", "11:8 UNDECIMAL"),
    31: ("3:2", "3:2 PURE FIFTH"),
    37: ("13:8", "13:8 TRIDECIMAL"),
    43: ("7:4", "7:4 HARMONIC 7TH"),
    48: ("15:8", "15:8 MAJ 7TH"),
}

ESCUTCHEON_STATES: dict[str, str] = {
    "IDLE": "53-EDO ASTROLABE",
    "1:1": "1:1  UNISON  (STEP 0)",
    "16:15": "16:15  SEMITONE  (STEP 5)",
    "9:8": "9:8  MAJ SECOND  (STEP 9)",
    "6:5": "6:5  MIN THIRD  (STEP 14)",
    "5:4": "5:4  JUST MAJ 3RD  (STEP 17)",
    "4:3": "4:3  PURE FOURTH  (STEP 22)",
    "11:8": "11:8  UNDECIMAL  (STEP 24)",
    "3:2": "3:2  PURE FIFTH  (STEP 31)",
    "13:8": "13:8  TRIDECIMAL  (STEP 37)",
    "7:4": "7:4  HARMONIC 7TH  (STEP 43)",
    "15:8": "15:8  JUST MAJ 7TH  (STEP 48)",
    "2:1": "2:1  OCTAVE  (STEP 53)",
    "4:5:6": "4:5:6  JUST MAJOR TRIAD",
    "10:12:15": "10:12:15  JUST MINOR TRIAD",
    "4:5:6:7": "4:5:6:7  SEPTIMAL TETRAD",
    "11_13_STAR": "11 & 13-LIMIT HARMONIC STAR",
    "COMMA_P1": "COMMA  k = +1  (+22.6c)",
    "COMMA_P2": "COMMA  k = +2  (+45.3c)",
    "CHORD_GENERIC": "JUST 53-EDO HARMONY",
}


def _link_exclusively(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _new_mesh_obj(
    col: bpy.types.Collection,
    name: str,
    bm: bmesh.types.BMesh,
    materials: list[bpy.types.Material],
    smooth: bool = True,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    for m in materials:
        obj.data.materials.append(m)
    col.objects.link(obj)
    return obj


def _new_empty(
    col: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.location = location
    emp.rotation_euler = rotation_euler
    col.objects.link(emp)
    if parent is not None:
        emp.parent = parent
        emp.matrix_parent_inverse = Matrix.Identity(4)
    return emp


def _clock_angle_rad(pc: int) -> float:
    """Clockwise angle from 12 o'clock (+Z) around +Y in radians."""
    return 2.0 * math.pi * ((pc % 53) / 53.0)


def _dial_xz(pc: int, radius: float) -> tuple[float, float]:
    """Return (X, Z) coordinates on dial plane for pitch class pc clockwise from +Z."""
    ang = _clock_angle_rad(pc)
    return (radius * math.sin(ang), radius * math.cos(ang))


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


def _add_tube_along_points(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    radii: list[float],
    n_sides: int = 12,
    cap_start: bool = True,
    cap_end: bool = True,
    mat_idx: int = 0,
) -> None:
    if len(pts) < 2:
        return
    rings: list[list[bmesh.types.BMVert]] = []
    for i, c in enumerate(pts):
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[i + 1] - pts[i - 1]).normalized()
        ref = Vector((0.0, 1.0, 0.0)) if abs(tan.y) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = tan.cross(ref).normalized()
        v = tan.cross(u).normalized()
        r = radii[i]
        ring = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * (k / float(n_sides))
            ring.append(bm.verts.new(c + (u * math.cos(ang) + v * math.sin(ang)) * r))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = mat_idx

    if cap_start:
        f = bm.faces.new(list(reversed(rings[0])))
        f.material_index = mat_idx
    if cap_end:
        f = bm.faces.new(rings[-1])
        f.material_index = mat_idx


def _build_stand_and_escutcheon(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> tuple[bpy.types.Object, dict[str, bpy.types.Object]]:
    """Build stepped DarkRosewood/BrushedGold plinth, twin meridian cradle, and ratio readout plaques."""
    # 1) Octagonal DarkRosewood plinth flush at z = PEDESTAL_Z (0.09m)
    bm_base = bmesh.new()
    bmesh.ops.create_cone(
        bm_base,
        cap_ends=True,
        cap_tris=False,
        segments=8,
        radius1=0.66,
        radius2=0.60,
        depth=0.070,
        matrix=Matrix.Translation((0.0, 0.0, PEDESTAL_Z + 0.035)) @ Matrix.Rotation(math.pi / 8.0, 4, "Z"),
    )
    bmesh.ops.create_cone(
        bm_base,
        cap_ends=True,
        cap_tris=False,
        segments=8,
        radius1=0.52,
        radius2=0.45,
        depth=0.055,
        matrix=Matrix.Translation((0.0, 0.0, PEDESTAL_Z + 0.0975)) @ Matrix.Rotation(math.pi / 8.0, 4, "Z"),
    )
    plinth_obj = _new_mesh_obj(col, "Astrolabe53_Plinth", bm_base, [mats["DarkRosewood"]], smooth=False)
    bev = plinth_obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.005
    bev.segments = 2

    # 2) BrushedGold stepped molding rings & sweeping twin meridian cradle brackets
    bm_cradle = bmesh.new()
    for z_r, r_r, thick in ((PEDESTAL_Z + 0.068, 0.59, 0.009), (PEDESTAL_Z + 0.123, 0.455, 0.007)):
        ring_pts = [
            Vector((r_r * math.cos(2.0 * math.pi * k / 8.0 + math.pi / 8.0),
                    r_r * math.sin(2.0 * math.pi * k / 8.0 + math.pi / 8.0), z_r))
            for k in range(9)
        ]
        _add_tube_along_points(bm_cradle, ring_pts, [thick] * len(ring_pts), n_sides=8, cap_start=False, cap_end=False, mat_idx=0)

    # Central rear cradle spine pillar + compact rear bezel bracket (leaves 3:2, 4:3, 11:8 100% unobstructed!)
    _add_cylinder_between(
        bm_cradle,
        Vector((0.0, 0.10, PEDESTAL_Z + 0.12)),
        Vector((0.0, 0.075, DIAL_CENTER_Z - BEZEL_RADIUS + 0.08)),
        0.048,
        0.036,
        n_sides=24,
        mat_idx=0,
    )
    # Recessed lower bezel cradle collar sitting behind bottom rim (y=+0.055..+0.075)
    arc_pts: list[Vector] = []
    arc_rads: list[float] = []
    for k in range(19):
        u = -1.0 + 2.0 * (k / 18.0)
        ang = math.radians(u * 20.0)  # compact +-20 deg around bottom 6 o'clock (clear of 4:3, 11:8, 3:2!)
        ax = (BEZEL_RADIUS + 0.020) * math.sin(ang)
        az = DIAL_CENTER_Z - (BEZEL_RADIUS + 0.020) * math.cos(ang)
        arc_pts.append(Vector((ax, 0.055, az)))
        arc_rads.append(0.018)
    _add_tube_along_points(bm_cradle, arc_pts, arc_rads, n_sides=14, mat_idx=0)
    for sx in (-1.0, 1.0):
        tip_p = arc_pts[-1] if sx > 0 else arc_pts[0]
        bmesh.ops.create_uvsphere(bm_cradle, u_segments=14, v_segments=10, radius=0.024, matrix=Matrix.Translation(tip_p))
        _add_cylinder_between(
            bm_cradle,
            Vector((0.0, 0.085, PEDESTAL_Z + 0.20)),
            tip_p,
            0.015,
            0.012,
            n_sides=12,
            mat_idx=0,
        )

    _new_mesh_obj(col, "Astrolabe53_MeridianCradle", bm_cradle, [mats["BrushedGold"]], smooth=True)

    # 3) Engraved Ratio Escutcheon plaque sloped smoothly on front plinth (well below DIAL_CENTER_Z - 0.96m)
    esc_pivot = _new_empty(
        col,
        "Astrolabe53_EscutcheonPivot",
        location=(0.0, -0.34, PEDESTAL_Z + 0.145),
        rotation_euler=(math.radians(-22.0), 0.0, 0.0),
    )
    bm_esc = bmesh.new()
    # GlossEbony housing (slot 0) + BrushedGold frame (slot 1)
    bmesh.ops.create_cube(
        bm_esc,
        size=1.0,
        matrix=Matrix.Diagonal((0.92, 0.032, 0.135, 1.0)),
    )
    frame_ret = bmesh.ops.create_cube(
        bm_esc,
        size=1.0,
        matrix=Matrix.Translation((0.0, 0.004, 0.0)) @ Matrix.Diagonal((0.955, 0.028, 0.160, 1.0)),
    )
    for v in frame_ret["verts"]:
        for f in v.link_faces:
            f.material_index = 1
    esc_obj = _new_mesh_obj(col, "Astrolabe53_EscutcheonHousing", bm_esc, [mats["GlossEbony"], mats["BrushedGold"]], smooth=False)
    esc_obj.parent = esc_pivot
    bev_e = esc_obj.modifiers.new("Bevel", "BEVEL")
    bev_e.width = 0.004
    bev_e.segments = 2

    # Build swappable 3D FONT readout plaques recessed flush on front of escutcheon
    plaques: dict[str, bpy.types.Object] = {}
    lum_mat = mats["LuminousElement"]
    for state_key, text_body in ESCUTCHEON_STATES.items():
        curve = bpy.data.curves.new(f"Astrolabe53_Plaque_{state_key}", "FONT")
        curve.body = text_body
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.size = 0.056
        curve.extrude = 0.004
        curve.bevel_depth = 0.0008
        p_obj = bpy.data.objects.new(f"Astrolabe53_Plaque_{state_key}", curve)
        p_obj.data.materials.append(lum_mat)
        col.objects.link(p_obj)
        p_obj.parent = esc_pivot
        p_obj.location = (0.0, -0.020, 0.0)
        p_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        p_obj.color = (0.98, 0.78, 0.30, 0.55)
        p_obj.scale = (1.0, 1.0, 1.0) if state_key == "IDLE" else (0.0, 0.0, 0.0)
        plaques[state_key] = p_obj

    return plinth_obj, plaques


def _build_clock_dial(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    dial_root: bpy.types.Object,
) -> dict[str, Any]:
    """Build concentric rings, 12-TET pips, Vernier ring, 53 spokes/crystals, escapement, hands & polygon pool."""
    # 1) Recessed dark matte-obsidian astrolabe backplate (zero square area-light mirror glare!)
    plate_mat = mats.get("DialSlate")
    if plate_mat is None:
        plate_mat = common._make_principled(
            "DialSlate",
            (0.012, 0.014, 0.020, 1.0),
            roughness=0.72,
            specular=0.14,
            coat_weight=0.0,
        )
    bm_plate = bmesh.new()
    bmesh.ops.create_cone(
        bm_plate,
        cap_ends=True,
        cap_tris=False,
        segments=72,
        radius1=0.68,
        radius2=0.68,
        depth=0.022,
        matrix=Matrix.Translation((0.0, 0.052, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
    )
    _new_mesh_obj(col, "Astrolabe53_Backplate", bm_plate, [plate_mat], smooth=True).parent = dial_root

    # Concentric hairlines & celestial crosshairs on front of backplate (y=+0.039)
    bm_lines = bmesh.new()
    for r_ring, tube_r in ((0.24, 0.0032), (0.44, 0.0035), (0.58, 0.0040)):
        pts = [Vector((r_ring * math.sin(2.0 * math.pi * k / 64), 0.039, r_ring * math.cos(2.0 * math.pi * k / 64))) for k in range(65)]
        _add_tube_along_points(bm_lines, pts, [tube_r] * len(pts), n_sides=8, cap_start=False, cap_end=False, mat_idx=0)
    # Orthogonal astrolabe cross-hairs & 45-degree rhumb lines
    for deg in (0, 45, 90, 135):
        ang = math.radians(deg)
        p_a = Vector((0.58 * math.sin(ang), 0.039, 0.58 * math.cos(ang)))
        p_b = Vector((-0.58 * math.sin(ang), 0.039, -0.58 * math.cos(ang)))
        _add_cylinder_between(bm_lines, p_a, p_b, 0.0022, 0.0022, n_sides=8, mat_idx=0)
    _new_mesh_obj(col, "Astrolabe53_FaceFiligree", bm_lines, [mats["BrushedGold"]], smooth=True).parent = dial_root

    # 2) Slowly Rotating Openwork Celestial Escapement Gear at center (y=+0.026)
    escapement_piv = _new_empty(col, "Astrolabe53_EscapementGearPivot", location=(0.0, 0.026, 0.0), parent=dial_root)
    bm_gear = bmesh.new()
    for r_g, rad_t in ((0.33, 0.0065), (0.16, 0.0055)):
        pts_g = [Vector((r_g * math.sin(2.0 * math.pi * k / 48), 0.0, r_g * math.cos(2.0 * math.pi * k / 48))) for k in range(49)]
        _add_tube_along_points(bm_gear, pts_g, [rad_t] * len(pts_g), n_sides=8, cap_start=False, cap_end=False, mat_idx=0)
    # 24 escapement teeth around outer gear rim + 8 curved radial spokes
    for k in range(24):
        ang = 2.0 * math.pi * (k / 24.0)
        _add_cylinder_between(
            bm_gear,
            Vector((0.33 * math.sin(ang), 0.0, 0.33 * math.cos(ang))),
            Vector((0.362 * math.sin(ang), 0.0, 0.362 * math.cos(ang))),
            0.007,
            0.004,
            n_sides=6,
            mat_idx=1,
        )
    for k in range(8):
        ang = 2.0 * math.pi * (k / 8.0)
        _add_cylinder_between(
            bm_gear,
            Vector((0.03 * math.sin(ang), 0.0, 0.03 * math.cos(ang))),
            Vector((0.33 * math.sin(ang), 0.0, 0.33 * math.cos(ang))),
            0.0045,
            0.0045,
            n_sides=8,
            mat_idx=0,
        )
    _new_mesh_obj(col, "Astrolabe53_EscapementGear", bm_gear, [mats["CastIronGold"], mats["PolishedBrass"]], smooth=True).parent = escapement_piv

    # 3) Fixed Outer Molded Bezel (r = 0.80m) + 12-TET Reference Silver Pips every 30 deg
    bm_bezel = bmesh.new()
    # Two GlossEbony rings cradling a central BrushedGold bezel torus
    for y_off, r_ring, thick, m_i in (
        (0.025, BEZEL_RADIUS, 0.026, 0),
        (0.0, BEZEL_RADIUS + 0.004, 0.018, 1),
        (-0.026, BEZEL_RADIUS - 0.018, 0.015, 0),
    ):
        pts_b = [Vector((r_ring * math.sin(2.0 * math.pi * k / 80), y_off, r_ring * math.cos(2.0 * math.pi * k / 80))) for k in range(81)]
        _add_tube_along_points(bm_bezel, pts_b, [thick] * len(pts_b), n_sides=12, cap_start=False, cap_end=False, mat_idx=m_i)
    # 12 subtle SilverMetal 12-TET pips on outer chamfer
    for m in range(12):
        ang = 2.0 * math.pi * (m / 12.0)
        sx, sz = (BEZEL_RADIUS + 0.018) * math.sin(ang), (BEZEL_RADIUS + 0.018) * math.cos(ang)
        p_in = Vector(((BEZEL_RADIUS - 0.006) * math.sin(ang), -0.024, (BEZEL_RADIUS - 0.006) * math.cos(ang)))
        p_out = Vector((sx, -0.024, sz))
        _add_cylinder_between(bm_bezel, p_in, p_out, 0.0055, 0.0040, n_sides=10, mat_idx=2)
    _new_mesh_obj(
        col,
        "Astrolabe53_OuterBezel",
        bm_bezel,
        [mats["GlossEbony"], mats["BrushedGold"], mats["SilverMetal"]],
        smooth=True,
    ).parent = dial_root

    # 4) Rotating Syntonic-Comma Vernier Ring (r = 0.72m) with Ruby-Gold k-Index Pointer at 12 o'clock
    vernier_piv = _new_empty(col, "Astrolabe53_VernierRingPivot", location=(0.0, -0.006, 0.0), parent=dial_root)
    bm_ver = bmesh.new()
    pts_v = [Vector((VERNIER_RADIUS * math.sin(2.0 * math.pi * k / 72), 0.0, VERNIER_RADIUS * math.cos(2.0 * math.pi * k / 72))) for k in range(73)]
    _add_tube_along_points(bm_ver, pts_v, [0.014] * len(pts_v), n_sides=10, cap_start=False, cap_end=False, mat_idx=0)
    # 53 engraved brass vernier teeth pointing inward slightly from 0.72m -> 0.695m
    for pc in range(53):
        x0, z0 = _dial_xz(pc, VERNIER_RADIUS - 0.006)
        x1, z1 = _dial_xz(pc, VERNIER_RADIUS - 0.026)
        rad_n = 0.0042 if pc in LANDMARKS else 0.0022
        _add_cylinder_between(bm_ver, Vector((x0, -0.006, z0)), Vector((x1, -0.006, z1)), rad_n, rad_n * 0.7, n_sides=8, mat_idx=0)
    _new_mesh_obj(col, "Astrolabe53_VernierRing", bm_ver, [mats["PolishedBrass"]], smooth=True).parent = vernier_piv

    # Ruby-Gold diamond k-index Crown Pointer anchored cleanly to Vernier ring at pc=0 (12 o'clock)
    bm_kptr = bmesh.new()
    bmesh.ops.create_cone(
        bm_kptr,
        cap_ends=True,
        cap_tris=False,
        segments=4,
        radius1=0.032,
        radius2=0.0,
        depth=0.070,
        matrix=Matrix.Translation((0.0, -0.024, VERNIER_RADIUS + 0.020)) @ Matrix.Rotation(math.pi, 4, "X"),
    )
    k_ptr_obj = _new_mesh_obj(col, "Astrolabe53_VernierKPointer", bm_kptr, [mats["LuminousElement"]], smooth=False)
    k_ptr_obj.parent = vernier_piv
    k_ptr_obj.color = (0.95, 0.16, 0.22, 0.75)

    # 5) 53 Radial Brass Needles + Faceted Luminous Crystal Tips + 11 Outer Ratio Medallions
    lum_mat = mats["LuminousElement"]
    bm_needles = bmesh.new()
    spokes: dict[int, bpy.types.Object] = {}
    labels: dict[int, bpy.types.Object] = {}

    for pc in range(53):
        is_lm = pc in LANDMARKS
        x_in, z_in = _dial_xz(pc, 0.19 if is_lm else 0.44)
        x_out, z_out = _dial_xz(pc, TIP_RADIUS - 0.02)
        _add_cylinder_between(
            bm_needles,
            Vector((x_in, 0.022, z_in)),
            Vector((x_out, 0.012, z_out)),
            0.0038 if is_lm else 0.0020,
            0.0025 if is_lm else 0.0014,
            n_sides=8,
            mat_idx=0,
        )

        # Faceted octagonal gem tip centered at local origin so scaling stays pinned at TIP_RADIUS!
        tx, tz = _dial_xz(pc, TIP_RADIUS)
        ang = _clock_angle_rad(pc)
        bm_gem = bmesh.new()
        gem_r = 0.021 if is_lm else 0.0125
        gem_len = 0.052 if is_lm else 0.032
        bmesh.ops.create_cone(
            bm_gem,
            cap_ends=True,
            cap_tris=False,
            segments=6,
            radius1=gem_r,
            radius2=0.002,
            depth=gem_len,
        )
        gem_obj = _new_mesh_obj(col, f"Astrolabe53_Crystal_{pc:02d}", bm_gem, [lum_mat], smooth=False)
        gem_obj.parent = dial_root
        gem_obj.location = (tx, -0.002, tz)
        gem_obj.rotation_euler = (0.0, ang, 0.0)
        base_rgb = common.vivid_53edo_color(pc)
        gem_obj.color = (*base_rgb, 0.14 if is_lm else 0.05)
        spokes[pc] = gem_obj

        if is_lm:
            ratio_txt, _ = LANDMARKS[pc]
            r_lbl = 0.99 if pc == 24 else 0.925
            lx, lz = _dial_xz(pc, r_lbl)
            curve = bpy.data.curves.new(f"Astrolabe53_RatioLbl_{pc:02d}", "FONT")
            curve.body = ratio_txt
            curve.align_x = "CENTER"
            curve.align_y = "CENTER"
            curve.size = 0.072
            curve.extrude = 0.005
            curve.bevel_depth = 0.0012
            l_obj = bpy.data.objects.new(f"Astrolabe53_RatioLbl_{pc:02d}", curve)
            l_obj.data.materials.append(lum_mat)
            col.objects.link(l_obj)
            l_obj.parent = dial_root
            l_obj.location = (lx, -0.022, lz)
            l_obj.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
            l_obj.color = (*base_rgb, 0.22)
            labels[pc] = l_obj

    _new_mesh_obj(col, "Astrolabe53_RadialNeedles", bm_needles, [mats["BrushedGold"]], smooth=True).parent = dial_root

    # 6) Six Polyphonic Articulated Horological Hands (1 Root Hand + 5 Voice Hands) & Central Hub
    bm_hub = bmesh.new()
    bmesh.ops.create_cone(
        bm_hub,
        cap_ends=True,
        cap_tris=False,
        segments=24,
        radius1=0.058,
        radius2=0.038,
        depth=0.086,
        matrix=Matrix.Translation((0.0, -0.025, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
    )
    _new_mesh_obj(col, "Astrolabe53_CenterBoss", bm_hub, [mats["BrushedGold"]], smooth=True).parent = dial_root

    # Root Hand: broad gilded cathedral lance (y=-0.034)
    root_hand_piv = _new_empty(col, "Astrolabe53_RootHandPivot", location=(0.0, -0.034, 0.0), parent=dial_root)
    bm_rh = bmesh.new()
    _add_cylinder_between(bm_rh, Vector((0.0, 0.0, -0.11)), Vector((0.0, 0.0, 0.48)), 0.016, 0.003, n_sides=12, mat_idx=0)
    bmesh.ops.create_cone(
        bm_rh,
        cap_ends=True,
        cap_tris=False,
        segments=4,
        radius1=0.026,
        radius2=0.026,
        depth=0.010,
        matrix=Matrix.Translation((0.0, 0.0, 0.36)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
    )
    _new_mesh_obj(col, "Astrolabe53_RootHand", bm_rh, [mats["PolishedBrass"]], smooth=True).parent = root_hand_piv

    # 5 Slender Silver & Jewel-Tipped Polyphonic Voice Hands (y=-0.042..-0.053)
    voice_hands: list[dict[str, Any]] = []
    for v_i in range(5):
        y_v = -0.042 - 0.0028 * v_i
        v_piv = _new_empty(col, f"Astrolabe53_VoiceHandPivot_{v_i}", location=(0.0, y_v, 0.0), parent=dial_root)
        bm_vh = bmesh.new()
        _add_cylinder_between(bm_vh, Vector((0.0, 0.0, -0.05)), Vector((0.0, 0.0, 0.56)), 0.0068, 0.0018, n_sides=10, mat_idx=0)
        _new_mesh_obj(col, f"Astrolabe53_VoiceHand_{v_i}", bm_vh, [mats["SilverMetal"]], smooth=True).parent = v_piv

        bm_vt = bmesh.new()
        bmesh.ops.create_cone(
            bm_vt,
            cap_ends=True,
            cap_tris=False,
            segments=4,
            radius1=0.0125,
            radius2=0.0,
            depth=0.050,
            matrix=Matrix.Translation((0.0, -0.001, 0.58)),
        )
        v_tip = _new_mesh_obj(col, f"Astrolabe53_VoiceHandTip_{v_i}", bm_vt, [lum_mat], smooth=False)
        v_tip.parent = v_piv
        v_tip.color = (0.95, 0.16, 0.22, 0.72)
        v_piv.scale = (0.0, 0.0, 0.0)
        voice_hands.append({"piv": v_piv, "tip": v_tip})

    # 7) Pooled 3D Luminous Interval Polygon Beams (unit cylinder from z=0..1, scaled dynamically to span chord edges!)
    poly_beams: list[bpy.types.Object] = []
    for b_i in range(POLY_POOL_SIZE):
        bm_beam = bmesh.new()
        bmesh.ops.create_cone(
            bm_beam,
            cap_ends=True,
            cap_tris=False,
            segments=10,
            radius1=0.0085,
            radius2=0.0085,
            depth=1.0,
            matrix=Matrix.Translation((0.0, 0.0, 0.5)),
        )
        b_obj = _new_mesh_obj(col, f"Astrolabe53_PolyBeam_{b_i:02d}", bm_beam, [lum_mat], smooth=True)
        b_obj.parent = dial_root
        b_obj.location = (0.0, -0.022, 0.0)
        b_obj.scale = (0.0, 0.0, 0.0)
        b_obj.color = (0.96, 0.62, 0.12, 0.0)
        poly_beams.append(b_obj)

    return {
        "spokes": spokes,
        "labels": labels,
        "vernier_piv": vernier_piv,
        "k_ptr": k_ptr_obj,
        "escapement_piv": escapement_piv,
        "root_hand_piv": root_hand_piv,
        "voice_hands": voice_hands,
        "poly_beams": poly_beams,
    }


def _classify_escutcheon_state(active_pcs: list[int], k_val: int) -> str:
    """Choose readable harmonic escutcheon key for the current chord / interval / comma state."""
    if k_val == 1:
        return "COMMA_P1"
    if k_val == 2:
        return "COMMA_P2"
    if not active_pcs:
        return "IDLE"
    pc_set = set(active_pcs)
    if len(pc_set) == 1:
        pc = active_pcs[0]
        return LANDMARKS[pc][0] if pc in LANDMARKS else "CHORD_GENERIC"
    if len(pc_set) == 2 and 0 in pc_set:
        other = next(p for p in pc_set if p != 0)
        return LANDMARKS[other][0] if other in LANDMARKS else "CHORD_GENERIC"
    if pc_set == {0, 17, 24, 31, 37, 43} or (24 in pc_set and 37 in pc_set):
        return "11_13_STAR"
    if pc_set >= {0, 17, 31, 43}:
        return "4:5:6:7"
    if pc_set == {0, 17, 31}:
        return "4:5:6"
    if pc_set == {0, 14, 31}:
        return "10:12:15"
    # Landmark walk with sustained bass C=0 + high C (multiple octaves map to pc 0) -> single landmark
    non_zero = [p for p in active_pcs if p != 0]
    if len(non_zero) == 1 and non_zero[0] in LANDMARKS:
        return LANDMARKS[non_zero[0]][0]
    return "CHORD_GENERIC"


def _load_comma_timeline(timeline: dict[str, Any]) -> list[tuple[float, int]]:
    """Build (time_sec, k_shift) timeline from score JSON comma_events or root note heuristics."""
    raw_commas = timeline.get("comma_events")
    if raw_commas is None and SCORE_PATH.exists():
        try:
            score_data = json.loads(SCORE_PATH.read_text(encoding="utf-8"))
            # Match if same title or notes overlap
            if score_data.get("title") == timeline.get("title"):
                raw_commas = score_data.get("comma_events")
                tempo_pts = sorted(score_data.get("tempo", [{"beat": 0.0, "bpm": 96.0}]), key=lambda x: x["beat"])

                def _b2s(beat: float) -> float:
                    el, cb, bpm = 0.0, 0.0, float(tempo_pts[0]["bpm"])
                    for pt in tempo_pts:
                        pb = float(pt["beat"])
                        if pb <= cb:
                            bpm = float(pt["bpm"])
                            continue
                        if beat <= pb:
                            return el + (beat - cb) * (60.0 / bpm)
                        el += (pb - cb) * (60.0 / bpm)
                        cb, bpm = pb, float(pt["bpm"])
                    return el + (beat - cb) * (60.0 / bpm)

                if raw_commas:
                    return [(_b2s(float(ce["beat"])), int(ce["k"])) for ce in raw_commas]
        except Exception:
            raw_commas = None

    # Fallback: infer k from sustained lowest piano/organ bass steps mod 53 in {-2..+3}
    events: list[tuple[float, int]] = [(0.0, 0)]
    for n in sorted(timeline.get("notes", []), key=lambda x: x["start_s"]):
        tid = str(n.get("track_id", "")).lower()
        if tid in ("piano", "church_organ"):
            pc = int(n["step"]) % 53
            k_cand = pc if pc <= 3 else (pc - 53 if pc >= 51 else None)
            if k_cand is not None and k_cand != events[-1][1]:
                events.append((float(n["start_s"]), k_cand))
    return events


def _animate_clock(
    timeline: dict[str, Any],
    dial_data: dict[str, Any],
    plaques: dict[str, bpy.types.Object],
) -> None:
    """Keyframe 53 crystals, 11 labels, Vernier ring, escapement, hands, polygon beams, and plaques."""
    fps = int(timeline["fps"])
    total_frames = int(timeline["total_frames"])
    notes = sorted(timeline.get("notes", []), key=lambda x: (x["start_s"], x["step"]))

    spokes = dial_data["spokes"]
    labels = dial_data["labels"]
    vernier_piv = dial_data["vernier_piv"]
    k_ptr = dial_data["k_ptr"]
    escapement_piv = dial_data["escapement_piv"]
    root_hand_piv = dial_data["root_hand_piv"]
    voice_hands = dial_data["voice_hands"]
    poly_beams = dial_data["poly_beams"]

    # 1) Continuous escapement wheel rotation (180 deg across timeline)
    escapement_piv.rotation_euler = (0.0, 0.0, 0.0)
    escapement_piv.keyframe_insert(data_path="rotation_euler", index=1, frame=1)
    escapement_piv.rotation_euler = (0.0, math.pi, 0.0)
    escapement_piv.keyframe_insert(data_path="rotation_euler", index=1, frame=total_frames)
    if escapement_piv.animation_data and escapement_piv.animation_data.action:
        for fc in escapement_piv.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    # 2) Syntonic-comma Vernier ring rotation (BEZIER steps cleanly at comma transitions)
    comma_pts = _load_comma_timeline(timeline)
    step_angle = 2.0 * math.pi / 53.0
    vernier_piv.rotation_euler = (0.0, 0.0, 0.0)
    vernier_piv.keyframe_insert(data_path="rotation_euler", index=1, frame=1)
    k_ptr.color = (0.95, 0.16, 0.22, 0.72)
    k_ptr.keyframe_insert(data_path="color", frame=1)

    for c_t, c_k in comma_pts:
        f_on = common.sec_to_frame(c_t, fps)
        f_pre = max(1, f_on - 3)
        f_settle = min(total_frames, f_on + 4)
        rot_y = c_k * step_angle
        if c_t > 0.05 and len(comma_pts) > 1:
            # Hold prior k just before shift for crisp mechanical glide
            pass
        vernier_piv.rotation_euler[1] = rot_y
        vernier_piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_settle)
        ptr_rgb = common.vivid_53edo_color(c_k)
        k_ptr.color = (*ptr_rgb, 0.96 if c_k != 0 else 0.72)
        k_ptr.keyframe_insert(data_path="color", frame=f_settle)

    if vernier_piv.animation_data and vernier_piv.animation_data.action:
        # Insert hold keyframes just before each transition
        for idx_c in range(1, len(comma_pts)):
            prev_k = comma_pts[idx_c - 1][1]
            f_hold = max(1, common.sec_to_frame(comma_pts[idx_c][0], fps) - 3)
            vernier_piv.rotation_euler[1] = prev_k * step_angle
            vernier_piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_hold)
        for fc in vernier_piv.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"

    # 3) Per-pitch-class crystal spoke & ratio label illumination
    notes_by_pc: dict[int, list[dict[str, Any]]] = {pc: [] for pc in range(53)}
    for n in notes:
        notes_by_pc[int(n["step"]) % 53].append(n)

    for pc in range(53):
        gem_obj = spokes[pc]
        lbl_obj = labels.get(pc)
        rgb = common.vivid_53edo_color(pc)
        is_lm = pc in LANDMARKS
        idle_gem_a = 0.14 if is_lm else 0.05
        gem_obj.color = (*rgb, idle_gem_a)
        gem_obj.scale = (1.0, 1.0, 1.0)
        gem_obj.keyframe_insert(data_path="color", frame=1)
        gem_obj.keyframe_insert(data_path="scale", frame=1)

        if lbl_obj is not None:
            lbl_obj.color = (*rgb, 0.22)
            lbl_obj.scale = (1.0, 1.0, 1.0)
            lbl_obj.keyframe_insert(data_path="color", frame=1)
            lbl_obj.keyframe_insert(data_path="scale", frame=1)

        evts = notes_by_pc[pc]
        if not evts:
            continue

        # Merge overlapping spans on the same pc
        spans: list[tuple[int, int, float]] = []
        for ev in evts:
            f0 = common.sec_to_frame(ev["start_s"], fps)
            f1 = min(total_frames, max(f0 + 2, common.sec_to_frame(ev["end_s"], fps)))
            peak = min(1.0, 0.85 + 0.16 * float(ev.get("vel", 0.8)))
            if spans and f0 <= spans[-1][1] + 1:
                p0, p1, ppk = spans[-1]
                spans[-1] = (p0, max(p1, f1), max(ppk, peak))
            else:
                spans.append((f0, f1, peak))

        const_g: set[int] = {1}
        for i, (f0, f1, peak) in enumerate(spans):
            next_f0 = spans[i + 1][0] if i + 1 < len(spans) else total_frames + 10
            hold_end = min(f1, next_f0 - 2)
            if f0 > 2:
                f_pre = f0 - 1
                gem_obj.color = (*rgb, idle_gem_a)
                gem_obj.scale = (1.0, 1.0, 1.0)
                gem_obj.keyframe_insert(data_path="color", frame=f_pre)
                gem_obj.keyframe_insert(data_path="scale", frame=f_pre)
                if lbl_obj is not None:
                    lbl_obj.color = (*rgb, 0.22)
                    lbl_obj.scale = (1.0, 1.0, 1.0)
                    lbl_obj.keyframe_insert(data_path="color", frame=f_pre)
                    lbl_obj.keyframe_insert(data_path="scale", frame=f_pre)
                const_g.add(f_pre)

            gem_obj.color = (*rgb, peak)
            gem_obj.scale = (1.28, 1.28, 1.28)
            gem_obj.keyframe_insert(data_path="color", frame=f0)
            gem_obj.keyframe_insert(data_path="scale", frame=f0)
            if lbl_obj is not None:
                lbl_obj.color = (*rgb, 0.96)
                lbl_obj.scale = (1.14, 1.14, 1.14)
                lbl_obj.keyframe_insert(data_path="color", frame=f0)
                lbl_obj.keyframe_insert(data_path="scale", frame=f0)

            if hold_end > f0:
                gem_obj.color = (*rgb, peak * 0.82)
                gem_obj.scale = (1.16, 1.16, 1.16)
                gem_obj.keyframe_insert(data_path="color", frame=hold_end)
                gem_obj.keyframe_insert(data_path="scale", frame=hold_end)
                if lbl_obj is not None:
                    lbl_obj.color = (*rgb, 0.84)
                    lbl_obj.scale = (1.08, 1.08, 1.08)
                    lbl_obj.keyframe_insert(data_path="color", frame=hold_end)
                    lbl_obj.keyframe_insert(data_path="scale", frame=hold_end)

            if hold_end + 1 < next_f0 and hold_end + 1 <= total_frames:
                f_rel = hold_end + 1
                gem_obj.color = (*rgb, idle_gem_a)
                gem_obj.scale = (1.0, 1.0, 1.0)
                gem_obj.keyframe_insert(data_path="color", frame=f_rel)
                gem_obj.keyframe_insert(data_path="scale", frame=f_rel)
                if lbl_obj is not None:
                    lbl_obj.color = (*rgb, 0.22)
                    lbl_obj.scale = (1.0, 1.0, 1.0)
                    lbl_obj.keyframe_insert(data_path="color", frame=f_rel)
                    lbl_obj.keyframe_insert(data_path="scale", frame=f_rel)
                const_g.add(f_rel)

        common.set_constant_segment(gem_obj, "color", -1, const_g)
        common.set_constant_segment(gem_obj, "scale", -1, const_g)
        if lbl_obj is not None:
            common.set_constant_segment(lbl_obj, "color", -1, const_g)
            common.set_constant_segment(lbl_obj, "scale", -1, const_g)

    # 4) Rolled-Attack State Clustering -> 3D Interval Polygon Beams, 6 Fanning Hands, & Escutcheon
    dur_total = float(timeline.get("duration_s", total_frames / float(fps)))
    cluster_starts: list[float] = []
    for n in notes:
        t_s = float(n["start_s"])
        if not cluster_starts or (t_s - cluster_starts[-1]) > 0.22:
            cluster_starts.append(t_s)

    if not cluster_starts:
        cluster_starts = [0.0]

    # Build clean harmonic intervals [t0, t1] separating silence gaps > 0.14s
    raw_states: list[tuple[float, float]] = []
    for idx_c, t_c in enumerate(cluster_starts):
        next_c = cluster_starts[idx_c + 1] if idx_c + 1 < len(cluster_starts) else dur_total
        # Check whether sounding notes drop to empty well before next cluster
        probe_c = min(next_c - 0.01, t_c + 0.21)
        sounding_c = [n for n in notes if float(n["start_s"]) <= probe_c < float(n["end_s"])]
        max_end = max((float(n["end_s"]) for n in sounding_c), default=t_c)
        if next_c - max_end > 0.14 and max_end > t_c + 0.05:
            raw_states.append((t_c, min(next_c, max_end)))
            raw_states.append((min(next_c, max_end), next_c))
        else:
            raw_states.append((t_c, next_c))

    if raw_states and raw_states[0][0] > 0.05:
        raw_states.insert(0, (0.0, raw_states[0][0]))

    # Initial frame-1 state
    root_hand_piv.rotation_euler = (0.0, 0.0, 0.0)
    root_hand_piv.keyframe_insert(data_path="rotation_euler", index=1, frame=1)
    for vh in voice_hands:
        vh["piv"].rotation_euler = (0.0, 0.0, 0.0)
        vh["piv"].scale = (0.0, 0.0, 0.0)
        vh["piv"].keyframe_insert(data_path="rotation_euler", index=1, frame=1)
        vh["piv"].keyframe_insert(data_path="scale", frame=1)
        vh["tip"].color = (0.95, 0.16, 0.22, 0.72)
        vh["tip"].keyframe_insert(data_path="color", frame=1)

    beam_const: list[set[int]] = [{1} for _ in poly_beams]
    for b_obj in poly_beams:
        b_obj.scale = (0.0, 0.0, 0.0)
        b_obj.color = (0.96, 0.62, 0.12, 0.0)
        b_obj.keyframe_insert(data_path="scale", frame=1)
        b_obj.keyframe_insert(data_path="color", frame=1)

    plaque_const: set[int] = {1}
    prev_root_ang = 0.0
    prev_root_kf = 1
    vh_angles = [0.0] * len(voice_hands)
    vh_active = [False] * len(voice_hands)
    vh_last_kf = [1] * len(voice_hands)
    prev_state = "IDLE"
    prev_beam_sig: tuple[tuple[int, int], ...] | None = None

    def _shortest_target(prev_ang: float, target_pc: int) -> float:
        base = _clock_angle_rad(target_pc)
        diff = (base - prev_ang + math.pi) % (2.0 * math.pi) - math.pi
        return prev_ang + diff

    def _ang_dist(a: float, target_pc: int) -> float:
        base = _clock_angle_rad(target_pc)
        return abs((base - a + math.pi) % (2.0 * math.pi) - math.pi)

    def _comma_at(t_sec: float) -> int:
        kv = 0
        for ct, ck in comma_pts:
            if t_sec >= ct - 1e-4:
                kv = ck
        return kv

    for t0, t1 in raw_states:
        probe_t = min(t1 - 0.008, t0 + 0.21) if (t1 - t0) > 0.02 else 0.5 * (t0 + t1)
        f0 = common.sec_to_frame(t0, fps)

        active = [n for n in notes if float(n["start_s"]) <= probe_t < float(n["end_s"])]
        active_pcs = sorted({int(n["step"]) % 53 for n in active})
        k_now = _comma_at(probe_t)

        # Update Root Hand + 5 Fanning Voice Hands cleanly with hold keyframes (zero snap-back!)
        if active:
            root_note = min(active, key=lambda n: int(n["step"]))
            root_pc = int(root_note["step"]) % 53
            other_pcs = [pc for pc in active_pcs if pc != root_pc][: len(voice_hands)]

            # Root hand with explicit hold before glide
            target_root_ang = _shortest_target(prev_root_ang, root_pc)
            if abs(target_root_ang - prev_root_ang) > 1e-4:
                f_hold_r = max(prev_root_kf + 1, f0 - 2)
                f_settle_r = min(total_frames, max(f_hold_r + 1, f0 + 2))
                if f_hold_r <= total_frames:
                    root_hand_piv.rotation_euler[1] = prev_root_ang
                    root_hand_piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_hold_r)
                root_hand_piv.rotation_euler[1] = target_root_ang
                root_hand_piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_settle_r)
                prev_root_ang = target_root_ang
                prev_root_kf = f_settle_r

            # Assign Voice Hands: match active hands greedily by shortest angular travel first
            assigned: dict[int, int] = {}  # v_idx -> pc
            unmatched_pcs = list(other_pcs)
            active_indices = [vi for vi in range(len(voice_hands)) if vh_active[vi]]
            free_indices = [vi for vi in range(len(voice_hands)) if not vh_active[vi]]

            # Greedy closest-pair matching among already-extended hands
            while active_indices and unmatched_pcs:
                best_pair = min(
                    ((_ang_dist(vh_angles[vi], pc), vi, pc) for vi in active_indices for pc in unmatched_pcs),
                    key=lambda x: x[0],
                )
                _, best_vi, best_pc = best_pair
                assigned[best_vi] = best_pc
                active_indices.remove(best_vi)
                unmatched_pcs.remove(best_pc)

            # Deploy retracted hands for remaining notes (retracted hands snap angle while still invisible at scale=0!)
            for pc in unmatched_pcs:
                if not free_indices:
                    break
                vi = free_indices.pop(0)
                assigned[vi] = pc
        else:
            assigned = {}

        for vi, vh in enumerate(voice_hands):
            piv = vh["piv"]
            tip = vh["tip"]
            if vi in assigned:
                pc = assigned[vi]
                rgb_v = common.vivid_53edo_color(pc)
                f_hold = max(vh_last_kf[vi] + 1, f0 - 2)
                f_settle = min(total_frames, max(f_hold + 1, f0 + 2))
                if not vh_active[vi]:
                    # Was retracted inside boss: aim to target angle while invisible, then extend straight out!
                    target_ang = _clock_angle_rad(pc)
                    if f_hold <= total_frames:
                        piv.rotation_euler[1] = target_ang
                        piv.scale = (0.0, 0.0, 0.0)
                        piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_hold)
                        piv.keyframe_insert(data_path="scale", frame=f_hold)
                        tip.color = (*rgb_v, 0.85)
                        tip.keyframe_insert(data_path="color", frame=f_hold)
                    piv.rotation_euler[1] = target_ang
                    piv.scale = (1.0, 1.0, 1.0)
                    piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_settle)
                    piv.keyframe_insert(data_path="scale", frame=f_settle)
                    tip.color = (*rgb_v, 0.90)
                    tip.keyframe_insert(data_path="color", frame=f_settle)
                    vh_angles[vi] = target_ang
                    vh_active[vi] = True
                    vh_last_kf[vi] = f_settle
                else:
                    target_ang = _shortest_target(vh_angles[vi], pc)
                    if abs(target_ang - vh_angles[vi]) > 1e-4 or tuple(round(c, 2) for c in tip.color[:3]) != tuple(round(c, 2) for c in rgb_v):
                        if f_hold <= total_frames:
                            piv.rotation_euler[1] = vh_angles[vi]
                            piv.scale = (1.0, 1.0, 1.0)
                            piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_hold)
                            piv.keyframe_insert(data_path="scale", frame=f_hold)
                            tip.keyframe_insert(data_path="color", frame=f_hold)
                        piv.rotation_euler[1] = target_ang
                        piv.scale = (1.0, 1.0, 1.0)
                        piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_settle)
                        piv.keyframe_insert(data_path="scale", frame=f_settle)
                        tip.color = (*rgb_v, 0.90)
                        tip.keyframe_insert(data_path="color", frame=f_settle)
                        vh_angles[vi] = target_ang
                        vh_last_kf[vi] = f_settle
            elif vh_active[vi]:
                # Smoothly retract unused hand back inside central brass hub while locking angle
                f_hold = max(vh_last_kf[vi] + 1, f0 - 2)
                f_settle = min(total_frames, max(f_hold + 1, f0 + 2))
                if f_hold <= total_frames:
                    piv.rotation_euler[1] = vh_angles[vi]
                    piv.scale = (1.0, 1.0, 1.0)
                    piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_hold)
                    piv.keyframe_insert(data_path="scale", frame=f_hold)
                piv.rotation_euler[1] = vh_angles[vi]
                piv.scale = (0.0, 0.0, 0.0)
                piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_settle)
                piv.keyframe_insert(data_path="scale", frame=f_settle)
                vh_active[vi] = False
                vh_last_kf[vi] = f_settle

        # Polygon edges: perimeter + root-anchored diagonals when >=4 voices
        edges: list[tuple[int, int]] = []
        if len(active_pcs) == 2:
            edges.append((active_pcs[0], active_pcs[1]))
        elif len(active_pcs) >= 3:
            m = len(active_pcs)
            for j in range(m):
                edges.append((active_pcs[j], active_pcs[(j + 1) % m]))
            if m >= 4:
                for j in range(2, m - 1):
                    edges.append((active_pcs[0], active_pcs[j]))

        beam_sig = tuple(edges[: len(poly_beams)])
        if beam_sig != prev_beam_sig:
            for b_i, b_obj in enumerate(poly_beams):
                if b_i < len(edges):
                    pa, pb = edges[b_i]
                    xa, za = _dial_xz(pa, BEAM_RADIUS)
                    xb, zb = _dial_xz(pb, BEAM_RADIUS)
                    vec = Vector((xb - xa, 0.0, zb - za))
                    dist = vec.length
                    if dist > 0.02:
                        quat = vec.normalized().to_track_quat("Z", "Y")
                        rgb_e = common.vivid_53edo_color((pb - pa) % 53)
                        b_obj.location = (xa, -0.022, za)
                        b_obj.rotation_euler = quat.to_euler()
                        b_obj.scale = (1.0, 1.0, dist)
                        b_obj.color = (*rgb_e, 0.88)
                        b_obj.keyframe_insert(data_path="location", frame=f0)
                        b_obj.keyframe_insert(data_path="rotation_euler", frame=f0)
                        b_obj.keyframe_insert(data_path="scale", frame=f0)
                        b_obj.keyframe_insert(data_path="color", frame=f0)
                        beam_const[b_i].add(f0)
                        continue

                b_obj.scale = (0.0, 0.0, 0.0)
                b_obj.color = (0.96, 0.62, 0.12, 0.0)
                b_obj.keyframe_insert(data_path="scale", frame=f0)
                b_obj.keyframe_insert(data_path="color", frame=f0)
                beam_const[b_i].add(f0)
            prev_beam_sig = beam_sig

        # Escutcheon readout plaque swap
        state_key = _classify_escutcheon_state(active_pcs, k_now)
        if state_key != prev_state:
            for pk, p_obj in plaques.items():
                is_on = pk == state_key
                p_obj.scale = (1.0, 1.0, 1.0) if is_on else (0.0, 0.0, 0.0)
                p_obj.color = (0.98, 0.80, 0.34, 0.72 if is_on else 0.0)
                p_obj.keyframe_insert(data_path="scale", frame=f0)
                p_obj.keyframe_insert(data_path="color", frame=f0)
            plaque_const.add(f0)
            prev_state = state_key

    # Set clean AUTO_CLAMPED BEZIER easing on all 6 hands so rotations never overshoot or flip
    for hand_obj in [root_hand_piv, *(vh["piv"] for vh in voice_hands)]:
        if hand_obj.animation_data and hand_obj.animation_data.action:
            for fc in hand_obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"

    for b_i, b_obj in enumerate(poly_beams):
        common.set_constant_segment(b_obj, "location", -1, beam_const[b_i])
        common.set_constant_segment(b_obj, "rotation_euler", -1, beam_const[b_i])
        common.set_constant_segment(b_obj, "scale", -1, beam_const[b_i])
        common.set_constant_segment(b_obj, "color", -1, beam_const[b_i])

    for p_obj in plaques.values():
        common.set_constant_segment(p_obj, "scale", -1, plaque_const)
        common.set_constant_segment(p_obj, "color", -1, plaque_const)


def build_instrument(
    mats: dict[str, bpy.types.Material],
    timeline: dict[str, Any],
    *,
    collection_name: str = "HarmonicClock53EDO",
    anchor_location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    anchor_rotation_z_deg: float = 0.0,
    anchor_scale: float = 1.0,
    include_stand: bool = True,
    orientation: str = "vertical",
) -> bpy.types.Object:
    """Build & animate the 53-Step Harmonic Ratio Astrolabe inside collection_name."""
    col = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(col)

    dial_rot = (-math.pi * 0.5, 0.0, 0.0) if orientation == "flat" else (0.0, 0.0, 0.0)
    dial_z = 0.25 if orientation == "flat" else DIAL_CENTER_Z
    dial_root = _new_empty(
        col,
        "Astrolabe53_DialRoot",
        location=(0.0, 0.0, dial_z),
        rotation_euler=dial_rot,
    )

    plaques: dict[str, bpy.types.Object] = {}
    if include_stand and orientation != "flat":
        _, plaques = _build_stand_and_escutcheon(col, mats)

    dial_data = _build_clock_dial(col, mats, dial_root)
    _animate_clock(timeline, dial_data, plaques)

    return common.parent_collection_to_anchor(
        col,
        f"{collection_name}_Anchor",
        location=anchor_location,
        rotation_z_deg=anchor_rotation_z_deg,
        scale=anchor_scale,
    )


def _tune_studio_look(scene: bpy.types.Scene, mats: dict[str, bpy.types.Material]) -> None:
    scene.view_settings.exposure = -0.34
    if scene.use_nodes and scene.node_tree:
        for node in scene.node_tree.nodes:
            if node.type == "GLARE":
                node.threshold = 1.15

    light_tweaks = {
        "KeyLight": (600.0, 3.4),
        "FillLight": (340.0, 3.8),
        "RimLight": (640.0, 3.0),
        "TopAccent": (300.0, 3.6),
    }
    for lname, (energy, size) in light_tweaks.items():
        lobj = bpy.data.objects.get(lname)
        if lobj and lobj.data:
            lobj.data.energy = energy
            lobj.data.size = size

    ped_bsdf = mats["PedestalWood"].node_tree.nodes.get("Principled BSDF")
    if ped_bsdf is not None:
        ped_bsdf.inputs["Roughness"].default_value = 0.58
        ped_bsdf.inputs["Specular IOR Level"].default_value = 0.16
        ped_bsdf.inputs["Coat Weight"].default_value = 0.02

    # Slightly restrain LuminousElement peak multiplier so etched 3D ratio fonts stay super crisp under AgX
    lum = mats.get("LuminousElement")
    if lum and lum.use_nodes:
        for node in lum.node_tree.nodes:
            if node.type == "MATH" and node.operation == "MULTIPLY":
                node.inputs[1].default_value = 6.2


def build_scene(taa_samples: int = 16) -> dict[str, Any]:
    """Assemble the standalone 09_harmonic_clock_53edo showcase scene."""
    scene = common.reset_scene(fps=24, res_x=1920, res_y=1080, taa_samples=taa_samples)
    mats = common.create_studio_materials()
    common.build_concert_stage(mats, pedestal_radius=1.65, pedestal_height=PEDESTAL_Z, light_target_z=1.18)
    _tune_studio_look(scene, mats)

    timeline = common.load_score_timeline(SCORE_PATH, WAV_PATH, fps=24)
    build_instrument(mats, timeline, collection_name="HarmonicClock53EDO")

    total_frames = int(timeline["total_frames"])
    # Subtle, ultra-readable front orbit keeping all 11 radial ratio labels crisp and unclipped
    cam_keyframes = [
        (1, (0.56, -4.05, 1.48)),
        (max(2, round(total_frames * 0.35)), (-0.42, -3.95, 1.54)),
        (max(3, round(total_frames * 0.72)), (0.36, -3.88, 1.44)),
        (total_frames, (0.0, -4.02, 1.50)),
    ]
    common.setup_orbit_camera(
        target_pos=(0.0, 0.0, 1.20),
        keyframes_cam_loc=cam_keyframes,
        lens_mm=34.0,
        dof_fstop=8.0,
    )
    return timeline


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    stills_only = "--stills-only" in argv
    render_vid = "--render-video" in argv

    taa = 8 if render_vid else 16
    timeline = build_scene(taa_samples=taa)
    common.save_blend(BLEND_PATH)
    print(f"[harmonic_clock_53edo] Saved blend: {BLEND_PATH}")

    if stills_only:
        frame_specs = [
            ("ratios", common.sec_to_frame(3.5, 24)),
            ("triad", common.sec_to_frame(6.0, 24)),
            ("polygon", common.sec_to_frame(10.2, 24)),
            ("comma", common.sec_to_frame(12.9, 24)),
        ]
        rendered = common.render_diagnostic_stills(frame_specs, OUT_DIR, "diag_clock")
        for p in rendered:
            print(f"[harmonic_clock_53edo] Diagnostic still: {p}")

    if render_vid:
        common.render_video(
            WEBM_PATH,
            WAV_PATH,
            int(timeline["total_frames"]),
            TMP_FRAMES_DIR,
            fps=24,
        )


if __name__ == "__main__":
    main()
