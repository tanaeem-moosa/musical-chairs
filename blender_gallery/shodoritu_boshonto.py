"""Shodoritu Season 6 — VI. Boshonto (বসন্ত): Rose-Gold Sunrise, Krishnachura Blossoms & Swirling Petals."""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_gallery import common, program_scroll, shodoritu_common  # noqa: E402

SEASON_KEY = "boshonto"
START_S = 318.0
DUR_S = 3.0
OUT_WEBM = shodoritu_common.OUT_DIR / "shodoritu_s6_boshonto_3s.webm"
OUT_PNG = shodoritu_common.OUT_DIR / "shodoritu_s6_boshonto_3s.png"


def _make_boshonto_materials(
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> dict[str, bpy.types.Material]:
    """Create rich crimson/vermilion Krishnachura, Shimul, foliage, bark, sunrise & sunbeam shaders."""
    extra: dict[str, bpy.types.Material] = {}

    def _petal_mat(
        name: str,
        rgb: tuple[float, float, float],
        emit_rgb: tuple[float, float, float],
        emit_str: float = 0.08,
        rough: float = 0.42,
    ) -> bpy.types.Material:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Specular IOR Level"].default_value = 0.42
            bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit_str
            if "Subsurface Weight" in bsdf.inputs:
                bsdf.inputs["Subsurface Weight"].default_value = 0.15
        return mat

    # Deep saturated crimson & flame vermilion (tiny emission so AgX preserves lush red saturation!)
    extra["KrishnachuraCrimson"] = _petal_mat(
        "KrishnachuraCrimson", (0.52, 0.008, 0.006), (0.72, 0.02, 0.01), emit_str=0.05
    )
    extra["KrishnachuraVermilion"] = _petal_mat(
        "KrishnachuraVermilion", (0.82, 0.055, 0.004), (0.92, 0.10, 0.015), emit_str=0.06
    )
    extra["KrishnachuraGold"] = _petal_mat(
        "KrishnachuraGold", (0.95, 0.34, 0.02), (1.00, 0.44, 0.05), emit_str=0.10
    )
    extra["ShimulRuby"] = _petal_mat(
        "ShimulRuby", (0.42, 0.006, 0.020), (0.62, 0.015, 0.03), emit_str=0.04
    )
    extra["KrishnachuraLeaf"] = _petal_mat(
        "KrishnachuraLeaf", (0.045, 0.18, 0.030), (0.06, 0.22, 0.04), emit_str=0.02, rough=0.48
    )

    extra["GnarledBark"] = shodoritu_common._make_procedural_terracotta(
        "KrishnachuraBark",
        (0.11, 0.055, 0.032),
        dark_factor=0.62,
        wetness=0.0,
        rough_base=0.82,
        noise_scale=6.5,
        bump_dist=0.016,
    )

    # Radiant rose-gold spring sunrise orb
    sun_orb = bpy.data.materials.new("SpringSunriseOrbMat")
    sun_orb.use_nodes = True
    nt = sun_orb.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.62, 0.30, 1.0)
    em.inputs["Strength"].default_value = 5.2
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    extra["SunriseOrb"] = sun_orb

    # Translucent rose-gold sunbeam shafts (UV-feathered EEVEE Next BLENDED shader)
    beam = bpy.data.materials.new("SunriseBeamMat")
    beam.use_nodes = True
    beam.surface_render_method = "BLENDED"
    beam.use_backface_culling = False
    bnt = beam.node_tree
    bnodes = bnt.nodes
    blinks = bnt.links
    bnodes.clear()

    b_out = bnodes.new("ShaderNodeOutputMaterial")
    b_tr = bnodes.new("ShaderNodeBsdfTransparent")
    b_em = bnodes.new("ShaderNodeEmission")
    b_em.inputs["Color"].default_value = (1.00, 0.66, 0.34, 1.0)
    b_em.inputs["Strength"].default_value = 2.4
    b_mix = bnodes.new("ShaderNodeMixShader")
    blinks.new(b_tr.outputs["BSDF"], b_mix.inputs[1])
    blinks.new(b_em.outputs["Emission"], b_mix.inputs[2])
    blinks.new(b_mix.outputs["Shader"], b_out.inputs["Surface"])

    tc = bnodes.new("ShaderNodeTexCoord")
    sep = bnodes.new("ShaderNodeSeparateXYZ")
    blinks.new(tc.outputs["UV"], sep.inputs["Vector"])

    map_u = bnodes.new("ShaderNodeMapping")
    map_u.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    map_u.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    blinks.new(tc.outputs["UV"], map_u.inputs["Vector"])
    grad = bnodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    blinks.new(map_u.outputs["Vector"], grad.inputs["Vector"])

    v_mr = bnodes.new("ShaderNodeMapRange")
    v_mr.clamp = True
    v_mr.inputs["From Min"].default_value = 0.04
    v_mr.inputs["From Max"].default_value = 0.96
    v_mr.inputs["To Min"].default_value = 0.08
    v_mr.inputs["To Max"].default_value = 1.00
    blinks.new(sep.outputs["Y"], v_mr.inputs["Value"])

    mul_a = bnodes.new("ShaderNodeMath")
    mul_a.operation = "MULTIPLY"
    blinks.new(grad.outputs["Fac"], mul_a.inputs[0])
    blinks.new(v_mr.outputs["Result"], mul_a.inputs[1])

    mul_b = bnodes.new("ShaderNodeMath")
    mul_b.operation = "MULTIPLY"
    mul_b.inputs[1].default_value = 0.22
    blinks.new(mul_a.outputs["Value"], mul_b.inputs[0])
    blinks.new(mul_b.outputs["Value"], b_mix.inputs["Fac"])

    for fnum in range(1, total_frames + 1, 8):
        u = (fnum - 1) / float(max(1, total_frames - 1))
        mul_b.inputs[1].default_value = 0.19 + 0.05 * math.sin(u * math.pi * 2.0)
        mul_b.inputs[1].keyframe_insert(data_path="default_value", frame=fnum)

    extra["SunriseBeam"] = beam
    mats.update(extra)
    return extra


def _add_curved_petal_to_bmesh(
    bm: bmesh.types.BMesh,
    center: Vector,
    rot_mat: Matrix,
    length: float,
    width: float,
    cup: float,
    mat_idx: int = 0,
) -> None:
    """Append a 6-triangle cupped floral petal at center oriented by rot_mat."""
    pts_local = [
        Vector((0.0, -0.45 * length, 0.0)),
        Vector((-0.42 * width, -0.05 * length, cup * 0.45)),
        Vector((0.42 * width, -0.05 * length, cup * 0.45)),
        Vector((-0.48 * width, 0.25 * length, cup)),
        Vector((0.0, 0.15 * length, -cup * 0.20)),
        Vector((0.48 * width, 0.25 * length, cup)),
        Vector((0.0, 0.55 * length, cup * 0.70)),
    ]
    vs = [bm.verts.new(center + (rot_mat @ p)) for p in pts_local]
    faces = [
        (vs[0], vs[1], vs[4]),
        (vs[0], vs[4], vs[2]),
        (vs[1], vs[3], vs[4]),
        (vs[4], vs[5], vs[2]),
        (vs[3], vs[6], vs[4]),
        (vs[4], vs[6], vs[5]),
    ]
    for f_vs in faces:
        f = bm.faces.new(f_vs)
        f.material_index = mat_idx


def _add_blossom_cluster(
    bm_blossom: bmesh.types.BMesh,
    bm_leaf: bmesh.types.BMesh,
    rng: random.Random,
    origin: Vector,
    radius: float,
    n_florets: int,
    n_leaves: int,
) -> None:
    """Populate a dense cluster of 5-petal Krishnachura/Shimul blossoms and pinnate leaves."""
    for _ in range(n_florets):
        off = Vector((
            rng.uniform(-radius, radius),
            rng.uniform(-radius * 0.75, radius * 0.75),
            rng.uniform(-radius * 0.58, radius * 0.58),
        ))
        c = origin + off
        tilt = Matrix.Rotation(rng.uniform(-0.90, 0.90), 3, "X") @ Matrix.Rotation(rng.uniform(0.0, 2.0 * math.pi), 3, "Z")
        base_m = rng.choices([0, 1, 3], weights=[5, 4, 2])[0]
        floret_sz = rng.uniform(0.068, 0.115)
        for p_i in range(5):
            ang = (2.0 * math.pi * p_i / 5.0) + rng.uniform(-0.12, 0.12)
            p_rot = tilt @ Matrix.Rotation(ang, 3, "Z") @ Matrix.Rotation(math.radians(-26.0), 3, "X")
            m_idx = 2 if (p_i == 0 and rng.random() < 0.55) else base_m
            _add_curved_petal_to_bmesh(
                bm_blossom,
                c + (p_rot @ Vector((0.0, floret_sz * 0.36, 0.0))),
                p_rot,
                length=floret_sz,
                width=floret_sz * 0.74,
                cup=floret_sz * 0.24,
                mat_idx=m_idx,
            )

    for _ in range(n_leaves):
        off = Vector((
            rng.uniform(-radius * 1.15, radius * 1.15),
            rng.uniform(-radius * 0.85, radius * 0.85),
            rng.uniform(-radius * 0.45, radius * 0.65),
        ))
        c = origin + off
        l_rot = Matrix.Rotation(rng.uniform(-0.6, 0.6), 3, "X") @ Matrix.Rotation(rng.uniform(0.0, 2.0 * math.pi), 3, "Z")
        _add_curved_petal_to_bmesh(
            bm_leaf,
            c,
            l_rot,
            length=rng.uniform(0.16, 0.28),
            width=rng.uniform(0.07, 0.12),
            cup=0.018,
            mat_idx=0,
        )


def _build_krishnachura_arch_canopy(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> None:
    """Build gnarled Krishnachura & Shimul branches draping terracotta arches in lush crimson blooms."""
    rng = random.Random(3186)

    bm_bark = bmesh.new()
    bm_blossom = bmesh.new()
    bm_leaf = bmesh.new()

    blossom_mats = [
        mats["KrishnachuraCrimson"],
        mats["KrishnachuraVermilion"],
        mats["KrishnachuraGold"],
        mats["ShimulRuby"],
    ]

    bough_paths = [
        [Vector((-4.95, 3.25, 2.85)), Vector((-4.35, 3.12, 3.85)), Vector((-3.45, 3.02, 4.18)), Vector((-2.62, 3.10, 3.88))],
        [Vector((-2.65, 3.25, 3.05)), Vector((-2.25, 3.08, 4.15)), Vector((-1.45, 3.02, 4.55)), Vector((-0.75, 3.08, 4.40))],
        [Vector((2.65, 3.25, 3.05)), Vector((2.20, 3.08, 4.12)), Vector((1.40, 3.02, 4.52)), Vector((0.68, 3.08, 4.38))],
        [Vector((4.95, 3.25, 2.85)), Vector((4.30, 3.12, 3.82)), Vector((3.40, 3.04, 4.15)), Vector((2.60, 3.12, 3.86))],
        [Vector((-5.15, 0.75, 2.70)), Vector((-4.55, 0.45, 3.75)), Vector((-3.85, 0.15, 4.10)), Vector((-3.15, -0.15, 3.92))],
        [Vector((-5.15, -1.75, 2.60)), Vector((-4.50, -1.55, 3.55)), Vector((-3.75, -1.30, 3.88))],
        [Vector((5.15, 0.75, 2.70)), Vector((4.55, 0.45, 3.72)), Vector((3.85, 0.15, 4.05)), Vector((3.20, -0.10, 3.88))],
        [Vector((5.15, -1.75, 2.60)), Vector((4.52, -1.55, 3.52)), Vector((3.80, -1.32, 3.84))],
    ]

    for path in bough_paths:
        for i in range(len(path) - 1):
            r0 = 0.088 * (0.76 ** i)
            r1 = 0.088 * (0.76 ** (i + 1))
            shodoritu_common._add_cylinder_between(bm_bark, path[i], path[i + 1], r0, r1, n_sides=10)
            mid = 0.5 * (path[i] + path[i + 1])
            _add_blossom_cluster(bm_blossom, bm_leaf, rng, mid, radius=0.46, n_florets=34, n_leaves=18)
        _add_blossom_cluster(bm_blossom, bm_leaf, rng, path[-1], radius=0.52, n_florets=42, n_leaves=22)

    garland_anchors = [
        (-3.80, 3.06, 4.08),
        (-2.55, 2.95, 3.55),
        (-1.85, 3.05, 4.32),
        (0.00, 3.02, 4.58),
        (1.85, 3.05, 4.30),
        (2.55, 2.95, 3.55),
        (3.80, 3.06, 4.08),
        (-4.72, 1.95, 3.95),
        (4.72, 1.95, 3.95),
    ]
    for gx, gy, gz in garland_anchors:
        _add_blossom_cluster(bm_blossom, bm_leaf, rng, Vector((gx, gy, gz)), radius=0.50, n_florets=38, n_leaves=18)

    bmesh.ops.recalc_face_normals(bm_bark, faces=bm_bark.faces)
    bmesh.ops.recalc_face_normals(bm_blossom, faces=bm_blossom.faces)
    bmesh.ops.recalc_face_normals(bm_leaf, faces=bm_leaf.faces)

    shodoritu_common._new_mesh_obj(col, "KrishnachuraBoughs", bm_bark, [mats["GnarledBark"]], smooth=True)
    blossom_obj = shodoritu_common._new_mesh_obj(col, "KrishnachuraArchBlossoms", bm_blossom, blossom_mats, smooth=True)
    leaf_obj = shodoritu_common._new_mesh_obj(col, "KrishnachuraFernLeaves", bm_leaf, [mats["KrishnachuraLeaf"]], smooth=True)

    for obj in (blossom_obj, leaf_obj):
        for fnum in range(1, total_frames + 1, 6):
            u = (fnum - 1) / float(max(1, total_frames - 1))
            sw = 0.018 * math.sin(u * math.pi * 2.0)
            obj.location = (sw, 0.008 * math.cos(u * math.pi * 2.0), 0.0)
            obj.keyframe_insert(data_path="location", frame=fnum)

    # Fallen crimson-gold blossoms scattered lightly across courtyard border & ghat steps
    bm_fallen = bmesh.new()
    for _ in range(95):
        fx = rng.uniform(-4.0, 3.8)
        fy = rng.uniform(-2.5, 2.9)
        if math.hypot(fx + 2.85, fy + 1.75) < 0.72 or math.hypot(fx - 2.75, fy + 1.85) < 0.68:
            continue
        fz = shodoritu_common.STAGE_TOP_Z + 0.008
        if fy > 2.65 and abs(fx) < 2.30:
            step_idx = min(4, int((fy - 2.65) / 0.36))
            fz = shodoritu_common.STAGE_TOP_Z - (step_idx + 1) * 0.145 + 0.008
        f_rot = Matrix.Rotation(rng.uniform(0.0, 2.0 * math.pi), 3, "Z") @ Matrix.Rotation(rng.uniform(-0.18, 0.18), 3, "X")
        _add_curved_petal_to_bmesh(
            bm_fallen,
            Vector((fx, fy, fz)),
            f_rot,
            length=rng.uniform(0.055, 0.088),
            width=rng.uniform(0.036, 0.058),
            cup=0.012,
            mat_idx=rng.choice([0, 1, 2, 3]),
        )
    bmesh.ops.recalc_face_normals(bm_fallen, faces=bm_fallen.faces)
    shodoritu_common._new_mesh_obj(col, "FallenKrishnachuraPetals", bm_fallen, blossom_mats, smooth=True)


def _build_sunrise_beams(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Create diagonal translucent rose-gold sunbeam shafts bursting through the terracotta arches."""
    beam_mat = mats["SunriseBeam"]
    beam_specs = [
        ("SunriseBeam_Center", (0.2, 2.1, 2.40), 2.4, 6.2, 54.0, 16.0, -14.0),
        ("SunriseBeam_Left", (-1.8, 1.9, 2.30), 1.6, 5.8, 56.0, 18.0, -16.0),
        ("SunriseBeam_Right", (2.1, 2.0, 2.25), 1.5, 5.6, 55.0, 14.0, -12.0),
    ]
    for name, loc, w, h, rx, ry, rz in beam_specs:
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        v0 = bm.verts.new((-w * 0.5, 0.0, -h * 0.5))
        v1 = bm.verts.new((w * 0.5, 0.0, -h * 0.5))
        v2 = bm.verts.new((w * 0.36, 0.0, h * 0.5))
        v3 = bm.verts.new((-w * 0.36, 0.0, h * 0.5))
        f = bm.faces.new((v0, v1, v2, v3))
        for loop, uv in zip(f.loops, ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            loop[uv_layer].uv = uv
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obj = shodoritu_common._new_mesh_obj(col, name, bm, [beam_mat], smooth=True)
        obj.location = loc
        obj.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        obj.visible_shadow = False


def _build_swirling_windborne_petals(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> None:
    """Create 105 animated red-gold petals swirling diagonally across the sunlit pavilion."""
    rng = random.Random(6318)
    blossom_mats = [
        mats["KrishnachuraCrimson"],
        mats["KrishnachuraVermilion"],
        mats["KrishnachuraGold"],
        mats["ShimulRuby"],
    ]

    for i in range(105):
        mat = blossom_mats[i % len(blossom_mats)]
        p_len = rng.uniform(0.072, 0.125)
        p_wid = p_len * rng.uniform(0.64, 0.84)
        bm = bmesh.new()
        _add_curved_petal_to_bmesh(
            bm,
            Vector((0.0, 0.0, 0.0)),
            Matrix.Identity(3),
            length=p_len,
            width=p_wid,
            cup=p_len * 0.24,
            mat_idx=0,
        )
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        p_obj = shodoritu_common._new_mesh_obj(col, f"SwirlingPetal_{i:02d}", bm, [mat], smooth=True)
        p_obj.visible_shadow = False

        x0 = rng.uniform(-4.4, 2.6)
        y0 = rng.uniform(-1.5, 2.8)
        z0 = rng.uniform(0.95, 3.30)

        dx = rng.uniform(1.25, 2.25)
        dy = rng.uniform(-0.35, 0.45)
        dz = rng.uniform(-0.85, -0.35)
        swirl_r = rng.uniform(0.14, 0.36)
        phase = rng.uniform(0.0, 2.0 * math.pi)
        rot0 = Vector((rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28), rng.uniform(0.0, 6.28)))
        spin = Vector((rng.uniform(-5.5, 5.5), rng.uniform(-4.5, 4.5), rng.uniform(-6.5, 6.5)))

        for fnum in range(1, total_frames + 1, 4):
            u = (fnum - 1) / float(max(1, total_frames - 1))
            px = x0 + dx * u + swirl_r * math.cos(u * math.pi * 2.2 + phase)
            py = y0 + dy * u + swirl_r * 0.55 * math.sin(u * math.pi * 2.2 + phase)
            pz = max(0.26, z0 + dz * u + 0.14 * math.sin(u * math.pi * 3.0 + phase))
            p_obj.location = (px, py, pz)
            p_obj.keyframe_insert(data_path="location", frame=fnum)

            p_obj.rotation_euler = (rot0.x + spin.x * u, rot0.y + spin.y * u, rot0.z + spin.z * u)
            p_obj.keyframe_insert(data_path="rotation_euler", frame=fnum)


def build_scene(samples: int = 20) -> dict[str, Any]:
    """Assemble the complete VI. Boshonto spring-sunrise & Krishnachura-bloom Blender scene."""
    pal = shodoritu_common.get_season_palette(
        SEASON_KEY,
        start_s=START_S,
        dur_s=DUR_S,
        sky_horizon_color=(0.98, 0.42, 0.32),
        sky_zenith_color=(0.12, 0.24, 0.62),
        sky_strength=1.18,
        sun_color=(1.00, 0.72, 0.42),
        sun_energy=2.0,
        sun_elevation_deg=18.0,
        sun_azimuth_deg=22.0,
        fill_color=(1.00, 0.86, 0.76),
        fill_energy=420.0,
        rim_color=(1.00, 0.58, 0.34),
        rim_energy=520.0,
        water_color=(0.04, 0.10, 0.20),
        water_roughness=0.05,
        water_wave_scale=2.2,
        water_wave_strength=0.10,
        floor_wetness=0.14,
        terracotta_tint=(0.44, 0.12, 0.05),
        prodip_energy=54.0,
        exposure=-0.68,
        camera_target=(0.08, 0.68, 1.10),
        camera_orbit_az_deg=(-5.5, 5.5),
        camera_dist=10.45,
        camera_z=(3.26, 3.46),
        camera_lens_mm=29.0,
    )
    rig = shodoritu_common.build_bengal_pavilion_base(pal, samples=samples)
    col = rig["collection"]
    mats = rig["mats"]
    total_frames = int(rig["total_frames"])

    _make_boshonto_materials(mats, total_frames)

    # Radiant rose-gold sunrise solar orb framed cleanly through the central terracotta arch
    bm_sun = bmesh.new()
    bmesh.ops.create_uvsphere(bm_sun, u_segments=28, v_segments=16, radius=1.90)
    sun_obj = shodoritu_common._new_mesh_obj(col, "SpringSunriseOrb", bm_sun, [mats["SunriseOrb"]], smooth=True)
    sun_obj.location = (0.85, 38.0, 5.20)
    sun_obj.visible_shadow = False

    # Balanced warm key lights celebrating Piano, Sitar, Velvet Flute & Violin without overexposing blossoms
    for tag, l_loc, l_tgt, l_en, l_col in (
        ("PianoWarmKey", (-3.8, -2.5, 2.6), (-2.85, 0.65, 0.85), 220.0, (1.0, 0.88, 0.72)),
        ("SitarFluteKey", (0.1, -3.2, 2.4), (0.05, -0.50, 0.65), 220.0, (1.0, 0.90, 0.78)),
        ("ViolinWarmKey", (3.0, -2.6, 2.4), (2.05, -0.35, 0.65), 230.0, (1.0, 0.86, 0.70)),
        ("ArchBlossomGlow", (0.0, 1.0, 2.0), (0.0, 3.1, 3.9), 180.0, (1.0, 0.62, 0.38)),
    ):
        common._add_area_light(col, tag, l_loc, l_tgt, energy=l_en, color=l_col, size=2.4)

    # Featured Spring Ensemble: Bosanquet Piano, 22-Shruti Sitar, Velvet Bansuri Flute & Violin
    shodoritu_common.place_piano((-2.85, 0.68), rot_z=34.0, scale=0.84, mats=mats)
    shodoritu_common.place_sitar((-0.68, -0.38), rot_z=16.0, scale=0.98, mats=mats)
    shodoritu_common.build_flute((0.68, -0.82), rot_z=-14.0, scale=1.28, style="bansuri", mats=mats)
    shodoritu_common.place_viol((1.52, -0.25), rot_z=-24.0, mode="violin", scale=1.34, mats=mats)

    _build_krishnachura_arch_canopy(col, mats, total_frames)
    _build_sunrise_beams(col, mats)
    _build_swirling_windborne_petals(col, mats, total_frames)
    return rig


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render Shodoritu Season 6 (Boshonto) 3s 3D preview.")
    parser.add_argument("--stills-only", action="store_true", help="Render mid-frame PNG diagnostic only")
    parser.add_argument("--samples", type=int, default=20, help="EEVEE Next TAA samples")
    return parser.parse_args(argv)


def main() -> None:
    args = _parse_args()
    rig = build_scene(samples=args.samples)
    if args.stills_only:
        mid_f = max(1, int(rig["total_frames"]) // 2)
        common.render_diagnostic_stills([("boshonto_mid", mid_f)], shodoritu_common.OUT_DIR, "diag")
        return

    scroll = program_scroll.build_shodoritu_scroll_spec(SEASON_KEY, START_S, DUR_S)
    shodoritu_common.render_season_clip(
        SEASON_KEY,
        START_S,
        DUR_S,
        OUT_WEBM,
        OUT_PNG,
        scroll_spec=scroll,
        samples=args.samples,
    )


if __name__ == "__main__":
    main()
