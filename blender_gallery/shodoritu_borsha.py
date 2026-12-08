"""Season 2 — II. Borsha (Monsoon Rain, Concentric Ripples & Prodip Lamps) 3s 3D showcase scene."""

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

SEASON_KEY = "borsha"
DEFAULT_START_S = 82.0
DEFAULT_DUR_S = 3.0
OUT_WEBM = shodoritu_common.OUT_DIR / "shodoritu_s2_borsha_3s.webm"
OUT_PNG = shodoritu_common.OUT_DIR / "shodoritu_s2_borsha_3s.png"


def _setup_monsoon_sky(scene: bpy.types.Scene) -> None:
    """Configure deep slate-indigo monsoon overcast gradient tightly across camera view."""
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.05
    links.new(bg.outputs["Background"], out.inputs["Surface"])

    geom = nodes.new("ShaderNodeNewGeometry")
    flip = nodes.new("ShaderNodeVectorMath")
    flip.operation = "SCALE"
    flip.inputs["Scale"].default_value = -1.0
    links.new(geom.outputs["Incoming"], flip.inputs[0])

    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(flip.outputs["Vector"], sep.inputs["Vector"])

    mr = nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.00
    mr.inputs["From Max"].default_value = 0.16
    links.new(sep.outputs["Z"], mr.inputs["Value"])

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.65
    links.new(flip.outputs["Vector"], noise.inputs["Vector"])

    mix_grad = nodes.new("ShaderNodeMix")
    mix_grad.data_type = "FLOAT"
    mix_grad.inputs["Factor"].default_value = 0.22
    links.new(mr.outputs["Result"], mix_grad.inputs["A"])
    links.new(noise.outputs["Fac"], mix_grad.inputs["B"])

    cr = nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.05
    cr.color_ramp.elements[0].color = (0.095, 0.135, 0.24, 1.0)
    mid = cr.color_ramp.elements.new(0.45)
    mid.color = (0.045, 0.068, 0.15, 1.0)
    cr.color_ramp.elements[1].position = 0.92
    cr.color_ramp.elements[1].color = (0.018, 0.028, 0.085, 1.0)
    links.new(mix_grad.outputs["Result"], cr.inputs["Fac"])
    links.new(cr.outputs["Color"], bg.inputs["Color"])


def _make_monsoon_cloud_material(name: str = "BorshaMonsoonCloud") -> bpy.types.Material:
    """Create brooding deep slate-indigo monsoon cloud shader with subtle silver-blue rim."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else "HASHED"
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Specular IOR Level"].default_value = 0.10
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.85
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.68
    noise.inputs["Distortion"].default_value = 0.85
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    cr = nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.24
    cr.color_ramp.elements[0].color = (0.020, 0.032, 0.088, 1.0)
    cr.color_ramp.elements[1].position = 0.80
    cr.color_ramp.elements[1].color = (0.12, 0.18, 0.30, 1.0)
    links.new(noise.outputs["Fac"], cr.inputs["Fac"])
    links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Emission Color"].default_value = (0.08, 0.12, 0.24, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.14

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    inv_f = nodes.new("ShaderNodeMath")
    inv_f.operation = "SUBTRACT"
    inv_f.inputs[0].default_value = 1.0
    links.new(lw.outputs["Facing"], inv_f.inputs[1])

    cr_a = nodes.new("ShaderNodeValToRGB")
    cr_a.color_ramp.elements[0].position = 0.22
    cr_a.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cr_a.color_ramp.elements[1].position = 0.72
    cr_a.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)
    links.new(noise.outputs["Fac"], cr_a.inputs["Fac"])

    mul = nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    links.new(cr_a.outputs["Color"], mul.inputs[0])
    links.new(inv_f.outputs["Value"], mul.inputs[1])
    links.new(mul.outputs["Value"], bsdf.inputs["Alpha"])

    mapping.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
    mapping.inputs["Location"].default_value = (0.9, 0.25, 0.1)
    mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=72)
    return mat


def _build_monsoon_clouds(col: bpy.types.Collection, total_frames: int) -> None:
    """Place layered slate-indigo monsoon cloud banks visibly billowing above river horizon."""
    mat = _make_monsoon_cloud_material()
    bm = bmesh.new()
    clouds = [
        (-12.5, 21.0, 5.8, 6.2, 3.0, 1.5),
        (-4.8, 22.5, 6.4, 6.8, 3.3, 1.7),
        (3.8, 22.0, 6.0, 6.6, 3.2, 1.6),
        (12.0, 20.5, 5.7, 6.0, 3.0, 1.5),
        (-8.2, 17.5, 5.2, 4.8, 2.5, 1.2),
        (6.8, 18.0, 5.4, 5.0, 2.6, 1.3),
    ]
    for cx, cy, cz, sx, sy, sz in clouds:
        bmesh.ops.create_icosphere(
            bm,
            subdivisions=3,
            radius=1.0,
            matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)),
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = shodoritu_common._new_mesh_obj(col, "MonsoonRainCloudBank", bm, [mat], smooth=True)
    obj.visible_shadow = False
    obj.location = (-0.6, 0.0, 0.0)
    obj.keyframe_insert(data_path="location", index=0, frame=1)
    obj.location = (0.8, 0.0, 0.0)
    obj.keyframe_insert(data_path="location", index=0, frame=total_frames)


def _build_rain_streaks(col: bpy.types.Collection, total_frames: int) -> None:
    """Build animated slanted silver 3D raindrop streaks sweeping seamlessly across the frame."""
    rain_mat = bpy.data.materials.new("BorshaSilverRain")
    rain_mat.use_nodes = True
    rain_mat.blend_method = "BLEND" if hasattr(rain_mat, "blend_method") else "HASHED"
    nt = rain_mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.86, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Emission Color"].default_value = (0.68, 0.82, 1.0, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.95
    bsdf.inputs["Alpha"].default_value = 0.46
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    fall_dx = -0.85
    fall_dz = -6.0
    streak_dir = Vector((fall_dx, 0.0, fall_dz)).normalized()
    quat = streak_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()

    rng = random.Random(820)

    def _make_rain_layer(
        layer_name: str,
        count: int,
        x_span: tuple[float, float],
        y_span: tuple[float, float],
        radius: float,
        length_rng: tuple[float, float],
        cycle_frames: int,
        phase_f: int,
        avoid_center_x: float = 0.0,
    ) -> None:
        bm = bmesh.new()
        z_tile = abs(fall_dz)
        placed = 0
        attempts = 0
        while placed < count and attempts < count * 4:
            attempts += 1
            rx = rng.uniform(*x_span)
            if avoid_center_x > 0.0 and abs(rx) < avoid_center_x and rng.random() < 0.72:
                continue
            ry = rng.uniform(*y_span)
            rz = rng.uniform(0.0, z_tile)
            r_len = rng.uniform(*length_rng)
            r_rad = radius * rng.uniform(0.75, 1.2)
            for z_off, x_off in ((0.0, 0.0), (z_tile, -fall_dx)):
                pos = Vector((rx + x_off, ry, rz + z_off))
                bmesh.ops.create_cone(
                    bm,
                    cap_ends=True,
                    cap_tris=False,
                    segments=6,
                    radius1=r_rad * 0.35,
                    radius2=r_rad,
                    depth=r_len,
                    matrix=Matrix.Translation(pos) @ quat,
                )
            placed += 1
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obj = shodoritu_common._new_mesh_obj(col, layer_name, bm, [rain_mat], smooth=True)
        obj.visible_shadow = False

        f_cur = 1 - phase_f
        while f_cur <= total_frames + cycle_frames:
            f_start = f_cur
            f_end = f_cur + cycle_frames - 1
            if f_end >= 1 and f_start <= total_frames:
                f_s_clamp = max(1, f_start)
                u_s = (f_s_clamp - f_start) / float(cycle_frames)
                obj.location = (fall_dx * u_s, 0.0, fall_dz * u_s)
                obj.keyframe_insert(data_path="location", frame=f_s_clamp)

                f_e_clamp = min(total_frames, f_end)
                u_e = (f_e_clamp - f_start + 1) / float(cycle_frames)
                obj.location = (fall_dx * u_e, 0.0, fall_dz * u_e)
                obj.keyframe_insert(data_path="location", frame=f_e_clamp)
            f_cur += cycle_frames

        if obj.animation_data and obj.animation_data.action:
            for fc in obj.animation_data.action.fcurves:
                kps = fc.keyframe_points
                for idx, kp in enumerate(kps):
                    if idx % 2 == 1 and idx + 1 < len(kps):
                        kp.interpolation = "CONSTANT"
                    else:
                        kp.interpolation = "LINEAR"

    # Fine delicate foreground rain (sparser directly in front of sheltered Cello & Sitar) + heavy river/side monsoon rain
    _make_rain_layer("RainStreaks_Foreground", 160, (-7.2, 7.2), (-6.2, -2.0), 0.0038, (0.28, 0.48), 18, 0, avoid_center_x=2.3)
    _make_rain_layer("RainStreaks_MidRiver", 240, (-10.0, 10.0), (2.8, 9.8), 0.0056, (0.38, 0.62), 22, 7)
    _make_rain_layer("RainStreaks_FarHorizon", 170, (-13.5, 13.5), (10.5, 18.5), 0.0075, (0.48, 0.76), 26, 13)


def _build_concentric_ripples(col: bpy.types.Collection, total_frames: int) -> None:
    """Build animated expanding concentric ripple rings in both courtyard basins and river water."""
    rip_mat = bpy.data.materials.new("BorshaRippleRing")
    rip_mat.use_nodes = True
    nt = rip_mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Specular IOR Level"].default_value = 0.90
    obj_info = nodes.new("ShaderNodeObjectInfo")
    mul_em = nodes.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    mul_em.inputs[1].default_value = 1.9
    links.new(obj_info.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(obj_info.outputs["Color"], bsdf.inputs["Emission Color"])
    links.new(obj_info.outputs["Alpha"], mul_em.inputs[0])
    links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])
    links.new(obj_info.outputs["Alpha"], bsdf.inputs["Alpha"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    rip_mat.blend_method = "BLEND" if hasattr(rip_mat, "blend_method") else "HASHED"

    def _add_ripple_site(
        tag: str,
        center: tuple[float, float, float],
        max_radius: float,
        ring_thick: float,
        n_rings: int,
        cycle_len: int,
        phase_offset: int,
    ) -> None:
        for r_i in range(n_rings):
            bm = bmesh.new()
            n_seg = 44
            r_in = max(0.05, 1.0 - ring_thick)
            r_out = 1.0
            v_bi, v_bo, v_ti, v_to = [], [], [], []
            for k in range(n_seg):
                a = 2.0 * math.pi * k / n_seg
                ca, sa = math.cos(a), math.sin(a)
                v_bi.append(bm.verts.new((r_in * ca, r_in * sa, 0.0)))
                v_bo.append(bm.verts.new((r_out * ca, r_out * sa, 0.0)))
                v_ti.append(bm.verts.new((r_in * ca, r_in * sa, 0.006)))
                v_to.append(bm.verts.new((r_out * ca, r_out * sa, 0.006)))
            for k in range(n_seg):
                kn = (k + 1) % n_seg
                bm.faces.new((v_ti[k], v_to[k], v_to[kn], v_ti[kn]))
                bm.faces.new((v_bo[k], v_to[k], v_to[kn], v_bo[kn]))
                bm.faces.new((v_bi[kn], v_ti[kn], v_ti[k], v_bi[k]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            obj = shodoritu_common._new_mesh_obj(col, f"Ripple_{tag}_{r_i}", bm, [rip_mat], smooth=True)
            obj.location = center
            obj.visible_shadow = False

            stagger = phase_offset + int(round(r_i * (cycle_len / float(n_rings))))
            for fnum in range(1, total_frames + 1, 2):
                u = ((fnum + stagger) % cycle_len) / float(cycle_len)
                rad = max_radius * (0.14 + 0.86 * u)
                alpha = max(0.0, 0.72 * math.sin(math.pi * min(1.0, u * 1.08)) * (1.0 - 0.65 * u))
                obj.scale = (rad, rad, 1.0)
                obj.keyframe_insert(data_path="scale", frame=fnum)
                obj.color = (0.74, 0.90, 1.0, alpha)
                obj.keyframe_insert(data_path="color", frame=fnum)

    # Courtyard puddle basins (left-front & right-front)
    _add_ripple_site("BasinL_A", (-2.85, -1.75, shodoritu_common.STAGE_TOP_Z + 0.011), 0.62, 0.058, 3, 24, 0)
    _add_ripple_site("BasinL_B", (-3.02, -1.62, shodoritu_common.STAGE_TOP_Z + 0.012), 0.36, 0.075, 2, 18, 9)
    _add_ripple_site("BasinR_A", (2.75, -1.85, shodoritu_common.STAGE_TOP_Z + 0.011), 0.58, 0.058, 3, 24, 6)
    _add_ripple_site("BasinR_B", (2.90, -1.72, shodoritu_common.STAGE_TOP_Z + 0.012), 0.34, 0.075, 2, 18, 15)

    # River ripples
    river_sites = [
        ("Riv0", (-1.1, 6.2, shodoritu_common.WATER_Z + 0.02), 1.05, 0.052, 0),
        ("Riv1", (1.2, 6.8, shodoritu_common.WATER_Z + 0.02), 1.10, 0.052, 8),
        ("Riv2", (-3.6, 7.6, shodoritu_common.WATER_Z + 0.02), 1.25, 0.050, 4),
        ("Riv3", (3.2, 8.0, shodoritu_common.WATER_Z + 0.02), 1.15, 0.052, 14),
        ("Riv4", (-7.6, 5.5, shodoritu_common.WATER_Z + 0.02), 1.25, 0.052, 11),
        ("Riv5", (-8.4, 8.8, shodoritu_common.WATER_Z + 0.02), 1.35, 0.050, 19),
        ("Riv6", (0.2, 9.5, shodoritu_common.WATER_Z + 0.02), 1.30, 0.050, 3),
    ]
    for tag, pos, max_r, thick, ph in river_sites:
        _add_ripple_site(tag, pos, max_r, thick, 3, 26, ph)


def _add_foreground_prodip_lamps(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> None:
    """Add intimate warm brass prodip lamps framing Cello & Sitar without mirror-hotspot glare."""
    lamp_specs = [
        (-2.10, 0.15, shodoritu_common.STAGE_TOP_Z, 0.14, 78.0),
        (-0.12, 1.38, shodoritu_common.STAGE_TOP_Z, 0.18, 86.0),
        (1.95, 0.15, shodoritu_common.STAGE_TOP_Z, 0.14, 78.0),
    ]
    bm_brass = bmesh.new()
    bm_terra = bmesh.new()
    for idx, (lx, ly, lz, ped_h, energy) in enumerate(lamp_specs):
        bmesh.ops.create_cone(
            bm_terra, cap_ends=True, cap_tris=False, segments=12,
            radius1=0.105, radius2=0.085, depth=ped_h,
            matrix=Matrix.Translation((lx, ly, lz + ped_h * 0.5)),
        )
        dish_z = lz + ped_h + 0.022
        bmesh.ops.create_cone(
            bm_brass, cap_ends=True, cap_tris=False, segments=20,
            radius1=0.045, radius2=0.092, depth=0.034,
            matrix=Matrix.Translation((lx, ly, dish_z)),
        )
        bm_f = bmesh.new()
        bmesh.ops.create_cone(
            bm_f, cap_ends=True, cap_tris=False, segments=12,
            radius1=0.017, radius2=0.002, depth=0.056,
            matrix=Matrix.Translation((0.0, 0.0, 0.026)),
        )
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        f_obj = shodoritu_common._new_mesh_obj(col, f"ShelterProdipFlame_{idx}", bm_f, [mats["ProdipFlame"]], smooth=True)
        f_obj.location = (lx, ly - 0.07, dish_z + 0.018)
        for fnum in range(1, total_frames + 1, 4):
            flick = 0.90 + 0.18 * math.sin(fnum * 0.52 + idx * 1.7)
            f_obj.scale = (1.0, 1.0, flick)
            f_obj.keyframe_insert(data_path="scale", frame=fnum)

        ldata = bpy.data.lights.new(name=f"ShelterProdipLight_{idx}", type="POINT")
        ldata.energy = energy
        ldata.color = (1.0, 0.56, 0.15)
        ldata.shadow_soft_size = 0.35
        ldata.specular_factor = 0.22
        lobj = bpy.data.objects.new(name=f"ShelterProdipLight_{idx}", object_data=ldata)
        lobj.location = (lx, ly - 0.07, dish_z + 0.20)
        col.objects.link(lobj)

    bmesh.ops.recalc_face_normals(bm_brass, faces=bm_brass.faces)
    bmesh.ops.recalc_face_normals(bm_terra, faces=bm_terra.faces)
    shodoritu_common._new_mesh_obj(col, "ShelterProdipBrass", bm_brass, [mats["PolishedBrass"]], smooth=True)
    shodoritu_common._new_mesh_obj(col, "ShelterProdipPedestals", bm_terra, [mats["TerracottaBrick"]], smooth=False)


def _build_sitar_active_timeline(start_s: float, dur_s: float, fps: int = 24) -> dict[str, Any]:
    """Ensure Sitar strings shimmer dynamically with Borsha melody phrases if sitar track is tacit."""
    tl = shodoritu_common.slice_score_timeline(
        start_s=start_s,
        dur_s=dur_s,
        track_ids={"sitar", "celesta", "harp", "pizzicato"},
        fps=fps,
    )
    sitar_notes = [n for n in tl.get("notes", []) if n.get("track_id") == "sitar"]
    if sitar_notes:
        return tl
    synth_notes = []
    for n in tl.get("notes", []):
        if n.get("track_id") in {"harp", "pizzicato", "celesta"}:
            synth_notes.append({**n, "track_id": "sitar", "instrument": "sitar"})
        else:
            synth_notes.append(n)
    return {**tl, "notes": synth_notes}


def build_scene(
    *,
    start_s: float = DEFAULT_START_S,
    dur_s: float = DEFAULT_DUR_S,
    fps: int = 24,
    samples: int = 20,
) -> dict[str, Any]:
    """Build Season 2 — II. Borsha (Monsoon Rain & Megh Malhar) scene."""
    pal = shodoritu_common.get_season_palette(
        SEASON_KEY,
        start_s=start_s,
        dur_s=dur_s,
        sky_horizon_color=(0.10, 0.14, 0.24),
        sky_zenith_color=(0.02, 0.03, 0.09),
        sky_strength=1.05,
        sun_color=(0.64, 0.78, 1.00),
        sun_energy=1.35,
        sun_elevation_deg=28.0,
        sun_azimuth_deg=38.0,
        fill_color=(0.66, 0.78, 0.98),
        fill_energy=480.0,
        rim_color=(0.56, 0.74, 1.00),
        rim_energy=600.0,
        terracotta_tint=(0.30, 0.082, 0.036),
        water_color=(0.018, 0.052, 0.11),
        water_roughness=0.10,
        water_wave_scale=4.2,
        water_wave_strength=0.28,
        floor_wetness=0.92,
        prodip_energy=68.0,
        exposure=-0.34,
        camera_target=(0.0, 0.85, 1.15),
        camera_orbit_az_deg=(-5.5, 5.5),
        camera_dist=10.4,
        camera_z=(3.18, 3.38),
        camera_lens_mm=28.5,
    )
    rig = shodoritu_common.build_bengal_pavilion_base(pal, fps=fps, samples=samples)
    _setup_monsoon_sky(bpy.context.scene)
    mats = rig["mats"]
    total_frames = int(rig["total_frames"])

    # Soften base prodip light specular factor so wet floor reflects rich warm amber glow without mirror-ball disks
    for pl in rig["prodip_lights"]:
        pl.data.shadow_soft_size = 0.32
        pl.data.specular_factor = 0.22
        pl.data.color = (1.0, 0.58, 0.16)

    # Singing Cello & Sitar sheltered inside the wet terracotta pavilion
    shodoritu_common.place_viol(
        (-1.25, 0.35),
        rot_z=18.0,
        mode="cello",
        scale=1.18,
        mats=mats,
    )
    sitar_tl = _build_sitar_active_timeline(start_s, dur_s, fps=fps)
    shodoritu_common.place_sitar(
        (0.95, 0.25),
        rot_z=-16.0,
        scale=1.12,
        timeline=sitar_tl,
        mats=mats,
        include_ektara=False,
    )

    _add_foreground_prodip_lamps(rig["collection"], mats, total_frames)
    _build_monsoon_clouds(rig["collection"], total_frames)
    _build_rain_streaks(rig["collection"], total_frames)
    _build_concentric_ripples(rig["collection"], total_frames)
    return rig


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build & render Shodoritu Season 2: II. Borsha (Monsoon Rain).")
    parser.add_argument("--start-sec", type=float, default=DEFAULT_START_S)
    parser.add_argument("--duration-sec", type=float, default=DEFAULT_DUR_S)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--stills-only", action="store_true", help="Render diagnostic frame 36 PNG only for fast QA")
    return parser.parse_args(argv)


def main() -> None:
    args = _parse_args()
    rig = build_scene(start_s=args.start_sec, dur_s=args.duration_sec, samples=args.samples)
    if args.stills_only:
        common.render_diagnostic_stills([("mid", max(1, int(rig["total_frames"]) // 2))], Path("/tmp/diag_shodoritu"), "diag_borsha")
        return
    scroll_spec = program_scroll.build_shodoritu_scroll_spec(SEASON_KEY, args.start_sec, args.duration_sec)
    shodoritu_common.render_season_clip(
        SEASON_KEY,
        args.start_sec,
        args.duration_sec,
        OUT_WEBM,
        OUT_PNG,
        scroll_spec=scroll_spec,
        fps=24,
        width=1280,
        height=720,
        samples=args.samples,
    )


if __name__ == "__main__":
    main()
