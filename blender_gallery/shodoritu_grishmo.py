"""Season 1 — I. Grishmo (Kalboishakhi Gale & Storm-Whipped Bengal Palm Grove) 3s 3D showcase scene."""

from __future__ import annotations

import argparse
import math
import random
import sys
from pathlib import Path
from typing import Any, Callable

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise as mnoise

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_gallery import common, program_scroll, shodoritu_common  # noqa: E402

SEASON_KEY = "grishmo"
DEFAULT_START_S = 41.5
DEFAULT_DUR_S = 3.0
OUT_WEBM = shodoritu_common.OUT_DIR / "shodoritu_s1_grishmo_3s.webm"
OUT_PNG = shodoritu_common.OUT_DIR / "shodoritu_s1_grishmo_3s.png"

FORMA_OUT_DIR = REPO_ROOT / "forma_assets" / "out"
FROND_GLB = FORMA_OUT_DIR / "palm_frond.glb"
SPEAR_GLB = FORMA_OUT_DIR / "palm_spear.glb"
COCONUTS_GLB = FORMA_OUT_DIR / "palm_coconuts.glb"


def _setup_norwester_twilight_sky(scene: bpy.types.Scene) -> None:
    """Build dramatic bruised amber-to-deep-indigo nor'wester twilight gradient visible in camera frame."""
    world = scene.world
    world.use_nodes = True
    nt = world.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.24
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
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.62
    noise.inputs["Distortion"].default_value = 0.65
    links.new(flip.outputs["Vector"], noise.inputs["Vector"])

    mix_grad = nodes.new("ShaderNodeMix")
    mix_grad.data_type = "FLOAT"
    mix_grad.inputs["Factor"].default_value = 0.18
    links.new(mr.outputs["Result"], mix_grad.inputs["A"])
    links.new(noise.outputs["Fac"], mix_grad.inputs["B"])

    cr = nodes.new("ShaderNodeValToRGB")
    el0 = cr.color_ramp.elements[0]
    el0.position = 0.05
    el0.color = (0.86, 0.27, 0.045, 1.0)
    el_mid1 = cr.color_ramp.elements.new(0.32)
    el_mid1.color = (0.28, 0.075, 0.13, 1.0)
    el_mid2 = cr.color_ramp.elements.new(0.62)
    el_mid2.color = (0.045, 0.045, 0.15, 1.0)
    el1 = cr.color_ramp.elements[1]
    el1.position = 0.92
    el1.color = (0.014, 0.018, 0.065, 1.0)
    links.new(mix_grad.outputs["Result"], cr.inputs["Fac"])
    links.new(cr.outputs["Color"], bg.inputs["Color"])


def _make_storm_cloud_material(
    name: str,
    *,
    alpha_mult: float = 0.92,
    emissive_boost: float = 0.06,
    dark_core: tuple[float, float, float, float] = (0.016, 0.016, 0.048, 1.0),
    rim_amber: tuple[float, float, float, float] = (0.34, 0.14, 0.06, 1.0),
    total_frames: int = 72,
) -> bpy.types.Material:
    """Create procedural swirling bruised indigo-amber storm cloud material for EEVEE Next."""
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
    noise.inputs["Scale"].default_value = 2.1
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.68
    noise.inputs["Distortion"].default_value = 1.4
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    cr_col = nodes.new("ShaderNodeValToRGB")
    cr_col.color_ramp.elements[0].position = 0.25
    cr_col.color_ramp.elements[0].color = dark_core
    cr_col.color_ramp.elements[1].position = 0.82
    cr_col.color_ramp.elements[1].color = rim_amber
    mid = cr_col.color_ramp.elements.new(0.55)
    mid.color = (0.07, 0.06, 0.14, 1.0)
    links.new(noise.outputs["Fac"], cr_col.inputs["Fac"])
    links.new(cr_col.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Emission Color"].default_value = (0.28, 0.18, 0.38, 1.0)
    bsdf.inputs["Emission Strength"].default_value = emissive_boost

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    inv_f = nodes.new("ShaderNodeMath")
    inv_f.operation = "SUBTRACT"
    inv_f.inputs[0].default_value = 1.0
    links.new(lw.outputs["Facing"], inv_f.inputs[1])

    cr_alpha = nodes.new("ShaderNodeValToRGB")
    cr_alpha.color_ramp.elements[0].position = 0.22
    cr_alpha.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cr_alpha.color_ramp.elements[1].position = 0.72
    cr_alpha.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(noise.outputs["Fac"], cr_alpha.inputs["Fac"])

    mul_a1 = nodes.new("ShaderNodeMath")
    mul_a1.operation = "MULTIPLY"
    links.new(cr_alpha.outputs["Color"], mul_a1.inputs[0])
    links.new(inv_f.outputs["Value"], mul_a1.inputs[1])

    mul_a2 = nodes.new("ShaderNodeMath")
    mul_a2.operation = "MULTIPLY"
    mul_a2.inputs[1].default_value = alpha_mult
    links.new(mul_a1.outputs["Value"], mul_a2.inputs[0])
    links.new(mul_a2.outputs["Value"], bsdf.inputs["Alpha"])

    mapping.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=1)
    mapping.inputs["Location"].default_value = (1.4, -0.4, -0.6)
    mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=max(2, total_frames))
    return mat


def _make_palm_materials() -> dict[str, bpy.types.Material]:
    """Create rich organic coastal coconut bark, olive-emerald foliage, husk, and riverbank materials."""
    mats: dict[str, bpy.types.Material] = {}
    mats["PalmBark"] = shodoritu_common._make_procedural_terracotta(
        "PalmTrunkBark",
        (0.24, 0.16, 0.10),
        dark_factor=0.54,
        wetness=0.14,
        rough_base=0.78,
        noise_scale=9.5,
        bump_dist=0.016,
    )
    mats["PalmRachis"] = shodoritu_common._make_procedural_terracotta(
        "PalmRachisWood",
        (0.22, 0.25, 0.08),
        dark_factor=0.65,
        wetness=0.10,
        rough_base=0.52,
        noise_scale=6.5,
        bump_dist=0.005,
    )
    mats["CoconutStem"] = shodoritu_common._make_procedural_terracotta(
        "CoconutStemMat",
        (0.20, 0.22, 0.08),
        dark_factor=0.65,
        wetness=0.10,
        rough_base=0.54,
        noise_scale=6.0,
        bump_dist=0.004,
    )
    mats["CoconutHusk"] = shodoritu_common._make_procedural_terracotta(
        "CoconutHuskMat",
        (0.26, 0.18, 0.07),
        dark_factor=0.60,
        wetness=0.12,
        rough_base=0.56,
        noise_scale=7.5,
        bump_dist=0.008,
    )
    mats["RiverBankEarth"] = shodoritu_common._make_procedural_terracotta(
        "PalmBankEarth",
        (0.085, 0.11, 0.055),
        dark_factor=0.55,
        wetness=0.22,
        rough_base=0.84,
        noise_scale=2.2,
        bump_dist=0.020,
    )

    for tag, col_rgb in (
        ("PalmFrondRich", (0.095, 0.29, 0.065)),
        ("PalmFrondYoung", (0.165, 0.36, 0.085)),
    ):
        mat = bpy.data.materials.new(name=tag)
        mat.use_nodes = True
        nt = mat.node_tree
        nodes = nt.nodes
        links = nt.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.42
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
        bsdf.inputs["Subsurface Weight"].default_value = 0.20
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tc = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 5.5
        noise.inputs["Detail"].default_value = 4.0
        links.new(tc.outputs["Object"], noise.inputs["Vector"])

        cr = nodes.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position = 0.25
        cr.color_ramp.elements[0].color = (col_rgb[0] * 0.62, col_rgb[1] * 0.68, col_rgb[2] * 0.60, 1.0)
        cr.color_ramp.elements[1].position = 0.78
        cr.color_ramp.elements[1].color = (col_rgb[0] * 1.18, col_rgb[1] * 1.18, col_rgb[2] * 1.12, 1.0)
        links.new(noise.outputs["Fac"], cr.inputs["Fac"])
        links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
        mats[tag] = mat

    return mats


def _import_forma_mesh(
    glb_path: Path,
    mesh_name: str,
    slot_materials: list[bpy.types.Material],
) -> bpy.types.Mesh:
    """Import a forma .glb asset once, assign clean procedural materials, and return its Mesh datablock."""
    if not glb_path.exists():
        raise FileNotFoundError(f"Missing forma asset: {glb_path}")
    prev_objs = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    new_objs = [o for o in bpy.data.objects if o not in prev_objs]

    mesh_data: bpy.types.Mesh | None = None
    for o in new_objs:
        if o.type == "MESH" and mesh_data is None:
            mesh_data = o.data.copy()
            mesh_data.name = mesh_name
            mesh_data.materials.clear()
            for mat in slot_materials:
                mesh_data.materials.append(mat)
    for o in new_objs:
        bpy.data.objects.remove(o, do_unlink=True)
    if mesh_data is None:
        raise RuntimeError(f"No mesh found in {glb_path}")
    return mesh_data


def _add_frond_whip_shape_key(mesh_data: bpy.types.Mesh, key_name: str = "WhipFlex") -> bpy.types.ShapeKey:
    """Add a procedural wind-whipping flex shape key along the +X frond length."""
    if not mesh_data.shape_keys:
        mesh_data.shape_keys if False else None
    tmp_obj = bpy.data.objects.new("_TmpFrondSK", mesh_data)
    tmp_obj.shape_key_add(name="Basis", from_mix=False)
    kb = tmp_obj.shape_key_add(name=key_name, from_mix=False)
    max_x = max(0.5, max(v.co.x for v in mesh_data.vertices))
    for i, v in enumerate(mesh_data.vertices):
        u = max(0.0, v.co.x / max_x)
        # Dramatic whip lift + lateral twist toward frond tip
        dz = 0.72 * (u ** 1.75)
        dy = 0.24 * (u ** 2.0) + 0.16 * u * (v.co.y / 0.5)
        dx = -0.18 * (u ** 2.1)
        kb.data[i].co = (v.co.x + dx, v.co.y + dy, v.co.z + dz)
    bpy.data.objects.remove(tmp_obj, do_unlink=True)
    return kb


def _shortest_angle_diff(target: float, source: float) -> float:
    return (target - source + math.pi) % (2.0 * math.pi) - math.pi


def _build_single_palm_tree(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    frond_meshes: list[bpy.types.Mesh],
    spear_mesh: bpy.types.Mesh,
    coconuts_mesh: bpy.types.Mesh,
    idx: int,
    base_loc: tuple[float, float, float],
    height: float,
    natural_lean_deg: float,
    lean_az_deg: float,
    wind_dir: Vector,
    rng: random.Random,
) -> dict[str, Any]:
    """Build one segmented curving coconut palm with GaleBend shape key, coconuts, spears & forma fronds."""
    root = bpy.data.objects.new(f"BengalPalm_{idx:02d}_Root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.location = base_loc
    col.objects.link(root)

    lean_rad = math.radians(lean_az_deg)
    lean_vec = Vector((math.cos(lean_rad), math.sin(lean_rad), 0.0))
    nat_lean = height * math.sin(math.radians(natural_lean_deg)) * 0.45

    n_rings = 20
    n_seg = 10
    bm_trunk = bmesh.new()
    rings_basis: list[list[bmesh.types.BMVert]] = []
    basis_centers: list[Vector] = []
    bent_centers: list[Vector] = []

    wind_xy = Vector((wind_dir.x, wind_dir.y, 0.0)).normalized()
    bend_horiz = height * 0.45
    bend_drop = height * 0.16

    for r_i in range(n_rings):
        u = r_i / float(n_rings - 1)
        ring_ridge = 1.0 + 0.048 * math.sin(u * 26.0 * math.pi)
        rad = (0.24 * ((1.0 - u) ** 1.35) + 0.092) * ring_ridge
        c0 = lean_vec * (nat_lean * (u ** 1.45)) + Vector((0.0, 0.0, height * u))
        c_bent = c0 + wind_xy * (bend_horiz * (u ** 1.65)) + Vector((0.0, 0.0, -bend_drop * (u ** 2.15)))
        basis_centers.append(c0)
        bent_centers.append(c_bent)

        ring: list[bmesh.types.BMVert] = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / float(n_seg)
            off = Vector((rad * math.cos(a), rad * math.sin(a), 0.0))
            ring.append(bm_trunk.verts.new(c0 + off))
        rings_basis.append(ring)

    shodoritu_common._loft_rings(bm_trunk, rings_basis, cap_start=True, cap_end=True)
    bmesh.ops.recalc_face_normals(bm_trunk, faces=bm_trunk.faces)
    trunk_obj = shodoritu_common._new_mesh_obj(col, f"BengalPalm_{idx:02d}_Trunk", bm_trunk, [mats["PalmBark"]], smooth=True)
    trunk_obj.parent = root

    trunk_obj.shape_key_add(name="Basis", from_mix=False)
    kb_bend = trunk_obj.shape_key_add(name="GaleBend", from_mix=False)
    tangent_bent = (bent_centers[-1] - bent_centers[-2]).normalized()
    up_z = Vector((0.0, 0.0, 1.0))
    for r_i in range(n_rings):
        c0 = basis_centers[r_i]
        cb = bent_centers[r_i]
        t_loc = (bent_centers[r_i + 1] - bent_centers[r_i]).normalized() if r_i < n_rings - 1 else tangent_bent
        rot_loc = up_z.rotation_difference(t_loc).to_matrix()
        for k in range(n_seg):
            v_idx = r_i * n_seg + k
            local_off = Vector(trunk_obj.data.vertices[v_idx].co) - c0
            kb_bend.data[v_idx].co = cb + (rot_loc @ local_off)

    # Crown pivot rides on the exact trunk tip
    crown_pivot = bpy.data.objects.new(f"BengalPalm_{idx:02d}_CrownPivot", None)
    crown_pivot.parent = root
    crown_pivot.location = basis_centers[-1]
    col.objects.link(crown_pivot)

    # Forma hanging coconut cluster nestled under crown
    coco_scale = max(0.75, min(1.05, height / 4.6))
    coco_obj = bpy.data.objects.new(f"BengalPalm_{idx:02d}_Coconuts", coconuts_mesh)
    coco_obj.parent = crown_pivot
    coco_obj.location = (0.0, 0.0, -0.02)
    coco_obj.rotation_euler = (0.0, 0.0, rng.uniform(0.0, 2.0 * math.pi))
    coco_obj.scale = (coco_scale, coco_scale, coco_scale)
    col.objects.link(coco_obj)

    # 2 emerging young palm spears in the crown heart (hidden in calm/storm, emerging in Borsha->Boshonto)
    spears: list[dict[str, Any]] = []
    for sp_i in range(2):
        sp_obj = bpy.data.objects.new(f"BengalPalm_{idx:02d}_Spear_{sp_i}", spear_mesh)
        sp_obj.parent = crown_pivot
        sp_obj.location = (0.03 * (1 if sp_i == 0 else -1), 0.02 * sp_i, 0.05)
        sp_tilt = math.radians(7.0 + sp_i * 6.0)
        sp_obj.rotation_euler = (sp_tilt * math.sin(sp_i * 2.1), sp_tilt * math.cos(sp_i * 2.1), rng.uniform(0.0, 6.28))
        sp_obj.scale = (0.001, 0.001, 0.001)
        sp_obj.hide_render = True
        col.objects.link(sp_obj)
        spears.append({"obj": sp_obj, "phase": rng.uniform(0.0, 6.28)})

    # 11 articulated forma palm fronds radiating from the crown
    n_fronds = 11
    fronds: list[dict[str, Any]] = []
    wind_yaw = math.atan2(wind_xy.y, wind_xy.x)
    frond_base_scale = (height / 4.8) * rng.uniform(0.86, 1.02)
    for f_i in range(n_fronds):
        tier = f_i % 3
        base_yaw = 2.0 * math.pi * f_i / float(n_fronds) + rng.uniform(-0.14, 0.14)
        base_pitch = math.radians(-22.0 + tier * 13.0 + rng.uniform(-4.0, 4.0))
        f_scale = frond_base_scale * rng.uniform(0.88, 1.06)
        f_mesh = frond_meshes[(idx + f_i) % len(frond_meshes)]

        f_pivot = bpy.data.objects.new(f"BengalPalm_{idx:02d}_FrondPivot_{f_i:02d}", None)
        f_pivot.parent = crown_pivot
        f_pivot.location = (0.0, 0.0, 0.04 + 0.035 * tier)
        f_pivot.rotation_euler = (0.0, base_pitch, base_yaw)
        col.objects.link(f_pivot)

        f_obj = bpy.data.objects.new(f"BengalPalm_{idx:02d}_Frond_{f_i:02d}", f_mesh)
        f_obj.parent = f_pivot
        f_obj.scale = (f_scale, f_scale, f_scale)
        col.objects.link(f_obj)

        fronds.append({
            "pivot": f_pivot,
            "obj": f_obj,
            "base_scale": f_scale,
            "local_z": 0.04 + 0.035 * tier,
            "base_yaw": base_yaw,
            "base_pitch": base_pitch,
            "wind_yaw": wind_yaw,
            "phase": rng.uniform(0.0, 2.0 * math.pi),
            "freq": rng.uniform(5.4, 9.2),
            "shed_t": None,
            "shed_obj": None,
            "spin": (rng.uniform(-4.2, 4.2), rng.uniform(-3.8, 3.8), rng.uniform(-5.2, 5.2)),
        })

    tip_bent_quat = up_z.rotation_difference(tangent_bent)
    return {
        "idx": idx,
        "root": root,
        "base_loc": Vector(base_loc),
        "trunk": trunk_obj,
        "kb_bend": kb_bend,
        "crown_pivot": crown_pivot,
        "tip_basis": basis_centers[-1],
        "tip_bent": bent_centers[-1],
        "tip_bent_euler": tip_bent_quat.to_euler(),
        "fronds": fronds,
        "spears": spears,
        "phase": rng.uniform(0.0, 2.0 * math.pi),
        "gust_freq": rng.uniform(2.8, 4.5),
    }


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def build_palm_grove(
    col: bpy.types.Collection,
    *,
    storm_intensity_fn: Callable[[float], float] | None = None,
    total_frames: int = 72,
    fps: int = 24,
    start_s: float = 0.0,
) -> dict[str, Any]:
    """Build and animate 11 Bengali coconut palms using forma .glb fronds, spears & coconuts.

    ``storm_intensity_fn(t_sec) -> float`` maps timeline seconds to wind strength ``0.0..1.0``.
    Includes lively continuous trunk sway, surging gale whipping, whole-frond storm shedding
    (with detached tumbling fronds), and Borsha->Boshonto spear regrowth returning seamlessly
    to full lush crowns by ``t = 360.124s``.
    """
    if storm_intensity_fn is None:
        def storm_intensity_fn(t_sec: float) -> float:
            return 0.88 + 0.12 * math.sin(t_sec * 3.8)

    mats = _make_palm_materials()

    # Import forma assets once and share across all 11 palm trees
    frond_meshes: list[bpy.types.Mesh] = []
    frond_kbs: list[bpy.types.ShapeKey] = []
    base_frond = _import_forma_mesh(FROND_GLB, "FormaPalmFrond_Base", [mats["PalmRachis"], mats["PalmFrondRich"]])
    for v_i in range(4):
        m_var = base_frond.copy()
        m_var.name = f"FormaPalmFrond_Var{v_i}"
        if v_i % 2 == 1:
            m_var.materials[1] = mats["PalmFrondYoung"]
        frond_kbs.append(_add_frond_whip_shape_key(m_var, "WhipFlex"))
        frond_meshes.append(m_var)
    bpy.data.meshes.remove(base_frond)

    spear_mesh = _import_forma_mesh(SPEAR_GLB, "FormaPalmSpear", [mats["PalmRachis"], mats["PalmFrondYoung"]])
    coconuts_mesh = _import_forma_mesh(COCONUTS_GLB, "FormaPalmCoconuts", [mats["CoconutStem"], mats["CoconutHusk"]])

    grove_anchor = bpy.data.objects.new("BengalPalmGrove_Anchor", None)
    grove_anchor.empty_display_type = "PLAIN_AXES"
    col.objects.link(grove_anchor)

    wind_dir = Vector((0.94, -0.34, 0.0)).normalized()

    # 11 palms: left riverbank strictly X <= -7.6 (clear of boat lane Y=10..14.5, X > -6.8)
    # and far delta island strictly Y >= 16.6 (clear of boat lane & right Astrolabe)
    palm_specs = [
        # Left riverbank peninsula (6 closer hero palms)
        (-7.60, 5.6, -0.08, 4.1, 7.0, 150.0),
        (-9.25, 8.2, -0.04, 4.6, 6.0, 175.0),
        (-8.10, 10.6, -0.03, 4.8, 5.0, 110.0),
        (-10.20, 13.2, -0.02, 5.0, 7.0, 195.0),
        (-8.60, 15.6, -0.05, 4.4, 6.0, 70.0),
        (-11.10, 16.8, -0.02, 4.9, 8.0, 140.0),
        # Far delta island behind central vista (5 palms)
        (-4.35, 16.8, -0.06, 4.3, 6.0, 95.0),
        (-2.10, 17.8, -0.04, 4.7, 5.0, 60.0),
        (0.25, 18.4, -0.05, 4.3, 6.0, 40.0),
        (2.10, 17.4, -0.08, 4.0, 7.0, 25.0),
        (-0.95, 20.4, -0.02, 4.9, 5.0, 120.0),
    ]

    bm_bank = bmesh.new()
    bank_strips = [
        # Left peninsula kept strictly X <= -6.8 along the shoreline
        ((-11.8, 4.6), (-9.6, 17.6), 22, 10, 2.2),
        # Far delta island kept strictly Y >= 15.5 (south shore north of boat lane)
        ((-6.6, 16.4), (3.4, 21.6), 22, 10, 2.1),
    ]
    for (x0, y0), (x1, y1), nx, ny, half_w in bank_strips:
        p_start = Vector((x0, y0, 0.0))
        p_end = Vector((x1, y1, 0.0))
        u_dir = (p_end - p_start).normalized()
        n_dir = Vector((-u_dir.y, u_dir.x, 0.0))
        grid_v: list[list[bmesh.types.BMVert]] = []
        for i in range(nx + 1):
            u = i / float(nx)
            spine = p_start.lerp(p_end, u)
            row: list[bmesh.types.BMVert] = []
            for j in range(ny + 1):
                v = (j / float(ny)) * 2.0 - 1.0
                pos_xy = spine + n_dir * (v * half_w)
                env_u = math.sin(math.pi * u) ** 0.45
                env_v = max(0.0, 1.0 - v * v) ** 0.75
                turb = mnoise.turbulence_vector(Vector((pos_xy.x * 0.25, pos_xy.y * 0.25, 1.3)), 3, False)
                pz = shodoritu_common.WATER_Z - 0.14 + (0.64 + 0.18 * turb.z) * env_u * env_v
                row.append(bm_bank.verts.new((pos_xy.x + turb.x * 0.30, pos_xy.y + turb.y * 0.30, pz)))
            grid_v.append(row)
        for i in range(nx):
            for j in range(ny):
                bm_bank.faces.new((grid_v[i][j], grid_v[i + 1][j], grid_v[i + 1][j + 1], grid_v[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm_bank, faces=bm_bank.faces)
    banks_obj = shodoritu_common._new_mesh_obj(col, "PalmRiverbankMounds", bm_bank, [mats["RiverBankEarth"]], smooth=True)
    banks_obj.parent = grove_anchor

    rng = random.Random(101)
    palms: list[dict[str, Any]] = []
    for idx, (px, py, pz, h, lean_deg, lean_az) in enumerate(palm_specs):
        pdata = _build_single_palm_tree(
            col, mats, frond_meshes, spear_mesh, coconuts_mesh,
            idx, (px, py, pz), h, lean_deg, lean_az, wind_dir, rng,
        )
        pdata["root"].parent = grove_anchor
        palms.append(pdata)

    # Tag 22 specific fronds across the 11 trees to snap off & tumble whole during Kalboishakhi (t = 32..54s),
    # with 6 hero fronds timed right inside the 3s preview [41.5..44.5s] so whole fronds visibly break & fly!
    shed_schedule = [
        # Visible hero detachments inside [41.5..44.5s] (visible across 0.5s, 1.5s, 2.5s)
        (7, 2, 41.55),
        (8, 4, 41.75),
        (2, 2, 41.95),
        (6, 5, 42.30),
        (8, 1, 42.65),
        (9, 3, 43.05),
        (7, 6, 43.45),
        (3, 6, 43.80),
        # Earlier/later Kalboishakhi storm detachments across [32.5..53.5s]
        (0, 1, 33.2),
        (1, 5, 34.8),
        (4, 2, 36.1),
        (5, 7, 37.5),
        (7, 8, 38.8),
        (2, 9, 39.9),
        (8, 6, 40.6),
        (10, 3, 41.1),
        (0, 7, 45.4),
        (1, 2, 46.8),
        (3, 10, 48.1),
        (4, 8, 49.3),
        (6, 0, 50.5),
        (9, 9, 51.6),
        (5, 3, 52.4),
        (10, 7, 53.3),
    ]
    shed_fronds: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for p_idx, f_idx, t_shed in shed_schedule:
        p = palms[p_idx]
        fr = p["fronds"][f_idx]
        fr["shed_t"] = float(t_shed)
        # Create dedicated world-space falling frond object (child of grove_anchor) for clean detachment
        fall_obj = bpy.data.objects.new(f"ShedPalmFrond_{p_idx:02d}_{f_idx:02d}", fr["obj"].data)
        fall_obj.parent = grove_anchor
        fall_obj.scale = (fr["base_scale"], fr["base_scale"], fr["base_scale"])
        fall_obj.hide_render = True
        col.objects.link(fall_obj)
        fr["shed_obj"] = fall_obj
        shed_fronds.append((p, fr))

    sample_frames = list(range(1, total_frames + 1))
    is_full_cycle = (total_frames > 120) or (start_s < 10.0 and (start_s + total_frames / float(max(1, fps))) > 120.0)

    def _eval_frond_pose(p: dict[str, Any], fr: dict[str, Any], t_sec: float, raw_storm: float) -> tuple[float, tuple[float, float, float], tuple[float, float, float]]:
        surge = 0.78 + 0.48 * math.sin(t_sec * 2.8 + p["phase"]) + 0.14 * math.cos(t_sec * 5.2 + p["phase"] * 1.5)
        calm_sway = 0.18 + 0.10 * math.sin(t_sec * 1.1 + p["phase"])
        bend = max(0.04, min(1.26, calm_sway * (1.0 - raw_storm) + surge * raw_storm))

        stream_frac = min(1.0, 0.86 * (raw_storm ** 1.12))
        dyaw = _shortest_angle_diff(fr["wind_yaw"], fr["base_yaw"])
        flutter_yaw = (0.07 + 0.38 * raw_storm) * math.sin(t_sec * fr["freq"] + fr["phase"])
        flutter_pitch = (0.06 + 0.38 * raw_storm) * math.cos(t_sec * (fr["freq"] * 1.25) + fr["phase"])
        flutter_roll = (0.05 + 0.44 * raw_storm) * math.sin(t_sec * (fr["freq"] * 1.65) + fr["phase"] * 0.7)
        yaw = fr["base_yaw"] + dyaw * stream_frac + flutter_yaw
        pitch = fr["base_pitch"] - 0.54 * raw_storm + flutter_pitch
        return bend, (flutter_roll, pitch, yaw), (0.0, 0.0, fr["local_z"])

    # Precompute exact detachment state (world position & orientation at t_shed) for every shed frond
    for p, fr in shed_fronds:
        t_sh = float(fr["shed_t"])
        rs = max(0.0, min(1.0, float(storm_intensity_fn(t_sh))))
        b_sh, f_rot, f_loc = _eval_frond_pose(p, fr, t_sh, rs)
        tip_pos = p["tip_basis"].lerp(p["tip_bent"], b_sh)
        e_bent = p["tip_bent_euler"]
        m_root = Matrix.Translation(p["base_loc"])
        m_crown = Matrix.Translation(tip_pos) @ Euler((e_bent.x * b_sh, e_bent.y * b_sh, e_bent.z * b_sh)).to_matrix().to_4x4()
        m_fpiv = Matrix.Translation(f_loc) @ Euler(f_rot).to_matrix().to_4x4()
        m_det = m_root @ m_crown @ m_fpiv
        fr["detach_pos"] = m_det.to_translation()
        fr["detach_euler"] = m_det.to_euler()

    prev_crown_hidden: dict[int, bool] = {}
    prev_fall_hidden: dict[int, bool] = {}
    prev_spear_hidden: dict[int, bool] = {}

    for fnum in sample_frames:
        t_sec = start_s + (fnum - 1) / float(max(1, fps))
        raw_storm = max(0.0, min(1.0, float(storm_intensity_fn(t_sec))))

        # Animate dynamic frond blade flex ShapeKeys on the 4 shared frond meshes
        for v_i, kb_whip in enumerate(frond_kbs):
            flex = (0.08 + 0.78 * raw_storm) * math.sin(t_sec * (5.2 + v_i * 1.1) + v_i * 1.6) + 0.35 * raw_storm
            kb_whip.value = max(-0.45, min(0.95, flex))
            kb_whip.keyframe_insert(data_path="value", frame=fnum)

        for p in palms:
            surge = (
                0.78
                + 0.48 * math.sin(t_sec * 2.8 + p["phase"])
                + 0.14 * math.cos(t_sec * 5.2 + p["phase"] * 1.5)
            )
            calm_sway = 0.18 + 0.10 * math.sin(t_sec * 1.1 + p["phase"])
            bend = max(0.04, min(1.26, calm_sway * (1.0 - raw_storm) + surge * raw_storm))

            p["kb_bend"].value = bend
            p["kb_bend"].keyframe_insert(data_path="value", frame=fnum)

            tip_pos = p["tip_basis"].lerp(p["tip_bent"], bend)
            p["crown_pivot"].location = tip_pos
            p["crown_pivot"].keyframe_insert(data_path="location", frame=fnum)

            e_bent = p["tip_bent_euler"]
            p["crown_pivot"].rotation_euler = (e_bent.x * bend, e_bent.y * bend, e_bent.z * bend)
            p["crown_pivot"].keyframe_insert(data_path="rotation_euler", frame=fnum)

            # Spear regrowth across Borsha -> Boshonto (t ≈ 85..345s) in full cycle
            if is_full_cycle:
                spear_up = _smoothstep(85.0, 175.0, t_sec) * (1.0 - _smoothstep(285.0, 342.0, t_sec))
            else:
                spear_up = 0.0

            for sp in p["spears"]:
                sp_obj = sp["obj"]
                sp_vis = spear_up > 0.02
                sp_id = id(sp_obj)
                if prev_spear_hidden.get(sp_id) != (not sp_vis):
                    sp_obj.hide_render = not sp_vis
                    sp_obj.keyframe_insert(data_path="hide_render", frame=fnum)
                    prev_spear_hidden[sp_id] = not sp_vis
                sc_sp = max(0.001, spear_up * (0.92 + 0.08 * math.sin(t_sec * 1.5 + sp["phase"])))
                sp_obj.scale = (sc_sp, sc_sp, sc_sp)
                sp_obj.keyframe_insert(data_path="scale", frame=fnum)

            stream_frac = min(1.0, 0.86 * (raw_storm ** 1.12))
            for fr in p["fronds"]:
                dyaw = _shortest_angle_diff(fr["wind_yaw"], fr["base_yaw"])
                flutter_yaw = (0.07 + 0.38 * raw_storm) * math.sin(t_sec * fr["freq"] + fr["phase"])
                flutter_pitch = (0.06 + 0.38 * raw_storm) * math.cos(t_sec * (fr["freq"] * 1.25) + fr["phase"])
                flutter_roll = (0.05 + 0.44 * raw_storm) * math.sin(t_sec * (fr["freq"] * 1.65) + fr["phase"] * 0.7)

                yaw = fr["base_yaw"] + dyaw * stream_frac + flutter_yaw
                pitch = fr["base_pitch"] - 0.54 * raw_storm + flutter_pitch

                shed_t = fr["shed_t"]
                if shed_t is None:
                    fr["pivot"].rotation_euler = (flutter_roll, pitch, yaw)
                    fr["pivot"].keyframe_insert(data_path="rotation_euler", frame=fnum)
                    continue

                # Shedding + regrowth lifecycle
                regrow_start = 195.0 + (p["idx"] % 5) * 14.0
                regrow_end = regrow_start + 55.0
                if t_sec < shed_t:
                    crown_vis = True
                    crown_sc = fr["base_scale"]
                    fall_vis = False
                elif is_full_cycle and t_sec >= regrow_start:
                    u_reg = _smoothstep(regrow_start, regrow_end, t_sec)
                    crown_vis = u_reg > 0.02
                    crown_sc = max(0.001, fr["base_scale"] * u_reg)
                    # Unfurl downward from upright spear angle (-68 deg) to natural base pitch
                    pitch = math.radians(-68.0) * (1.0 - u_reg) + pitch * u_reg
                    fall_vis = False
                else:
                    crown_vis = False
                    crown_sc = 0.001
                    dt = t_sec - shed_t
                    fall_vis = 0.0 <= dt <= 2.35

                c_obj = fr["obj"]
                cid = id(c_obj)
                if prev_crown_hidden.get(cid) != (not crown_vis):
                    c_obj.hide_render = not crown_vis
                    c_obj.keyframe_insert(data_path="hide_render", frame=fnum)
                    prev_crown_hidden[cid] = not crown_vis
                c_obj.scale = (crown_sc, crown_sc, crown_sc)
                c_obj.keyframe_insert(data_path="scale", frame=fnum)
                fr["pivot"].rotation_euler = (flutter_roll, pitch, yaw)
                fr["pivot"].keyframe_insert(data_path="rotation_euler", frame=fnum)

                f_obj = fr["shed_obj"]
                fid = id(f_obj)
                if prev_fall_hidden.get(fid) != (not fall_vis):
                    f_obj.hide_render = not fall_vis
                    f_obj.keyframe_insert(data_path="hide_render", frame=fnum)
                    prev_fall_hidden[fid] = not fall_vis
                if fall_vis:
                    dt = t_sec - shed_t
                    p_det = fr["detach_pos"]
                    e_det = fr["detach_euler"]
                    pos = p_det + wind_dir * (3.6 * dt + 0.75 * dt * dt) + Vector((0.0, 0.0, 1.05 * dt - 2.35 * dt * dt))
                    sx, sy, sz = fr["spin"]
                    f_obj.location = pos
                    f_obj.rotation_euler = (e_det.x + sx * dt, e_det.y + sy * dt, e_det.z + sz * dt)
                    f_obj.keyframe_insert(data_path="location", frame=fnum)
                    f_obj.keyframe_insert(data_path="rotation_euler", frame=fnum)

    for p in palms:
        shodoritu_common._clamp_shape_key_handles(p["trunk"])

    return {"grove_anchor": grove_anchor, "palms": palms, "banks_obj": banks_obj}


def _build_kalboishakhi_storm_fx(
    col: bpy.types.Collection,
    total_frames: int,
    fps: int,
    start_s: float,
) -> dict[str, Any]:
    """Build Kalboishakhi storm clouds, choppy dark river whitecaps & forked lightning (no confetti chips)."""
    rng = random.Random(415)

    # 1) Organic undulating foamy wave crests across the choppy wind-whipped river
    foam_mat = bpy.data.materials.new("StormWaveFoam")
    foam_mat.use_nodes = True
    foam_mat.blend_method = "BLEND" if hasattr(foam_mat, "blend_method") else "HASHED"
    fn = foam_mat.node_tree.nodes
    fl = foam_mat.node_tree.links
    fn.clear()
    f_out = fn.new("ShaderNodeOutputMaterial")
    f_bsdf = fn.new("ShaderNodeBsdfPrincipled")
    f_bsdf.inputs["Base Color"].default_value = (0.58, 0.68, 0.80, 1.0)
    f_bsdf.inputs["Roughness"].default_value = 0.30
    f_noise = fn.new("ShaderNodeTexNoise")
    f_noise.inputs["Scale"].default_value = 7.0
    f_noise.inputs["Detail"].default_value = 4.0
    f_cr = fn.new("ShaderNodeValToRGB")
    f_cr.color_ramp.elements[0].position = 0.40
    f_cr.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    f_cr.color_ramp.elements[1].position = 0.74
    f_cr.color_ramp.elements[1].color = (0.52, 0.52, 0.52, 1.0)
    fl.new(f_noise.outputs["Fac"], f_cr.inputs["Fac"])
    fl.new(f_cr.outputs["Color"], f_bsdf.inputs["Alpha"])
    fl.new(f_bsdf.outputs["BSDF"], f_out.inputs["Surface"])

    bm_caps = bmesh.new()
    for _ in range(34):
        wx = rng.uniform(-14.0, 4.5)
        wy = rng.uniform(5.8, 17.5)
        rad = rng.uniform(0.65, 1.45)
        ang_c = rng.uniform(-0.3, 0.3)
        n_arc = 10
        v_near, v_far = [], []
        for s in range(n_arc + 1):
            u = (s / float(n_arc)) - 0.5
            a = ang_c + u * 1.15
            px = wx + rad * math.sin(a) * 1.4
            py = wy + rad * (1.0 - math.cos(a)) * 0.45
            pz = shodoritu_common.WATER_Z + 0.025 + 0.045 * math.cos(math.pi * u)
            v_near.append(bm_caps.verts.new((px, py - 0.09, pz - 0.02)))
            v_far.append(bm_caps.verts.new((px, py + 0.09, pz)))
        for s in range(n_arc):
            bm_caps.faces.new((v_near[s], v_near[s + 1], v_far[s + 1], v_far[s]))
    bmesh.ops.recalc_face_normals(bm_caps, faces=bm_caps.faces)
    caps_obj = shodoritu_common._new_mesh_obj(col, "WindWhippedWhitecaps", bm_caps, [foam_mat], smooth=True)
    caps_obj.visible_shadow = False
    caps_obj.location = (0.0, 0.0, 0.0)
    caps_obj.keyframe_insert(data_path="location", frame=1)
    caps_obj.location = (2.1, -0.8, 0.01)
    caps_obj.keyframe_insert(data_path="location", frame=total_frames)

    # 2) Churning overhead nor'wester thunderhead clouds
    mat_shelf = _make_storm_cloud_material(
        "NorwesterCloudShelf", alpha_mult=0.92, emissive_boost=0.05,
        dark_core=(0.015, 0.016, 0.048, 1.0), rim_amber=(0.32, 0.13, 0.05, 1.0),
        total_frames=total_frames,
    )
    bm_cloud = bmesh.new()
    cloud_specs = [
        (-8.2, 16.5, 7.8, 5.2, 2.8, 1.4),
        (-13.5, 19.0, 8.3, 5.8, 3.1, 1.5),
        (-1.8, 18.5, 8.2, 5.6, 2.9, 1.45),
        (5.2, 19.5, 8.0, 5.5, 3.0, 1.45),
        (-15.0, 22.0, 8.6, 5.5, 3.2, 1.6),
    ]
    for cx, cy, cz, sx, sy, sz in cloud_specs:
        ret = bmesh.ops.create_icosphere(
            bm_cloud,
            subdivisions=3,
            radius=1.0,
            matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)),
        )
        for v in ret["verts"]:
            disp = mnoise.turbulence_vector(v.co * 0.28, 3, False)
            v.co += Vector((disp.x * 0.85, disp.y * 0.65, disp.z * 0.45))
            if v.co.z < cz - sz * 0.35:
                v.co.z = cz - sz * 0.35 + (v.co.z - (cz - sz * 0.35)) * 0.25
    bmesh.ops.recalc_face_normals(bm_cloud, faces=bm_cloud.faces)
    cloud_obj = shodoritu_common._new_mesh_obj(col, "NorwesterStormClouds", bm_cloud, [mat_shelf], smooth=True)
    cloud_obj.visible_shadow = False
    cloud_obj.location = (-0.8, 0.0, 0.0)
    cloud_obj.keyframe_insert(data_path="location", index=0, frame=1)
    cloud_obj.location = (1.6, -0.4, 0.0)
    cloud_obj.keyframe_insert(data_path="location", index=0, frame=total_frames)

    # 3) Crisp forked lightning bolt + storm-flash illumination across palms, river & Astrolabe
    bolt_mat = bpy.data.materials.new("KalboishakhiLightning")
    bolt_mat.use_nodes = True
    bn = bolt_mat.node_tree.nodes
    bl = bolt_mat.node_tree.links
    bn.clear()
    b_out = bn.new("ShaderNodeOutputMaterial")
    b_emit = bn.new("ShaderNodeEmission")
    b_emit.inputs["Color"].default_value = (0.78, 0.88, 1.0, 1.0)
    b_emit.inputs["Strength"].default_value = 15.0
    bl.new(b_emit.outputs["Emission"], b_out.inputs["Surface"])

    bm_bolt = bmesh.new()
    main_pts: list[Vector] = []
    cur = Vector((-6.2, 18.0, 8.6))
    for _ in range(13):
        main_pts.append(cur.copy())
        cur += Vector((rng.uniform(-0.32, 0.42), rng.uniform(-0.08, 0.08), -0.48))
    for i in range(len(main_pts) - 1):
        t = i / float(len(main_pts) - 1)
        shodoritu_common._add_cylinder_between(
            bm_bolt, main_pts[i], main_pts[i + 1],
            0.030 * (1.0 - 0.65 * t), 0.026 * (1.0 - 0.65 * t), n_sides=6,
        )
    for start_idx, dx_dir in ((3, 0.46), (6, -0.40), (8, 0.34)):
        fp = main_pts[start_idx].copy()
        for k in range(5):
            fn_p = fp + Vector((dx_dir + rng.uniform(-0.18, 0.18), 0.0, -0.38))
            shodoritu_common._add_cylinder_between(bm_bolt, fp, fn_p, 0.014 * (1.0 - 0.16 * k), 0.008 * (1.0 - 0.16 * k), n_sides=5)
            fp = fn_p
    bmesh.ops.recalc_face_normals(bm_bolt, faces=bm_bolt.faces)
    bolt_obj = shodoritu_common._new_mesh_obj(col, "KalboishakhiLightningBolt", bm_bolt, [bolt_mat], smooth=True)
    bolt_obj.visible_shadow = False

    flash_data = bpy.data.lights.new(name="StormLightningFlash", type="POINT")
    flash_data.color = (0.72, 0.85, 1.0)
    flash_data.shadow_soft_size = 2.6
    flash_obj = bpy.data.objects.new("StormLightningFlash", flash_data)
    flash_obj.location = (-5.5, 13.0, 6.8)
    col.objects.link(flash_obj)

    flash_curve = {
        1: (30.0, True),
        14: (35.0, True),
        16: (2100.0, False),
        18: (850.0, False),
        21: (40.0, True),
        33: (50.0, True),
        35: (1850.0, False),
        36: (2150.0, False),
        38: (720.0, False),
        41: (40.0, True),
        56: (35.0, True),
        58: (1750.0, False),
        61: (40.0, True),
        total_frames: (35.0, True),
    }
    for fnum, (energy, hidden) in sorted(flash_curve.items()):
        if fnum > total_frames:
            continue
        flash_data.energy = energy
        flash_data.keyframe_insert(data_path="energy", frame=fnum)
        bolt_obj.hide_render = hidden
        bolt_obj.keyframe_insert(data_path="hide_render", frame=fnum)

    common._add_area_light(
        col,
        "AstrolabeStormCatchLight",
        (1.6, -2.5, 3.6),
        shodoritu_common.CLOCK_ANCHOR,
        energy=620.0,
        color=(1.0, 0.70, 0.32),
        size=2.2,
    )
    return {"bolt_obj": bolt_obj, "flash_obj": flash_obj, "cloud_obj": cloud_obj}


def _build_sitar_active_timeline(start_s: float, dur_s: float, fps: int = 24) -> dict[str, Any]:
    """Borrow active melodic phrasing in the Grishmo window if sitar track is silent, so strings shimmer."""
    tl = shodoritu_common.slice_score_timeline(
        start_s=start_s,
        dur_s=dur_s,
        track_ids={"sitar", "ektara", "violin", "harp"},
        fps=fps,
    )
    sitar_notes = [n for n in tl.get("notes", []) if n.get("track_id") == "sitar"]
    if sitar_notes:
        return tl
    synth_notes = []
    for n in tl.get("notes", []):
        if n.get("track_id") in {"violin", "harp"}:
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
    """Build Season 1 — I. Grishmo (Kalboishakhi Gale & Storm-Whipped Palms) scene."""
    pal = shodoritu_common.get_season_palette(
        SEASON_KEY,
        start_s=start_s,
        dur_s=dur_s,
        sky_horizon_color=(0.86, 0.27, 0.045),
        sky_zenith_color=(0.02, 0.02, 0.10),
        sky_strength=1.18,
        sun_color=(1.00, 0.58, 0.20),
        sun_energy=2.6,
        sun_elevation_deg=15.0,
        sun_azimuth_deg=-58.0,
        fill_color=(0.68, 0.74, 0.96),
        fill_energy=540.0,
        rim_color=(1.00, 0.54, 0.18),
        rim_energy=900.0,
        terracotta_tint=(0.35, 0.095, 0.038),
        water_color=(0.020, 0.045, 0.090),
        water_roughness=0.20,
        water_wave_scale=6.4,
        water_wave_strength=0.58,
        prodip_energy=95.0,
        exposure=-0.34,
        camera_target=(-0.15, 0.95, 1.24),
        camera_orbit_az_deg=(-5.0, 4.0),
        camera_dist=11.0,
        camera_z=(3.16, 3.36),
        camera_lens_mm=27.0,
    )
    rig = shodoritu_common.build_bengal_pavilion_base(pal, fps=fps, samples=samples)
    _setup_norwester_twilight_sky(bpy.context.scene)
    mats = rig["mats"]
    total_frames = int(rig["total_frames"])

    sitar_tl = _build_sitar_active_timeline(start_s, dur_s, fps=fps)
    shodoritu_common.place_sitar(
        (-1.25, -0.15),
        rot_z=16.0,
        scale=1.15,
        timeline=sitar_tl,
        mats=mats,
        include_ektara=False,
    )
    shodoritu_common.build_ektara(
        (0.95, -0.55),
        rot_z=-14.0,
        scale=1.24,
        mats=mats,
    )

    def _grishmo_gale(t_sec: float) -> float:
        return 0.88 + 0.12 * math.sin(t_sec * 4.2)

    build_palm_grove(
        rig["collection"],
        storm_intensity_fn=_grishmo_gale,
        total_frames=total_frames,
        fps=fps,
        start_s=start_s,
    )
    _build_kalboishakhi_storm_fx(rig["collection"], total_frames, fps, start_s)
    return rig


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build & render Shodoritu Season 1: I. Grishmo (Kalboishakhi Palms).")
    parser.add_argument("--start-sec", type=float, default=DEFAULT_START_S)
    parser.add_argument("--duration-sec", type=float, default=DEFAULT_DUR_S)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--stills-only", action="store_true", help="Render diagnostic stills (0.5s, 1.5s, 2.5s) for QA")
    return parser.parse_args(argv)


def main() -> None:
    args = _parse_args()
    rig = build_scene(start_s=args.start_sec, dur_s=args.duration_sec, samples=args.samples)
    if args.stills_only:
        common.render_diagnostic_stills(
            [("05s", 13), ("15s", 36), ("25s", 61)],
            Path("/tmp/diag_shodoritu"),
            "diag_grishmo_forma",
        )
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
