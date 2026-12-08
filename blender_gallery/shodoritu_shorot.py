"""Shodoritu Season 3 — III. Shorot (Clear Autumn Skies, Kashful & Bhatiali Boat)."""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_gallery import program_scroll, shodoritu_common  # noqa: E402

SEASON_KEY = "shorot"
START_S = 137.0
DUR_S = 3.0
FPS = 24
OUT_WEBM = shodoritu_common.OUT_DIR / "shodoritu_s3_shorot_3s.webm"
OUT_PNG = shodoritu_common.OUT_DIR / "shodoritu_s3_shorot_3s.png"


def _new_mesh_obj(
    col: bpy.types.Collection,
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    *,
    smooth: bool = True,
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
    return obj


def _tune_shorot_sky_and_water(scene: bpy.types.Scene, mats: dict[str, bpy.types.Material]) -> None:
    """Deepen sky to crisp azure-cerulean and enrich water to sparkling turquoise under AgX."""
    if scene.world and scene.world.use_nodes:
        wnodes = scene.world.node_tree.nodes
        bg = next((n for n in wnodes if n.type == "BACKGROUND"), None)
        if bg is not None:
            bg.inputs["Strength"].default_value = 1.08
        mr = next((n for n in wnodes if n.type == "MAP_RANGE"), None)
        if mr is not None:
            mr.inputs["From Min"].default_value = 0.495
            mr.inputs["From Max"].default_value = 0.595
        cr = next((n for n in wnodes if n.type == "VALTORGB"), None)
        if cr is not None:
            cr.color_ramp.elements[0].position = 0.02
            cr.color_ramp.elements[0].color = (0.20, 0.60, 0.96, 1.0)
            cr.color_ramp.elements[1].position = 0.94
            cr.color_ramp.elements[1].color = (0.015, 0.13, 0.60, 1.0)
            mid = cr.color_ramp.elements.new(0.42)
            mid.color = (0.05, 0.34, 0.88, 1.0)

    water_mat = mats.get("RiverWater")
    if water_mat and water_mat.use_nodes:
        bsdf = next((n for n in water_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.012, 0.28, 0.34, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.055
            bsdf.inputs["Specular IOR Level"].default_value = 0.58
            bsdf.inputs["Coat Weight"].default_value = 0.30

    shore_mat = mats.get("DistantShore")
    if shore_mat and shore_mat.use_nodes:
        cr = next((n for n in shore_mat.node_tree.nodes if n.type == "VALTORGB"), None)
        if cr is not None:
            cr.color_ramp.elements[0].color = (0.08, 0.18, 0.08, 1.0)
            cr.color_ramp.elements[1].color = (0.14, 0.28, 0.11, 1.0)


def _make_cumulus_material() -> bpy.types.Material:
    """Luminous sunlit ivory-white cumulus cloud shader with soft azure underside shading."""
    mat = bpy.data.materials.new("ShorotCumulusCloud")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Specular IOR Level"].default_value = 0.06
    bsdf.inputs["Subsurface Weight"].default_value = 0.60
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.96, 0.92)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    geom = nodes.new("ShaderNodeNewGeometry")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(geom.outputs["Normal"], sep.inputs["Vector"])

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2.8
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.60
    links.new(geom.outputs["Position"], noise.inputs["Vector"])

    mix_nz = nodes.new("ShaderNodeMix")
    mix_nz.data_type = "FLOAT"
    mix_nz.inputs["Factor"].default_value = 0.22
    links.new(sep.outputs["Z"], mix_nz.inputs["A"])
    links.new(noise.outputs["Fac"], mix_nz.inputs["B"])

    cr = nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.18
    cr.color_ramp.elements[0].color = (0.56, 0.76, 0.96, 1.0)
    cr.color_ramp.elements[1].position = 0.70
    cr.color_ramp.elements[1].color = (1.00, 0.99, 0.97, 1.0)
    links.new(mix_nz.outputs["Result"], cr.inputs["Fac"])
    links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(cr.outputs["Color"], bsdf.inputs["Emission Color"])

    em_mr = nodes.new("ShaderNodeMapRange")
    em_mr.clamp = True
    em_mr.inputs["From Min"].default_value = -0.2
    em_mr.inputs["From Max"].default_value = 0.85
    em_mr.inputs["To Min"].default_value = 0.30
    em_mr.inputs["To Max"].default_value = 0.95
    links.new(sep.outputs["Z"], em_mr.inputs["Value"])
    links.new(em_mr.outputs["Result"], bsdf.inputs["Emission Strength"])
    return mat


def _build_drifting_cumulus_clouds(col: bpy.types.Collection, total_frames: int) -> None:
    """Build multi-lobe billowing cumulus cloud banks drifting gently across the azure sky."""
    cloud_mat = _make_cumulus_material()
    rng = random.Random(303)

    cloud_specs = [
        (-0.8, 26.0, 4.35, 1.38, 1.25),   # Framed cleanly in central arch
        (3.4, 28.5, 4.90, 1.25, 0.95),    # Central-right cumulus edge
        (-8.2, 24.5, 4.15, 1.48, 1.15),   # Framed inside left wing arch
        (8.4, 24.8, 4.25, 1.45, 1.00),    # Framed inside right wing arch
        (-4.8, 22.5, 7.20, 1.65, 1.35),   # Floating above left roofline
        (4.6, 23.0, 7.50, 1.60, 1.10),    # Floating above right roofline
    ]

    for idx, (cx, cy, cz, scale, drift_dx) in enumerate(cloud_specs):
        bm = bmesh.new()
        n_puffs = 14
        for p_i in range(n_puffs):
            u = (p_i / float(n_puffs - 1)) * 2.0 - 1.0
            px = u * 1.95 * scale + rng.uniform(-0.22, 0.22) * scale
            py = rng.uniform(-0.52, 0.52) * scale
            arch_h = max(0.15, 1.0 - 0.72 * (u ** 2))
            pz = 0.34 * arch_h * scale + rng.uniform(0.0, 0.42) * scale
            r_puff = (0.46 + 0.40 * arch_h + rng.uniform(-0.08, 0.14)) * scale
            mat_p = Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((1.28, 0.88, 0.78, 1.0))
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r_puff, matrix=mat_p)

        for b_i in range(5):
            bx = (-1.4 + b_i * 0.7) * scale
            mat_b = Matrix.Translation((bx, 0.0, 0.04 * scale)) @ Matrix.Diagonal((1.4, 0.95, 0.42, 1.0))
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.60 * scale, matrix=mat_b)

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        c_obj = _new_mesh_obj(col, f"ShorotCumulus_{idx}", bm, [cloud_mat], smooth=True)
        c_obj.visible_shadow = False
        c_obj.location = (cx, cy, cz)
        c_obj.keyframe_insert(data_path="location", frame=1)
        c_obj.location = (cx + drift_dx, cy, cz + 0.05)
        c_obj.keyframe_insert(data_path="location", frame=max(2, total_frames))
        if c_obj.animation_data and c_obj.animation_data.action:
            for fc in c_obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"


def _build_sunlit_terracotta_riverbanks(col: bpy.types.Collection) -> None:
    """Build continuous sunlit terracotta-ochre riverbanks extending off-screen on both sides."""
    bank_mat = shodoritu_common._make_procedural_terracotta(
        "ShorotSunlitRiverbank",
        (0.68, 0.30, 0.12),
        dark_factor=0.68,
        wetness=0.05,
        rough_base=0.64,
        noise_scale=2.0,
        bump_dist=0.022,
    )
    grass_mat = shodoritu_common._make_procedural_terracotta(
        "ShorotAutumnGrass",
        (0.22, 0.42, 0.12),
        dark_factor=0.66,
        wetness=0.0,
        rough_base=0.72,
        noise_scale=3.4,
        bump_dist=0.012,
    )

    bank_defs = [
        ("LeftSunlitRiverbank", -1.0, 4.9, 17.5),
        ("RightSunlitRiverbank", 1.0, 4.9, 17.0),
    ]
    for b_name, side_sign, y_start, y_end in bank_defs:
        bm_clay = bmesh.new()
        bm_grass = bmesh.new()
        n_y, n_x = 20, 10
        grid_clay: list[list[bmesh.types.BMVert]] = []
        grid_grass: list[list[bmesh.types.BMVert]] = []
        for j in range(n_y + 1):
            v = j / float(n_y)
            py = y_start + (y_end - y_start) * v
            # Continuous shore curving outward downstream, extending to X=±26 (off-screen!)
            x_shore = side_sign * (1.85 + 1.15 * (v ** 1.25) + 0.32 * math.sin(v * math.pi * 1.4))
            x_back = side_sign * 26.0
            row_c, row_g = [], []
            for i in range(n_x + 1):
                u = i / float(n_x)
                px = x_shore + (x_back - x_shore) * (u ** 1.35)
                if u < 0.15:
                    pz = shodoritu_common.WATER_Z - 0.16 + (u / 0.15) * 0.42
                else:
                    bluff = 0.26 + 0.34 * math.sin(min(1.0, (u - 0.15) * 2.2) * math.pi * 0.5)
                    undul = 0.08 * math.sin(v * 7.5 + u * 5.0)
                    pz = shodoritu_common.WATER_Z + bluff + undul
                row_c.append(bm_clay.verts.new((px, py, pz)))
                # Grass starts well back from the exposed sunlit terracotta clay shoreline!
                if i >= 4:
                    row_g.append(bm_grass.verts.new((px, py, pz + 0.022)))
            grid_clay.append(row_c)
            grid_grass.append(row_g)

        for j in range(n_y):
            for i in range(n_x):
                bm_clay.faces.new((grid_clay[j][i], grid_clay[j][i + 1], grid_clay[j + 1][i + 1], grid_clay[j + 1][i]))
            for i in range(len(grid_grass[j]) - 1):
                bm_grass.faces.new((grid_grass[j][i], grid_grass[j][i + 1], grid_grass[j + 1][i + 1], grid_grass[j + 1][i]))

        bmesh.ops.recalc_face_normals(bm_clay, faces=bm_clay.faces)
        bmesh.ops.recalc_face_normals(bm_grass, faces=bm_grass.faces)
        _new_mesh_obj(col, b_name, bm_clay, [bank_mat], smooth=True)
        _new_mesh_obj(col, f"{b_name}_Grass", bm_grass, [grass_mat], smooth=True)


def _make_kashful_materials() -> tuple[bpy.types.Material, bpy.types.Material]:
    """Create green reed stem material and feathery ivory-white kashful plume material."""
    stem_mat = shodoritu_common._make_procedural_terracotta(
        "KashfulStem",
        (0.24, 0.42, 0.14),
        dark_factor=0.70,
        wetness=0.0,
        rough_base=0.58,
        noise_scale=6.0,
        bump_dist=0.004,
    )

    plume_mat = bpy.data.materials.new("KashfulPlumeWhite")
    plume_mat.use_nodes = True
    nt = plume_mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.96, 0.94, 0.89, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.64
    bsdf.inputs["Subsurface Weight"].default_value = 0.55
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.96, 0.90)
    bsdf.inputs["Sheen Weight"].default_value = 0.75
    bsdf.inputs["Sheen Roughness"].default_value = 0.35
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.97, 0.90, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.22
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return stem_mat, plume_mat


def _add_single_kashful_stalk(
    bm_stem: bmesh.types.BMesh,
    bm_plume: bmesh.types.BMesh,
    base_pos: Vector,
    height: float,
    lean_vec: Vector,
    rng: random.Random,
) -> None:
    """Build one slender curved reed stalk + feathery multi-tuft white Kashful plume."""
    n_seg = 6
    pts: list[Vector] = []
    for i in range(n_seg + 1):
        t = i / float(n_seg)
        p = base_pos + Vector((lean_vec.x * (t ** 1.45), lean_vec.y * (t ** 1.45), height * t))
        pts.append(p)

    for i in range(n_seg):
        t0 = i / float(n_seg)
        t1 = (i + 1) / float(n_seg)
        r0 = 0.011 * (1.0 - 0.52 * t0)
        r1 = 0.011 * (1.0 - 0.52 * t1)
        shodoritu_common._add_cylinder_between(bm_stem, pts[i], pts[i + 1], r0, r1, n_sides=6)

    for side in (-1.0, 1.0):
        leaf_base = pts[1].lerp(pts[2], 0.4)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        ldir = Vector((math.cos(ang) * side, math.sin(ang) * side, 0.25)).normalized()
        l_mid = leaf_base + ldir * 0.22 + Vector((0.0, 0.0, 0.08))
        l_tip = leaf_base + ldir * 0.42 + Vector((0.0, 0.0, -0.06))
        v0 = bm_stem.verts.new(leaf_base + Vector((0.0, 0.012, 0.0)))
        v1 = bm_stem.verts.new(leaf_base - Vector((0.0, 0.012, 0.0)))
        v2 = bm_stem.verts.new(l_mid + Vector((0.0, 0.014, 0.0)))
        v3 = bm_stem.verts.new(l_mid - Vector((0.0, 0.014, 0.0)))
        v4 = bm_stem.verts.new(l_tip)
        bm_stem.faces.new((v0, v1, v3, v2))
        bm_stem.faces.new((v2, v3, v4))

    p_start = pts[-3].lerp(pts[-2], 0.35)
    p_tip = pts[-1] + (pts[-1] - pts[-2]).normalized() * (height * 0.24)
    axis = (p_tip - p_start).normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(axis.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    u_ax = axis.cross(ref).normalized()
    v_ax = axis.cross(u_ax).normalized()

    n_tufts = 11
    for t_i in range(n_tufts):
        u = t_i / float(n_tufts - 1)
        center = p_start.lerp(p_tip, u)
        env = math.sin(math.pi * (0.12 + 0.85 * u)) ** 0.85
        n_rays = 4 if u < 0.82 else 2
        for r_i in range(n_rays):
            ang = (t_i * 2.39996) + (2.0 * math.pi * r_i / n_rays) + rng.uniform(-0.25, 0.25)
            out_dir = (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * (0.65 + 0.35 * env) + axis * 0.85
            out_dir.normalize()
            tuft_len = (0.14 + 0.16 * env) * (height / 1.55)
            tuft_tip = center + out_dir * tuft_len
            shodoritu_common._add_cylinder_between(bm_plume, center, tuft_tip, 0.022 * env + 0.007, 0.003, n_sides=5)


def _build_swaying_kashful_clusters(col: bpy.types.Collection, total_frames: int) -> None:
    """Build animated gently swaying feathery white Kashful reed clusters along both sunlit riverbanks."""
    stem_mat, plume_mat = _make_kashful_materials()
    rng = random.Random(137)

    cluster_specs = [
        # Left sunlit riverbank
        (-2.25, 5.55, -0.20, 1.48, 9),
        (-2.90, 6.40, -0.10, 1.72, 11),
        (-2.55, 7.65, -0.10, 1.66, 11),
        (-3.35, 8.85, -0.05, 1.82, 12),
        (-3.10, 10.30, -0.06, 1.76, 10),
        (-4.25, 7.15, -0.02, 1.68, 9),
        (-5.65, 8.60, 0.02, 1.58, 9),
        # Right sunlit riverbank
        (2.20, 5.65, -0.20, 1.46, 9),
        (2.85, 6.60, -0.10, 1.70, 11),
        (2.55, 7.85, -0.10, 1.64, 11),
        (3.30, 9.05, -0.05, 1.78, 12),
        (3.10, 10.50, -0.06, 1.72, 10),
        (4.25, 7.35, -0.02, 1.65, 9),
        (5.60, 8.80, 0.02, 1.55, 9),
    ]

    for idx, (cx, cy, cz, mean_h, n_stalks) in enumerate(cluster_specs):
        bm_stem = bmesh.new()
        bm_plume = bmesh.new()
        for _ in range(n_stalks):
            ox = rng.uniform(-0.36, 0.36)
            oy = rng.uniform(-0.32, 0.32)
            sh = mean_h * rng.uniform(0.76, 1.18)
            lean = Vector((rng.uniform(-0.28, 0.28), rng.uniform(-0.20, 0.24), 0.0))
            _add_single_kashful_stalk(bm_stem, bm_plume, Vector((ox, oy, 0.0)), sh, lean, rng)

        bmesh.ops.recalc_face_normals(bm_stem, faces=bm_stem.faces)
        bmesh.ops.recalc_face_normals(bm_plume, faces=bm_plume.faces)

        pivot = bpy.data.objects.new(f"KashfulClusterPivot_{idx}", None)
        pivot.location = (cx, cy, cz)
        col.objects.link(pivot)

        s_obj = _new_mesh_obj(col, f"KashfulStems_{idx}", bm_stem, [stem_mat], smooth=True)
        p_obj = _new_mesh_obj(col, f"KashfulPlumes_{idx}", bm_plume, [plume_mat], smooth=True)
        s_obj.parent = pivot
        p_obj.parent = pivot

        phase = idx * 0.65
        for fnum in range(1, total_frames + 1, 6):
            t = (fnum - 1) / float(max(1, total_frames - 1))
            sway_x = math.radians(4.8 * math.sin(2.0 * math.pi * t + phase) + 1.8 * math.cos(4.0 * math.pi * t + phase))
            sway_y = math.radians(6.2 * math.cos(2.0 * math.pi * t + phase * 0.7))
            pivot.rotation_euler = Euler((sway_x, sway_y, 0.0), "XYZ")
            pivot.keyframe_insert(data_path="rotation_euler", frame=fnum)
        pivot.rotation_euler = Euler(
            (
                math.radians(4.8 * math.sin(2.0 * math.pi + phase) + 1.8 * math.cos(4.0 * math.pi + phase)),
                math.radians(6.2 * math.cos(2.0 * math.pi + phase * 0.7)),
                0.0,
            ),
            "XYZ",
        )
        pivot.keyframe_insert(data_path="rotation_euler", frame=max(2, total_frames))
        if pivot.animation_data and pivot.animation_data.action:
            for fc in pivot.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"


def _build_bhatiali_boat(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> bpy.types.Object:
    """Build traditional curved wooden Bengal Bhatiali country boat (Nouka) bobbing on turquoise river."""
    boat_pivot = bpy.data.objects.new("BhatialiBoatPivot", None)
    base_loc = Vector((0.15, 7.80, shodoritu_common.WATER_Z + 0.03))
    base_rot_z = math.radians(-24.0)
    boat_pivot.location = base_loc
    boat_pivot.rotation_euler = (0.0, 0.0, base_rot_z)
    col.objects.link(boat_pivot)

    hull_mat = shodoritu_common._make_procedural_terracotta(
        "NoukaTeakHull",
        (0.36, 0.15, 0.05),
        dark_factor=0.65,
        wetness=0.22,
        rough_base=0.36,
        noise_scale=5.0,
        bump_dist=0.004,
    )
    tar_mat = shodoritu_common._make_procedural_terracotta(
        "NoukaTarKeel",
        (0.04, 0.035, 0.035),
        dark_factor=0.60,
        wetness=0.45,
        rough_base=0.26,
        noise_scale=4.0,
        bump_dist=0.005,
    )
    canopy_mat = mats.get("BambooWood", mats["AntiqueSpruce"])

    bm_hull = bmesh.new()
    n_u, n_prof = 24, 9
    hull_rings: list[list[bmesh.types.BMVert]] = []
    for i in range(n_u):
        u = i / float(n_u - 1)
        s = 2.0 * u - 1.0
        lx = 1.98 * s
        keel_z = -0.14 + 0.58 * (abs(s) ** 2.30)
        sheer_z = 0.24 + 0.54 * (abs(s) ** 2.45)
        half_beam = max(0.012, 0.48 * math.cos(0.5 * math.pi * s) ** 0.72)

        ring: list[bmesh.types.BMVert] = []
        for k in range(n_prof):
            v = k / float(n_prof - 1)
            ang = math.pi * v
            py = -half_beam * math.cos(ang)
            pz = sheer_z - (sheer_z - keel_z) * math.sin(ang)
            ring.append(bm_hull.verts.new((lx, py, pz)))
        hull_rings.append(ring)

    for i in range(n_u - 1):
        r0 = hull_rings[i]
        r1 = hull_rings[i + 1]
        for k in range(n_prof - 1):
            bm_hull.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))

    for side in (-1.0, 1.0):
        pts_rail = []
        for i in range(n_u):
            s = 2.0 * (i / float(n_u - 1)) - 1.0
            lx = 1.98 * s
            sheer_z = 0.24 + 0.54 * (abs(s) ** 2.45)
            hb = max(0.012, 0.48 * math.cos(0.5 * math.pi * s) ** 0.72)
            pts_rail.append(Vector((lx, side * hb, sheer_z)))
        for i in range(n_u - 1):
            shodoritu_common._add_cylinder_between(bm_hull, pts_rail[i], pts_rail[i + 1], 0.025, 0.025, n_sides=8, mat_idx=1)

    for tx in (-0.85, -0.35, 0.35, 0.90):
        s = tx / 1.98
        hb = max(0.04, 0.44 * math.cos(0.5 * math.pi * s) ** 0.72)
        tz = 0.16 + 0.30 * (abs(s) ** 2.45)
        bmesh.ops.create_cube(
            bm_hull,
            size=1.0,
            matrix=Matrix.Translation((tx, 0.0, tz)) @ Matrix.Diagonal((0.14, hb * 1.90, 0.03, 1.0)),
        )

    bmesh.ops.recalc_face_normals(bm_hull, faces=bm_hull.faces)
    hull_obj = _new_mesh_obj(col, "BhatialiBoatHull", bm_hull, [hull_mat, tar_mat], smooth=True)
    hull_obj.parent = boat_pivot

    bm_chhoi = bmesh.new()
    n_cx, n_ca = 10, 14
    c_rings: list[list[bmesh.types.BMVert]] = []
    for i in range(n_cx + 1):
        u = i / float(n_cx)
        cx = -0.68 + u * 1.08
        s = cx / 1.98
        hb = 0.44 * (math.cos(0.5 * math.pi * s) ** 0.72)
        base_z = 0.21 + 0.25 * (abs(s) ** 2.45)
        arch_h = 0.48 + 0.06 * math.sin(math.pi * u)
        ring = []
        for k in range(n_ca + 1):
            ang = math.pi * (k / float(n_ca))
            cy = -hb * math.cos(ang)
            cz = base_z + arch_h * math.sin(ang)
            ring.append(bm_chhoi.verts.new((cx, cy, cz)))
        c_rings.append(ring)
    for i in range(n_cx):
        for k in range(n_ca):
            bm_chhoi.faces.new((c_rings[i][k], c_rings[i + 1][k], c_rings[i + 1][k + 1], c_rings[i][k + 1]))
    bmesh.ops.recalc_face_normals(bm_chhoi, faces=bm_chhoi.faces)
    chhoi_obj = _new_mesh_obj(col, "BhatialiBoatChhoi", bm_chhoi, [canopy_mat], smooth=True)
    solid = chhoi_obj.modifiers.new("Solidify", "SOLIDIFY")
    solid.thickness = 0.025
    chhoi_obj.parent = boat_pivot

    bm_oar = bmesh.new()
    p_oar_in = Vector((-0.55, -0.32, 0.30))
    p_oar_out = Vector((-1.68, -0.70, -0.06))
    shodoritu_common._add_cylinder_between(bm_oar, p_oar_in, p_oar_out, 0.018, 0.014, n_sides=10)
    bmesh.ops.create_cube(
        bm_oar,
        size=1.0,
        matrix=Matrix.Translation(p_oar_out)
        @ Matrix.Rotation(math.radians(18.0), 4, "Z")
        @ Matrix.Rotation(math.radians(16.0), 4, "Y")
        @ Matrix.Diagonal((0.46, 0.12, 0.016, 1.0)),
    )
    bmesh.ops.recalc_face_normals(bm_oar, faces=bm_oar.faces)
    oar_obj = _new_mesh_obj(col, "BhatialiBoatOar", bm_oar, [mats["WarmMahogany"]], smooth=True)
    oar_obj.parent = boat_pivot

    for fnum in range(1, total_frames + 1, 6):
        t = (fnum - 1) / float(max(1, total_frames - 1))
        heave = 0.032 * math.sin(2.0 * math.pi * t)
        roll = math.radians(2.2 * math.sin(2.0 * math.pi * t + 0.6))
        pitch = math.radians(1.5 * math.cos(2.0 * math.pi * t + 0.2))
        yaw = base_rot_z + math.radians(1.4 * math.sin(2.0 * math.pi * t))
        boat_pivot.location = (base_loc.x, base_loc.y, base_loc.z + heave)
        boat_pivot.rotation_euler = (roll, pitch, yaw)
        boat_pivot.keyframe_insert(data_path="location", frame=fnum)
        boat_pivot.keyframe_insert(data_path="rotation_euler", frame=fnum)

    boat_pivot.location = (base_loc.x, base_loc.y, base_loc.z)
    boat_pivot.rotation_euler = (
        math.radians(2.2 * math.sin(0.6)),
        math.radians(1.5 * math.cos(0.2)),
        base_rot_z,
    )
    boat_pivot.keyframe_insert(data_path="location", frame=max(2, total_frames))
    boat_pivot.keyframe_insert(data_path="rotation_euler", frame=max(2, total_frames))
    if boat_pivot.animation_data and boat_pivot.animation_data.action:
        for fc in boat_pivot.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
    return boat_pivot


def build_scene(*, samples: int = 20) -> dict[str, Any]:
    """Build Season 3 — III. Shorot (Clear Autumn Skies, Kashful, Bhatiali Boat & Trio)."""
    pal = shodoritu_common.get_season_palette(
        SEASON_KEY,
        start_s=START_S,
        dur_s=DUR_S,
        sky_horizon_color=(0.20, 0.60, 0.96),
        sky_zenith_color=(0.015, 0.13, 0.60),
        sky_strength=1.08,
        sun_color=(1.00, 0.96, 0.86),
        sun_energy=4.2,
        sun_elevation_deg=42.0,
        sun_azimuth_deg=36.0,
        fill_color=(0.82, 0.92, 1.00),
        fill_energy=640.0,
        rim_color=(1.00, 0.95, 0.85),
        rim_energy=760.0,
        water_color=(0.012, 0.28, 0.34),
        water_roughness=0.055,
        water_wave_scale=3.0,
        water_wave_strength=0.14,
        terracotta_tint=(0.48, 0.15, 0.06),
        prodip_energy=22.0,
        exposure=-0.34,
        camera_target=(0.10, 1.15, 1.18),
        camera_orbit_az_deg=(-5.0, 5.0),
        camera_dist=10.4,
        camera_z=(3.18, 3.36),
        camera_lens_mm=28.5,
    )
    rig = shodoritu_common.build_bengal_pavilion_base(
        pal,
        start_s=START_S,
        dur_s=DUR_S,
        fps=FPS,
        width=1280,
        height=720,
        samples=samples,
        reset=True,
    )
    mats = rig["mats"]
    col = rig["collection"]
    total_frames = int(rig["total_frames"])

    _tune_shorot_sky_and_water(bpy.context.scene, mats)
    _build_drifting_cumulus_clouds(col, total_frames)
    _build_sunlit_terracotta_riverbanks(col)
    _build_swaying_kashful_clusters(col, total_frames)
    _build_bhatiali_boat(col, mats, total_frames)

    # Shorot Trio: Glowing Harp (mid-left), Dotara (foreground-left), Concert/Velvet Silver Flute (foreground-right)
    harp_tl = shodoritu_common.slice_score_timeline(
        season_key=SEASON_KEY, start_s=START_S, dur_s=DUR_S, track_ids={"harp", "piano"}, fps=FPS
    )
    dotara_tl = shodoritu_common.slice_score_timeline(
        season_key=SEASON_KEY, start_s=START_S, dur_s=DUR_S, track_ids={"dotara"}, fps=FPS
    )
    flute_tl = shodoritu_common.slice_score_timeline(
        season_key=SEASON_KEY, start_s=START_S, dur_s=DUR_S, track_ids={"flute", "bansuri", "slow_strings"}, fps=FPS
    )

    shodoritu_common.place_harp((-2.18, -0.05), rot_z=30.0, scale=0.96, timeline=harp_tl, mats=mats)
    shodoritu_common.build_dotara((-0.82, -1.28), rot_z=18.0, scale=1.26, timeline=dotara_tl, mats=mats)
    shodoritu_common.build_flute((1.22, -1.18), rot_z=-24.0, scale=1.34, style="silver", timeline=flute_tl, mats=mats)

    return rig


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render Shodoritu Season 3 (Shorot) 3s 3D preview.")
    parser.add_argument("--samples", type=int, default=20, help="EEVEE Next TAA samples")
    parser.add_argument("--preview-frame", type=int, default=0, help="If >0, render single diagnostic PNG only")
    return parser.parse_args(argv)


def main() -> None:
    args = _parse_args()
    build_scene(samples=args.samples)
    if args.preview_frame > 0:
        scene = bpy.context.scene
        scene.frame_set(max(1, min(scene.frame_end, args.preview_frame)))
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(OUT_PNG)
        bpy.ops.render.render(write_still=True)
        print(f"[shorot] Rendered single preview frame {args.preview_frame} -> {OUT_PNG}")
        return

    scroll = program_scroll.build_shodoritu_scroll_spec(SEASON_KEY, START_S, DUR_S)
    shodoritu_common.render_season_clip(
        SEASON_KEY,
        START_S,
        DUR_S,
        OUT_WEBM,
        OUT_PNG,
        scroll_spec=scroll,
        fps=FPS,
        width=1280,
        height=720,
        samples=args.samples,
    )


if __name__ == "__main__":
    main()
