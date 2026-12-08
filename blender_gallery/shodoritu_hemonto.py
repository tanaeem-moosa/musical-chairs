"""Shodoritu Season 4 — IV. Hemonto (Harvest Gold, Swaying Paddy, Terracotta Lanterns & Baul Spirit)."""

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

SEASON_KEY = "hemonto"
START_S = 188.0
DUR_S = 3.0
FPS = 24
OUT_WEBM = shodoritu_common.OUT_DIR / "shodoritu_s4_hemonto_3s.webm"
OUT_PNG = shodoritu_common.OUT_DIR / "shodoritu_s4_hemonto_3s.png"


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


def _tune_hemonto_sunset_sky_and_water(scene: bpy.types.Scene, mats: dict[str, bpy.types.Material]) -> None:
    """Tune world sky into rich honeyed amber-gold sunset & twilight indigo zenith under AgX."""
    if scene.world and scene.world.use_nodes:
        wnodes = scene.world.node_tree.nodes
        bg = next((n for n in wnodes if n.type == "BACKGROUND"), None)
        if bg is not None:
            bg.inputs["Strength"].default_value = 0.92
        mr = next((n for n in wnodes if n.type == "MAP_RANGE"), None)
        if mr is not None:
            mr.inputs["From Min"].default_value = 0.495
            mr.inputs["From Max"].default_value = 0.590
        cr = next((n for n in wnodes if n.type == "VALTORGB"), None)
        if cr is not None:
            cr.color_ramp.elements[0].position = 0.02
            cr.color_ramp.elements[0].color = (0.94, 0.30, 0.03, 1.0)
            cr.color_ramp.elements[1].position = 0.94
            cr.color_ramp.elements[1].color = (0.09, 0.07, 0.22, 1.0)
            mid = cr.color_ramp.elements.new(0.38)
            mid.color = (0.64, 0.22, 0.05, 1.0)

    water_mat = mats.get("RiverWater")
    if water_mat and water_mat.use_nodes:
        bsdf = next((n for n in water_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.16, 0.07, 0.015, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.07
            bsdf.inputs["Specular IOR Level"].default_value = 0.62
            bsdf.inputs["Coat Weight"].default_value = 0.35

    shore_mat = mats.get("DistantShore")
    if shore_mat and shore_mat.use_nodes:
        cr = next((n for n in shore_mat.node_tree.nodes if n.type == "VALTORGB"), None)
        if cr is not None:
            cr.color_ramp.elements[0].color = (0.28, 0.16, 0.03, 1.0)
            cr.color_ramp.elements[1].color = (0.48, 0.28, 0.05, 1.0)


def _build_golden_sunset_and_amber_shafts(
    col: bpy.types.Collection,
    total_frames: int,
) -> None:
    """Add glowing golden-hour sunset sun with soft aura, amber shafts, and warm harvest motes."""
    # Glowing low golden-hour sun orb with soft amber radial glow
    sun_mat = bpy.data.materials.new("HemontoSunsetOrb")
    sun_mat.use_nodes = True
    nt = sun_mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.48, 0.08, 1.0)
    em.inputs["Strength"].default_value = 3.2
    links.new(em.outputs["Emission"], out.inputs["Surface"])

    bm_sun = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sun, u_segments=24, v_segments=14, radius=1.55)
    bmesh.ops.recalc_face_normals(bm_sun, faces=bm_sun.faces)
    sun_orb = _new_mesh_obj(col, "HemontoSunsetDisc", bm_sun, [sun_mat], smooth=True)
    sun_orb.location = (-13.2, 35.0, 5.1)
    sun_orb.visible_shadow = False

    # Soft additive-transparent slanting amber sunbeam shafts
    beam_mat = bpy.data.materials.new("HemontoAmberSunbeam")
    beam_mat.use_nodes = True
    beam_mat.surface_render_method = "BLENDED"
    bnt = beam_mat.node_tree
    bnodes = bnt.nodes
    blinks = bnt.links
    bnodes.clear()

    bout = bnodes.new("ShaderNodeOutputMaterial")
    add = bnodes.new("ShaderNodeAddShader")
    transp = bnodes.new("ShaderNodeBsdfTransparent")
    emit = bnodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (1.00, 0.56, 0.12, 1.0)

    lw = bnodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.52
    inv = bnodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    blinks.new(lw.outputs["Facing"], inv.inputs[1])

    tc = bnodes.new("ShaderNodeTexCoord")
    sep = bnodes.new("ShaderNodeSeparateXYZ")
    blinks.new(tc.outputs["Generated"], sep.inputs["Vector"])

    mr_z = bnodes.new("ShaderNodeMapRange")
    mr_z.clamp = True
    mr_z.inputs["From Min"].default_value = 0.05
    mr_z.inputs["From Max"].default_value = 0.92
    mr_z.inputs["To Min"].default_value = 0.22
    mr_z.inputs["To Max"].default_value = 1.0
    blinks.new(sep.outputs["Z"], mr_z.inputs["Value"])

    mul_f = bnodes.new("ShaderNodeMath")
    mul_f.operation = "MULTIPLY"
    blinks.new(inv.outputs["Value"], mul_f.inputs[0])
    blinks.new(mr_z.outputs["Result"], mul_f.inputs[1])

    mul_s = bnodes.new("ShaderNodeMath")
    mul_s.operation = "MULTIPLY"
    mul_s.inputs[1].default_value = 0.24
    blinks.new(mul_f.outputs["Value"], mul_s.inputs[0])

    blinks.new(mul_s.outputs["Value"], emit.inputs["Strength"])
    blinks.new(transp.outputs["BSDF"], add.inputs[0])
    blinks.new(emit.outputs["Emission"], add.inputs[1])
    blinks.new(add.outputs["Shader"], bout.inputs["Surface"])

    # 3 slanted amber light shafts cutting from upper-left sunset across paddy & courtyard
    beam_specs = [
        (-2.6, 2.3, 2.55, 0.58, 1.35, 8.2, 54.0, -34.0),
        (-0.5, 2.7, 2.75, 0.72, 1.55, 8.8, 56.0, -35.0),
        (1.4, 2.9, 2.65, 0.55, 1.28, 8.0, 54.0, -32.0),
    ]
    for idx, (bx, by, bz, r_top, r_bot, length, rx_deg, ry_deg) in enumerate(beam_specs):
        bm_b = bmesh.new()
        bmesh.ops.create_cone(
            bm_b,
            cap_ends=False,
            cap_tris=False,
            segments=20,
            radius1=r_bot,
            radius2=r_top,
            depth=length,
        )
        bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
        b_obj = _new_mesh_obj(col, f"HemontoSunbeam_{idx}", bm_b, [beam_mat], smooth=True)
        b_obj.location = (bx, by, bz)
        b_obj.rotation_euler = (math.radians(rx_deg), math.radians(ry_deg), 0.0)
        b_obj.visible_shadow = False

    # Gentle warm floating golden harvest motes
    mote_mat = bpy.data.materials.new("HemontoGoldenMote")
    mote_mat.use_nodes = True
    mnt = mote_mat.node_tree
    mnt.nodes.clear()
    mout = mnt.nodes.new("ShaderNodeOutputMaterial")
    mem = mnt.nodes.new("ShaderNodeEmission")
    mem.inputs["Color"].default_value = (1.0, 0.74, 0.22, 1.0)
    mem.inputs["Strength"].default_value = 5.5
    mnt.links.new(mem.outputs["Emission"], mout.inputs["Surface"])

    rng = random.Random(188)
    for m_i in range(20):
        bm_m = bmesh.new()
        bmesh.ops.create_icosphere(bm_m, subdivisions=1, radius=rng.uniform(0.012, 0.020))
        m_obj = _new_mesh_obj(col, f"HemontoMote_{m_i}", bm_m, [mote_mat], smooth=True)
        m_obj.visible_shadow = False
        x0 = rng.uniform(-3.8, 3.8)
        y0 = rng.uniform(-1.6, 4.0)
        z0 = rng.uniform(0.45, 2.35)
        for fnum in range(1, total_frames + 1, 12):
            t = (fnum - 1) / float(max(1, total_frames - 1))
            dx = 0.22 * math.sin(2.0 * math.pi * t + m_i * 0.8)
            dz = 0.16 * math.cos(2.0 * math.pi * t + m_i * 1.1) + 0.12 * t
            m_obj.location = (x0 + dx, y0, z0 + dz)
            m_obj.keyframe_insert(data_path="location", frame=fnum)


def _make_paddy_materials() -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """Create rich earthen terrace bund, golden straw stalk, and deep ripe harvest-gold grain materials."""
    earth_mat = shodoritu_common._make_procedural_terracotta(
        "HemontoTerraceEarth",
        (0.24, 0.12, 0.05),
        dark_factor=0.60,
        wetness=0.04,
        rough_base=0.80,
        noise_scale=2.8,
        bump_dist=0.018,
    )
    stalk_mat = shodoritu_common._make_procedural_terracotta(
        "HemontoGoldenStalk",
        (0.62, 0.38, 0.05),
        dark_factor=0.68,
        wetness=0.0,
        rough_base=0.52,
        noise_scale=6.0,
        bump_dist=0.005,
    )

    grain_mat = bpy.data.materials.new("HemontoRipePaddyGold")
    grain_mat.use_nodes = True
    nt = grain_mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.86, 0.50, 0.045, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.44
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Subsurface Weight"].default_value = 0.14
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.65, 0.15)
    bsdf.inputs["Sheen Weight"].default_value = 0.45
    bsdf.inputs["Emission Color"].default_value = (0.95, 0.55, 0.06, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.05
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return earth_mat, stalk_mat, grain_mat


def _add_paddy_stalk(
    bm_stalk: bmesh.types.BMesh,
    bm_grain: bmesh.types.BMesh,
    base_pos: Vector,
    height: float,
    droop_dir: Vector,
    rng: random.Random,
) -> None:
    """Build one golden ripe paddy stalk arching gracefully under heavy beaded grain panicle."""
    d_hor = Vector((droop_dir.x, droop_dir.y, 0.0))
    if d_hor.length < 1e-4:
        d_hor = Vector((1.0, 0.0, 0.0))
    d_hor.normalize()

    pts = [
        base_pos,
        base_pos + d_hor * (0.04 * height) + Vector((0.0, 0.0, 0.36 * height)),
        base_pos + d_hor * (0.14 * height) + Vector((0.0, 0.0, 0.72 * height)),
        base_pos + d_hor * (0.30 * height) + Vector((0.0, 0.0, 0.92 * height)),
        base_pos + d_hor * (0.48 * height) + Vector((0.0, 0.0, 0.88 * height)),
        base_pos + d_hor * (0.62 * height) + Vector((0.0, 0.0, 0.74 * height)),
    ]
    for i in range(3):
        r0 = 0.009 * (1.0 - 0.18 * i)
        r1 = 0.009 * (1.0 - 0.18 * (i + 1))
        shodoritu_common._add_cylinder_between(bm_stalk, pts[i], pts[i + 1], r0, r1, n_sides=5)

    l_dir = Vector((-d_hor.y, d_hor.x, 0.0)) * rng.choice((-1.0, 1.0)) + d_hor * 0.4
    l_dir.normalize()
    lb = pts[1]
    lm = lb + l_dir * (0.18 * height) + Vector((0.0, 0.0, 0.08 * height))
    lt = lb + l_dir * (0.34 * height) + Vector((0.0, 0.0, -0.04 * height))
    v0 = bm_stalk.verts.new(lb + Vector((0.0, 0.011, 0.0)))
    v1 = bm_stalk.verts.new(lb - Vector((0.0, 0.011, 0.0)))
    v2 = bm_stalk.verts.new(lm + Vector((0.0, 0.013, 0.0)))
    v3 = bm_stalk.verts.new(lm - Vector((0.0, 0.013, 0.0)))
    v4 = bm_stalk.verts.new(lt)
    bm_stalk.faces.new((v0, v1, v3, v2))
    bm_stalk.faces.new((v2, v3, v4))

    # Crisp golden grain panicle (6 sculpted amber kernels along drooping tip)
    n_grains = 6
    for g_i in range(n_grains):
        u = g_i / float(n_grains - 1)
        if u < 0.5:
            gp = pts[3].lerp(pts[4], u * 2.0)
        else:
            gp = pts[4].lerp(pts[5], (u - 0.5) * 2.0)
        side = Vector((-d_hor.y, d_hor.x, 0.0)) * (0.016 if g_i % 2 == 0 else -0.016)
        g_center = gp + side + Vector((0.0, 0.0, -0.012 * u))
        mat_g = Matrix.Translation(g_center) @ Matrix.Diagonal((0.022, 0.016, 0.032, 1.0))
        bmesh.ops.create_icosphere(bm_grain, subdivisions=1, radius=1.0, matrix=mat_g)


def _build_terraced_golden_paddy(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> None:
    """Build stepped earthen paddy terraces + courtyard harvest planters with animated swaying golden rice stalks."""
    earth_mat, stalk_mat, grain_mat = _make_paddy_materials()
    rng = random.Random(404)

    bm_terrace = bmesh.new()
    terrace_steps = [
        # Continuous left & right rear stepped paddy terraces extending wide off-screen
        (-13.5, 5.20, -0.08, 22.0, 2.20, 0.48),
        (-14.0, 7.60, -0.22, 23.0, 2.60, 0.48),
        (13.5, 5.20, -0.08, 22.0, 2.20, 0.48),
        (14.0, 7.60, -0.22, 23.0, 2.60, 0.48),
        # Far-distant golden harvest ridge across horizon
        (0.0, 14.50, -0.30, 32.0, 5.50, 0.40),
        # Outer left & right pavilion colonnade terraces
        (-6.25, 0.30, -0.12, 1.85, 6.40, 0.48),
        (6.25, 0.30, -0.12, 1.85, 6.40, 0.48),
    ]
    for tx, ty, tz_top, sx, sy, h in terrace_steps:
        bmesh.ops.create_cube(
            bm_terrace,
            size=1.0,
            matrix=Matrix.Translation((tx, ty, tz_top - h * 0.5)) @ Matrix.Diagonal((sx, sy, h, 1.0)),
        )

    bm_planter = bmesh.new()
    inner_beds = [
        (-4.20, -0.30, shodoritu_common.STAGE_TOP_Z, 0.92, 1.45),
        (-4.20, 1.85, shodoritu_common.STAGE_TOP_Z, 0.92, 1.30),
        (4.20, -0.30, shodoritu_common.STAGE_TOP_Z, 0.92, 1.45),
        (4.20, 1.85, shodoritu_common.STAGE_TOP_Z, 0.92, 1.30),
    ]
    for px, py, pz, sx, sy in inner_beds:
        bmesh.ops.create_cube(
            bm_planter,
            size=1.0,
            matrix=Matrix.Translation((px, py, pz + 0.08)) @ Matrix.Diagonal((sx, sy, 0.16, 1.0)),
        )
        bmesh.ops.create_cube(
            bm_terrace,
            size=1.0,
            matrix=Matrix.Translation((px, py, pz + 0.14)) @ Matrix.Diagonal((sx - 0.10, sy - 0.10, 0.06, 1.0)),
        )

    bmesh.ops.recalc_face_normals(bm_terrace, faces=bm_terrace.faces)
    bmesh.ops.recalc_face_normals(bm_planter, faces=bm_planter.faces)
    _new_mesh_obj(col, "HemontoPaddyTerraces", bm_terrace, [earth_mat], smooth=False)
    _new_mesh_obj(col, "HemontoPaddyPlanterBorders", bm_planter, [mats["TerracottaBrick"]], smooth=False)

    clump_specs = [
        # Inner pavilion side wings (frames Baul instruments!)
        (-4.20, -0.35, shodoritu_common.STAGE_TOP_Z + 0.16, 1.08, 11),
        (-4.20, 1.85, shodoritu_common.STAGE_TOP_Z + 0.16, 1.12, 11),
        (4.20, -0.35, shodoritu_common.STAGE_TOP_Z + 0.16, 1.08, 11),
        (4.20, 1.85, shodoritu_common.STAGE_TOP_Z + 0.16, 1.12, 11),
        # Rear ghat terraced paddy banks (left, right & distant harvest horizon)
        (-3.20, 4.75, -0.08, 1.24, 12),
        (-4.70, 5.10, -0.08, 1.26, 12),
        (-3.60, 7.10, -0.22, 1.32, 12),
        (-5.50, 7.35, -0.22, 1.30, 12),
        (3.20, 4.75, -0.08, 1.24, 12),
        (4.70, 5.10, -0.08, 1.26, 12),
        (3.60, 7.10, -0.22, 1.32, 12),
        (5.50, 7.35, -0.22, 1.30, 12),
        (-1.40, 12.60, -0.30, 1.40, 12),
        (0.00, 12.80, -0.30, 1.42, 12),
        (1.40, 12.60, -0.30, 1.40, 12),
        # Outer flank paddy terraces
        (-5.95, 0.25, -0.12, 1.26, 11),
        (-5.95, 2.25, -0.12, 1.24, 11),
        (5.95, 0.25, -0.12, 1.26, 11),
        (5.95, 2.25, -0.12, 1.24, 11),
    ]

    for idx, (cx, cy, cz, mean_h, n_stalks) in enumerate(clump_specs):
        bm_stalk = bmesh.new()
        bm_grain = bmesh.new()
        for _ in range(n_stalks):
            ox = rng.uniform(-0.36, 0.36)
            oy = rng.uniform(-0.42, 0.42)
            sh = mean_h * rng.uniform(0.84, 1.16)
            droop = Vector((rng.uniform(-0.5, 1.0), rng.uniform(-0.7, 0.7), 0.0))
            _add_paddy_stalk(bm_stalk, bm_grain, Vector((ox, oy, 0.0)), sh, droop, rng)

        bmesh.ops.recalc_face_normals(bm_stalk, faces=bm_stalk.faces)
        bmesh.ops.recalc_face_normals(bm_grain, faces=bm_grain.faces)

        pivot = bpy.data.objects.new(f"GoldenPaddyPivot_{idx}", None)
        pivot.location = (cx, cy, cz)
        col.objects.link(pivot)

        s_obj = _new_mesh_obj(col, f"GoldenPaddyStalks_{idx}", bm_stalk, [stalk_mat], smooth=True)
        g_obj = _new_mesh_obj(col, f"GoldenPaddyGrains_{idx}", bm_grain, [grain_mat], smooth=True)
        s_obj.parent = pivot
        g_obj.parent = pivot

        phase = idx * 0.55
        for fnum in range(1, total_frames + 1, 6):
            t = (fnum - 1) / float(max(1, total_frames - 1))
            sway_x = math.radians(4.2 * math.sin(2.0 * math.pi * t + phase))
            sway_y = math.radians(5.8 * math.cos(2.0 * math.pi * t + phase * 0.8) + 1.5 * math.sin(4.0 * math.pi * t))
            pivot.rotation_euler = Euler((sway_x, sway_y, 0.0), "XYZ")
            pivot.keyframe_insert(data_path="rotation_euler", frame=fnum)
        pivot.rotation_euler = Euler(
            (
                math.radians(4.2 * math.sin(2.0 * math.pi + phase)),
                math.radians(5.8 * math.cos(2.0 * math.pi + phase * 0.8) + 1.5 * math.sin(4.0 * math.pi)),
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


def _build_terracotta_oil_lanterns(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> None:
    """Build hanging and pedestal pierced terracotta oil lanterns glowing softly with warm amber light."""
    lantern_clay = shodoritu_common._make_procedural_terracotta(
        "HemontoLanternTerracotta",
        (0.46, 0.14, 0.045),
        dark_factor=0.64,
        wetness=0.0,
        rough_base=0.52,
        noise_scale=6.0,
        bump_dist=0.008,
    )
    glow_core_mat = bpy.data.materials.new("HemontoLanternGlowCore")
    glow_core_mat.use_nodes = True
    nt = glow_core_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.56, 0.12, 1.0)
    em.inputs["Strength"].default_value = 9.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    def _make_lantern_body(
        lx: float, ly: float, lz: float, idx: int, hanging: bool, anchor_z: float, add_light: bool
    ) -> None:
        bm_clay = bmesh.new()
        bm_core = bmesh.new()
        bm_brass = bmesh.new()

        bmesh.ops.create_cone(
            bm_clay,
            cap_ends=True,
            cap_tris=False,
            segments=12,
            radius1=0.14,
            radius2=0.11,
            depth=0.05,
            matrix=Matrix.Translation((0.0, 0.0, 0.025)),
        )
        for r_i in range(6):
            ang = 2.0 * math.pi * r_i / 6.0
            rx, ry = 0.092 * math.cos(ang), 0.092 * math.sin(ang)
            shodoritu_common._add_cylinder_between(
                bm_clay,
                Vector((rx, ry, 0.045)),
                Vector((rx * 0.92, ry * 0.92, 0.24)),
                0.014,
                0.012,
                n_sides=8,
            )
        bmesh.ops.create_cone(
            bm_clay,
            cap_ends=True,
            cap_tris=False,
            segments=12,
            radius1=0.135,
            radius2=0.025,
            depth=0.10,
            matrix=Matrix.Translation((0.0, 0.0, 0.285)),
        )
        bmesh.ops.create_icosphere(
            bm_brass,
            subdivisions=2,
            radius=0.024,
            matrix=Matrix.Translation((0.0, 0.0, 0.345)),
        )
        if hanging:
            shodoritu_common._add_cylinder_between(
                bm_brass,
                Vector((0.0, 0.0, 0.35)),
                Vector((0.0, 0.0, max(0.42, anchor_z - lz))),
                0.006,
                0.006,
                n_sides=8,
            )

        bmesh.ops.create_uvsphere(
            bm_core,
            u_segments=12,
            v_segments=8,
            radius=0.055,
            matrix=Matrix.Translation((0.0, 0.0, 0.14)) @ Matrix.Diagonal((1.0, 1.0, 1.35, 1.0)),
        )

        bmesh.ops.recalc_face_normals(bm_clay, faces=bm_clay.faces)
        bmesh.ops.recalc_face_normals(bm_core, faces=bm_core.faces)
        bmesh.ops.recalc_face_normals(bm_brass, faces=bm_brass.faces)

        l_pivot = bpy.data.objects.new(f"TerracottaLanternPivot_{idx}", None)
        l_pivot.location = (lx, ly, lz)
        col.objects.link(l_pivot)

        c_obj = _new_mesh_obj(col, f"TerracottaLanternCage_{idx}", bm_clay, [lantern_clay], smooth=True)
        g_obj = _new_mesh_obj(col, f"TerracottaLanternCore_{idx}", bm_core, [glow_core_mat], smooth=True)
        b_obj = _new_mesh_obj(col, f"TerracottaLanternBrass_{idx}", bm_brass, [mats["PolishedBrass"]], smooth=True)
        for o in (c_obj, g_obj, b_obj):
            o.parent = l_pivot

        if add_light:
            ldata = bpy.data.lights.new(name=f"TerracottaLanternLight_{idx}", type="POINT")
            ldata.energy = 75.0
            ldata.color = (1.00, 0.56, 0.16)
            ldata.shadow_soft_size = 0.24
            lobj = bpy.data.objects.new(name=f"TerracottaLanternLight_{idx}", object_data=ldata)
            lobj.location = (0.0, 0.0, 0.14)
            lobj.parent = l_pivot
            col.objects.link(lobj)

            for fnum in range(1, total_frames + 1, 6):
                t = (fnum - 1) / float(max(1, total_frames - 1))
                ldata.energy = 72.0 + 12.0 * math.sin(2.0 * math.pi * t * 2.0 + idx * 1.1)
                ldata.keyframe_insert(data_path="energy", frame=fnum)

        if hanging:
            for fnum in range(1, total_frames + 1, 6):
                t = (fnum - 1) / float(max(1, total_frames - 1))
                sway = math.radians(2.4 * math.sin(2.0 * math.pi * t + idx * 1.4))
                l_pivot.rotation_euler = (0.0, sway, 0.0)
                l_pivot.keyframe_insert(data_path="rotation_euler", frame=fnum)

    specs = [
        (-1.82, 3.18, 2.95, True, 3.68, True),
        (1.82, 3.18, 2.95, True, 3.68, True),
        (-3.45, 2.38, shodoritu_common.STAGE_TOP_Z, False, 0.0, False),
        (3.45, 2.38, shodoritu_common.STAGE_TOP_Z, False, 0.0, False),
        (-3.60, -1.35, shodoritu_common.STAGE_TOP_Z, False, 0.0, False),
        (3.60, -1.35, shodoritu_common.STAGE_TOP_Z, False, 0.0, False),
    ]
    for i, (lx, ly, lz, hang, az, add_l) in enumerate(specs):
        _make_lantern_body(lx, ly, lz, i, hang, az, add_l)


def build_scene(*, samples: int = 20) -> dict[str, Any]:
    """Build Season 4 — IV. Hemonto (Harvest Gold, Golden-Hour Sunbeams, Terraced Paddy & Baul Quartet)."""
    pal = shodoritu_common.get_season_palette(
        SEASON_KEY,
        start_s=START_S,
        dur_s=DUR_S,
        sky_horizon_color=(0.94, 0.30, 0.03),
        sky_zenith_color=(0.09, 0.07, 0.22),
        sky_strength=0.92,
        sun_color=(1.00, 0.66, 0.20),
        sun_energy=4.2,
        sun_elevation_deg=13.5,
        sun_azimuth_deg=-52.0,
        fill_color=(1.00, 0.78, 0.48),
        fill_energy=540.0,
        rim_color=(1.00, 0.62, 0.18),
        rim_energy=760.0,
        water_color=(0.16, 0.07, 0.015),
        water_roughness=0.07,
        water_wave_scale=2.0,
        water_wave_strength=0.10,
        terracotta_tint=(0.44, 0.12, 0.04),
        prodip_energy=95.0,
        exposure=-0.34,
        camera_target=(0.05, 0.85, 1.12),
        camera_orbit_az_deg=(-5.5, 5.5),
        camera_dist=10.5,
        camera_z=(3.18, 3.36),
        camera_lens_mm=29.0,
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

    _tune_hemonto_sunset_sky_and_water(bpy.context.scene, mats)
    _build_golden_sunset_and_amber_shafts(col, total_frames)
    _build_terraced_golden_paddy(col, mats, total_frames)
    _build_terracotta_oil_lanterns(col, mats, total_frames)

    # Hemonto Ensemble: Foreground Baul Ektara & Dotara featured alongside English Horn & French Horn
    ektara_tl = shodoritu_common.slice_score_timeline(
        season_key=SEASON_KEY, start_s=START_S, dur_s=DUR_S, track_ids={"ektara"}, fps=FPS
    )
    dotara_tl = shodoritu_common.slice_score_timeline(
        season_key=SEASON_KEY, start_s=START_S, dur_s=DUR_S, track_ids={"dotara"}, fps=FPS
    )
    eh_tl = shodoritu_common.slice_score_timeline(
        season_key=SEASON_KEY, start_s=START_S, dur_s=DUR_S, track_ids={"english_horn"}, fps=FPS
    )
    fh_tl = shodoritu_common.slice_score_timeline(
        season_key=SEASON_KEY, start_s=START_S, dur_s=DUR_S, track_ids={"french_horn", "english_horn"}, fps=FPS
    )

    shodoritu_common.build_ektara((-0.92, -1.26), rot_z=16.0, scale=1.28, timeline=ektara_tl, mats=mats)
    shodoritu_common.build_dotara((0.76, -1.20), rot_z=-18.0, scale=1.26, timeline=dotara_tl, mats=mats)
    shodoritu_common.place_winds(
        (-1.58, 0.45),
        rot_z=24.0,
        show=("clarinet",),
        scale=1.16,
        timeline=eh_tl,
        mats=mats,
        collection_name="EnglishHornHemonto",
    )
    shodoritu_common.place_winds(
        (2.02, 0.52),
        rot_z=-26.0,
        show=("horn",),
        scale=1.18,
        timeline=fh_tl,
        mats=mats,
        collection_name="FrenchHornHemonto",
    )

    return rig


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render Shodoritu Season 4 (Hemonto) 3s 3D preview.")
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
        print(f"[hemonto] Rendered single preview frame {args.preview_frame} -> {OUT_PNG}")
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
