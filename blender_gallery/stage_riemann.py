"""Ode to the Riemann Hypothesis — Outdoor Night Amphitheater, 3-Tower Organ, Stage Lifts & Floating Astrolabe."""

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


def _create_amphitheater_materials(mats: dict[str, bpy.types.Material]) -> None:
    """Tune core materials and register nocturnal stone & cypress materials for outdoor amphitheater."""
    stage_mundi._tune_stage_materials(mats)

    def _pbr(
        name: str,
        color: tuple[float, float, float, float],
        *,
        metallic: float = 0.0,
        roughness: float = 0.55,
        specular: float = 0.35,
    ) -> None:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = color
            bsdf.inputs["Metallic"].default_value = metallic
            bsdf.inputs["Roughness"].default_value = roughness
            bsdf.inputs["Specular IOR Level"].default_value = specular
        mats[name] = mat

    _pbr("AmphitheaterStone", (0.048, 0.052, 0.062, 1.0), roughness=0.54, specular=0.38)
    _pbr("ClassicalLimestone", (0.24, 0.225, 0.205, 1.0), roughness=0.58, specular=0.35)
    _pbr("CypressSilhouette", (0.016, 0.030, 0.022, 1.0), roughness=0.85, specular=0.12)

    # Give the terrace deck a moonlit dark basalt/slate warmth instead of indoor wood
    stage_bsdf = mats["PedestalWood"].node_tree.nodes.get("Principled BSDF")
    if stage_bsdf is not None:
        stage_bsdf.inputs["Base Color"].default_value = (0.032, 0.030, 0.038, 1.0)
        stage_bsdf.inputs["Roughness"].default_value = 0.62
        stage_bsdf.inputs["Specular IOR Level"].default_value = 0.24


def _setup_night_sky_world(scene: bpy.types.Scene, col: bpy.types.Collection) -> None:
    """Build procedural starry midnight sky gradient + distant glowing full moon."""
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

    # World-space ray direction = -Geometry.Incoming (exact Z=0 horizon, Z=1 zenith)
    geom = nodes.new("ShaderNodeNewGeometry")
    flip = nodes.new("ShaderNodeVectorMath")
    flip.operation = "SCALE"
    flip.inputs["Scale"].default_value = -1.0
    links.new(geom.outputs["Incoming"], flip.inputs[0])

    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(flip.outputs["Vector"], sep.inputs["Vector"])

    # Sky dome vertical gradient
    sky_ramp = nodes.new("ShaderNodeValToRGB")
    cr = sky_ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.016, 0.028, 0.062, 1.0)
    cr.elements[1].position = 0.62
    cr.elements[1].color = (0.002, 0.005, 0.016, 1.0)
    mid_el = cr.elements.new(0.18)
    mid_el.color = (0.006, 0.013, 0.036, 1.0)
    links.new(sep.outputs["Z"], sky_ramp.inputs["Fac"])

    # Horizon mask so stars vanish cleanly below landscape treeline
    mask = nodes.new("ShaderNodeMapRange")
    mask.clamp = True
    mask.inputs["From Min"].default_value = 0.04
    mask.inputs["From Max"].default_value = 0.16
    mask.inputs["To Min"].default_value = 0.0
    mask.inputs["To Max"].default_value = 1.0
    links.new(sep.outputs["Z"], mask.inputs["Value"])

    # Star layer 1: crisp bright beacon stars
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

    # Star layer 2: dense fainter silver-blue stars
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

    # Subtle celestial haze band
    neb = nodes.new("ShaderNodeTexNoise")
    neb.inputs["Scale"].default_value = 3.2
    neb.inputs["Detail"].default_value = 3.0
    links.new(flip.outputs["Vector"], neb.inputs["Vector"])
    neb_col = nodes.new("ShaderNodeMix")
    neb_col.data_type = "RGBA"
    neb_col.inputs[6].default_value = (0.0, 0.0, 0.0, 1.0)
    neb_col.inputs[7].default_value = (0.012, 0.020, 0.044, 1.0)
    links.new(neb.outputs["Fac"], neb_col.inputs[0])

    # Combine stars + haze, gate by horizon mask, add over sky gradient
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

    # Visible glowing full moon upper-left behind colonnade vista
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
    """Build widened rear stone riser (center=(0, 5.10), r=3.15m, top z=0.50m) for 3-Tower Organ & Timpani."""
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


def _build_colonnade_and_landscape(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Build classical stone colonnade wings (open center vista for Organ) + moonlit hills & cypress silhouettes."""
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
        # Angle measured clockwise from +Y rear axis: x = r*sin(ang), y = r*cos(ang)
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

    # 1) Curved low classical parapet wall spanning rear -86..+86 deg at r=10.6..11.2m
    _add_prism_arc(bm_stone, 10.65, 11.25, -0.30, 0.72, -86.0, 86.0, 48)
    _add_prism_arc(bm_stone, 10.55, 11.35, 0.72, 0.86, -86.5, 86.5, 48)
    _add_prism_arc(bm_gold, 10.54, 11.36, 0.85, 0.88, -86.5, 86.5, 48)

    # 2) Fluted classical columns in symmetric L/R wings (wide open -42..+42 deg sky vista for Organ & Astrolabe)
    col_angles = [-82.0, -72.0, -62.0, -52.0, -42.0, 42.0, 52.0, 62.0, 72.0, 82.0]
    r_col = 10.95
    for ang_deg in col_angles:
        a = math.radians(ang_deg)
        cx, cy = r_col * math.sin(a), r_col * math.cos(a)
        mat_rot = Matrix.Rotation(-a, 4, "Z")

        # Square column plinth base
        bmesh.ops.create_cube(
            bm_stone,
            size=1.0,
            matrix=Matrix.Translation((cx, cy, 1.00)) @ mat_rot @ Matrix.Diagonal((0.68, 0.68, 0.28, 1.0)),
        )
        # Fluted shaft (16 alternating outer/flute vertices, z=1.14..4.42m)
        z_bot, z_top = 1.14, 4.42
        r_bot, r_top = 0.24, 0.20
        n_flutes = 24
        v_bot, v_top = [], []
        for k in range(n_flutes):
            phi = 2.0 * math.pi * k / n_flutes
            flute = 1.0 if (k % 2 == 0) else 0.92
            v_bot.append(bm_stone.verts.new((cx + r_bot * flute * math.cos(phi), cy + r_bot * flute * math.sin(phi), z_bot)))
            v_top.append(bm_stone.verts.new((cx + r_top * flute * math.cos(phi), cy + r_top * flute * math.sin(phi), z_top)))
        for k in range(n_flutes):
            kn = (k + 1) % n_flutes
            bm_stone.faces.new((v_bot[k], v_bot[kn], v_top[kn], v_top[k]))
        bm_stone.faces.new(v_top)
        # Doric echinus + abacus capital (z=4.42..4.76m)
        bmesh.ops.create_cone(
            bm_stone,
            cap_ends=True,
            cap_tris=False,
            segments=16,
            radius1=0.20,
            radius2=0.31,
            depth=0.16,
            matrix=Matrix.Translation((cx, cy, 4.50)),
        )
        bmesh.ops.create_cube(
            bm_stone,
            size=1.0,
            matrix=Matrix.Translation((cx, cy, 4.67)) @ mat_rot @ Matrix.Diagonal((0.68, 0.68, 0.18, 1.0)),
        )

    # 3) Curved entablature architraves over Left (-84..-40) & Right (+40..+84) colonnades
    for ang0, ang1 in ((-84.0, -40.0), (40.0, 84.0)):
        _add_prism_arc(bm_stone, 10.58, 11.32, 4.76, 5.20, ang0, ang1, 18)
        _add_prism_arc(bm_stone, 10.48, 11.42, 5.20, 5.38, ang0 - 0.5, ang1 + 0.5, 18)
        _add_prism_arc(bm_gold, 10.47, 11.43, 5.18, 5.22, ang0 - 0.5, ang1 + 0.5, 18)

    bmesh.ops.recalc_face_normals(bm_stone, faces=bm_stone.faces)
    bmesh.ops.recalc_face_normals(bm_gold, faces=bm_gold.faces)
    _make_mesh_obj(col, "ColonnadeLimestone", bm_stone, mats["ClassicalLimestone"], smooth=False)
    _make_mesh_obj(col, "ColonnadeGoldTrim", bm_gold, mats["BrushedGold"], smooth=True)

    # 4) Distant moonlit hill skirt & clustered Mediterranean cypress silhouettes behind outer colonnade wings
    bm_hills = bmesh.new()
    n_hill = 96
    r_inner, r_outer = 12.0, 44.0
    ring_in, ring_out = [], []
    for i in range(n_hill):
        a = 2.0 * math.pi * i / n_hill
        sa, ca = math.sin(a), math.cos(a)
        # Raise gentle distant ridge behind colonnade & wings, dip slightly toward front camera
        back_w = max(0.0, ca * 0.8 + 0.2)
        ridge_z = -0.8 + back_w * (1.85 + 0.75 * math.sin(a * 5.0 + 0.6) + 0.45 * math.cos(a * 9.0))
        ring_in.append(bm_hills.verts.new((r_inner * sa, r_inner * ca, -0.55)))
        ring_out.append(bm_hills.verts.new((r_outer * sa, r_outer * ca, ridge_z)))
    for i in range(n_hill):
        inext = (i + 1) % n_hill
        bm_hills.faces.new((ring_in[i], ring_in[inext], ring_out[inext], ring_out[i]))
    bmesh.ops.recalc_face_normals(bm_hills, faces=bm_hills.faces)
    _make_mesh_obj(col, "DistantHillsStone", bm_hills, mats["AmphitheaterStone"], smooth=True)

    bm_cypress = bmesh.new()
    cypress_specs = [
        (-86.0, 16.5, 5.6), (-77.0, 15.2, 6.4), (-70.0, 18.0, 5.2), (-63.0, 15.6, 6.6),
        (-54.0, 17.2, 5.8), (-46.0, 16.0, 6.4), (-38.0, 18.8, 4.9), (-31.0, 21.0, 4.4),
        (31.0, 21.0, 4.5), (38.0, 18.5, 5.0), (46.0, 16.2, 6.3), (55.0, 17.5, 5.7),
        (63.0, 15.6, 6.5), (70.0, 18.2, 5.3), (78.0, 15.0, 6.2), (86.0, 16.8, 5.5),
    ]
    for ang_deg, dist, h in cypress_specs:
        a = math.radians(ang_deg)
        tx, ty = dist * math.sin(a), dist * math.cos(a)
        base_r = 0.72 + 0.05 * h
        n_rings, n_sec = 10, 12
        c_rings = []
        for rz_idx in range(n_rings):
            u = rz_idx / float(n_rings - 1)
            zz = -0.35 + u * h
            # Tiered organic foliage bulge so cypress trees read like soft Mediterranean evergreens
            tier_ripple = 1.0 + 0.10 * math.sin(u * 4.5 * math.pi)
            rr = base_r * (math.sin(math.pi * (0.14 + 0.84 * u)) ** 0.78) * (1.0 - 0.58 * u) * tier_ripple
            rr = max(0.06, rr)
            rv = []
            for s_idx in range(n_sec):
                phi = 2.0 * math.pi * s_idx / n_sec
                wob = 1.0 + 0.16 * math.sin(4.0 * phi + rz_idx * 1.3)
                rv.append(bm_cypress.verts.new((tx + rr * wob * math.cos(phi), ty + rr * wob * math.sin(phi), zz)))
            c_rings.append(rv)
        for rz_idx in range(n_rings - 1):
            r0, r1 = c_rings[rz_idx], c_rings[rz_idx + 1]
            for s_idx in range(n_sec):
                sn = (s_idx + 1) % n_sec
                bm_cypress.faces.new((r0[s_idx], r0[sn], r1[sn], r1[s_idx]))
        bm_cypress.faces.new(c_rings[-1])
    bmesh.ops.recalc_face_normals(bm_cypress, faces=bm_cypress.faces)
    _make_mesh_obj(col, "CypressSilhouettes", bm_cypress, mats["CypressSilhouette"], smooth=True)


def build_riemann_night_amphitheater(
    mats: dict[str, bpy.types.Material],
) -> dict[str, list[bpy.types.Object]]:
    """Build outdoor moonlit amphitheater terrace, colonnade, starry night sky & stage lighting."""
    scene = bpy.context.scene
    col = bpy.data.collections.new("RiemannNightAmphitheater")
    scene.collection.children.link(col)

    _setup_night_sky_world(scene, col)

    # 1) Ground & Subterranean Podium (solid stone drum r=9.40m enclosing lift drop zones down to Z=-6.0m)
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

    # 2) Widened Organ Riser + 53-Division Compass Ring + Colonnade + Landscape
    _build_organ_riser_stone(col, mats)
    stage_mundi._build_harmonic_compass_ring(col, mats)
    _build_colonnade_and_landscape(col, mats)

    # 3) Nocturnal Moonlight + Theatrical Amphitheater Lighting Rig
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
    # Warm architectural sconces illuminating left & right stone colonnade wings
    stage_mundi._add_spot_light(
        col,
        "ColonnadeWashL",
        location=(-4.0, 1.5, 1.6),
        target=(-7.8, 7.6, 3.0),
        energy=1850.0,
        color=(1.0, 0.76, 0.45),
        spot_size_deg=75.0,
        spot_blend=0.68,
        radius=1.5,
    )
    stage_mundi._add_spot_light(
        col,
        "ColonnadeWashR",
        location=(4.0, 1.5, 1.6),
        target=(7.8, 7.6, 3.0),
        energy=1850.0,
        color=(1.0, 0.76, 0.45),
        spot_size_deg=75.0,
        spot_blend=0.68,
        radius=1.5,
    )
    # Dedicated Organ reveal uplights (keyframed dynamically with Organ lift rise!)
    org_l = stage_mundi._add_spot_light(
        col,
        "OrganFrontUplightL",
        location=(-2.1, 2.5, 0.65),
        target=(-1.0, 5.4, 3.2),
        energy=950.0,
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
        energy=950.0,
        color=(1.0, 0.80, 0.50),
        spot_size_deg=68.0,
        spot_blend=0.62,
        radius=0.8,
    )
    # Astrolabe subtle front accent
    stage_mundi._add_spot_light(
        col,
        "AstrolabeAccent",
        location=(2.2, -5.0, 4.2),
        target=(4.65, 4.10, 3.63),
        energy=680.0,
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


def _add_astrolabe_gallery_cradle(
    anchor_clock: bpy.types.Object,
    mats: dict[str, bpy.types.Material],
) -> None:
    """Add a gilded lower astronomical crescent cradle & star nodes beneath the elevated Astrolabe."""
    col = bpy.data.collections.get("HarmonicClock53EDO")
    if col is None:
        return
    cz = harmonic_clock_53edo.DIAL_CENTER_Z
    cradle_r = harmonic_clock_53edo.BEZEL_RADIUS + 0.14
    bm_gold = bmesh.new()
    bm_glow = bmesh.new()

    n_arc, n_tube = 32, 10
    arc_rings = []
    for i in range(n_arc + 1):
        ang = math.radians(-148.0 + i * (116.0 / n_arc))
        cpt = Vector((cradle_r * math.cos(ang), 0.0, cz + cradle_r * math.sin(ang)))
        rad_dir = Vector((math.cos(ang), 0.0, math.sin(ang)))
        y_dir = Vector((0.0, 1.0, 0.0))
        ring = []
        for j in range(n_tube):
            phi = 2.0 * math.pi * j / n_tube
            pt = cpt + rad_dir * (0.016 * math.cos(phi)) + y_dir * (0.016 * math.sin(phi))
            ring.append(bm_gold.verts.new(pt))
        arc_rings.append(ring)
    for i in range(n_arc):
        r0, r1 = arc_rings[i], arc_rings[i + 1]
        for j in range(n_tube):
            jn = (j + 1) % n_tube
            bm_gold.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_gold.faces.new(list(reversed(arc_rings[0])))
    bm_gold.faces.new(arc_rings[-1])

    for deg in (-148.0, -90.0, -32.0):
        ang = math.radians(deg)
        pt = Vector((cradle_r * math.cos(ang), 0.0, cz + cradle_r * math.sin(ang)))
        bmesh.ops.create_icosphere(
            bm_glow,
            subdivisions=1,
            radius=0.028,
            matrix=Matrix.Translation(pt),
        )

    gold_obj = _make_mesh_obj(col, "AstrolabeGalleryCradle", bm_gold, mats["BrushedGold"], smooth=True)
    glow_obj = _make_mesh_obj(col, "AstrolabeGalleryNodes", bm_glow, mats["LuminousElement"], smooth=False)
    glow_obj.color = (1.0, 0.82, 0.35, 0.55)
    gold_obj.parent = anchor_clock
    glow_obj.parent = anchor_clock


def _build_lift_hatch(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    name: str,
    center_xy: tuple[float, float],
    z_deck: float,
    *,
    shape: str = "circle",
    radius: float = 1.2,
    box_size: tuple[float, float] = (5.05, 1.25),
) -> bpy.types.Object:
    """Build brass-trimmed floor lift hatch ring + glowing amber pit-motion collar."""
    cx, cy = center_xy
    bm_brass = bmesh.new()
    bm_glow = bmesh.new()
    segments = 48

    if shape == "box":
        hw, hd = box_size[0] * 0.5, box_size[1] * 0.5
        # Chamfered stadium/rectangular perimeter points
        pts_2d: list[tuple[float, float]] = []
        cr = min(0.28, hd * 0.45)
        corners = [
            (cx + hw - cr, cy + hd - cr, 0.0, 90.0),
            (cx - hw + cr, cy + hd - cr, 90.0, 180.0),
            (cx - hw + cr, cy - hd + cr, 180.0, 270.0),
            (cx + hw - cr, cy - hd + cr, 270.0, 360.0),
        ]
        for ccx, ccy, a0, a1 in corners:
            for k in range(6):
                ang = math.radians(a0 + (a1 - a0) * (k / 5.0))
                pts_2d.append((ccx + cr * math.cos(ang), ccy + cr * math.sin(ang)))
        _extrude_perimeter_collar(bm_brass, pts_2d, z_deck, half_w=0.045, h=0.014)
        _extrude_perimeter_collar(bm_glow, pts_2d, z_deck + 0.004, half_w=0.018, h=0.008)
    else:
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
    *,
    spot_lights: list[bpy.types.Object] | None = None,
) -> float:
    """Keyframe Z-travel, amber lift glow, subterranean hide_render, and optional reveal lights."""
    total_dur_s = float(full_tl["duration_s"])
    windows = _compute_active_windows(full_tl, track_ids, total_dur_s)
    z_up = float(anchor.location.z)
    z_down = z_up - drop_m

    col = bpy.data.collections.get(col_name)
    child_meshes = [o for o in (col.objects if col else []) if o is not anchor and o.type == "MESH"]
    light_base = [(lo, float(lo.data.energy)) for lo in (spot_lights or []) if lo and lo.data]

    # Sample smoothly every 2 frames so smoothstep rise/descend + CONSTANT flat rests are rock solid
    sample_frames = sorted({1, total_frames, *range(1, total_frames + 1, 2)})
    # Also include exact transitions if within clip
    for s0, s1 in windows:
        for edge_t in (
            s0 - LIFT_RISE_LEAD_S,
            s0 - LIFT_ARRIVE_LEAD_S,
            s1 + LIFT_DESCEND_DELAY_S,
            s1 + LIFT_DESCEND_DELAY_S + LIFT_DESCEND_DUR_S,
        ):
            rel = edge_t - win_start_s
            if 0.0 <= rel <= win_dur_s:
                sample_frames.append(max(1, min(total_frames, common.sec_to_frame(rel, fps))))
    sample_frames = sorted(set(sample_frames))

    prev_hidden: bool | None = None
    const_glow: set[int] = set()
    for fnum in sample_frames:
        abs_t = win_start_s + (fnum - 1) / float(fps)
        frac = _lift_height_frac_at_time(abs_t, windows)
        z_cur = z_down + frac * drop_m
        anchor.location.z = z_cur
        anchor.keyframe_insert(data_path="location", index=2, frame=fnum)

        moving = 0.005 < frac < 0.995
        glow_a = 0.54 if moving else 0.025
        hatch_glow.color = (1.0, 0.72, 0.22, glow_a)
        hatch_glow.keyframe_insert(data_path="color", frame=fnum)
        if not moving:
            const_glow.add(fnum)

        for lo, e0 in light_base:
            lo.data.energy = e0 * (0.20 + 0.80 * frac)
            lo.data.keyframe_insert(data_path="energy", frame=fnum)

        hidden = frac <= 0.002
        if hidden != prev_hidden:
            for m_obj in child_meshes:
                m_obj.hide_render = hidden
                m_obj.keyframe_insert(data_path="hide_render", frame=fnum)
            prev_hidden = hidden

    if const_glow:
        common.set_constant_segment(hatch_glow, "color", 3, const_glow)

    # Set initial frame value cleanly
    init_frac = _lift_height_frac_at_time(win_start_s, windows)
    anchor.location.z = z_down + init_frac * drop_m
    return init_frac


def _verify_riemann_clearances(
    anchors: list[tuple[str, bpy.types.Object, str]],
    anchor_organ: bpy.types.Object,
    anchor_clock: bpy.types.Object,
    fps: int,
) -> None:
    """Evaluate all ensembles at full UP pose (t=4.0s) and verify floor + elevated horizontal separation."""
    scene = bpy.context.scene
    check_f = min(scene.frame_end, common.sec_to_frame(4.0, fps))
    scene.frame_set(check_f)
    stage_mundi._verify_anchors_and_clearances(anchors)

    # Confirm Organ (X_max) vs Astrolabe (X_min) clean horizontal clearance
    bpy.context.view_layer.update()
    def _x_bounds(anc: bpy.types.Object, cname: str) -> tuple[float, float, float, float]:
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

    ox0, ox1, oz0, oz1 = _x_bounds(anchor_organ, "OrganTimpani53EDO")
    cx0, cx1, cz0, cz1 = _x_bounds(anchor_clock, "HarmonicClock53EDO")
    gap_x = cx0 - ox1
    print(
        f"[stage_riemann] Elevated Astrolabe vs 3-Tower Organ: "
        f"Organ X=[{ox0:.2f},{ox1:.2f}] Z=[{oz0:.2f},{oz1:.2f}] | "
        f"Astrolabe X=[{cx0:.2f},{cx1:.2f}] Z=[{cz0:.2f},{cz1:.2f}] gap_x={gap_x:+.2f}m"
    )
    if gap_x < 0.35:
        print(f"[stage_riemann] WARNING: Astrolabe horizontal gap beside Organ is tight ({gap_x:.2f}m)")
    scene.frame_set(1)


def _setup_riemann_camera(total_frames: int) -> bpy.types.Object:
    """Frame nocturnal stone amphitheater, 3-tower Organ reveal, and upper-right Astrolabe."""
    tx, ty, _ = RIEMANN_CAMERA_TARGET

    def polar(az_deg: float, dist: float, z: float) -> tuple[float, float, float]:
        rad = math.radians(az_deg)
        return (tx + dist * math.sin(rad), ty - dist * math.cos(rad), z)

    def tf(frac: float) -> int:
        return max(1, min(total_frames, round(frac * (total_frames - 1)) + 1))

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
    """Assemble Ode to the Riemann Hypothesis in an Outdoor Night Amphitheater with dynamic lifts."""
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

    # Dedicated collection holding floor brass hatches & lift glow collars
    lift_col = bpy.data.collections.new("StageLiftHatches")
    scene.collection.children.link(lift_col)

    # 1) Rear Riser Center: Wide 3-Tower Concert Organ (separate lift for dramatic IV.3 rise!)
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
    hatch_organ = _build_lift_hatch(
        lift_col,
        mats,
        "OrganHatch",
        (0.0, 5.75),
        ORGAN_RISER_TOP_Z,
        shape="box",
        box_size=(5.08, 1.32),
    )

    # 2) Rear Riser Front: 4 Copper 53-EDO Timpani (independent lift in front of Organ)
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
    hatch_timpani = _build_lift_hatch(
        lift_col,
        mats,
        "TimpaniHatch",
        (0.0, 4.18),
        ORGAN_RISER_TOP_Z,
        shape="circle",
        radius=1.35,
    )

    # 3) Elevated Floating Gallery (Upper-Right beside Organ towers): The Astrolabe of 53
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
    _add_astrolabe_gallery_cradle(anchor_clock, mats)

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

    # Keyframe score-driven mechanical stage lifts across all 8 stage sections
    lift_specs = [
        ("organ", anchor_organ, "OrganTimpani53EDO", hatch_organ, organ_tracks, 5.20, rig_info["organ_lights"]),
        ("timpani", anchor_timpani, "TimpaniQuartet53EDO", hatch_timpani, timpani_tracks, 1.50, None),
        ("herald", anchor_herald, "HeraldOracleAI", hatch_herald, herald_tracks, 2.50, None),
        ("piano", anchor_piano, "BosanquetPiano", hatch_piano, piano_tracks, 2.30, None),
        ("harp", anchor_harp, "AlexandrianArchHarp", hatch_harp, harp_tracks, 2.50, None),
        ("winds", anchor_winds, "WindsBrassConsort", hatch_winds, winds_tracks, 1.70, None),
        ("viol", anchor_viol, "ConcertViolDuo", hatch_viol, viol_tracks, 2.00, None),
        ("guitar", anchor_guitar, "Guitar53EDO", hatch_guitar, guitar_tracks, 1.40, None),
    ]
    for label, anc, cname, hatch, trks, drop_m, lights in lift_specs:
        f0 = _animate_stage_lift(anc, cname, hatch, full_tl, trks, start_s, dur_s, fps, total_frames, drop_m, spot_lights=lights)
        print(f"[stage_riemann] Lift {label:8s} drop={drop_m:.2f}m init_pose={f0:.2f}")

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
            ("lift_start", 1),
            ("lift_mid", common.sec_to_frame(1.4, fps)),
            ("triumph", common.sec_to_frame(3.2, fps)),
            ("climax", common.sec_to_frame(7.8, fps)),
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
