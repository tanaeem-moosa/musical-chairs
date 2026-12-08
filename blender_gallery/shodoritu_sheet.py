"""Shodoritu Season 5 — V. Sheet (শীত): Winter Dawn Mist, Frosted Lanterns & Ice-Blue Frost Dew."""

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

SEASON_KEY = "sheet"
START_S = 250.0
DUR_S = 3.0
OUT_WEBM = shodoritu_common.OUT_DIR / "shodoritu_s5_sheet_3s.webm"
OUT_PNG = shodoritu_common.OUT_DIR / "shodoritu_s5_sheet_3s.png"


def _make_frost_materials(mats: dict[str, bpy.types.Material]) -> dict[str, bpy.types.Material]:
    """Create pale frosted limestone, ice-rime caps, lantern core, and dew mote shaders."""
    extra: dict[str, bpy.types.Material] = {}

    # Frosted carved stone for lantern colonnade
    extra["FrostedStone"] = shodoritu_common._make_procedural_terracotta(
        "FrostedGraniteStone",
        (0.32, 0.38, 0.48),
        dark_factor=0.68,
        wetness=0.28,
        rough_base=0.44,
        noise_scale=5.5,
        bump_dist=0.008,
    )

    # Crystalline frost-rime cap on lantern roofs
    rime = bpy.data.materials.new("FrostRimeCap")
    rime.use_nodes = True
    bsdf = rime.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (0.72, 0.86, 0.98, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Specular IOR Level"].default_value = 0.80
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    extra["FrostRime"] = rime

    # Warm-amber-gold lantern flame core contrasting against cool silver-blue winter mist
    core = bpy.data.materials.new("LanternWarmCore")
    core.use_nodes = True
    nt = core.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.00, 0.74, 0.32, 1.0)
    em.inputs["Strength"].default_value = 8.5
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    extra["LanternCore"] = core

    # Pale silver-blue winter dawn moon orb
    moon = bpy.data.materials.new("WinterDawnMoonMat")
    moon.use_nodes = True
    nt = moon.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.76, 0.88, 1.00, 1.0)
    em.inputs["Strength"].default_value = 3.6
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    extra["WinterMoon"] = moon

    # Shimmering ice-blue frost dew motes reading per-object color + alpha
    mote = bpy.data.materials.new("FrostDewMoteMat")
    mote.use_nodes = True
    mote.surface_render_method = "BLENDED"
    nt = mote.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    obj_info = nt.nodes.new("ShaderNodeObjectInfo")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 2.6
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(obj_info.outputs["Color"], em.inputs["Color"])
    nt.links.new(obj_info.outputs["Alpha"], mix_sh.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    extra["FrostDewMote"] = mote

    mats.update(extra)
    return extra


def _make_animated_mist_material(
    name: str,
    mist_rgb: tuple[float, float, float],
    max_opacity: float,
    noise_scale: float,
    drift_vec: tuple[float, float, float],
    emit_strength: float,
    total_frames: int,
) -> bpy.types.Material:
    """Create a soft UV-feathered EEVEE Next BLENDED mist shader with drifting wispy noise."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = False
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    transp = nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*mist_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Emission Color"].default_value = (*mist_rgb, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emit_strength

    mix_sh = nodes.new("ShaderNodeMixShader")
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["UV"], sep.inputs["Vector"])

    # Horizontal & radial fade so sheet edges are completely invisible
    grad_x = nodes.new("ShaderNodeTexGradient")
    grad_x.gradient_type = "QUADRATIC_SPHERE"
    map_uv = nodes.new("ShaderNodeMapping")
    map_uv.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    map_uv.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    links.new(tc.outputs["UV"], map_uv.inputs["Vector"])
    links.new(map_uv.outputs["Vector"], grad_x.inputs["Vector"])

    # Bottom-heavy fog curtain profile (dense near river surface, feathering smoothly into sky)
    v_fade = nodes.new("ShaderNodeMapRange")
    v_fade.clamp = True
    v_fade.inputs["From Min"].default_value = 0.08
    v_fade.inputs["From Max"].default_value = 0.88
    v_fade.inputs["To Min"].default_value = 1.0
    v_fade.inputs["To Max"].default_value = 0.0
    links.new(sep.outputs["Y"], v_fade.inputs["Value"])

    # Animated wispy cloud noise stretched horizontally
    map_n = nodes.new("ShaderNodeMapping")
    map_n.inputs["Scale"].default_value = (0.75, 2.2, 1.0)
    links.new(tc.outputs["UV"], map_n.inputs["Vector"])

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.65
    links.new(map_n.outputs["Vector"], noise.inputs["Vector"])

    cr_n = nodes.new("ShaderNodeValToRGB")
    cr_n.color_ramp.elements[0].position = 0.20
    cr_n.color_ramp.elements[0].color = (0.08, 0.08, 0.08, 1.0)
    cr_n.color_ramp.elements[1].position = 0.64
    cr_n.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(noise.outputs["Fac"], cr_n.inputs["Fac"])

    mul1 = nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    links.new(grad_x.outputs["Fac"], mul1.inputs[0])
    links.new(v_fade.outputs["Result"], mul1.inputs[1])

    mul2 = nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    links.new(mul1.outputs["Value"], mul2.inputs[0])
    links.new(cr_n.outputs["Color"], mul2.inputs[1])

    mul3 = nodes.new("ShaderNodeMath")
    mul3.operation = "MULTIPLY"
    mul3.inputs[1].default_value = max_opacity
    links.new(mul2.outputs["Value"], mul3.inputs[0])
    links.new(mul3.outputs["Value"], mix_sh.inputs["Fac"])

    map_n.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    map_n.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
    map_n.inputs["Location"].default_value = drift_vec
    map_n.inputs["Location"].keyframe_insert(data_path="default_value", frame=max(2, total_frames))
    if nt.animation_data and nt.animation_data.action:
        for fc in nt.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    return mat


def _build_frosted_lantern_colonnade(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Build 8 frosted stone & brass river-ghat lanterns flanking the colonnade and steps."""
    lantern_specs = [
        (-2.48, 2.78, shodoritu_common.STAGE_TOP_Z, 1.00, True),
        (2.48, 2.78, shodoritu_common.STAGE_TOP_Z, 1.00, True),
        (-3.65, 1.48, shodoritu_common.STAGE_TOP_Z, 0.94, True),
        (3.55, 1.48, shodoritu_common.STAGE_TOP_Z, 0.94, True),
        (-4.42, -0.45, shodoritu_common.STAGE_TOP_Z, 0.92, False),
        (4.42, -0.45, shodoritu_common.STAGE_TOP_Z, 0.92, False),
        (-2.42, 4.18, -0.18, 0.88, True),
        (2.42, 4.18, -0.18, 0.88, True),
    ]

    bm_stone = bmesh.new()
    bm_rime = bmesh.new()
    bm_brass = bmesh.new()
    bm_core = bmesh.new()

    for idx, (lx, ly, bz, sc, add_light) in enumerate(lantern_specs):
        bmesh.ops.create_cone(
            bm_stone,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.17 * sc,
            radius2=0.14 * sc,
            depth=0.12 * sc,
            matrix=Matrix.Translation((lx, ly, bz + 0.06 * sc)),
        )
        bmesh.ops.create_cone(
            bm_stone,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.078 * sc,
            radius2=0.068 * sc,
            depth=0.56 * sc,
            matrix=Matrix.Translation((lx, ly, bz + 0.40 * sc)),
        )
        deck_z = bz + 0.70 * sc
        bmesh.ops.create_cone(
            bm_brass,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.135 * sc,
            radius2=0.145 * sc,
            depth=0.045 * sc,
            matrix=Matrix.Translation((lx, ly, deck_z)),
        )
        cam_z = deck_z + 0.13 * sc
        for c_i in range(4):
            ang = math.radians(45.0 + 90.0 * c_i)
            mx = lx + 0.095 * sc * math.cos(ang)
            my = ly + 0.095 * sc * math.sin(ang)
            bmesh.ops.create_cone(
                bm_stone,
                cap_ends=True,
                cap_tris=False,
                segments=6,
                radius1=0.015 * sc,
                radius2=0.014 * sc,
                depth=0.22 * sc,
                matrix=Matrix.Translation((mx, my, cam_z)),
            )
        bmesh.ops.create_cone(
            bm_core,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.054 * sc,
            radius2=0.046 * sc,
            depth=0.16 * sc,
            matrix=Matrix.Translation((lx, ly, cam_z)),
        )
        roof_z = deck_z + 0.27 * sc
        bmesh.ops.create_cone(
            bm_stone,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.19 * sc,
            radius2=0.05 * sc,
            depth=0.12 * sc,
            matrix=Matrix.Translation((lx, ly, roof_z)),
        )
        bmesh.ops.create_cone(
            bm_rime,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.195 * sc,
            radius2=0.052 * sc,
            depth=0.045 * sc,
            matrix=Matrix.Translation((lx, ly, roof_z + 0.032 * sc)),
        )
        bmesh.ops.create_icosphere(
            bm_brass,
            subdivisions=2,
            radius=0.028 * sc,
            matrix=Matrix.Translation((lx, ly, roof_z + 0.08 * sc)),
        )

        if add_light:
            ldata = bpy.data.lights.new(name=f"FrostLanternLight_{idx}", type="POINT")
            ldata.energy = 42.0
            ldata.color = (1.0, 0.80, 0.46)
            ldata.shadow_soft_size = 0.16
            lobj = bpy.data.objects.new(name=f"FrostLanternLight_{idx}", object_data=ldata)
            lobj.location = (lx, ly, cam_z)
            col.objects.link(lobj)

    for bm_c in (bm_stone, bm_rime, bm_brass, bm_core):
        bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    shodoritu_common._new_mesh_obj(col, "FrostedLanternStone", bm_stone, [mats["FrostedStone"]], smooth=False)
    shodoritu_common._new_mesh_obj(col, "FrostedLanternRime", bm_rime, [mats["FrostRime"]], smooth=True)
    shodoritu_common._new_mesh_obj(col, "FrostedLanternBrass", bm_brass, [mats["PolishedBrass"]], smooth=True)
    shodoritu_common._new_mesh_obj(col, "FrostedLanternCores", bm_core, [mats["LanternCore"]], smooth=True)


def _add_uv_plane(
    col: bpy.types.Collection,
    name: str,
    mat: bpy.types.Material,
    center: tuple[float, float, float],
    width: float,
    height: float,
    rot_z_deg: float = 0.0,
    tilt_x_deg: float = 0.0,
) -> bpy.types.Object:
    """Create a subdivided quad plane with clean [0..1] UVs for EEVEE Next mist sheets."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    nx, nz = 8, 4
    verts = []
    for j in range(nz + 1):
        v_f = j / float(nz)
        z_local = (v_f - 0.5) * height
        row = []
        for i in range(nx + 1):
            u_f = i / float(nx)
            x_local = (u_f - 0.5) * width
            y_curve = 0.35 * math.sin(u_f * math.pi)
            row.append(bm.verts.new((x_local, y_curve, z_local)))
        verts.append(row)
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
            uvs = [
                (i / float(nx), j / float(nz)),
                ((i + 1) / float(nx), j / float(nz)),
                ((i + 1) / float(nx), (j + 1) / float(nz)),
                (i / float(nx), (j + 1) / float(nz)),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = shodoritu_common._new_mesh_obj(col, name, bm, [mat], smooth=True)
    obj.location = center
    obj.rotation_euler = (math.radians(tilt_x_deg), 0.0, math.radians(rot_z_deg))
    obj.visible_shadow = False
    return obj


def _build_animated_river_mist(
    col: bpy.types.Collection,
    total_frames: int,
) -> None:
    """Create layered animated translucent winter mist sheets drifting across the glassy river."""
    mist_mat_a = _make_animated_mist_material(
        "RiverMistSheetA",
        mist_rgb=(0.80, 0.91, 1.00),
        max_opacity=0.68,
        noise_scale=2.2,
        drift_vec=(0.52, 0.06, 0.0),
        emit_strength=1.45,
        total_frames=total_frames,
    )
    mist_mat_b = _make_animated_mist_material(
        "RiverMistSheetB",
        mist_rgb=(0.86, 0.94, 1.00),
        max_opacity=0.58,
        noise_scale=3.0,
        drift_vec=(-0.44, 0.08, 0.0),
        emit_strength=1.25,
        total_frames=total_frames,
    )
    wisp_mat = _make_animated_mist_material(
        "GhatWispMistMat",
        mist_rgb=(0.76, 0.89, 1.00),
        max_opacity=0.38,
        noise_scale=3.6,
        drift_vec=(0.36, 0.04, 0.0),
        emit_strength=1.05,
        total_frames=total_frames,
    )

    river_sheets = [
        ("RiverMist_0", mist_mat_a, (-0.4, 4.6, 0.14), 12.0, 1.65, 2.0, 0.55),
        ("RiverMist_1", mist_mat_b, (0.6, 6.2, 0.32), 15.5, 2.10, -3.0, -0.58),
        ("RiverMist_2", mist_mat_a, (-1.2, 8.4, 0.54), 19.5, 2.50, 4.0, 0.65),
        ("RiverMist_3", mist_mat_b, (1.0, 11.2, 0.82), 24.0, 2.95, -2.5, -0.62),
        ("RiverMist_4", mist_mat_a, (0.0, 14.6, 1.12), 28.0, 3.40, 1.5, 0.60),
        ("RiverMist_5", mist_mat_b, (-0.8, 19.0, 1.45), 33.0, 3.80, -2.0, -0.54),
        ("RiverMist_West0", mist_mat_a, (-8.4, 1.2, 0.16), 9.5, 1.75, 72.0, 0.44),
        ("RiverMist_West1", mist_mat_b, (-10.2, 3.4, 0.42), 11.5, 2.10, 68.0, -0.46),
    ]
    for name, mat, loc, w, h, rz, dx in river_sheets:
        obj = _add_uv_plane(col, name, mat, loc, w, h, rot_z_deg=rz)
        obj.location = loc
        obj.keyframe_insert(data_path="location", frame=1)
        obj.location = (loc[0] + dx, loc[1] + 0.12, loc[2] + 0.04)
        obj.keyframe_insert(data_path="location", frame=max(2, total_frames))

    ghat_wisps = [
        ("GhatMistWisp_L", wisp_mat, (-3.15, 2.25, 0.34), 3.6, 0.65, 8.0, 0.28),
        ("GhatMistWisp_R", wisp_mat, (3.05, 2.20, 0.34), 3.4, 0.62, -10.0, -0.26),
        ("GhatMistWisp_CenterLow", wisp_mat, (0.0, 3.15, 0.20), 4.8, 0.58, 0.0, 0.26),
    ]
    for name, mat, loc, w, h, rz, dx in ghat_wisps:
        obj = _add_uv_plane(col, name, mat, loc, w, h, rot_z_deg=rz, tilt_x_deg=12.0)
        obj.location = loc
        obj.keyframe_insert(data_path="location", frame=1)
        obj.location = (loc[0] + dx, loc[1], loc[2] + 0.03)
        obj.keyframe_insert(data_path="location", frame=max(2, total_frames))


def _build_frost_dew_motes(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> None:
    """Create 60 animated shimmering ice-blue frost-dew light motes around Cello, Celesta & Harp."""
    rng = random.Random(2505)
    centers = [
        (-1.68, -0.22, 0.72),  # Around Cello
        (0.18, 0.42, 0.78),    # Around Celesta
        (2.05, -0.24, 0.90),   # Around Harp
        (0.00, 2.10, 0.62),    # Drifting at river ghat threshold
    ]

    mote_mat = mats["FrostDewMote"]
    for i in range(60):
        cx, cy, cz = centers[i % len(centers)]
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.28, 1.05)
        x0 = cx + rad * math.cos(ang)
        y0 = cy + rad * math.sin(ang) * 0.72
        z0 = max(0.22, cz + rng.uniform(-0.38, 0.78))

        base_r = rng.uniform(0.014, 0.028)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=base_r)
        m_obj = shodoritu_common._new_mesh_obj(col, f"FrostDewMote_{i:02d}", bm, [mote_mat], smooth=True)
        m_obj.visible_shadow = False

        # Distinct ice-blue & frost-cyan tones
        tone = rng.choice([
            (0.08, 0.58, 1.00),
            (0.18, 0.74, 1.00),
            (0.36, 0.85, 1.00),
        ])
        phase = rng.uniform(0.0, 2.0 * math.pi)
        sway_x = rng.uniform(0.08, 0.22) * (1.0 if i % 2 == 0 else -1.0)
        rise_z = rng.uniform(0.16, 0.34)

        for fnum in range(1, total_frames + 1, 4):
            u = (fnum - 1) / float(max(1, total_frames - 1))
            px = x0 + sway_x * math.sin(u * math.pi * 1.5 + phase) + 0.12 * u
            py = y0 + 0.06 * math.cos(u * math.pi * 2.0 + phase)
            pz = z0 + rise_z * u + 0.05 * math.sin(u * math.pi * 2.5 + phase)
            m_obj.location = (px, py, pz)
            m_obj.keyframe_insert(data_path="location", frame=fnum)

            twinkle = 0.5 + 0.5 * math.sin(u * math.pi * 4.0 + phase)
            alpha = 0.42 + 0.54 * twinkle
            sc = 0.78 + 0.44 * twinkle
            m_obj.color = (*tone, alpha)
            m_obj.keyframe_insert(data_path="color", frame=fnum)
            m_obj.scale = (sc, sc, sc)
            m_obj.keyframe_insert(data_path="scale", frame=fnum)


def build_scene(samples: int = 20) -> dict[str, Any]:
    """Assemble the complete V. Sheet winter river-mist & frost-dew Blender scene."""
    pal = shodoritu_common.get_season_palette(
        SEASON_KEY,
        start_s=START_S,
        dur_s=DUR_S,
        sky_horizon_color=(0.24, 0.38, 0.58),
        sky_zenith_color=(0.02, 0.05, 0.16),
        sky_strength=0.95,
        sun_color=(0.76, 0.88, 1.00),
        sun_energy=1.35,
        sun_elevation_deg=18.0,
        sun_azimuth_deg=22.0,
        fill_color=(0.76, 0.88, 1.00),
        fill_energy=380.0,
        rim_color=(0.66, 0.84, 1.00),
        rim_energy=620.0,
        water_color=(0.008, 0.025, 0.068),
        water_roughness=0.015,
        water_wave_scale=1.0,
        water_wave_strength=0.018,
        floor_wetness=0.40,
        terracotta_tint=(0.36, 0.12, 0.07),
        prodip_energy=64.0,
        exposure=-0.58,
        camera_target=(0.12, 0.72, 1.08),
        camera_orbit_az_deg=(-5.0, 5.0),
        camera_dist=10.35,
        camera_z=(3.24, 3.44),
        camera_lens_mm=29.0,
    )
    rig = shodoritu_common.build_bengal_pavilion_base(pal, samples=samples)
    col = rig["collection"]
    mats = rig["mats"]
    total_frames = int(rig["total_frames"])

    _make_frost_materials(mats)

    # Pale silver-blue winter dawn moon visible cleanly through the central ghat arch
    bm_moon = bmesh.new()
    bmesh.ops.create_uvsphere(bm_moon, u_segments=28, v_segments=16, radius=1.20)
    moon_obj = shodoritu_common._new_mesh_obj(col, "WinterDawnMoon", bm_moon, [mats["WinterMoon"]], smooth=True)
    moon_obj.location = (0.35, 38.0, 5.1)
    moon_obj.visible_shadow = False

    # Cool moonlight-frost backlight + balanced instrument key lights so Cello, Celesta & Harp read crisply
    frost_back = bpy.data.lights.new(name="MoonlightFrostBackSpot", type="SPOT")
    frost_back.energy = 900.0
    frost_back.color = (0.64, 0.84, 1.0)
    frost_back.spot_size = math.radians(64.0)
    frost_back.spot_blend = 0.70
    frost_back.shadow_soft_size = 1.6
    fb_obj = bpy.data.objects.new("MoonlightFrostBackSpot", frost_back)
    fb_obj.location = (0.0, 11.5, 3.8)
    fb_obj.rotation_euler = (Vector((0.0, 3.5, 0.6)) - fb_obj.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(fb_obj)

    for tag, l_loc, l_tgt, l_en, l_col in (
        ("CelloKey", (-2.4, -3.2, 1.9), (-1.65, -0.20, 0.65), 140.0, (1.0, 0.92, 0.82)),
        ("CelestaKey", (0.2, -3.2, 1.9), (0.18, 0.35, 0.65), 150.0, (0.90, 0.95, 1.0)),
        ("HarpKey", (2.7, -3.0, 2.0), (2.05, -0.24, 0.85), 145.0, (1.0, 0.90, 0.80)),
    ):
        common._add_area_light(col, tag, l_loc, l_tgt, energy=l_en, color=l_col, size=2.2)

    # Featured Winter Ensemble: Cello (left-center), Celesta (center), Harp (right-center)
    shodoritu_common.place_viol((-1.42, -0.25), rot_z=16.0, mode="cello", scale=1.08, mats=mats)
    shodoritu_common.build_celesta((0.18, 0.40), rot_z=0.0, scale=1.08, mats=mats)
    shodoritu_common.place_harp((2.05, -0.24), rot_z=-24.0, scale=0.95, mats=mats)

    _build_frosted_lantern_colonnade(col, mats)
    _build_animated_river_mist(col, total_frames)
    _build_frost_dew_motes(col, mats, total_frames)
    return rig


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render Shodoritu Season 5 (Sheet) 3s 3D preview.")
    parser.add_argument("--stills-only", action="store_true", help="Render mid-frame PNG diagnostic only")
    parser.add_argument("--samples", type=int, default=20, help="EEVEE Next TAA samples")
    return parser.parse_args(argv)


def main() -> None:
    args = _parse_args()
    rig = build_scene(samples=args.samples)
    if args.stills_only:
        mid_f = max(1, int(rig["total_frames"]) // 2)
        common.render_diagnostic_stills([("sheet_mid", mid_f)], shodoritu_common.OUT_DIR, "diag")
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
