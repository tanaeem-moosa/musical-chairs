"""Ode to the Riemann Hypothesis — Outdoor Night Amphitheater, 3-Tower Organ, Mounted Astrolabe & Mosaic Stage."""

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
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_gallery import common, program_scroll, stage_mundi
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

FULL_BLEND_PATH = REPO_ROOT / "output" / "showcase_3d" / "riemann_hypothesis_3d.blend"
FULL_WEBM_PATH = REPO_ROOT / "output" / "showcase_3d" / "riemann_hypothesis_3d.webm"
FULL_TMP_FRAMES_DIR = REPO_ROOT / "output" / "showcase_3d" / "_tmp_frames_riemann_full"

STAGE_RADIUS = 8.40
STAGE_TOP_Z = 0.09
ORGAN_RISER_CENTER = (0.0, 5.10)
ORGAN_RISER_RADIUS = 3.15
ORGAN_RISER_TOP_Z = 0.50

RIEMANN_CAMERA_TARGET = (0.35, 1.35, 2.10)

CLOCK_ANCHOR = (4.65, 4.10, 1.55)
CLOCK_SCALE = 1.58
CLOCK_ROT_Z_DEG = -18.0

HERALD_ANCHOR = (0.0, -0.35, 0.0)
HERALD_SCALE = 1.12

# Score-driven mechanical stage lift timing constants (seconds)
LIFT_GAP_MERGE_S = 22.0
LIFT_RISE_LEAD_S = 2.50
LIFT_ARRIVE_LEAD_S = 0.12
LIFT_DESCEND_DELAY_S = 2.80
LIFT_DESCEND_DUR_S = 2.40


def _link_exclusively(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _make_mesh_obj(
    col: bpy.types.Collection,
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    *,
    smooth: bool = True,
    bevel_w: float = 0.0,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    if bevel_w > 0.0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
    return obj


def _apply_veined_stone_shader(
    mat: bpy.types.Material,
    dark_col: tuple[float, float, float, float],
    light_col: tuple[float, float, float, float],
    *,
    rough_min: float = 0.42,
    rough_max: float = 0.64,
    specular: float = 0.34,
) -> None:
    """Apply lightweight procedural basalt/slate veining and roughness variation to a material."""
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Specular IOR Level"].default_value = specular
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nodes.new("ShaderNodeTexCoord")
    noise_macro = nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 1.1
    noise_macro.inputs["Detail"].default_value = 4.0
    noise_macro.inputs["Roughness"].default_value = 0.58
    noise_macro.inputs["Distortion"].default_value = 0.75
    links.new(tc.outputs["Object"], noise_macro.inputs["Vector"])

    noise_fine = nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = 4.5
    noise_fine.inputs["Detail"].default_value = 5.0
    noise_fine.inputs["Roughness"].default_value = 0.62
    links.new(tc.outputs["Object"], noise_fine.inputs["Vector"])

    mix_pat = nodes.new("ShaderNodeMix")
    mix_pat.data_type = "FLOAT"
    mix_pat.inputs["Factor"].default_value = 0.35
    links.new(noise_macro.outputs["Fac"], mix_pat.inputs["A"])
    links.new(noise_fine.outputs["Fac"], mix_pat.inputs["B"])

    cr = nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.32
    cr.color_ramp.elements[0].color = dark_col
    cr.color_ramp.elements[1].position = 0.72
    cr.color_ramp.elements[1].color = light_col
    links.new(mix_pat.outputs["Result"], cr.inputs["Fac"])
    links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])

    mr = nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.30
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    links.new(mix_pat.outputs["Result"], mr.inputs["Value"])
    links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])


def _create_amphitheater_materials(mats: dict[str, bpy.types.Material]) -> None:
    """Configure rich veined stone, travertine inlay, and classical limestone materials."""
    stage_mundi._tune_stage_materials(mats)

    def _pbr(
        name: str,
        color: tuple[float, float, float, float],
        *,
        metallic: float = 0.0,
        roughness: float = 0.55,
        specular: float = 0.35,
    ) -> bpy.types.Material:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = color
            bsdf.inputs["Metallic"].default_value = metallic
            bsdf.inputs["Roughness"].default_value = roughness
            bsdf.inputs["Specular IOR Level"].default_value = specular
        mats[name] = mat
        return mat

    amb = _pbr("AmphitheaterStone", (0.044, 0.048, 0.058, 1.0), roughness=0.54, specular=0.36)
    _apply_veined_stone_shader(
        amb,
        (0.032, 0.036, 0.046, 1.0),
        (0.062, 0.068, 0.080, 1.0),
        rough_min=0.46,
        rough_max=0.68,
        specular=0.34,
    )
    _pbr("ClassicalLimestone", (0.24, 0.225, 0.205, 1.0), roughness=0.58, specular=0.35)
    _pbr("TravertineInlay", (0.145, 0.135, 0.122, 1.0), roughness=0.46, specular=0.38)

    # Give main amphitheater stage deck subtle veined dark basalt stone instead of flat monochrome
    _apply_veined_stone_shader(
        mats["PedestalWood"],
        (0.022, 0.024, 0.031, 1.0),
        (0.036, 0.038, 0.048, 1.0),
        rough_min=0.44,
        rough_max=0.60,
        specular=0.30,
    )


def _setup_night_sky_world(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """Build procedural starry midnight sky gradient + distant textured glowing full moon."""
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0
    links.new(bg.outputs["Background"], out.inputs["Surface"])

    geom = nodes.new("ShaderNodeNewGeometry")
    flip = nodes.new("ShaderNodeVectorMath")
    flip.operation = "SCALE"
    flip.inputs["Scale"].default_value = -1.0
    links.new(geom.outputs["Incoming"], flip.inputs[0])

    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(flip.outputs["Vector"], sep.inputs["Vector"])

    sky_ramp = nodes.new("ShaderNodeValToRGB")
    cr = sky_ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.016, 0.028, 0.062, 1.0)
    cr.elements[1].position = 0.62
    cr.elements[1].color = (0.002, 0.005, 0.016, 1.0)
    mid_el = cr.elements.new(0.18)
    mid_el.color = (0.006, 0.013, 0.036, 1.0)
    links.new(sep.outputs["Z"], sky_ramp.inputs["Fac"])

    mask = nodes.new("ShaderNodeMapRange")
    mask.clamp = True
    mask.inputs["From Min"].default_value = 0.04
    mask.inputs["From Max"].default_value = 0.16
    mask.inputs["To Min"].default_value = 0.0
    mask.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["Z"], mask.inputs["Value"])

    vor1 = nodes.new("ShaderNodeTexVoronoi")
    vor1.voronoi_dimensions = "3D"
    vor1.inputs["Scale"].default_value = 145.0
    links.new(flip.outputs["Vector"], vor1.inputs["Vector"])
    sr1 = nodes.new("ShaderNodeValToRGB")
    sr1.color_ramp.interpolation = "EASE"
    sr1.color_ramp.elements[0].position = 0.0
    sr1.color_ramp.elements[0].color = (1.0, 0.96, 0.88, 1.0)
    sr1.color_ramp.elements[1].position = 0.032
    sr1.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor1.outputs["Distance"], sr1.inputs["Fac"])

    vor2 = nodes.new("ShaderNodeTexVoronoi")
    vor2.voronoi_dimensions = "3D"
    vor2.inputs["Scale"].default_value = 310.0
    links.new(flip.outputs["Vector"], vor2.inputs["Vector"])
    sr2 = nodes.new("ShaderNodeValToRGB")
    sr2.color_ramp.interpolation = "EASE"
    sr2.color_ramp.elements[0].position = 0.0
    sr2.color_ramp.elements[0].color = (0.42, 0.56, 0.85, 1.0)
    sr2.color_ramp.elements[1].position = 0.028
    sr2.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor2.outputs["Distance"], sr2.inputs["Fac"])

    neb = nodes.new("ShaderNodeTexNoise")
    neb.inputs["Scale"].default_value = 3.2
    neb.inputs["Detail"].default_value = 3.0
    links.new(flip.outputs["Vector"], neb.inputs["Vector"])
    neb_col = nodes.new("ShaderNodeMix")
    neb_col.data_type = "RGBA"
    neb_col.inputs[6].default_value = (0.0, 0.0, 0.0, 1.0)
    neb_col.inputs[7].default_value = (0.012, 0.020, 0.044, 1.0)
    links.new(neb.outputs["Fac"], neb_col.inputs[0])

    add_stars = nodes.new("ShaderNodeMix")
    add_stars.data_type = "RGBA"
    add_stars.blend_type = "ADD"
    add_stars.inputs[0].default_value = 1.0
    links.new(sr1.outputs["Color"], add_stars.inputs[6])
    links.new(sr2.outputs["Color"], add_stars.inputs[7])

    add_neb = nodes.new("ShaderNodeMix")
    add_neb.data_type = "RGBA"
    add_neb.blend_type = "ADD"
    add_neb.inputs[0].default_value = 1.0
    links.new(add_stars.outputs[2], add_neb.inputs[6])
    links.new(neb_col.outputs[2], add_neb.inputs[7])

    gate_stars = nodes.new("ShaderNodeMix")
    gate_stars.data_type = "RGBA"
    gate_stars.blend_type = "MULTIPLY"
    gate_stars.inputs[0].default_value = 1.0
    links.new(add_neb.outputs[2], gate_stars.inputs[6])
    links.new(mask.outputs["Result"], gate_stars.inputs[7])

    final_sky = nodes.new("ShaderNodeMix")
    final_sky.data_type = "RGBA"
    final_sky.blend_type = "ADD"
    final_sky.inputs[0].default_value = 1.0
    links.new(sky_ramp.outputs["Color"], final_sky.inputs[6])
    links.new(gate_stars.outputs[2], final_sky.inputs[7])
    links.new(final_sky.outputs[2], bg.inputs["Color"])

    moon_mat = bpy.data.materials.new(name="NightMoonSurface")
    moon_mat.use_nodes = True
    mnt = moon_mat.node_tree
    mnodes = mnt.nodes
    mlinks = mnt.links
    mnodes.clear()
    mout = mnodes.new("ShaderNodeOutputMaterial")
    mem = mnodes.new("ShaderNodeEmission")
    mem.inputs["Strength"].default_value = 1.65
    mnoise = mnodes.new("ShaderNodeTexNoise")
    mnoise.inputs["Scale"].default_value = 5.2
    mnoise.inputs["Detail"].default_value = 6.0
    mnoise.inputs["Roughness"].default_value = 0.65
    mramp = mnodes.new("ShaderNodeValToRGB")
    mramp.color_ramp.elements[0].position = 0.38
    mramp.color_ramp.elements[0].color = (0.48, 0.56, 0.72, 1.0)
    mramp.color_ramp.elements[1].position = 0.68
    mramp.color_ramp.elements[1].color = (1.0, 0.97, 0.89, 1.0)
    mlinks.new(mnoise.outputs["Fac"], mramp.inputs["Fac"])
    mlinks.new(mramp.outputs["Color"], mem.inputs["Color"])
    mlinks.new(mem.outputs["Emission"], mout.inputs["Surface"])

    bm_moon = bmesh.new()
    bmesh.ops.create_uvsphere(bm_moon, u_segments=32, v_segments=16, radius=1.42)
    moon_obj = _make_mesh_obj(col, "AmphitheaterMoon", bm_moon, moon_mat, smooth=True)
    moon_obj.location = (-22.5, 38.0, 15.8)
    moon_obj.visible_shadow = False


def _build_organ_riser_stone(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Build widened rear stone riser (top z=0.50m) with travertine & brass trim anchoring the 3-Tower Organ."""
    cx, cy = ORGAN_RISER_CENTER
    n_seg = 96

    def _clamped_ring(radius: float) -> list[tuple[float, float]]:
        pts: list[tuple[float, float]] = []
        max_r = STAGE_RADIUS - 0.04
        for i in range(n_seg):
            ang = (2.0 * math.pi * i) / n_seg
            px = cx + radius * math.cos(ang)
            py = cy + radius * math.sin(ang)
            r_stage = math.hypot(px, py)
            if r_stage > max_r:
                s = max_r / r_stage
                px *= s
                py *= s
            pts.append((px, py))
        return pts

    def _add_step(radius: float, z0: float, z1: float, mat: bpy.types.Material, name: str) -> None:
        bm = bmesh.new()
        ring = _clamped_ring(radius)
        v_bot = [bm.verts.new((px, py, z0)) for px, py in ring]
        v_top = [bm.verts.new((px, py, z1)) for px, py in ring]
        for i in range(n_seg):
            inext = (i + 1) % n_seg
            bm.faces.new((v_bot[i], v_bot[inext], v_top[inext], v_top[i]))
        bm.faces.new(list(reversed(v_bot)))
        bm.faces.new(v_top)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        _make_mesh_obj(col, name, bm, mat, smooth=True)

    _add_step(ORGAN_RISER_RADIUS + 0.16, 0.09, 0.28, mats["ClassicalLimestone"], "OrganRiserStep1")
    _add_step(ORGAN_RISER_RADIUS + 0.17, 0.275, 0.295, mats["BrushedGold"], "OrganRiserGold1")
    _add_step(ORGAN_RISER_RADIUS, 0.28, ORGAN_RISER_TOP_Z, mats["AmphitheaterStone"], "OrganRiserDeck")
    _add_step(ORGAN_RISER_RADIUS + 0.015, ORGAN_RISER_TOP_Z - 0.020, ORGAN_RISER_TOP_Z, mats["BrushedGold"], "OrganRiserGoldTop")

    # Flush travertine border & permanent gold Organ threshold plate on top of riser deck
    bm_trav = bmesh.new()
    bm_gold = bmesh.new()
    outer_r = _clamped_ring(ORGAN_RISER_RADIUS - 0.08)
    inner_r = _clamped_ring(ORGAN_RISER_RADIUS - 0.34)
    z_inlay = ORGAN_RISER_TOP_Z + 0.0025
    v_out = [bm_trav.verts.new((p[0], p[1], z_inlay)) for p in outer_r]
    v_in = [bm_trav.verts.new((p[0], p[1], z_inlay)) for p in inner_r]
    for i in range(n_seg):
        inext = (i + 1) % n_seg
        bm_trav.faces.new((v_in[i], v_out[i], v_out[inext], v_in[inext]))

    # Crisp brass frame seated around the permanent 3-Tower Organ base (center=(0, 5.75))
    bmesh.ops.create_cube(
        bm_gold,
        size=1.0,
        matrix=Matrix.Translation((0.0, 5.75, ORGAN_RISER_TOP_Z + 0.003)) @ Matrix.Diagonal((5.02, 1.04, 0.006, 1.0)),
    )
    bmesh.ops.recalc_face_normals(bm_trav, faces=bm_trav.faces)
    bmesh.ops.recalc_face_normals(bm_gold, faces=bm_gold.faces)
    _make_mesh_obj(col, "OrganRiserTravertineBorder", bm_trav, mats["TravertineInlay"], smooth=True)
    _make_mesh_obj(col, "OrganPermanentThresholdPlate", bm_gold, mats["BrushedGold"], smooth=False)


def _add_quad_band(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float],
    p1: tuple[float, float],
    half_w: float,
    z: float,
) -> None:
    vx, vy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(vx, vy)
    if length < 1e-4:
        return
    nx, ny = -vy / length * half_w, vx / length * half_w
    v0 = bm.verts.new((p0[0] - nx, p0[1] - ny, z))
    v1 = bm.verts.new((p1[0] - nx, p1[1] - ny, z))
    v2 = bm.verts.new((p1[0] + nx, p1[1] + ny, z))
    v3 = bm.verts.new((p0[0] + nx, p0[1] + ny, z))
    bm.faces.new((v0, v1, v2, v3))


def _build_amphitheater_floor_mosaic(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Build flush geometric travertine & brushed-brass floor mosaic + foreground lantern bollards."""
    bm_trav = bmesh.new()
    bm_gold = bmesh.new()
    z_m = STAGE_TOP_Z + 0.0025
    z_g = STAGE_TOP_Z + 0.0035

    def _add_ring_band(bm: bmesh.types.BMesh, cx: float, cy: float, r0: float, r1: float, z: float, segs: int = 96, oct_clip: bool = False) -> None:
        v_in, v_out = [], []
        offset = (math.pi / 8.0) if oct_clip else 0.0
        for i in range(segs):
            a = offset + 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            px0, py0 = cx + r0 * ca, cy + r0 * sa
            px1, py1 = cx + r1 * ca, cy + r1 * sa
            v_in.append(bm.verts.new((px0, py0, z)))
            v_out.append(bm.verts.new((px1, py1, z)))
        for i in range(segs):
            inext = (i + 1) % segs
            # Skip ring segments clipped by rear Organ riser
            midx = 0.5 * (v_out[i].co.x + v_out[inext].co.x)
            midy = 0.5 * (v_out[i].co.y + v_out[inext].co.y)
            if math.hypot(midx - ORGAN_RISER_CENTER[0], midy - ORGAN_RISER_CENTER[1]) < ORGAN_RISER_RADIUS + 0.22:
                continue
            bm.faces.new((v_in[i], v_out[i], v_out[inext], v_in[inext]))

    # 1) Concentric Travertine Promenade Bands + BrushedGold hairline borders
    for r_in, r_out in ((3.70, 3.96), (6.88, 7.16)):
        _add_ring_band(bm_trav, 0.0, 0.0, r_in, r_out, z_m)
        _add_ring_band(bm_gold, 0.0, 0.0, r_in - 0.024, r_in, z_g)
        _add_ring_band(bm_gold, 0.0, 0.0, r_out, r_out + 0.024, z_g)

    # 2) Octagonal Sunburst Medallion surrounding Center Herald/Oracle Plinth (0.0, -0.35)
    hx, hy = HERALD_ANCHOR[0], HERALD_ANCHOR[1]
    _add_ring_band(bm_trav, hx, hy, 1.54, 1.80, z_m, segs=8, oct_clip=True)
    _add_ring_band(bm_gold, hx, hy, 1.515, 1.54, z_g, segs=8, oct_clip=True)
    _add_ring_band(bm_gold, hx, hy, 1.80, 1.825, z_g, segs=8, oct_clip=True)

    # 3) 16 Radial Travertine & Gold Pavement Spokes across the terrace
    for k in range(16):
        ang = math.radians(k * (360.0 / 16.0))
        dx, dy = math.cos(ang), math.sin(ang)
        # Step outward along ray, emitting segments outside center medallion & outside Organ riser
        pts_on_ray: list[float] = []
        r = 1.85
        while r <= 7.42:
            px, py = r * dx, r * dy
            d_herald = math.hypot(px - hx, py - hy)
            d_organ = math.hypot(px - ORGAN_RISER_CENTER[0], py - ORGAN_RISER_CENTER[1])
            in_ring = (3.68 <= r <= 3.98) or (6.86 <= r <= 7.18)
            valid = (d_herald > 1.82) and (d_organ > ORGAN_RISER_RADIUS + 0.24) and (not in_ring)
            if valid:
                pts_on_ray.append(r)
            elif len(pts_on_ray) >= 2:
                p0 = (pts_on_ray[0] * dx, pts_on_ray[0] * dy)
                p1 = (pts_on_ray[-1] * dx, pts_on_ray[-1] * dy)
                _add_quad_band(bm_trav, p0, p1, 0.042, z_m)
                _add_quad_band(bm_gold, p0, p1, 0.011, z_g)
                pts_on_ray.clear()
            else:
                pts_on_ray.clear()
            r += 0.14
        if len(pts_on_ray) >= 2:
            p0 = (pts_on_ray[0] * dx, pts_on_ray[0] * dy)
            p1 = (pts_on_ray[-1] * dx, pts_on_ray[-1] * dy)
            _add_quad_band(bm_trav, p0, p1, 0.042, z_m)
            _add_quad_band(bm_gold, p0, p1, 0.011, z_g)

    # 4) Central Re(s) = 1/2 Critical-Line Meridian Spine (Y=-7.42..+1.78, interrupted cleanly by Herald medallion)
    for y0, y1 in ((-7.42, -2.18), (1.42, 1.78)):
        _add_quad_band(bm_trav, (0.0, y0), (0.0, y1), 0.16, z_m)
        for sx in (-0.17, 0.17):
            _add_quad_band(bm_gold, (sx, y0), (sx, y1), 0.016, z_g)

    bmesh.ops.recalc_face_normals(bm_trav, faces=bm_trav.faces)
    bmesh.ops.recalc_face_normals(bm_gold, faces=bm_gold.faces)
    _make_mesh_obj(col, "FloorTravertineMosaic", bm_trav, mats["TravertineInlay"], smooth=False)
    _make_mesh_obj(col, "FloorBrassMosaic", bm_gold, mats["BrushedGold"], smooth=False)

    # 5) Two Low Classical Stone & Brass Perimeter Lantern Bollards framing outer foreground flanks
    bm_bol_stone = bmesh.new()
    bm_bol_gold = bmesh.new()
    bm_bol_glow = bmesh.new()
    for sx in (-1.0, 1.0):
        bx, by = sx * 5.20, -4.55
        bmesh.ops.create_cone(
            bm_bol_stone,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.26,
            radius2=0.22,
            depth=0.14,
            matrix=Matrix.Translation((bx, by, STAGE_TOP_Z + 0.07)),
        )
        bmesh.ops.create_cone(
            bm_bol_stone,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.16,
            radius2=0.14,
            depth=0.40,
            matrix=Matrix.Translation((bx, by, STAGE_TOP_Z + 0.34)),
        )
        bmesh.ops.create_cone(
            bm_bol_gold,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.18,
            radius2=0.18,
            depth=0.04,
            matrix=Matrix.Translation((bx, by, STAGE_TOP_Z + 0.56)),
        )
        bmesh.ops.create_cone(
            bm_bol_glow,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.11,
            radius2=0.12,
            depth=0.14,
            matrix=Matrix.Translation((bx, by, STAGE_TOP_Z + 0.65)),
        )
        bmesh.ops.create_cone(
            bm_bol_gold,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=0.20,
            radius2=0.04,
            depth=0.10,
            matrix=Matrix.Translation((bx, by, STAGE_TOP_Z + 0.77)),
        )
    bmesh.ops.recalc_face_normals(bm_bol_stone, faces=bm_bol_stone.faces)
    bmesh.ops.recalc_face_normals(bm_bol_gold, faces=bm_bol_gold.faces)
    bmesh.ops.recalc_face_normals(bm_bol_glow, faces=bm_bol_glow.faces)
    _make_mesh_obj(col, "ForegroundBollardsStone", bm_bol_stone, mats["ClassicalLimestone"], smooth=False)
    _make_mesh_obj(col, "ForegroundBollardsGold", bm_bol_gold, mats["BrushedGold"], smooth=False)
    glow_bol = _make_mesh_obj(col, "ForegroundBollardsGlow", bm_bol_glow, mats["LuminousElement"], smooth=True)
    glow_bol.color = (1.0, 0.74, 0.32, 0.72)


def _add_fluted_column(
    bm_stone: bmesh.types.BMesh,
    bm_gold: bmesh.types.BMesh,
    cx: float,
    cy: float,
    z_base: float,
    shaft_h: float,
    r_bot: float,
    r_top: float,
    rot_z_rad: float = 0.0,
) -> None:
    """Append a classical fluted shaft + plinth base + Doric echinus/abacus capital."""
    mat_rot = Matrix.Rotation(rot_z_rad, 4, "Z")
    bmesh.ops.create_cube(
        bm_stone,
        size=1.0,
        matrix=Matrix.Translation((cx, cy, z_base + 0.14)) @ mat_rot @ Matrix.Diagonal((r_bot * 2.8, r_bot * 2.8, 0.28, 1.0)),
    )
    z0 = z_base + 0.28
    z1 = z0 + shaft_h
    n_flutes = 24
    v_bot, v_top = [], []
    for k in range(n_flutes):
        phi = 2.0 * math.pi * k / n_flutes
        flute = 1.0 if (k % 2 == 0) else 0.92
        v_bot.append(bm_stone.verts.new((cx + r_bot * flute * math.cos(phi), cy + r_bot * flute * math.sin(phi), z0)))
        v_top.append(bm_stone.verts.new((cx + r_top * flute * math.cos(phi), cy + r_top * flute * math.sin(phi), z1)))
    for k in range(n_flutes):
        kn = (k + 1) % n_flutes
        bm_stone.faces.new((v_bot[k], v_bot[kn], v_top[kn], v_top[k]))
    bm_stone.faces.new(v_top)

    # Brass necking ring + Doric echinus + abacus
    bmesh.ops.create_cone(
        bm_gold,
        cap_ends=True,
        cap_tris=False,
        segments=20,
        radius1=r_top * 1.12,
        radius2=r_top * 1.12,
        depth=0.05,
        matrix=Matrix.Translation((cx, cy, z1 + 0.02)),
    )
    bmesh.ops.create_cone(
        bm_stone,
        cap_ends=True,
        cap_tris=False,
        segments=16,
        radius1=r_top,
        radius2=r_top * 1.52,
        depth=0.16,
        matrix=Matrix.Translation((cx, cy, z1 + 0.10)),
    )
    bmesh.ops.create_cube(
        bm_stone,
        size=1.0,
        matrix=Matrix.Translation((cx, cy, z1 + 0.26)) @ mat_rot @ Matrix.Diagonal((r_bot * 2.8, r_bot * 2.8, 0.16, 1.0)),
    )


def _build_colonnade_and_landscape(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Build multi-tier classical colonnade, stepped amphitheater seating, Roman arcade & moonlit pavilions."""
    bm_stone = bmesh.new()
    bm_gold = bmesh.new()

    def _add_prism_arc(
        bm: bmesh.types.BMesh,
        r_in: float,
        r_out: float,
        z0: float,
        z1: float,
        ang0_deg: float,
        ang1_deg: float,
        steps: int,
    ) -> None:
        rings_bot_in, rings_bot_out, rings_top_in, rings_top_out = [], [], [], []
        for i in range(steps + 1):
            a = math.radians(ang0_deg + (ang1_deg - ang0_deg) * (i / float(steps)))
            sa, ca = math.sin(a), math.cos(a)
            rings_bot_in.append(bm.verts.new((r_in * sa, r_in * ca, z0)))
            rings_bot_out.append(bm.verts.new((r_out * sa, r_out * ca, z0)))
            rings_top_in.append(bm.verts.new((r_in * sa, r_in * ca, z1)))
            rings_top_out.append(bm.verts.new((r_out * sa, r_out * ca, z1)))
        for i in range(steps):
            bm.faces.new((rings_bot_in[i], rings_bot_in[i + 1], rings_top_in[i + 1], rings_top_in[i]))
            bm.faces.new((rings_bot_out[i + 1], rings_bot_out[i], rings_top_out[i], rings_top_out[i + 1]))
            bm.faces.new((rings_top_in[i], rings_top_in[i + 1], rings_top_out[i + 1], rings_top_out[i]))
            bm.faces.new((rings_bot_out[i], rings_bot_out[i + 1], rings_bot_in[i + 1], rings_bot_in[i]))
        bm.faces.new((rings_bot_out[0], rings_bot_in[0], rings_top_in[0], rings_top_out[0]))
        bm.faces.new((rings_bot_in[-1], rings_bot_out[-1], rings_top_out[-1], rings_top_in[-1]))

    # 1) Inner Curved Parapet & Symmetric Fluted Colonnade Wings (open central vista -42..+42 deg)
    _add_prism_arc(bm_stone, 10.65, 11.25, -0.30, 0.72, -86.0, 86.0, 48)
    _add_prism_arc(bm_stone, 10.55, 11.35, 0.72, 0.86, -86.5, 86.5, 48)
    _add_prism_arc(bm_gold, 10.54, 11.36, 0.85, 0.88, -86.5, 86.5, 48)

    r_col = 10.95
    for ang_deg in (-82.0, -72.0, -62.0, -52.0, -42.0, 42.0, 52.0, 62.0, 72.0, 82.0):
        a = math.radians(ang_deg)
        _add_fluted_column(bm_stone, bm_gold, r_col * math.sin(a), r_col * math.cos(a), 0.86, 3.28, 0.24, 0.20, -a)

    for ang0, ang1 in ((-84.0, -40.0), (40.0, 84.0)):
        _add_prism_arc(bm_stone, 10.58, 11.32, 4.76, 5.20, ang0, ang1, 18)
        _add_prism_arc(bm_stone, 10.48, 11.42, 5.20, 5.38, ang0 - 0.5, ang1 + 0.5, 18)
        _add_prism_arc(bm_gold, 10.47, 11.43, 5.18, 5.22, ang0 - 0.5, ang1 + 0.5, 18)

    # 2) Concentric Stepped Amphitheater Seating Tiers (r=11.4..15.2m, -88..+88 deg)
    for idx, (r0, r1, z_top) in enumerate(((11.35, 12.25, 0.42), (12.25, 13.15, 0.84), (13.15, 14.10, 1.26), (14.10, 15.15, 1.68))):
        _add_prism_arc(bm_stone, r0, r1, -0.30, z_top, -88.0, 88.0, 48)
        _add_prism_arc(bm_gold, r0 - 0.01, r0 + 0.03, z_top - 0.02, z_top + 0.005, -88.0, 88.0, 48)

    # 3) Outer Curved Roman Arched Arcade Wings (r=15.45..16.25m, Left -84..-42 & Right +42..+84)
    # Continuous low rear apse parapet across center (-42..+42) keeping sky open for Organ & Astrolabe
    _add_prism_arc(bm_stone, 15.45, 16.20, 1.68, 2.38, -42.5, 42.5, 24)
    _add_prism_arc(bm_gold, 15.42, 16.24, 2.36, 2.40, -42.5, 42.5, 24)

    r_arc_in, r_arc_out = 15.45, 16.25
    r_arc_mid = 0.5 * (r_arc_in + r_arc_out)
    for wing0, wing1 in ((-84.0, -42.0), (42.0, 84.0)):
        n_bays = 6
        bay_span = (wing1 - wing0) / n_bays
        # Piers at bay boundaries
        for b in range(n_bays + 1):
            pa_deg = wing0 + b * bay_span
            pa = math.radians(pa_deg)
            px, py = r_arc_mid * math.sin(pa), r_arc_mid * math.cos(pa)
            mat_rot = Matrix.Rotation(-pa, 4, "Z")
            bmesh.ops.create_cube(
                bm_stone,
                size=1.0,
                matrix=Matrix.Translation((px, py, 3.84)) @ mat_rot @ Matrix.Diagonal((0.52, 0.84, 4.32, 1.0)),
            )
            # Impost capital moulding where arch springs (z=4.20m)
            bmesh.ops.create_cube(
                bm_stone,
                size=1.0,
                matrix=Matrix.Translation((px, py, 4.20)) @ mat_rot @ Matrix.Diagonal((0.62, 0.92, 0.14, 1.0)),
            )
        # Smooth semicircular spandrel arches spanning each bay (z=4.22..5.95m, continuous curved intrados)
        for b in range(n_bays):
            a0 = wing0 + b * bay_span + 0.9
            a1 = wing0 + (b + 1) * bay_span - 0.9
            bay_chord = r_arc_mid * math.radians(a1 - a0)
            arch_r = bay_chord * 0.46
            n_seg_a = 12
            r0_in, r0_out = r_arc_in + 0.04, r_arc_out - 0.04
            v_bi, v_bo, v_ti, v_to = [], [], [], []
            for s in range(n_seg_a + 1):
                u = s / float(n_seg_a)
                ang_s = math.radians(a0 + (a1 - a0) * u)
                sa_s, ca_s = math.sin(ang_s), math.cos(ang_s)
                z_arch = 4.22 + arch_r * math.sin(math.pi * u)
                v_bi.append(bm_stone.verts.new((r0_in * sa_s, r0_in * ca_s, z_arch)))
                v_bo.append(bm_stone.verts.new((r0_out * sa_s, r0_out * ca_s, z_arch)))
                v_ti.append(bm_stone.verts.new((r0_in * sa_s, r0_in * ca_s, 5.95)))
                v_to.append(bm_stone.verts.new((r0_out * sa_s, r0_out * ca_s, 5.95)))
            for s in range(n_seg_a):
                bm_stone.faces.new((v_bi[s], v_bi[s + 1], v_ti[s + 1], v_ti[s]))
                bm_stone.faces.new((v_bo[s + 1], v_bo[s], v_to[s], v_to[s + 1]))
                bm_stone.faces.new((v_bo[s], v_bo[s + 1], v_bi[s + 1], v_bi[s]))
                bm_stone.faces.new((v_ti[s], v_ti[s + 1], v_to[s + 1], v_to[s]))
            bm_stone.faces.new((v_bo[0], v_bi[0], v_ti[0], v_to[0]))
            bm_stone.faces.new((v_bi[-1], v_bo[-1], v_to[-1], v_ti[-1]))

        # Continuous arcade cornice & gold frieze beam over each wing (z=5.95..6.48m)
        _add_prism_arc(bm_stone, r_arc_in - 0.10, r_arc_out + 0.10, 5.95, 6.45, wing0 - 1.2, wing1 + 1.2, 18)
        _add_prism_arc(bm_gold, r_arc_in - 0.12, r_arc_out + 0.12, 6.26, 6.32, wing0 - 1.2, wing1 + 1.2, 18)

    # 4) Far Architectural Flanking Monuments (r=22.5m): Left Observatory Cupola + Right Classical Belvedere
    # Far-left Classical Observatory Dome Pavilion (-58 deg, r=22.5m)
    obs_a = math.radians(-58.0)
    ox, oy = 22.5 * math.sin(obs_a), 22.5 * math.cos(obs_a)
    bmesh.ops.create_cone(
        bm_stone, cap_ends=True, cap_tris=False, segments=24, radius1=3.20, radius2=3.00, depth=1.20,
        matrix=Matrix.Translation((ox, oy, 0.90)),
    )
    bmesh.ops.create_cone(
        bm_stone, cap_ends=True, cap_tris=False, segments=20, radius1=1.85, radius2=1.85, depth=4.00,
        matrix=Matrix.Translation((ox, oy, 3.50)),
    )
    for k in range(10):
        ca = 2.0 * math.pi * k / 10.0
        _add_fluted_column(bm_stone, bm_gold, ox + 2.55 * math.cos(ca), oy + 2.55 * math.sin(ca), 1.50, 3.40, 0.18, 0.15, 0.0)
    bmesh.ops.create_cone(
        bm_stone, cap_ends=True, cap_tris=False, segments=24, radius1=2.95, radius2=2.95, depth=0.50,
        matrix=Matrix.Translation((ox, oy, 5.72)),
    )
    bmesh.ops.create_cone(
        bm_gold, cap_ends=True, cap_tris=False, segments=24, radius1=2.98, radius2=2.98, depth=0.08,
        matrix=Matrix.Translation((ox, oy, 5.95)),
    )
    # Ribbed Hemisphere Dome (z=5.95..8.75m)
    dome_rings, dome_segs = 8, 24
    dome_r = 2.68
    d_verts = []
    for r_i in range(dome_rings):
        phi = (math.pi * 0.48) * (r_i / float(dome_rings - 1))
        rr = dome_r * math.cos(phi)
        zz = 5.98 + dome_r * math.sin(phi)
        d_verts.append([bm_stone.verts.new((ox + rr * math.cos(2.0 * math.pi * s / dome_segs), oy + rr * math.sin(2.0 * math.pi * s / dome_segs), zz)) for s in range(dome_segs)])
    for r_i in range(dome_rings - 1):
        for s in range(dome_segs):
            sn = (s + 1) % dome_segs
            bm_stone.faces.new((d_verts[r_i][s], d_verts[r_i][sn], d_verts[r_i + 1][sn], d_verts[r_i + 1][s]))
    bmesh.ops.create_cone(
        bm_gold, cap_ends=True, cap_tris=False, segments=12, radius1=0.14, radius2=0.02, depth=0.68,
        matrix=Matrix.Translation((ox, oy, 9.00)),
    )

    # Far-right Classical Temple Belvedere Pavilion (+58 deg, r=22.5m)
    bel_a = math.radians(58.0)
    bx, by = 22.5 * math.sin(bel_a), 22.5 * math.cos(bel_a)
    bel_rot = Matrix.Rotation(-bel_a, 4, "Z")
    bmesh.ops.create_cube(
        bm_stone, size=1.0,
        matrix=Matrix.Translation((bx, by, 0.90)) @ bel_rot @ Matrix.Diagonal((6.20, 3.60, 1.20, 1.0)),
    )
    bmesh.ops.create_cube(
        bm_stone, size=1.0,
        matrix=Matrix.Translation((bx, by + 0.55, 3.60)) @ bel_rot @ Matrix.Diagonal((4.60, 1.80, 4.20, 1.0)),
    )
    for cx_off in (-2.45, -1.47, -0.49, 0.49, 1.47, 2.45):
        world_p = Matrix.Translation((bx, by, 0.0)) @ bel_rot @ Vector((cx_off, -1.15, 0.0))
        _add_fluted_column(bm_stone, bm_gold, world_p.x, world_p.y, 1.50, 3.45, 0.19, 0.16, -bel_a)
    bmesh.ops.create_cube(
        bm_stone, size=1.0,
        matrix=Matrix.Translation((bx, by, 5.78)) @ bel_rot @ Matrix.Diagonal((6.10, 3.50, 0.56, 1.0)),
    )
    bmesh.ops.create_cube(
        bm_gold, size=1.0,
        matrix=Matrix.Translation((bx, by, 6.04)) @ bel_rot @ Matrix.Diagonal((6.16, 3.56, 0.08, 1.0)),
    )
    # Classical triangular pediment (z=6.08..7.85m)
    n_ped = 8
    for p_i in range(n_ped):
        frac = p_i / float(n_ped - 1)
        pw = 5.95 * (1.0 - 0.92 * frac)
        pz = 6.18 + frac * 1.65
        bmesh.ops.create_cube(
            bm_stone, size=1.0,
            matrix=Matrix.Translation((bx, by, pz)) @ bel_rot @ Matrix.Diagonal((pw, 3.30, 0.24, 1.0)),
        )

    bmesh.ops.recalc_face_normals(bm_stone, faces=bm_stone.faces)
    bmesh.ops.recalc_face_normals(bm_gold, faces=bm_gold.faces)
    _make_mesh_obj(col, "ColonnadeLimestone", bm_stone, mats["ClassicalLimestone"], smooth=False)
    _make_mesh_obj(col, "ColonnadeGoldTrim", bm_gold, mats["BrushedGold"], smooth=True)

    # 5) Subtle dark moonlit terrain apron behind outer architecture (r=16..46m)
    bm_hills = bmesh.new()
    n_hill = 96
    r_inner, r_outer = 15.8, 46.0
    ring_in, ring_out = [], []
    for i in range(n_hill):
        a = 2.0 * math.pi * i / n_hill
        sa, ca = math.sin(a), math.cos(a)
        back_w = max(0.0, ca * 0.75 + 0.25)
        ridge_z = -0.6 + back_w * (1.55 + 0.55 * math.sin(a * 4.0 + 0.5) + 0.35 * math.cos(a * 7.0))
        ring_in.append(bm_hills.verts.new((r_inner * sa, r_inner * ca, -0.45)))
        ring_out.append(bm_hills.verts.new((r_outer * sa, r_outer * ca, ridge_z)))
    for i in range(n_hill):
        inext = (i + 1) % n_hill
        bm_hills.faces.new((ring_in[i], ring_in[inext], ring_out[inext], ring_out[i]))
    bmesh.ops.recalc_face_normals(bm_hills, faces=bm_hills.faces)
    _make_mesh_obj(col, "DistantHillsStone", bm_hills, mats["AmphitheaterStone"], smooth=True)


def build_riemann_night_amphitheater(
    mats: dict[str, bpy.types.Material],
) -> dict[str, list[bpy.types.Object]]:
    """Build outdoor moonlit amphitheater terrace, mosaics, classical arcade, starry sky & lighting."""
    scene = bpy.context.scene
    col = bpy.data.collections.new("RiemannNightAmphitheater")
    scene.collection.children.link(col)

    _setup_night_sky_world(scene, col)

    # 1) Ground & Subterranean Stage Drum (encloses mobile lift travel down to Z=-6.0m)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=32.0, depth=0.40, location=(0.0, 0.0, -0.55))
    outer_ground = bpy.context.active_object
    outer_ground.name = "OuterNightTerrace"
    outer_ground.data.materials.append(mats["AmphitheaterStone"])
    _link_exclusively(outer_ground, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=9.40, depth=6.05, location=(0.0, 0.0, -3.00))
    sub_drum = bpy.context.active_object
    sub_drum.name = "SubterraneanStageDrum"
    sub_drum.data.materials.append(mats["AmphitheaterStone"])
    _link_exclusively(sub_drum, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=8.90, depth=0.06, location=(0.0, 0.0, 0.02))
    lower_terrace = bpy.context.active_object
    lower_terrace.name = "StageLowerLimestoneTerrace"
    lower_terrace.data.materials.append(mats["ClassicalLimestone"])
    _link_exclusively(lower_terrace, col)

    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=STAGE_RADIUS, depth=STAGE_TOP_Z, location=(0.0, 0.0, STAGE_TOP_Z * 0.5))
    stage_deck = bpy.context.active_object
    stage_deck.name = "StageMainDeck"
    stage_deck.data.materials.append(mats["PedestalWood"])
    bev = stage_deck.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.012
    bev.segments = 2
    _link_exclusively(stage_deck, col)

    bpy.ops.mesh.primitive_torus_add(
        major_radius=STAGE_RADIUS - 0.008,
        minor_radius=0.014,
        major_segments=96,
        minor_segments=12,
        location=(0.0, 0.0, STAGE_TOP_Z - 0.012),
    )
    upper_trim = bpy.context.active_object
    upper_trim.name = "StageMainGoldTrim"
    upper_trim.data.materials.append(mats["BrushedGold"])
    _link_exclusively(upper_trim, col)

    # 2) Organ Riser + Floor Mosaic + 53-Compass + Classical Architecture
    _build_organ_riser_stone(col, mats)
    _build_amphitheater_floor_mosaic(col, mats)
    stage_mundi._build_harmonic_compass_ring(col, mats)
    _build_colonnade_and_landscape(col, mats)

    # 3) Nocturnal Moonlight + Architectural Arcade + Organ Reveal Lighting
    common._add_area_light(
        col,
        "MoonlightKey",
        location=(-14.0, 16.0, 14.0),
        target=(0.0, 1.5, 1.2),
        energy=3200.0,
        color=(0.56, 0.74, 1.0),
        size=11.0,
    )
    stage_mundi._add_spot_light(
        col,
        "StageFrontKeySpot",
        location=(9.0, -13.0, 9.2),
        target=(0.0, 0.6, 1.1),
        energy=3900.0,
        color=(1.0, 0.90, 0.78),
        spot_size_deg=78.0,
        spot_blend=0.72,
        radius=2.4,
    )
    common._add_area_light(
        col,
        "StageIndigoFill",
        location=(-12.5, -7.5, 6.8),
        target=(0.0, 0.8, 1.2),
        energy=1950.0,
        color=(0.44, 0.62, 1.0),
        size=9.5,
    )
    common._add_area_light(
        col,
        "StageOverheadWash",
        location=(0.0, 0.5, 13.5),
        target=(0.0, 1.2, 1.0),
        energy=780.0,
        color=(0.86, 0.91, 1.0),
        size=13.0,
    )
    for side, sx in (("L", -1.0), ("R", 1.0)):
        stage_mundi._add_spot_light(
            col,
            f"ColonnadeWash{side}",
            location=(sx * 4.0, 1.5, 1.6),
            target=(sx * 7.8, 7.6, 3.0),
            energy=1850.0,
            color=(1.0, 0.76, 0.45),
            spot_size_deg=75.0,
            spot_blend=0.68,
            radius=1.5,
        )
        # Warm architectural uplights grazing the outer arched Roman arcade gallery
        stage_mundi._add_spot_light(
            col,
            f"ArcadeGlow{side}",
            location=(sx * 10.6, 5.2, 1.8),
            target=(sx * 13.5, 7.4, 4.2),
            energy=1650.0,
            color=(1.0, 0.72, 0.38),
            spot_size_deg=85.0,
            spot_blend=0.75,
            radius=1.8,
        )

    org_l = stage_mundi._add_spot_light(
        col,
        "OrganFrontUplightL",
        location=(-2.1, 2.5, 0.65),
        target=(-1.0, 5.4, 3.2),
        energy=1050.0,
        color=(1.0, 0.80, 0.50),
        spot_size_deg=68.0,
        spot_blend=0.62,
        radius=0.8,
    )
    org_r = stage_mundi._add_spot_light(
        col,
        "OrganFrontUplightR",
        location=(2.1, 2.5, 0.65),
        target=(1.0, 5.4, 3.2),
        energy=1050.0,
        color=(1.0, 0.80, 0.50),
        spot_size_deg=68.0,
        spot_blend=0.62,
        radius=0.8,
    )
    stage_mundi._add_spot_light(
        col,
        "AstrolabeAccent",
        location=(2.2, -5.0, 4.2),
        target=(4.65, 4.10, 3.63),
        energy=720.0,
        color=(0.94, 0.96, 1.0),
        spot_size_deg=44.0,
        spot_blend=0.60,
        radius=1.2,
    )
    return {"organ_lights": [org_l, org_r]}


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
        matrix=Matrix.Translation((hx, hy, 0.61)),
    )
    obj = _make_mesh_obj(col, "HeraldProjectorColumn", bm, mats["LuminousElement"], smooth=True)
    obj.color = (0.08, 0.72, 1.0, 0.16)
    obj.parent = anchor_herald


def _build_astrolabe_column(
    anchor_clock: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
) -> bpy.types.Object:
    """Build fluted classical Astronomical Column + rear brass gimbal yoke mounting the Astrolabe."""
    col = bpy.data.collections.get("HarmonicClock53EDO")
    assert col is not None, "Missing HarmonicClock53EDO collection"

    bm_stone = bmesh.new()
    bm_gold = bmesh.new()
    bm_glow = bmesh.new()

    cx, cy, _ = CLOCK_ANCHOR
    rot_rad = math.radians(CLOCK_ROT_Z_DEG)
    mat_rot = Matrix.Rotation(rot_rad, 4, "Z")

    # Convert points in local unscaled pedestal space around (cx, cy) with rotation
    def to_w(lx: float, ly: float, lz: float) -> Vector:
        v = mat_rot @ Vector((lx, ly, 0.0))
        return Vector((cx + v.x, cy + v.y, lz))

    # 1) Stepped Octagonal Limestone & Brass Base Plinth on stage deck (z=0.09..0.38m)
    def _add_oct_tier(z0: float, z1: float, r0: float, r1: float, bm: bmesh.types.BMesh) -> None:
        v_b, v_t = [], []
        for k in range(8):
            a = (k + 0.5) * (2.0 * math.pi / 8.0) + rot_rad
            ca, sa = math.cos(a), math.sin(a)
            v_b.append(bm.verts.new((cx + r0 * ca, cy + r0 * sa, z0)))
            v_t.append(bm.verts.new((cx + r1 * ca, cy + r1 * sa, z1)))
        for k in range(8):
            kn = (k + 1) % 8
            bm.faces.new((v_b[k], v_b[kn], v_t[kn], v_t[k]))
        bm.faces.new(list(reversed(v_b)))
        bm.faces.new(v_t)

    _add_oct_tier(STAGE_TOP_Z, STAGE_TOP_Z + 0.13, 0.56, 0.50, bm_stone)
    _add_oct_tier(STAGE_TOP_Z + 0.13, STAGE_TOP_Z + 0.16, 0.51, 0.51, bm_gold)
    _add_oct_tier(STAGE_TOP_Z + 0.16, STAGE_TOP_Z + 0.29, 0.45, 0.39, bm_stone)

    # 2) Fluted Classical Column Shaft (z=0.38..1.42m) + Doric capital (z=1.42..1.66m, +46cm clear below 11:8 text!)
    _add_fluted_column(bm_stone, bm_gold, cx, cy, STAGE_TOP_Z + 0.10, 1.04, 0.23, 0.19, rot_rad)

    # 3) Swept BrushedGold Rear Yoke Stem & Crescent Cradle (offset y_local=+0.18m BEHIND dial text!)
    dial_cz = CLOCK_ANCHOR[2] + harmonic_clock_53edo.DIAL_CENTER_Z * CLOCK_SCALE  # 3.636m
    cradle_r = (harmonic_clock_53edo.BEZEL_RADIUS + 0.14) * CLOCK_SCALE         # 1.485m
    bezel_r = harmonic_clock_53edo.BEZEL_RADIUS * CLOCK_SCALE                   # 1.264m
    y_back = 0.18

    # Curved yoke neck sweeping cleanly from column abacus top (0, 0, 1.66) back & up to crescent nadir (0, y_back, dial_cz - cradle_r)
    neck_pts = [
        to_w(0.0, 0.0, 1.64),
        to_w(0.0, 0.08, 1.80),
        to_w(0.0, y_back, 1.98),
        to_w(0.0, y_back, dial_cz - cradle_r),
    ]
    for i in range(len(neck_pts) - 1):
        p0, p1 = neck_pts[i], neck_pts[i + 1]
        vec = p1 - p0
        if vec.length > 1e-4:
            q = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
            bmesh.ops.create_cone(
                bm_gold, cap_ends=True, cap_tris=False, segments=14,
                radius1=0.068 - i * 0.012, radius2=0.056 - i * 0.010, depth=vec.length,
                matrix=Matrix.Translation((p0 + p1) * 0.5) @ q,
            )

    # Crescent cradle arc (-146..-34 deg) behind dial face at y_local = +0.18m
    n_arc, n_tube = 32, 10
    arc_rings = []
    for i in range(n_arc + 1):
        ang = math.radians(-146.0 + i * (112.0 / n_arc))
        lx = cradle_r * math.cos(ang)
        lz = dial_cz + cradle_r * math.sin(ang)
        cpt = to_w(lx, y_back, lz)
        rad_dir = (mat_rot @ Vector((math.cos(ang), 0.0, math.sin(ang)))).normalized()
        y_dir = (mat_rot @ Vector((0.0, 1.0, 0.0))).normalized()
        ring = []
        for j in range(n_tube):
            phi = 2.0 * math.pi * j / n_tube
            pt = cpt + rad_dir * (0.026 * math.cos(phi)) + y_dir * (0.026 * math.sin(phi))
            ring.append(bm_gold.verts.new(pt))
        arc_rings.append(ring)
    for i in range(n_arc):
        r0, r1 = arc_rings[i], arc_rings[i + 1]
        for j in range(n_tube):
            jn = (j + 1) % n_tube
            bm_gold.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_gold.faces.new(list(reversed(arc_rings[0])))
    bm_gold.faces.new(arc_rings[-1])

    # Two side trunnion struts coming forward from crescent tips (+/-34 deg below horizontal) to grip the bezel rim
    for deg in (-146.0, -34.0):
        ang = math.radians(deg)
        p_outer = to_w(cradle_r * math.cos(ang), y_back, dial_cz + cradle_r * math.sin(ang))
        p_bezel = to_w(bezel_r * math.cos(ang), 0.0, dial_cz + bezel_r * math.sin(ang))
        vec = p_bezel - p_outer
        q = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm_gold, cap_ends=True, cap_tris=False, segments=12,
            radius1=0.026, radius2=0.022, depth=vec.length,
            matrix=Matrix.Translation((p_outer + p_bezel) * 0.5) @ q,
        )
        bmesh.ops.create_icosphere(
            bm_glow, subdivisions=1, radius=0.042, matrix=Matrix.Translation(p_outer),
        )
    bmesh.ops.create_icosphere(
        bm_glow, subdivisions=1, radius=0.044, matrix=Matrix.Translation(to_w(0.0, y_back, dial_cz - cradle_r)),
    )

    bmesh.ops.recalc_face_normals(bm_stone, faces=bm_stone.faces)
    bmesh.ops.recalc_face_normals(bm_gold, faces=bm_gold.faces)
    col_anchor = bpy.data.objects.new("AstrolabeColumn_Anchor", None)
    col_anchor.empty_display_type = "PLAIN_AXES"
    col_anchor.location = (0.0, 0.0, 0.0)
    col.objects.link(col_anchor)

    stone_obj = _make_mesh_obj(col, "AstrolabeColumnStone", bm_stone, mats["ClassicalLimestone"], smooth=False)
    gold_obj = _make_mesh_obj(col, "AstrolabeColumnBrassYoke", bm_gold, mats["BrushedGold"], smooth=True)
    glow_obj = _make_mesh_obj(col, "AstrolabeColumnStarNodes", bm_glow, mats["LuminousElement"], smooth=False)
    glow_obj.color = (1.0, 0.82, 0.35, 0.55)
    for o in (stone_obj, gold_obj, glow_obj):
        o.parent = col_anchor
    return col_anchor


def _build_lift_hatch(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    name: str,
    center_xy: tuple[float, float],
    z_deck: float,
    *,
    shape: str = "circle",
    radius: float = 1.2,
) -> bpy.types.Object:
    """Build brass-trimmed floor lift hatch ring + glowing amber pit-motion collar."""
    cx, cy = center_xy
    bm_brass = bmesh.new()
    bm_glow = bmesh.new()
    segments = 48
    n_sides = 8 if shape == "octagon" else segments
    pts_2d = []
    offset = (0.5 if shape == "octagon" else 0.0) * (2.0 * math.pi / n_sides)
    for i in range(n_sides):
        ang = offset + (2.0 * math.pi * i) / n_sides
        pts_2d.append((cx + radius * math.cos(ang), cy + radius * math.sin(ang)))
    _extrude_perimeter_collar(bm_brass, pts_2d, z_deck, half_w=0.040, h=0.012)
    _extrude_perimeter_collar(bm_glow, pts_2d, z_deck + 0.004, half_w=0.016, h=0.008)

    _make_mesh_obj(col, f"{name}_BrassHatch", bm_brass, mats["BrushedGold"], smooth=False)
    glow_obj = _make_mesh_obj(col, f"{name}_LiftGlow", bm_glow, mats["LuminousElement"], smooth=True)
    glow_obj.color = (1.0, 0.72, 0.22, 0.03)
    return glow_obj


def _extrude_perimeter_collar(
    bm: bmesh.types.BMesh,
    pts_2d: list[tuple[float, float]],
    z_base: float,
    *,
    half_w: float,
    h: float,
) -> None:
    n = len(pts_2d)
    cx = sum(p[0] for p in pts_2d) / n
    cy = sum(p[1] for p in pts_2d) / n
    v_in_b, v_out_b, v_in_t, v_out_t = [], [], [], []
    for px, py in pts_2d:
        vx, vy = px - cx, py - cy
        d = max(1e-4, math.hypot(vx, vy))
        nx, ny = vx / d, vy / d
        v_in_b.append(bm.verts.new((px - half_w * nx, py - half_w * ny, z_base - 0.002)))
        v_out_b.append(bm.verts.new((px + half_w * nx, py + half_w * ny, z_base - 0.002)))
        v_in_t.append(bm.verts.new((px - half_w * nx, py - half_w * ny, z_base + h)))
        v_out_t.append(bm.verts.new((px + half_w * nx, py + half_w * ny, z_base + h)))
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((v_in_t[i], v_in_t[inext], v_out_t[inext], v_out_t[i]))
        bm.faces.new((v_out_b[i], v_out_b[inext], v_out_t[inext], v_out_t[i]))
        bm.faces.new((v_in_b[inext], v_in_b[i], v_in_t[i], v_in_t[inext]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def _compute_active_windows(
    full_tl: dict[str, Any],
    track_ids: set[str],
    total_dur_s: float,
) -> list[tuple[float, float]]:
    """Compute merged active intervals [start_s, end_s] in absolute score time."""
    notes = [
        n
        for n in full_tl.get("notes", [])
        if n.get("track_id", "") in track_ids or n.get("instrument", "") in track_ids
    ]
    if not notes:
        return []
    notes.sort(key=lambda x: float(x["start_s"]))
    spans: list[list[float]] = []
    for n in notes:
        s0 = float(n["start_s"])
        s1 = max(s0 + 0.1, float(n.get("end_s", s0 + float(n.get("dur_s", 0.5)))))
        if not spans or s0 - spans[-1][1] > LIFT_GAP_MERGE_S:
            spans.append([s0, min(total_dur_s + 5.0, s1)])
        else:
            spans[-1][1] = max(spans[-1][1], min(total_dur_s + 5.0, s1))
    return [(a, b) for a, b in spans]


def _lift_height_frac_at_time(abs_t: float, windows: list[tuple[float, float]]) -> float:
    """Return 0.0 (submerged) .. 1.0 (flush up) with smoothstep motion profile."""
    if not windows:
        return 0.0
    best = 0.0
    for s0, s1 in windows:
        t_rise0 = s0 - LIFT_RISE_LEAD_S
        t_rise1 = s0 - LIFT_ARRIVE_LEAD_S
        t_desc0 = s1 + LIFT_DESCEND_DELAY_S
        t_desc1 = t_desc0 + LIFT_DESCEND_DUR_S
        if t_rise1 <= abs_t <= t_desc0:
            return 1.0
        if t_rise0 < abs_t < t_rise1:
            u = (abs_t - t_rise0) / max(1e-3, t_rise1 - t_rise0)
            best = max(best, u * u * (3.0 - 2.0 * u))
        elif t_desc0 < abs_t < t_desc1:
            u = 1.0 - (abs_t - t_desc0) / max(1e-3, t_desc1 - t_desc0)
            best = max(best, u * u * (3.0 - 2.0 * u))
    return max(0.0, min(1.0, best))


def _collect_transition_frames(
    transition_spans_s: list[tuple[float, float]],
    win_start_s: float,
    win_dur_s: float,
    fps: int,
    total_frames: int,
) -> list[int]:
    """Build sparse frame list: endpoints + 2-frame sampling inside transition windows + hold shoulders."""
    frames: set[int] = {1, total_frames}
    win_end_s = win_start_s + win_dur_s
    for t0, t1 in transition_spans_s:
        if t1 < win_start_s or t0 > win_end_s:
            continue
        f_lo = max(1, min(total_frames, common.sec_to_frame(max(0.0, t0 - win_start_s), fps)))
        f_hi = max(1, min(total_frames, common.sec_to_frame(min(win_dur_s, t1 - win_start_s), fps)))
        if f_lo > 1:
            frames.add(f_lo - 1)
        for f in range(f_lo, f_hi + 1, 2):
            frames.add(f)
        frames.add(f_hi)
        if f_hi < total_frames:
            frames.add(f_hi + 1)
    return sorted(frames)


def _animate_stage_lift(
    anchor: bpy.types.Object,
    col_name: str,
    hatch_glow: bpy.types.Object,
    full_tl: dict[str, Any],
    track_ids: set[str],
    win_start_s: float,
    win_dur_s: float,
    fps: int,
    total_frames: int,
    drop_m: float,
) -> float:
    """Keyframe Z-travel, amber lift glow, and subterranean hide_render on mobile ensembles."""
    total_dur_s = float(full_tl["duration_s"])
    windows = _compute_active_windows(full_tl, track_ids, total_dur_s)
    z_up = float(anchor.location.z)
    z_down = z_up - drop_m

    col = bpy.data.collections.get(col_name)
    child_meshes = [o for o in (col.objects if col else []) if o is not anchor and o.type == "MESH"]

    transitions: list[tuple[float, float]] = []
    for s0, s1 in windows:
        transitions.append((s0 - LIFT_RISE_LEAD_S, s0 - LIFT_ARRIVE_LEAD_S))
        transitions.append((s1 + LIFT_DESCEND_DELAY_S, s1 + LIFT_DESCEND_DELAY_S + LIFT_DESCEND_DUR_S))
    sample_frames = _collect_transition_frames(transitions, win_start_s, win_dur_s, fps, total_frames)

    prev_hidden: bool | None = None
    const_glow: set[int] = set()
    const_z: set[int] = set()
    for fnum in sample_frames:
        abs_t = win_start_s + (fnum - 1) / float(fps)
        frac = _lift_height_frac_at_time(abs_t, windows)
        anchor.location.z = z_down + frac * drop_m
        anchor.keyframe_insert(data_path="location", index=2, frame=fnum)

        moving = 0.005 < frac < 0.995
        glow_a = 0.54 if moving else 0.025
        hatch_glow.color = (1.0, 0.72, 0.22, glow_a)
        hatch_glow.keyframe_insert(data_path="color", frame=fnum)
        if not moving:
            const_glow.add(fnum)
            const_z.add(fnum)

        hidden = frac <= 0.002
        if hidden != prev_hidden:
            for m_obj in child_meshes:
                m_obj.hide_render = hidden
                m_obj.keyframe_insert(data_path="hide_render", frame=fnum)
            prev_hidden = hidden

    if const_glow:
        common.set_constant_segment(hatch_glow, "color", 3, const_glow)
    if const_z:
        common.set_constant_segment(anchor, "location", 2, const_z)

    init_frac = _lift_height_frac_at_time(win_start_s, windows)
    anchor.location.z = z_down + init_frac * drop_m
    return init_frac


def _animate_organ_awakening_lights(
    organ_lights: list[bpy.types.Object],
    full_tl: dict[str, Any],
    win_start_s: float,
    win_dur_s: float,
    fps: int,
    total_frames: int,
) -> None:
    """Hold Organ uplights dim in moonlight before church_organ enters, then swell to full glory at IV.3."""
    windows = _compute_active_windows(full_tl, {"church_organ"}, float(full_tl["duration_s"]))
    base_energies = [(lo, float(lo.data.energy)) for lo in organ_lights if lo and lo.data]
    if not base_energies:
        return

    def _light_scale(abs_t: float) -> float:
        best = 0.14
        for s0, s1 in windows:
            t_in0, t_in1 = s0 - 0.35, s0 + 0.35
            t_out0, t_out1 = s1 + 0.4, s1 + 2.4
            if t_in1 <= abs_t <= t_out0:
                return 1.0
            if t_in0 < abs_t < t_in1:
                u = (abs_t - t_in0) / (t_in1 - t_in0)
                best = max(best, 0.14 + 0.86 * (u * u * (3.0 - 2.0 * u)))
            elif t_out0 < abs_t < t_out1:
                u = 1.0 - (abs_t - t_out0) / (t_out1 - t_out0)
                best = max(best, 0.14 + 0.86 * (u * u * (3.0 - 2.0 * u)))
        return best

    transitions = []
    for s0, s1 in windows:
        transitions.append((s0 - 0.35, s0 + 0.35))
        transitions.append((s1 + 0.4, s1 + 2.4))
    sample_frames = _collect_transition_frames(transitions, win_start_s, win_dur_s, fps, total_frames)

    for fnum in sample_frames:
        abs_t = win_start_s + (fnum - 1) / float(fps)
        sc = _light_scale(abs_t)
        for lo, e0 in base_energies:
            lo.data.energy = e0 * sc
            lo.data.keyframe_insert(data_path="energy", frame=fnum)


def _verify_riemann_clearances(
    anchors: list[tuple[str, bpy.types.Object, str]],
    anchor_organ: bpy.types.Object,
    anchor_clock: bpy.types.Object,
    fps: int,
) -> None:
    """Evaluate all ensembles when every lift is raised (t=780s in full score, t=4s in clip) and check clearances."""
    scene = bpy.context.scene
    check_sec = 780.0 if scene.frame_end > 1000 else 4.0
    check_f = min(scene.frame_end, common.sec_to_frame(check_sec, fps))
    scene.frame_set(check_f)
    stage_mundi._verify_anchors_and_clearances(anchors)

    bpy.context.view_layer.update()

    def _bounds(anc: bpy.types.Object, cname: str) -> tuple[float, float, float, float]:
        col = bpy.data.collections.get(cname)
        xs, zs = [], []
        for obj in col.objects:
            if obj is anc or obj.type != "MESH":
                continue
            for c in obj.bound_box:
                p = obj.matrix_world @ Vector(c)
                if p.z >= 0.05:
                    xs.append(p.x)
                    zs.append(p.z)
        return min(xs), max(xs), min(zs), max(zs)

    ox0, ox1, oz0, oz1 = _bounds(anchor_organ, "OrganTimpani53EDO")
    cx0, cx1, cz0, cz1 = _bounds(anchor_clock, "HarmonicClock53EDO")
    gap_x = cx0 - ox1
    print(
        f"[stage_riemann] Mounted Astrolabe Column vs 3-Tower Organ: "
        f"Organ X=[{ox0:.2f},{ox1:.2f}] Z=[{oz0:.2f},{oz1:.2f}] | "
        f"Astrolabe+Col X=[{cx0:.2f},{cx1:.2f}] Z=[{cz0:.2f},{cz1:.2f}] gap_x={gap_x:+.2f}m"
    )
    if gap_x < 0.35:
        print(f"[stage_riemann] WARNING: Astrolabe horizontal gap beside Organ is tight ({gap_x:.2f}m)")
    scene.frame_set(1)


def _setup_riemann_camera(total_frames: int) -> bpy.types.Object:
    """Frame nocturnal classical amphitheater, permanent 3-tower Organ awakening, and mounted Astrolabe Column."""
    tx, ty, _ = RIEMANN_CAMERA_TARGET

    def polar(az_deg: float, dist: float, z: float) -> tuple[float, float, float]:
        rad = math.radians(az_deg)
        return (tx + dist * math.sin(rad), ty - dist * math.cos(rad), z)

    def tf(frac: float) -> int:
        return max(1, min(total_frames, round(frac * (total_frames - 1)) + 1))

    if total_frames > 1000:
        keyframes = [
            (1, polar(13.5, 15.10, 3.05)),          # 0.00 Mvt I start
            (tf(0.22), polar(6.0, 14.90, 3.30)),    # 0.22 End of Mvt I
            (tf(0.45), polar(-7.5, 15.20, 3.60)),   # 0.45 Mvt II Critical Strip
            (tf(0.65), polar(4.0, 14.90, 3.35)),    # 0.65 Mvt III Passacaglia/Climb
            (tf(0.76), polar(11.5, 14.80, 3.10)),   # 0.76 Mvt IV.1 Herald awakening
            (tf(0.85), polar(13.0, 15.00, 3.15)),   # 0.85 Mvt IV.3 Triumph of the Proof
            (tf(0.91), polar(2.0, 15.10, 3.55)),    # 0.91 Triumph climax
            (total_frames, polar(6.5, 15.60, 3.85)),# 1.00 Epilogue farewell
        ]
    else:
        keyframes = [
            (1, polar(13.5, 15.00, 3.00)),
            (tf(0.32), polar(10.5, 14.90, 3.20)),
            (tf(0.68), polar(5.5, 15.00, 3.45)),
            (total_frames, polar(1.0, 15.20, 3.65)),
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
        lens_mm=28.0,
        dof_fstop=8.0,
    )


def build_scene(
    *,
    start_s: float = 776.0,
    dur_s: float = 10.0,
    full: bool = False,
) -> tuple[dict[str, Any], Path]:
    """Assemble Ode to the Riemann Hypothesis in an Outdoor Classical Amphitheater."""
    fps = 24
    scene = common.reset_scene(fps=fps, res_x=1920, res_y=1080, taa_samples=8)
    scene.view_settings.exposure = -0.26

    mats = common.create_studio_materials()
    _create_amphitheater_materials(mats)
    rig_info = build_riemann_night_amphitheater(mats)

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

    lift_col = bpy.data.collections.new("StageLiftHatches")
    scene.collection.children.link(lift_col)

    # 1) Rear Riser Center: Permanent 3-Tower Concert Organ (stationary, awakened by uplights at IV.3)
    organ_tracks = {"church_organ"}
    anchor_organ = organ_timpani_53edo.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids=organ_tracks),
        collection_name="OrganTimpani53EDO",
        anchor_location=(0.0, 5.40, 0.41),
        anchor_rotation_z_deg=0.0,
        facade_style="concert_3tower",
        include_organ=True,
        include_timpani=False,
    )
    _animate_organ_awakening_lights(rig_info["organ_lights"], full_tl, start_s, dur_s, fps, total_frames)

    # 2) Rear Riser Front: 4 Copper 53-EDO Timpani on floor stage lift
    timpani_tracks = {"timpani"}
    anchor_timpani = organ_timpani_53edo.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids=timpani_tracks),
        collection_name="TimpaniQuartet53EDO",
        anchor_location=(0.0, 4.75, 0.41),
        anchor_rotation_z_deg=0.0,
        include_organ=False,
        include_timpani=True,
    )
    hatch_timpani = _build_lift_hatch(lift_col, mats, "TimpaniHatch", (0.0, 4.18), ORGAN_RISER_TOP_Z, radius=1.35)

    # 3) Mounted Astronomical Clock Column (Stage-Right): The Astrolabe of 53 on fluted column + yoke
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
        anchor_rotation_z_deg=CLOCK_ROT_Z_DEG,
        anchor_scale=CLOCK_SCALE,
        include_stand=False,
        orientation="vertical",
    )
    col_anchor_clock = _build_astrolabe_column(anchor_clock, mats)

    # 4) Center Stage Showcase: The Herald & The Oracle
    herald_tracks = {"ai_strip", "ai_architect"}
    anchor_herald = herald_oracle_ai.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids=herald_tracks),
        collection_name="HeraldOracleAI",
        anchor_location=HERALD_ANCHOR,
        anchor_rotation_z_deg=0.0,
        anchor_scale=HERALD_SCALE,
    )
    _add_herald_projector_column(anchor_herald, mats)
    hatch_herald = _build_lift_hatch(
        lift_col,
        mats,
        "HeraldHatch",
        (HERALD_ANCHOR[0], HERALD_ANCHOR[1]),
        STAGE_TOP_Z,
        shape="octagon",
        radius=1.32,
    )

    # 5) Outer Left Wing: Bosanquet 53-EDO Concert Grand Piano
    piano_tracks = {"piano"}
    anchor_piano = piano_bosanquet.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids=piano_tracks),
        collection_name="BosanquetPiano",
        anchor_location=(-4.95, -0.95, 0.0),
        anchor_rotation_z_deg=36.0,
    )
    hatch_piano = _build_lift_hatch(lift_col, mats, "PianoHatch", (-4.95, -0.95), STAGE_TOP_Z, radius=1.45)

    # 6) Outer Right Wing: Alexandrian 53-EDO Arch-Harp
    harp_tracks = {"harp"}
    anchor_harp = harp_53edo.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids=harp_tracks),
        collection_name="AlexandrianArchHarp",
        anchor_location=(5.15, -1.05, 0.0),
        anchor_rotation_z_deg=-36.0,
    )
    hatch_harp = _build_lift_hatch(lift_col, mats, "HarpHatch", (5.15, -1.05), STAGE_TOP_Z, radius=0.95)

    # 7) Mid-Left Tier: Woodwind & Brass Consort
    winds_tracks = {"flute", "clarinet", "english_horn", "bassoon", "french_horn", "trombone"}
    anchor_winds = winds_brass_53edo.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids=winds_tracks),
        collection_name="WindsBrassConsort",
        anchor_location=(-3.55, 2.35, 0.0),
        anchor_rotation_z_deg=26.0,
    )
    hatch_winds = _build_lift_hatch(lift_col, mats, "WindsHatch", (-3.55, 2.35), STAGE_TOP_Z, radius=1.25)

    # 8) Front-Center-Left: Concert Viol & String Ensemble
    viol_tracks = {"cello", "viola", "string_ensemble", "tremolo_strings"}
    anchor_viol = viol_53edo.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids=viol_tracks),
        collection_name="ConcertViolDuo",
        anchor_location=(-2.15, -2.65, 0.0),
        anchor_rotation_z_deg=15.0,
    )
    hatch_viol = _build_lift_hatch(lift_col, mats, "ViolHatch", (-2.15, -2.65), STAGE_TOP_Z, radius=0.95)

    # 9) Front-Center-Right: Pizzicato / 53-Fret Concert Guitar
    guitar_tracks = {"pizzicato"}
    anchor_guitar = guitar_53edo.build_instrument(
        mats,
        common.slice_timeline(full_tl, start_s, dur_s, track_ids=guitar_tracks),
        collection_name="Guitar53EDO",
        anchor_location=(2.25, -2.45, 0.0),
        anchor_rotation_z_deg=-18.0,
    )
    hatch_guitar = _build_lift_hatch(lift_col, mats, "GuitarHatch", (2.25, -2.45), STAGE_TOP_Z, radius=0.85)

    # Keyframe score-driven stage lifts on the 7 mobile ensembles (Organ stays permanently grounded!)
    lift_specs = [
        ("timpani", anchor_timpani, "TimpaniQuartet53EDO", hatch_timpani, timpani_tracks, 1.50),
        ("herald", anchor_herald, "HeraldOracleAI", hatch_herald, herald_tracks, 2.50),
        ("piano", anchor_piano, "BosanquetPiano", hatch_piano, piano_tracks, 2.30),
        ("harp", anchor_harp, "AlexandrianArchHarp", hatch_harp, harp_tracks, 2.50),
        ("winds", anchor_winds, "WindsBrassConsort", hatch_winds, winds_tracks, 1.70),
        ("viol", anchor_viol, "ConcertViolDuo", hatch_viol, viol_tracks, 2.00),
        ("guitar", anchor_guitar, "Guitar53EDO", hatch_guitar, guitar_tracks, 1.40),
    ]
    for label, anc, cname, hatch, trks, drop_m in lift_specs:
        f0 = _animate_stage_lift(anc, cname, hatch, full_tl, trks, start_s, dur_s, fps, total_frames, drop_m)
        print(f"[stage_riemann] Lift {label:8s} drop={drop_m:.2f}m init_pose={f0:.2f}")

    # Temporary reparent col_anchor_clock inside HarmonicClock53EDO check only after verifying clock anchor cleanly
    _verify_riemann_clearances(
        [
            ("organ", anchor_organ, "OrganTimpani53EDO"),
            ("timpani", anchor_timpani, "TimpaniQuartet53EDO"),
            ("herald", anchor_herald, "HeraldOracleAI"),
            ("piano", anchor_piano, "BosanquetPiano"),
            ("harp", anchor_harp, "AlexandrianArchHarp"),
            ("winds", anchor_winds, "WindsBrassConsort"),
            ("viol", anchor_viol, "ConcertViolDuo"),
            ("guitar", anchor_guitar, "Guitar53EDO"),
        ],
        anchor_organ,
        anchor_clock,
        fps,
    )
    del col_anchor_clock  # attached into HarmonicClock53EDO collection cleanly

    _setup_riemann_camera(total_frames)
    return win_tl, wav_path


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build & render Ode to the Riemann Hypothesis Night Amphitheater stage.")
    parser.add_argument("--start-sec", type=float, default=776.0, help="Excerpt start second in riemann_hypothesis_15min.json")
    parser.add_argument("--duration-sec", type=float, default=10.0, help="Excerpt duration in seconds")
    parser.add_argument("--full", action="store_true", help="Render full 15-minute score timeline")
    parser.add_argument("--stills-only", action="store_true", help="Save .blend and render 4 diagnostic PNGs")
    parser.add_argument("--render-video", action="store_true", help="Render H.264 MP4, VP9 WebM, and poster JPEG")
    parser.add_argument("--resume", action="store_true", help="Resume interrupted frame sequence render without wiping completed JPEGs")
    parser.add_argument("--no-scroll", action="store_true", help="Disable the Rolling Program Scroll overlay")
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

    blend_path = FULL_BLEND_PATH if args.full else BLEND_PATH
    webm_path = FULL_WEBM_PATH if args.full else WEBM_PATH
    tmp_dir = FULL_TMP_FRAMES_DIR if args.full else TMP_FRAMES_DIR

    common.save_blend(blend_path)
    print(f"[stage_riemann] Saved {blend_path} (total_frames={total_frames}, fps={fps}, wav={wav_path})")

    if args.stills_only:
        if args.full:
            frame_specs = [
                ("mvt1_20s", common.sec_to_frame(20.0, fps)),
                ("mvt3_560s", common.sec_to_frame(560.0, fps)),
                ("triumph_785s", common.sec_to_frame(785.0, fps)),
                ("epilogue_875s", common.sec_to_frame(875.0, fps)),
            ]
            prefix = "diag_riemann_full"
        else:
            frame_specs = [
                ("quiet_oracle", 1),
                ("awakening", common.sec_to_frame(2.9, fps)),
                ("triumph", common.sec_to_frame(5.5, fps)),
                ("climax", common.sec_to_frame(8.5, fps)),
            ]
            prefix = "diag_riemann"
        t0 = time.perf_counter()
        rendered = common.render_diagnostic_stills(frame_specs, STILLS_DIR, prefix)
        elapsed = time.perf_counter() - t0
        per_frame = elapsed / max(1, len(rendered))
        print(
            f"[stage_riemann] Rendered {len(rendered)} diagnostic stills in {elapsed:.2f}s "
            f"({per_frame:.2f}s/frame): {[str(p) for p in rendered]}"
        )
    elif args.render_video:
        scroll_spec = None
        if not args.no_scroll:
            scroll_start = 0.0 if args.full else float(args.start_sec)
            scroll_dur = float(timeline["duration_s"]) if args.full else float(args.duration_sec)
            scroll_spec = program_scroll.build_scroll_spec(
                SCORE_PATH,
                start_s=scroll_start,
                dur_s=scroll_dur,
                total_score_dur_s=915.33 if args.full else None,
            )
        common.render_video(
            webm_path,
            wav_path,
            total_frames,
            tmp_dir,
            fps=fps,
            resume=args.resume,
            poster_frac=(0.86 if args.full else 0.45),
            scroll_spec=scroll_spec,
        )


if __name__ == "__main__":
    main()
