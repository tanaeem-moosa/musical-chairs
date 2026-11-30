"""The Micro-Valve Brass & Woodwind Consort (Clarinet, French Horn, Slide Trombone) — Blender 4.2 EEVEE Next."""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh
import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from blender_gallery import common  # noqa: E402

SCORE_PATH = REPO_ROOT / "scores" / "showcase_3d" / "06_winds_brass_53edo.json"
WAV_PATH = REPO_ROOT / "output" / "showcase_3d" / "06_winds_brass_53edo.wav"
OUT_DIR = REPO_ROOT / "output" / "showcase_3d"
BLEND_PATH = OUT_DIR / "06_winds_brass_53edo.blend"
WEBM_PATH = OUT_DIR / "06_winds_brass_53edo.webm"
TMP_FRAMES_DIR = Path("/tmp/frames_winds_brass_53edo")

PEDESTAL_Z = 0.09
CLARINET_STEP_MIN = -26
CLARINET_STEP_MAX = 60
HORN_STEP_MIN = -44
HORN_STEP_MAX = 22
TROMBONE_STEP_MIN = -53
TROMBONE_STEP_MAX = 0


# ---------------------------------------------------------------------------
# Local Translucent Acoustic Materials (never mutates shared mats dict)
# ---------------------------------------------------------------------------

def _get_or_create_translucent_emission_mat(
    name: str,
    emission_mult: float,
    use_uv_grad: bool = False,
) -> bpy.types.Material:
    """Create a BLENDED additive-transparent emission shader driven by Object Info Color & Alpha."""
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    add = nodes.new("ShaderNodeAddShader")
    transp = nodes.new("ShaderNodeBsdfTransparent")
    emit = nodes.new("ShaderNodeEmission")
    obj_info = nodes.new("ShaderNodeObjectInfo")

    str_mul = nodes.new("ShaderNodeMath")
    str_mul.operation = "MULTIPLY"
    str_mul.inputs[1].default_value = emission_mult

    if use_uv_grad:
        uv_node = nodes.new("ShaderNodeUVMap")
        uv_node.uv_map = "ThroatGrad"
        sep = nodes.new("ShaderNodeSeparateXYZ")
        grad_mul = nodes.new("ShaderNodeMath")
        grad_mul.operation = "MULTIPLY"
        links.new(uv_node.outputs["UV"], sep.inputs["Vector"])
        links.new(obj_info.outputs["Alpha"], grad_mul.inputs[0])
        links.new(sep.outputs["X"], grad_mul.inputs[1])
        links.new(grad_mul.outputs["Value"], str_mul.inputs[0])
    else:
        links.new(obj_info.outputs["Alpha"], str_mul.inputs[0])

    links.new(obj_info.outputs["Color"], emit.inputs["Color"])
    links.new(str_mul.outputs["Value"], emit.inputs["Strength"])

    links.new(transp.outputs["BSDF"], add.inputs[0])
    links.new(emit.outputs["Emission"], add.inputs[1])
    links.new(add.outputs["Shader"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------

def _make_mesh_obj(
    col: bpy.types.Collection,
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    smooth: bool = True,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    for mat in mats:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _new_empty(
    col: bpy.types.Collection,
    name: str,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rotation_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.05
    obj.location = location
    obj.rotation_euler = rotation_euler
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _add_bevel(obj: bpy.types.Object, width: float = 0.002, segments: int = 2) -> None:
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = width
    bev.segments = segments
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(32.0)


def _loft_rings(
    bm: bmesh.types.BMesh,
    rings: list[list[bmesh.types.BMVert]],
    cap_start: bool = True,
    cap_end: bool = True,
    mat_idx: int = 0,
) -> None:
    n_seg = len(rings[0])
    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.material_index = mat_idx
    if cap_start:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f0.material_index = mat_idx
    if cap_end:
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mat_idx


def _add_tube_along_points(
    bm: bmesh.types.BMesh,
    pts: list[Vector],
    radii: list[float],
    n_sides: int = 16,
    cap_start: bool = True,
    cap_end: bool = True,
    mat_idx: int = 0,
    closed: bool = False,
) -> None:
    rings: list[list[bmesh.types.BMVert]] = []
    prev_n = Vector((1.0, 0.0, 0.0))
    n_pts = len(pts)
    for i, p in enumerate(pts):
        if closed:
            tangent = (pts[(i + 1) % n_pts] - pts[(i - 1) % n_pts]).normalized()
        elif i == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[i + 1] - pts[i - 1]).normalized()

        if abs(tangent.dot(prev_n)) > 0.96:
            alt = Vector((0.0, 1.0, 0.0)) if abs(tangent.y) < 0.9 else Vector((0.0, 0.0, 1.0))
            n_vec = tangent.cross(alt).normalized()
        else:
            n_vec = (prev_n - tangent * prev_n.dot(tangent)).normalized()
        b_vec = tangent.cross(n_vec).normalized()
        prev_n = n_vec

        r = radii[i]
        ring = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            offset = (n_vec * math.cos(ang) + b_vec * math.sin(ang)) * r
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    if closed:
        rings.append(rings[0])
        _loft_rings(bm, rings, cap_start=False, cap_end=False, mat_idx=mat_idx)
    else:
        _loft_rings(bm, rings, cap_start=cap_start, cap_end=cap_end, mat_idx=mat_idx)


def _add_cylinder_between(
    bm: bmesh.types.BMesh,
    p0: Vector,
    p1: Vector,
    r0: float,
    r1: float,
    n_sides: int = 16,
    mat_idx: int = 0,
) -> None:
    _add_tube_along_points(bm, [p0, p1], [r0, r1], n_sides=n_sides, mat_idx=mat_idx)


def _bell_flare_radius(t: float, r_throat: float, r_rim: float) -> float:
    flare = (math.exp(3.4 * t) - 1.0) / (math.exp(3.4) - 1.0)
    return r_throat + (r_rim - r_throat) * flare


def _add_hollow_rim_bead(
    bm: bmesh.types.BMesh,
    center: Vector,
    axis_dir: Vector,
    radius: float,
    tube_r: float = 0.0028,
    n_seg: int = 32,
    mat_idx: int = 1,
) -> None:
    """Add an open hollow rolled trim ring around a bell mouth (never capping the bell)."""
    axis = axis_dir.normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(axis.x) < 0.9 else Vector((0.0, 1.0, 0.0))
    u_vec = axis.cross(ref).normalized()
    v_vec = axis.cross(u_vec).normalized()
    pts = [
        center + (u_vec * math.cos(2.0 * math.pi * k / n_seg) + v_vec * math.sin(2.0 * math.pi * k / n_seg)) * radius
        for k in range(n_seg)
    ]
    _add_tube_along_points(bm, pts, [tube_r] * n_seg, n_sides=10, mat_idx=mat_idx, closed=True)


def _add_flared_bell(
    bm: bmesh.types.BMesh,
    center_base: Vector,
    axis_dir: Vector,
    length: float,
    r_throat: float,
    r_rim: float,
    n_len: int = 16,
    n_sides: int = 28,
    mat_idx: int = 0,
    wall_thick: float = 0.0022,
) -> None:
    """Build a hollow flared brass/woodwind bell with rolled outer rim."""
    axis = axis_dir.normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(axis.x) < 0.9 else Vector((0.0, 1.0, 0.0))
    u_vec = axis.cross(ref).normalized()
    v_vec = axis.cross(u_vec).normalized()

    outer_rings: list[list[bmesh.types.BMVert]] = []
    inner_rings: list[list[bmesh.types.BMVert]] = []
    for i in range(n_len + 1):
        t = i / float(n_len)
        r_out = _bell_flare_radius(t, r_throat, r_rim)
        r_in = max(0.002, r_out - wall_thick * (1.0 + 0.6 * t))
        c = center_base + axis * (t * length)
        ro = []
        ri = []
        for k in range(n_sides):
            ang = 2.0 * math.pi * k / n_sides
            dir_r = u_vec * math.cos(ang) + v_vec * math.sin(ang)
            ro.append(bm.verts.new(c + dir_r * r_out))
            ri.append(bm.verts.new(c + dir_r * r_in))
        outer_rings.append(ro)
        inner_rings.append(ri)

    _loft_rings(bm, outer_rings, cap_start=False, cap_end=False, mat_idx=mat_idx)
    _loft_rings(bm, [outer_rings[-1], inner_rings[-1]], cap_start=False, cap_end=False, mat_idx=mat_idx)
    _loft_rings(bm, list(reversed(inner_rings)), cap_start=False, cap_end=False, mat_idx=mat_idx)


def _build_floor_stand_base(
    bm: bmesh.types.BMesh,
    radius: float = 0.145,
) -> None:
    """Add a sleek GlossEbony + BrushedGold floor disk grounded flush at local z=0 (world z=0.09)."""
    _add_cylinder_between(bm, Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.018)), radius, radius * 0.90, n_sides=36, mat_idx=0)
    _add_cylinder_between(bm, Vector((0.0, 0.0, 0.018)), Vector((0.0, 0.0, 0.025)), radius * 0.91, radius * 0.85, n_sides=36, mat_idx=1)
    _add_cylinder_between(bm, Vector((0.0, 0.0, 0.025)), Vector((0.0, 0.0, 0.036)), radius * 0.34, radius * 0.24, n_sides=24, mat_idx=0)


def _assign_uv_grad(bm: bmesh.types.BMesh, ring_u_values: list[float], rings: list[list[bmesh.types.BMVert]]) -> None:
    """Store axial fade factor in UV layer 'ThroatGrad' (U coordinate) for seamless edge falloff."""
    uv_layer = bm.loops.layers.uv.new("ThroatGrad")
    vert_u: dict[bmesh.types.BMVert, float] = {}
    for u_val, ring in zip(ring_u_values, rings):
        for v in ring:
            vert_u[v] = u_val
    for f in bm.faces:
        for loop in f.loops:
            loop[uv_layer].uv = (vert_u.get(loop.vert, 0.0), 0.5)


def _add_bell_acoustic_fx(
    col: bpy.types.Collection,
    prefix: str,
    parent: bpy.types.Object,
    bell_base: Vector,
    bell_dir: Vector,
    bell_len: float,
    r_throat: float,
    r_rim: float,
    throat_mat: bpy.types.Material,
    ripple_mat: bpy.types.Material,
    n_ripples: int = 3,
) -> dict[str, Any]:
    """Build recessed internal bell throat glow core + inner wall wash + 3 delicate breath ripple rings."""
    axis = bell_dir.normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(axis.x) < 0.9 else Vector((0.0, 1.0, 0.0))
    u_vec = axis.cross(ref).normalized()
    v_vec = axis.cross(u_vec).normalized()

    # 1) Recessed tapered/ovoid acoustic glow core deep inside the bell throat (t = 0.05 .. 0.36)
    bm_core = bmesh.new()
    core_rings: list[list[bmesh.types.BMVert]] = []
    core_u: list[float] = []
    n_c_len = 10
    n_c_seg = 20
    for i in range(n_c_len + 1):
        s = i / float(n_c_len)
        t = 0.05 + 0.31 * s
        env = math.sin(math.pi * s) ** 0.78
        r_here = max(0.0010, _bell_flare_radius(t, r_throat, r_rim) * 0.46 * env)
        c = bell_base + axis * (t * bell_len)
        ring = []
        for k in range(n_c_seg):
            ang = 2.0 * math.pi * k / n_c_seg
            ring.append(bm_core.verts.new(c + (u_vec * math.cos(ang) + v_vec * math.sin(ang)) * r_here))
        core_rings.append(ring)
        core_u.append(1.0 - 0.55 * s)
    _loft_rings(bm_core, core_rings, cap_start=True, cap_end=True, mat_idx=0)
    _assign_uv_grad(bm_core, core_u, core_rings)
    bmesh.ops.recalc_face_normals(bm_core, faces=bm_core.faces)
    throat_core = _make_mesh_obj(col, f"{prefix}BellThroatGlowCore", bm_core, [throat_mat], smooth=True)
    throat_core.parent = parent
    throat_core.color = (1.0, 0.7, 0.3, 0.0)

    # 2) Seamless UV-faded inner bell wall acoustic wash deep inside the flare (t = 0.06 .. 0.76)
    bm_mist = bmesh.new()
    mist_rings: list[list[bmesh.types.BMVert]] = []
    mist_u: list[float] = []
    for i in range(12):
        s = i / 11.0
        t = 0.06 + 0.70 * s
        r_wall = max(0.004, _bell_flare_radius(t, r_throat, r_rim) - 0.0038)
        c = bell_base + axis * (t * bell_len)
        ring = []
        for k in range(28):
            ang = 2.0 * math.pi * k / 28
            ring.append(bm_mist.verts.new(c + (u_vec * math.cos(ang) + v_vec * math.sin(ang)) * r_wall))
        mist_rings.append(ring)
        mist_u.append((1.0 - s) ** 1.8)
    _loft_rings(bm_mist, mist_rings, cap_start=False, cap_end=False, mat_idx=0)
    _assign_uv_grad(bm_mist, mist_u, mist_rings)
    bmesh.ops.recalc_face_normals(bm_mist, faces=bm_mist.faces)
    throat_mist = _make_mesh_obj(col, f"{prefix}BellThroatInnerWash", bm_mist, [throat_mat], smooth=True)
    throat_mist.parent = parent
    throat_mist.color = (1.0, 0.7, 0.3, 0.0)

    # 3) Delicate ultra-thin (~1.6mm tube radius) propagating breath ripple pool anchored inside bell mouth
    mouth_pos = bell_base + axis * (bell_len * 0.84)
    rot_quat = axis.to_track_quat("Z", "Y")
    ripple_origin = _new_empty(
        col,
        f"{prefix}BreathRippleOrigin",
        location=tuple(mouth_pos),
        rotation_euler=tuple(rot_quat.to_euler()),
        parent=parent,
    )

    ripples: list[bpy.types.Object] = []
    ring_rad = r_rim * 0.80
    tube_rad = 0.0016  # 1.6 mm ultra-thin acoustic ripple filament
    n_seg_r = 40
    for r_i in range(n_ripples):
        bm_r = bmesh.new()
        pts_r = [
            Vector((ring_rad * math.cos(2.0 * math.pi * k / n_seg_r), ring_rad * math.sin(2.0 * math.pi * k / n_seg_r), 0.0))
            for k in range(n_seg_r)
        ]
        _add_tube_along_points(bm_r, pts_r, [tube_rad] * n_seg_r, n_sides=12, mat_idx=0, closed=True)
        bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
        r_obj = _make_mesh_obj(col, f"{prefix}BreathRipple_{r_i}", bm_r, [ripple_mat], smooth=True)
        r_obj.parent = ripple_origin
        r_obj.location = (0.0, 0.0, 0.0)
        r_obj.scale = (0.0, 0.0, 0.0)
        r_obj.color = (1.0, 1.0, 1.0, 0.0)
        ripples.append(r_obj)

    return {
        "throat_core": throat_core,
        "throat_mist": throat_mist,
        "ripples": ripples,
    }


# ---------------------------------------------------------------------------
# 1) Left Instrument: 53-Key Clarinet
# ---------------------------------------------------------------------------

def _build_clarinet_assembly(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    throat_mat: bpy.types.Material,
    ripple_mat: bpy.types.Material,
) -> dict[str, Any]:
    """Build 53-Key Clarinet tilted ~16 deg on offset rear stand so bell clears post + crisp silver keywork."""
    root = _new_empty(
        col,
        "ClarinetStandRoot",
        location=(-0.56, -0.04, PEDESTAL_Z),
        rotation_euler=(0.0, 0.0, math.radians(18.0)),
    )

    # Side-offset rear stand post (x=-0.115, y=+0.045) so open dark air frames the bell & ripples from all front angles
    bm_st = bmesh.new()
    _build_floor_stand_base(bm_st, radius=0.145)
    _add_tube_along_points(
        bm_st,
        [
            Vector((-0.072, 0.020, 0.024)),
            Vector((-0.112, 0.036, 0.140)),
            Vector((-0.115, 0.045, 0.413)),
            Vector((-0.115, 0.055, 0.683)),
        ],
        [0.0115, 0.010, 0.009, 0.0085],
        n_sides=14,
        mat_idx=1,
    )

    # Lower offset cradle reaching sideways & forward to support clarinet just above bell collar (z_cl=0.17)
    _add_tube_along_points(
        bm_st,
        [
            Vector((-0.115, 0.045, 0.413)),
            Vector((-0.045, 0.005, 0.413)),
            Vector((0.0, -0.015, 0.413)),
            Vector((0.026, -0.034, 0.426)),
        ],
        [0.0078, 0.0072, 0.0070, 0.0060],
        n_sides=10,
        mat_idx=1,
    )
    _add_cylinder_between(bm_st, Vector((0.0, -0.015, 0.413)), Vector((-0.026, -0.034, 0.426)), 0.0070, 0.0060, n_sides=10, mat_idx=1)

    # Upper offset cradle supporting upper joint (z_cl=0.45)
    _add_tube_along_points(
        bm_st,
        [
            Vector((-0.115, 0.055, 0.683)),
            Vector((-0.045, 0.060, 0.683)),
            Vector((0.0, 0.062, 0.683)),
            Vector((0.024, 0.038, 0.695)),
        ],
        [0.0074, 0.0070, 0.0068, 0.0058],
        n_sides=10,
        mat_idx=1,
    )
    _add_cylinder_between(bm_st, Vector((0.0, 0.062, 0.683)), Vector((-0.024, 0.038, 0.695)), 0.0068, 0.0058, n_sides=10, mat_idx=1)
    st_obj = _make_mesh_obj(col, "ClarinetFloorStand", bm_st, [mats["GlossEbony"], mats["BrushedGold"]], smooth=True)
    _add_bevel(st_obj, width=0.0015, segments=2)
    st_obj.parent = root

    # Tilted -16 deg around X so bell hangs forward (-Y) completely clear of rear post & keys face elevated camera
    body_pivot = _new_empty(
        col,
        "ClarinetBodyPivot",
        location=(0.0, -0.062, 0.25),
        rotation_euler=(math.radians(-16.0), 0.0, 0.0),
        parent=root,
    )

    bm_cl = bmesh.new()
    bell_base = Vector((0.0, 0.0, 0.16))
    bell_dir = Vector((0.0, 0.0, -1.0))
    bell_len = 0.12
    _add_flared_bell(
        bm_cl,
        center_base=bell_base,
        axis_dir=bell_dir,
        length=bell_len,
        r_throat=0.0185,
        r_rim=0.047,
        n_len=14,
        n_sides=28,
        mat_idx=0,
        wall_thick=0.003,
    )
    # PolishedBrass hollow rolled bell trim ring (keeps bell mouth completely open!)
    _add_hollow_rim_bead(bm_cl, Vector((0.0, 0.0, 0.043)), Vector((0.0, 0.0, -1.0)), radius=0.0468, tube_r=0.0028, n_seg=28, mat_idx=1)

    bore_sections = [
        (0.16, 0.36, 0.0185, 0.0172, 0),
        (0.36, 0.369, 0.0192, 0.0192, 2),
        (0.369, 0.555, 0.0172, 0.0162, 0),
        (0.555, 0.564, 0.0184, 0.0184, 2),
        (0.564, 0.625, 0.0188, 0.0178, 0),
        (0.625, 0.633, 0.0186, 0.0186, 2),
    ]
    for z0, z1, r0, r1, midx in bore_sections:
        _add_cylinder_between(bm_cl, Vector((0.0, 0.0, z0)), Vector((0.0, 0.0, z1)), r0, r1, n_sides=24, mat_idx=midx)

    # Mouthpiece beak
    mp_rings: list[list[bmesh.types.BMVert]] = []
    for k in range(7):
        u = k / 6.0
        z = 0.633 + u * 0.083
        rx = 0.0155 * (1.0 - 0.15 * u)
        ry = 0.0155 * (1.0 - 0.74 * (u ** 1.35))
        ring = []
        for s in range(18):
            ang = 2.0 * math.pi * s / 18
            ring.append(bm_cl.verts.new((rx * math.cos(ang), ry * math.sin(ang), z)))
        mp_rings.append(ring)
    _loft_rings(bm_cl, mp_rings, cap_start=True, cap_end=True, mat_idx=3)

    # IvoryKey Reed + PolishedBrass Ligature
    _add_cylinder_between(bm_cl, Vector((0.0, -0.014, 0.656)), Vector((0.0, -0.006, 0.713)), 0.0085, 0.007, n_sides=8, mat_idx=4)
    _add_cylinder_between(bm_cl, Vector((0.0, 0.0, 0.641)), Vector((0.0, 0.0, 0.666)), 0.0170, 0.0160, n_sides=20, mat_idx=1)

    # Crisp SilverMetal side linkage rods + bridge posts framing the keywork silhouette
    for side_x, z_lo, z_hi in ((-0.0235, 0.18, 0.55), (0.0235, 0.19, 0.54), (-0.0165, 0.365, 0.55), (0.0165, 0.21, 0.36)):
        _add_cylinder_between(
            bm_cl,
            Vector((side_x, -0.0145, z_lo)),
            Vector((side_x, -0.0145, z_hi)),
            0.0026,
            0.0026,
            n_sides=10,
            mat_idx=2,
        )
        for zp in (z_lo + 0.01, 0.5 * (z_lo + z_hi), z_hi - 0.01):
            _add_cylinder_between(
                bm_cl,
                Vector((side_x * 0.62, -0.008, zp)),
                Vector((side_x, -0.0145, zp)),
                0.0020,
                0.0020,
                n_sides=8,
                mat_idx=2,
            )

    bmesh.ops.recalc_face_normals(bm_cl, faces=bm_cl.faces)
    cl_obj = _make_mesh_obj(
        col,
        "ClarinetBody",
        bm_cl,
        [mats["Grenadilla"], mats["PolishedBrass"], mats["SilverMetal"], mats["GlossEbony"], mats["IvoryKey"]],
        smooth=True,
    )
    cl_obj.parent = body_pivot

    # 16 Articulated SilverMetal Key Cups + inner tone-hole glow jewels
    key_cups: list[dict[str, Any]] = []
    n_keys = 16
    for k_i in range(n_keys):
        u = k_i / float(n_keys - 1)
        zk = 0.538 - u * 0.348
        ang_offset = 0.26 * math.sin(k_i * 1.45)
        r_bore = 0.0170 + 0.0014 * u
        hinge_side = -1.0 if (k_i % 2 == 0) else 1.0
        hinge_x = hinge_side * 0.0235
        cup_x = math.sin(ang_offset) * (r_bore + 0.0035)
        cup_y = -math.cos(ang_offset) * (r_bore + 0.0035)

        # Tone-hole jewel flush on bore
        bm_th = bmesh.new()
        _add_cylinder_between(
            bm_th,
            Vector((cup_x, cup_y + 0.0035, zk)),
            Vector((cup_x, cup_y - 0.0012, zk)),
            0.0074,
            0.0070,
            n_sides=14,
            mat_idx=0,
        )
        th_obj = _make_mesh_obj(col, f"ClarinetToneHole_{k_i:02d}", bm_th, [mats["LuminousElement"]], smooth=True)
        th_obj.parent = body_pivot
        th_obj.color = (*common.vivid_53edo_color(k_i * 3), 0.02)

        # Crisp articulated key cup + lever arm
        cup_pivot = _new_empty(
            col,
            f"ClarinetKeyPivot_{k_i:02d}",
            location=(hinge_x, cup_y - 0.0035, zk),
            parent=body_pivot,
        )
        bm_kc = bmesh.new()
        rel_cx = cup_x - hinge_x
        _add_cylinder_between(
            bm_kc,
            Vector((0.0, 0.0, 0.0)),
            Vector((rel_cx, 0.0, 0.0)),
            0.0022,
            0.0022,
            n_sides=8,
            mat_idx=0,
        )
        _add_cylinder_between(
            bm_kc,
            Vector((rel_cx, 0.0022, 0.0)),
            Vector((rel_cx, -0.0042, 0.0)),
            0.0092,
            0.0076,
            n_sides=18,
            mat_idx=0,
        )
        kc_obj = _make_mesh_obj(col, f"ClarinetKeyCup_{k_i:02d}", bm_kc, [mats["SilverMetal"]], smooth=True)
        kc_obj.parent = cup_pivot

        key_cups.append({
            "pivot": cup_pivot,
            "hinge_side": hinge_side,
            "tone_hole": th_obj,
        })

    bell_fx = _add_bell_acoustic_fx(
        col,
        "Clarinet",
        body_pivot,
        bell_base=bell_base,
        bell_dir=bell_dir,
        bell_len=bell_len,
        r_throat=0.0185,
        r_rim=0.047,
        throat_mat=throat_mat,
        ripple_mat=ripple_mat,
        n_ripples=3,
    )

    return {
        "key_cups": key_cups,
        **bell_fx,
    }


# ---------------------------------------------------------------------------
# 2) Center Instrument: 53-Valve French Horn
# ---------------------------------------------------------------------------

def _build_french_horn_assembly(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    throat_mat: bpy.types.Material,
    ripple_mat: bpy.types.Material,
) -> dict[str, Any]:
    """Build 53-Valve French Horn on grounded ebony/brass cradle with crisp rotary valves & bell FX."""
    root = _new_empty(col, "FrenchHornStandRoot", location=(-0.02, 0.16, PEDESTAL_Z))

    bm_st = bmesh.new()
    _build_floor_stand_base(bm_st, radius=0.165)
    _add_cylinder_between(bm_st, Vector((0.0, 0.0, 0.034)), Vector((0.0, 0.02, 0.42)), 0.013, 0.010, n_sides=16, mat_idx=1)
    _add_tube_along_points(
        bm_st,
        [
            Vector((-0.11, -0.02, 0.48)),
            Vector((-0.055, 0.01, 0.435)),
            Vector((0.0, 0.02, 0.42)),
            Vector((0.055, 0.01, 0.435)),
            Vector((0.11, -0.02, 0.48)),
        ],
        [0.008, 0.008, 0.010, 0.008, 0.008],
        n_sides=12,
        mat_idx=1,
    )
    st_obj = _make_mesh_obj(col, "FrenchHornStand", bm_st, [mats["GlossEbony"], mats["BrushedGold"]], smooth=True)
    _add_bevel(st_obj, width=0.0015, segments=2)
    st_obj.parent = root

    horn_base_rot = (math.radians(-6.0), 0.0, math.radians(-14.0))
    horn_pivot = _new_empty(
        col,
        "FrenchHornBodyPivot",
        location=(0.0, 0.0, 0.67),
        rotation_euler=horn_base_rot,
        parent=root,
    )

    bm_hr = bmesh.new()
    loop_r = 0.200
    n_coil = 58
    coil_pts: list[Vector] = []
    coil_rads: list[float] = []
    # Sweep ~1.42 turns counter-clockwise from upper-left (135 deg) around to bottom-right (285 deg = 645 deg)
    for i in range(n_coil):
        u = i / float(n_coil - 1)
        ang = math.radians(135.0) + u * math.radians(510.0)
        rad_here = loop_r * (0.94 + 0.14 * (u ** 2))
        y_off = -0.018 + 0.042 * u
        x = rad_here * math.cos(ang)
        z = rad_here * math.sin(ang)
        coil_pts.append(Vector((x, y_off, z)))
        coil_rads.append(0.0068 + 0.027 * (u ** 2.2))

    # Smooth S-bend tail exiting bottom-right outward & forward toward audience (+X, -Y, -Z)
    tail_start = coil_pts[-1]
    bell_neck = [
        tail_start + Vector((0.055, -0.015, -0.005)),
        tail_start + Vector((0.110, -0.048, -0.028)),
        tail_start + Vector((0.155, -0.088, -0.055)),
    ]
    full_pts = coil_pts + bell_neck
    full_rads = coil_rads + [0.035, 0.0365, 0.038]
    _add_tube_along_points(bm_hr, full_pts, full_rads, n_sides=18, mat_idx=0)

    bell_base = bell_neck[-1]
    bell_dir = Vector((0.52, -0.74, -0.42)).normalized()
    bell_len = 0.21
    _add_flared_bell(
        bm_hr,
        center_base=bell_base - bell_dir * 0.01,
        axis_dir=bell_dir,
        length=bell_len,
        r_throat=0.038,
        r_rim=0.154,
        n_len=16,
        n_sides=34,
        mat_idx=0,
        wall_thick=0.0024,
    )

    # Inner tuning slide crooks & bracing struts
    for k in range(3):
        ang0 = math.radians(-20.0 + k * 75.0)
        ang1 = ang0 + math.radians(52.0)
        crook_pts = []
        crook_rads = []
        for s in range(14):
            t = s / 13.0
            a = ang0 + t * (ang1 - ang0)
            rc = 0.136 + 0.015 * math.sin(math.pi * t)
            crook_pts.append(Vector((rc * math.cos(a), 0.012 * (k - 1), rc * math.sin(a))))
            crook_rads.append(0.0070)
        _add_tube_along_points(bm_hr, crook_pts, crook_rads, n_sides=12, mat_idx=0)
        _add_cylinder_between(bm_hr, crook_pts[2], crook_pts[3], 0.0086, 0.0086, n_sides=12, mat_idx=1)
        for end_pt in (crook_pts[0], crook_pts[-1]):
            ang_e = math.atan2(end_pt.z, end_pt.x)
            outer_pt = Vector((loop_r * 0.98 * math.cos(ang_e), end_pt.y * 0.4, loop_r * 0.98 * math.sin(ang_e)))
            _add_cylinder_between(bm_hr, end_pt, outer_pt, 0.0068, 0.0068, n_sides=10, mat_idx=0)

    # Curved Leadpipe + SilverMetal Mouthpiece on upper-left side
    lp_pts = [
        Vector((-0.14, -0.02, 0.15)),
        Vector((-0.24, -0.05, 0.12)),
        Vector((-0.30, -0.09, 0.06)),
    ]
    _add_tube_along_points(bm_hr, lp_pts, [0.0068, 0.0058, 0.0050], n_sides=12, mat_idx=0)
    _add_cylinder_between(bm_hr, lp_pts[-1], lp_pts[-1] + Vector((-0.025, -0.022, -0.015)), 0.0052, 0.0105, n_sides=14, mat_idx=1)

    # 4 Rotary Valve Casings + manifold tubes
    valve_centers = [
        Vector((-0.078, -0.022, 0.038)),
        Vector((-0.043, -0.022, 0.013)),
        Vector((-0.008, -0.022, -0.012)),
        Vector((0.027, -0.022, -0.037)),
    ]
    _add_cylinder_between(bm_hr, lp_pts[0], valve_centers[0], 0.0066, 0.0066, n_sides=10, mat_idx=0)
    _add_cylinder_between(bm_hr, valve_centers[0], valve_centers[-1], 0.0078, 0.0078, n_sides=12, mat_idx=0)
    _add_cylinder_between(bm_hr, valve_centers[-1], Vector((0.140, 0.0, -0.120)), 0.0068, 0.0068, n_sides=10, mat_idx=0)
    for vc in valve_centers:
        _add_tube_along_points(
            bm_hr,
            [
                vc + Vector((0.0, 0.012, 0.0)),
                vc + Vector((0.028, 0.028, 0.038)),
                vc + Vector((0.048, 0.022, 0.020)),
                vc + Vector((0.012, 0.010, -0.004)),
            ],
            [0.0062, 0.0062, 0.0062, 0.0062],
            n_sides=10,
            mat_idx=0,
        )
        _add_cylinder_between(
            bm_hr,
            vc + Vector((0.0, 0.018, 0.0)),
            vc + Vector((0.0, -0.018, 0.0)),
            0.0165,
            0.0165,
            n_sides=18,
            mat_idx=2,
        )
        _add_cylinder_between(
            bm_hr,
            vc + Vector((0.0, -0.018, 0.0)),
            vc + Vector((0.0, -0.025, 0.0)),
            0.0125,
            0.0095,
            n_sides=16,
            mat_idx=1,
        )

    bmesh.ops.recalc_face_normals(bm_hr, faces=bm_hr.faces)
    hr_obj = _make_mesh_obj(
        col,
        "FrenchHornBody",
        bm_hr,
        [mats["PolishedBrass"], mats["SilverMetal"], mats["BrushedGold"]],
        smooth=True,
    )
    hr_obj.parent = horn_pivot

    # 4 Articulated Rotary Valve Paddles + visible twisting linkage rotor caps
    paddles: list[bpy.types.Object] = []
    rotors: list[bpy.types.Object] = []
    for v_i, vc in enumerate(valve_centers):
        piv = _new_empty(
            col,
            f"HornValvePaddlePivot_{v_i}",
            location=(vc.x - 0.014, vc.y - 0.028, vc.z + 0.032),
            parent=horn_pivot,
        )
        bm_pd = bmesh.new()
        _add_cylinder_between(bm_pd, Vector((0.0, 0.0, 0.0)), Vector((0.012, -0.022, -0.028)), 0.0026, 0.0026, n_sides=8, mat_idx=0)
        _add_cylinder_between(
            bm_pd,
            Vector((0.006, -0.024, -0.030)),
            Vector((0.022, -0.027, -0.033)),
            0.0092,
            0.0082,
            n_sides=16,
            mat_idx=0,
        )
        pd_obj = _make_mesh_obj(col, f"HornValvePaddle_{v_i}", bm_pd, [mats["SilverMetal"]], smooth=True)
        pd_obj.parent = piv
        paddles.append(piv)

        # Rotary stop-arm linkage rotating on valve casing face
        rot_piv = _new_empty(
            col,
            f"HornValveRotorPivot_{v_i}",
            location=(vc.x, vc.y - 0.027, vc.z),
            parent=horn_pivot,
        )
        bm_rt = bmesh.new()
        _add_cylinder_between(bm_rt, Vector((0.0, 0.0, 0.0)), Vector((0.011, -0.003, 0.011)), 0.0024, 0.0024, n_sides=8, mat_idx=0)
        _add_cylinder_between(bm_rt, Vector((0.0, 0.002, 0.0)), Vector((0.0, -0.004, 0.0)), 0.0065, 0.0060, n_sides=12, mat_idx=0)
        rt_obj = _make_mesh_obj(col, f"HornValveRotor_{v_i}", bm_rt, [mats["BrushedGold"]], smooth=True)
        rt_obj.parent = rot_piv
        rotors.append(rot_piv)

    bell_fx = _add_bell_acoustic_fx(
        col,
        "FrenchHorn",
        horn_pivot,
        bell_base=bell_base,
        bell_dir=bell_dir,
        bell_len=bell_len,
        r_throat=0.038,
        r_rim=0.154,
        throat_mat=throat_mat,
        ripple_mat=ripple_mat,
        n_ripples=3,
    )

    return {
        "horn_pivot": horn_pivot,
        "horn_base_rot": horn_base_rot,
        "paddles": paddles,
        "rotors": rotors,
        **bell_fx,
    }


# ---------------------------------------------------------------------------
# 3) Right Instrument: 53-Position Slide Trombone (42 deg Orchestral Diagonal)
# ---------------------------------------------------------------------------

def _build_trombone_assembly(
    col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    throat_mat: bpy.types.Material,
    ripple_mat: bpy.types.Material,
) -> dict[str, Any]:
    """Build 53-Position Slide Trombone at a graceful 42 deg orchestral diagonal on a twin-post cradle."""
    root = _new_empty(
        col,
        "TromboneStandRoot",
        location=(0.53, -0.05, PEDESTAL_Z),
        rotation_euler=(0.0, 0.0, math.radians(-22.0)),
    )

    # Sleek twin-post low brass cradle grounded at z_local=0 (world z=0.09)
    bm_st = bmesh.new()
    _build_floor_stand_base(bm_st, radius=0.155)
    # Rear brace post cradling lower bell gooseneck (x=-0.12, z=0.45)
    _add_cylinder_between(bm_st, Vector((-0.04, 0.0, 0.032)), Vector((-0.12, 0.015, 0.45)), 0.010, 0.008, n_sides=14, mat_idx=1)
    # Front main post cradling slide receiver saddle (x=+0.02, z=0.56)
    _add_cylinder_between(bm_st, Vector((0.02, 0.0, 0.032)), Vector((0.02, 0.0, 0.56)), 0.0115, 0.0085, n_sides=16, mat_idx=1)
    # Structural diagonal cross-strut linking twin posts
    _add_cylinder_between(bm_st, Vector((-0.075, 0.006, 0.22)), Vector((0.02, 0.0, 0.34)), 0.0065, 0.0065, n_sides=10, mat_idx=1)
    # Rear U-yoke + front saddle yoke (GlossEbony pads + BrushedGold brackets)
    _add_tube_along_points(
        bm_st,
        [Vector((-0.12, -0.025, 0.475)), Vector((-0.12, 0.015, 0.45)), Vector((-0.12, 0.048, 0.475))],
        [0.006, 0.0075, 0.006],
        n_sides=10,
        mat_idx=0,
    )
    _add_tube_along_points(
        bm_st,
        [Vector((0.02, -0.032, 0.585)), Vector((0.02, 0.0, 0.558)), Vector((0.02, 0.032, 0.585))],
        [0.0065, 0.008, 0.0065],
        n_sides=10,
        mat_idx=0,
    )
    st_obj = _make_mesh_obj(col, "TromboneFloorStand", bm_st, [mats["GlossEbony"], mats["BrushedGold"]], smooth=True)
    _add_bevel(st_obj, width=0.0015, segments=2)
    st_obj.parent = root

    # SlideAxis: rotated -42 deg around Y so local +X points diagonally UP-RIGHT at 42 deg!
    slide_base_rot_y = math.radians(-42.0)
    slide_axis = _new_empty(
        col,
        "TromboneSlideAxis",
        location=(0.02, 0.0, 0.575),
        rotation_euler=(0.0, slide_base_rot_y, 0.0),
        parent=root,
    )

    # Local coordinates of TromboneSlideAxis:
    # +X = forward-upward along the 42-deg orchestral diagonal (slide extension direction)
    # +Z = perpendicular upward in the broadside profile plane
    # +Y = slightly behind the slide plane (bell gooseneck sits at y=+0.020)
    z_rail = 0.036
    bm_tb = bmesh.new()

    # 1) Twin Inner Chrome Slide Tubes (SilverMetal = slot 1), x = +0.02 .. +0.52
    for sz in (-z_rail, z_rail):
        _add_cylinder_between(bm_tb, Vector((0.02, -0.008, sz)), Vector((0.52, -0.008, sz)), 0.0056, 0.0056, n_sides=14, mat_idx=1)

    # Mouthpiece branch & cup at rear of upper slide tube
    _add_cylinder_between(bm_tb, Vector((0.02, -0.008, z_rail)), Vector((-0.075, -0.012, z_rail + 0.008)), 0.0062, 0.0102, n_sides=14, mat_idx=1)

    # 2) Rear Tuning Slide U-Bow & Counterweight Medallion (arch back to x=-0.22 behind player shoulder)
    rear_pts: list[Vector] = []
    rear_rads: list[float] = []
    for i in range(18):
        t = i / 17.0
        ang = math.pi * t
        px = -0.05 - 0.175 * math.sin(ang)
        pz = -z_rail + (0.145 * t)
        py = 0.020
        rear_pts.append(Vector((px, py, pz)))
        rear_rads.append(0.0074 + 0.0030 * t)
    _add_tube_along_points(bm_tb, rear_pts, rear_rads, n_sides=14, mat_idx=0)
    # Connect lower slide receiver cleanly into rear bow
    _add_cylinder_between(bm_tb, Vector((0.02, -0.008, -z_rail)), rear_pts[0], 0.0076, 0.0074, n_sides=14, mat_idx=0)

    # BrushedGold counterweight medallion on rear bow
    _add_cylinder_between(
        bm_tb,
        Vector((-0.222, 0.016, 0.034)),
        Vector((-0.222, 0.036, 0.034)),
        0.028,
        0.026,
        n_sides=24,
        mat_idx=2,
    )

    # Bell throat ascending smoothly above the slide toward flared bell opening (+X, slightly angled toward camera -Y)
    bell_pts = [
        rear_pts[-1],
        Vector((-0.02, 0.020, 0.112)),
        Vector((0.07, 0.004, 0.115)),
        Vector((0.15, -0.024, 0.110)),
    ]
    _add_tube_along_points(bm_tb, bell_pts, [0.0105, 0.0135, 0.0180, 0.0245], n_sides=18, mat_idx=0)

    bell_base = bell_pts[-1]
    bell_dir = Vector((0.86, -0.46, -0.10)).normalized()
    bell_len = 0.205
    _add_flared_bell(
        bm_tb,
        center_base=bell_base - bell_dir * 0.01,
        axis_dir=bell_dir,
        length=bell_len,
        r_throat=0.0245,
        r_rim=0.114,
        n_len=16,
        n_sides=32,
        mat_idx=0,
        wall_thick=0.0022,
    )
    rim_c = bell_base + bell_dir * (bell_len - 0.011)
    _add_hollow_rim_bead(bm_tb, rim_c, bell_dir, radius=0.1142, tube_r=0.0032, n_seg=32, mat_idx=2)

    # Structural cross-braces
    _add_cylinder_between(bm_tb, Vector((0.025, -0.008, -z_rail)), Vector((0.025, -0.008, z_rail)), 0.0046, 0.0046, n_sides=10, mat_idx=2)
    _add_cylinder_between(bm_tb, Vector((0.03, -0.008, z_rail)), Vector((0.05, 0.018, 0.115)), 0.0044, 0.0044, n_sides=10, mat_idx=2)

    bmesh.ops.recalc_face_normals(bm_tb, faces=bm_tb.faces)
    tb_obj = _make_mesh_obj(
        col,
        "TromboneBellSection",
        bm_tb,
        [mats["PolishedBrass"], mats["SilverMetal"], mats["BrushedGold"]],
        smooth=True,
    )
    tb_obj.parent = slide_axis

    # 3) Gleaming Telescoping Outer U-Slide (translates along local +X of TromboneSlideAxis!)
    # Tubes run x = 0.05 .. 0.44 (+ bow tip at x = 0.485).
    # At pos=1.0 (travel=+0.23m), collars are at x=0.28 while inner tubes reach x=0.52 -> 0.24m clean overlap!
    bm_os = bmesh.new()
    for sz in (-z_rail, z_rail):
        _add_cylinder_between(bm_os, Vector((0.05, -0.008, sz)), Vector((0.44, -0.008, sz)), 0.0080, 0.0078, n_sides=16, mat_idx=0)
        _add_cylinder_between(bm_os, Vector((0.045, -0.008, sz)), Vector((0.082, -0.008, sz)), 0.0094, 0.0094, n_sides=16, mat_idx=1)
    # Cross-brace near collar end
    _add_cylinder_between(bm_os, Vector((0.09, -0.008, -z_rail)), Vector((0.09, -0.008, z_rail)), 0.0050, 0.0050, n_sides=10, mat_idx=1)
    # Outer U-bow connecting the two rails
    u_pts: list[Vector] = []
    u_rads: list[float] = []
    for k in range(15):
        t = k / 14.0
        ang = -math.pi * 0.5 + math.pi * t
        ux = 0.44 + 0.044 * math.cos(ang)
        uz = z_rail * math.sin(ang)
        u_pts.append(Vector((ux, -0.008, uz)))
        u_rads.append(0.0080)
    _add_tube_along_points(bm_os, u_pts, u_rads, n_sides=14, mat_idx=0)
    # Brass spit-valve on bottom of bow
    _add_cylinder_between(bm_os, Vector((0.484, -0.008, -0.008)), Vector((0.480, -0.016, -0.024)), 0.0024, 0.0032, n_sides=8, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm_os, faces=bm_os.faces)
    outer_slide = _make_mesh_obj(
        col,
        "TromboneOuterSlide",
        bm_os,
        [mats["PolishedBrass"], mats["BrushedGold"]],
        smooth=True,
    )
    outer_slide.parent = slide_axis

    bell_fx = _add_bell_acoustic_fx(
        col,
        "Trombone",
        slide_axis,
        bell_base=bell_base,
        bell_dir=bell_dir,
        bell_len=bell_len,
        r_throat=0.0245,
        r_rim=0.114,
        throat_mat=throat_mat,
        ripple_mat=ripple_mat,
        n_ripples=3,
    )

    return {
        "slide_axis": slide_axis,
        "slide_base_rot_y": slide_base_rot_y,
        "outer_slide": outer_slide,
        **bell_fx,
    }


# ---------------------------------------------------------------------------
# Keyframe Animation Helpers
# ---------------------------------------------------------------------------

def _set_curve_interp(obj: bpy.types.Object, data_path: str, index: int = -1, interp: str = "BEZIER") -> None:
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    for fc in ad.action.fcurves:
        if fc.data_path == data_path and (index < 0 or fc.array_index == index):
            for kp in fc.keyframe_points:
                kp.interpolation = interp
                if interp == "BEZIER":
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"


def _animate_bell_throat_glow(
    throat_core: bpy.types.Object,
    throat_mist: bpy.types.Object,
    notes: list[dict[str, Any]],
    fps: int,
    total_frames: int,
    default_rgb: tuple[float, float, float],
) -> None:
    """Smooth BEZIER internal bell throat glow: attack -> sustain -> warm fade per note."""
    throat_core.color = (*default_rgb, 0.0)
    throat_core.keyframe_insert(data_path="color", frame=1)
    throat_mist.color = (*default_rgb, 0.0)
    throat_mist.keyframe_insert(data_path="color", frame=1)

    if not notes:
        return

    sorted_notes = sorted(notes, key=lambda x: x["start_s"])
    last_written_frame = 1
    for i, ev in enumerate(sorted_notes):
        f0 = common.sec_to_frame(ev["start_s"], fps)
        f1 = min(total_frames, common.sec_to_frame(ev["end_s"], fps))
        next_f0 = common.sec_to_frame(sorted_notes[i + 1]["start_s"], fps) if i + 1 < len(sorted_notes) else total_frames + 20
        rgb = common.vivid_53edo_color(ev["step"])

        # Moderate AgX-safe emission alpha so colors stay rich amber/emerald/ruby
        peak_core = min(0.54, 0.34 + 0.18 * ev["vel"])
        peak_mist = peak_core * 0.42

        f_pre = max(last_written_frame + 1, f0 - 2)
        if f_pre < f0 and f0 > last_written_frame + 1:
            throat_core.color = (*rgb, 0.0)
            throat_core.keyframe_insert(data_path="color", frame=f_pre)
            throat_mist.color = (*rgb, 0.0)
            throat_mist.keyframe_insert(data_path="color", frame=f_pre)
            last_written_frame = f_pre

        f_atk = max(last_written_frame + 1, f0)
        f_peak = min(f1, f_atk + 3)
        f_hold = min(f1, next_f0 - 3)
        f_hold = max(f_peak, f_hold)

        throat_core.color = (*rgb, peak_core * 0.45)
        throat_core.keyframe_insert(data_path="color", frame=f_atk)
        throat_mist.color = (*rgb, peak_mist * 0.45)
        throat_mist.keyframe_insert(data_path="color", frame=f_atk)
        last_written_frame = f_atk

        if f_peak > f_atk:
            throat_core.color = (*rgb, peak_core)
            throat_core.keyframe_insert(data_path="color", frame=f_peak)
            throat_mist.color = (*rgb, peak_mist)
            throat_mist.keyframe_insert(data_path="color", frame=f_peak)
            last_written_frame = f_peak

        if f_hold > last_written_frame:
            throat_core.color = (*rgb, peak_core * 0.78)
            throat_core.keyframe_insert(data_path="color", frame=f_hold)
            throat_mist.color = (*rgb, peak_mist * 0.78)
            throat_mist.keyframe_insert(data_path="color", frame=f_hold)
            last_written_frame = f_hold

        # Warm fade after note release if gap allows
        f_fade = min(total_frames, f1 + 6, next_f0 - 2)
        if f_fade > last_written_frame and next_f0 > f1 + 2:
            throat_core.color = (*rgb, 0.0)
            throat_core.keyframe_insert(data_path="color", frame=f_fade)
            throat_mist.color = (*rgb, 0.0)
            throat_mist.keyframe_insert(data_path="color", frame=f_fade)
            last_written_frame = f_fade

    _set_curve_interp(throat_core, "color", -1, "BEZIER")
    _set_curve_interp(throat_mist, "color", -1, "BEZIER")


def _animate_breath_ripples(
    ripples: list[bpy.types.Object],
    notes: list[dict[str, Any]],
    fps: int,
    total_frames: int,
    travel_dist: float,
    default_rgb: tuple[float, float, float],
) -> None:
    """Spawn delicate expanding ripple rings on note onset, fading smoothly to alpha=0 over ~0.68s."""
    pulse_frames = max(12, round(0.70 * fps))
    n_pool = len(ripples)
    pool_const_frames: list[set[int]] = [{1} for _ in range(n_pool)]
    pool_last_end: list[int] = [1 for _ in range(n_pool)]

    for r_obj in ripples:
        r_obj.location = (0.0, 0.0, 0.0)
        r_obj.scale = (0.0, 0.0, 0.0)
        r_obj.color = (*default_rgb, 0.0)
        r_obj.keyframe_insert(data_path="location", index=2, frame=1)
        r_obj.keyframe_insert(data_path="scale", frame=1)
        r_obj.keyframe_insert(data_path="color", frame=1)

    if not notes:
        return

    sorted_notes = sorted(notes, key=lambda x: x["start_s"])
    for ev in sorted_notes:
        f_start = common.sec_to_frame(ev["start_s"], fps)
        if f_start >= total_frames:
            continue

        # Pick least-busy ripple ring from pool
        r_idx = min(range(n_pool), key=lambda idx: pool_last_end[idx])
        r_obj = ripples[r_idx]
        if f_start <= pool_last_end[r_idx] + 1:
            if f_start < pool_last_end[r_idx] - 3:
                continue
            f_start = pool_last_end[r_idx] + 2
            if f_start >= total_frames:
                continue

        rgb = common.vivid_53edo_color(ev["step"])
        peak_alpha = min(0.85, 0.56 + 0.24 * ev["vel"])
        f_peak = min(total_frames, f_start + 2)
        f_end = min(total_frames, f_start + pulse_frames)
        if f_end <= f_peak:
            continue
        f_mid = min(f_end - 1, max(f_peak + 1, f_start + round(0.60 * pulse_frames)))

        # Clamp hidden state right up to spawn frame
        if f_start > 2:
            f_pre = f_start - 1
            r_obj.location[2] = 0.0
            r_obj.scale = (0.0, 0.0, 0.0)
            r_obj.color = (*rgb, 0.0)
            r_obj.keyframe_insert(data_path="location", index=2, frame=f_pre)
            r_obj.keyframe_insert(data_path="scale", frame=f_pre)
            r_obj.keyframe_insert(data_path="color", frame=f_pre)
            pool_const_frames[r_idx].add(f_pre)

        # Spawn inside bell mouth (0.9x)
        r_obj.location[2] = 0.0
        r_obj.scale = (0.90, 0.90, 0.90)
        r_obj.color = (*rgb, peak_alpha * 0.30)
        r_obj.keyframe_insert(data_path="location", index=2, frame=f_start)
        r_obj.keyframe_insert(data_path="scale", frame=f_start)
        r_obj.keyframe_insert(data_path="color", frame=f_start)

        # Peak luminosity shortly after emergence
        u_p = (f_peak - f_start) / float(f_end - f_start)
        sc_p = 0.90 + (1.65 - 0.90) * u_p
        r_obj.location[2] = travel_dist * u_p
        r_obj.scale = (sc_p, sc_p, sc_p)
        r_obj.color = (*rgb, peak_alpha)
        r_obj.keyframe_insert(data_path="location", index=2, frame=f_peak)
        r_obj.keyframe_insert(data_path="scale", frame=f_peak)
        r_obj.keyframe_insert(data_path="color", frame=f_peak)

        # Graceful mid-flight sustain before final dissolve
        if f_mid > f_peak:
            u_m = (f_mid - f_start) / float(f_end - f_start)
            sc_m = 0.90 + (1.65 - 0.90) * u_m
            r_obj.location[2] = travel_dist * u_m
            r_obj.scale = (sc_m, sc_m, sc_m)
            r_obj.color = (*rgb, peak_alpha * 0.62)
            r_obj.keyframe_insert(data_path="location", index=2, frame=f_mid)
            r_obj.keyframe_insert(data_path="scale", frame=f_mid)
            r_obj.keyframe_insert(data_path="color", frame=f_mid)

        # Smooth fade to alpha=0 at 1.65x outward along bell_dir
        r_obj.location[2] = travel_dist
        r_obj.scale = (1.65, 1.65, 1.65)
        r_obj.color = (*rgb, 0.0)
        r_obj.keyframe_insert(data_path="location", index=2, frame=f_end)
        r_obj.keyframe_insert(data_path="scale", frame=f_end)
        r_obj.keyframe_insert(data_path="color", frame=f_end)

        # Hide cleanly immediately after fade-out
        if f_end < total_frames:
            f_hide = f_end + 1
            r_obj.location[2] = 0.0
            r_obj.scale = (0.0, 0.0, 0.0)
            r_obj.color = (*rgb, 0.0)
            r_obj.keyframe_insert(data_path="location", index=2, frame=f_hide)
            r_obj.keyframe_insert(data_path="scale", frame=f_hide)
            r_obj.keyframe_insert(data_path="color", frame=f_hide)
            pool_const_frames[r_idx].add(f_hide)
            pool_last_end[r_idx] = f_hide
        else:
            pool_last_end[r_idx] = f_end

    for r_idx, r_obj in enumerate(ripples):
        _set_curve_interp(r_obj, "location", 2, "BEZIER")
        _set_curve_interp(r_obj, "scale", -1, "BEZIER")
        _set_curve_interp(r_obj, "color", -1, "BEZIER")
        common.set_constant_segment(r_obj, "location", 2, pool_const_frames[r_idx])
        common.set_constant_segment(r_obj, "scale", -1, pool_const_frames[r_idx])
        common.set_constant_segment(r_obj, "color", -1, pool_const_frames[r_idx])


def _animate_clarinet(
    cl_data: dict[str, Any],
    notes: list[dict[str, Any]],
    fps: int,
    total_frames: int,
) -> None:
    """Animate Clarinet SilverMetal key cups lifting smoothly, tone holes glowing, and bell FX."""
    key_cups = cl_data["key_cups"]
    n_keys = len(key_cups)

    for kc in key_cups:
        kc["pivot"].rotation_euler = (0.0, 0.0, 0.0)
        kc["pivot"].keyframe_insert(data_path="rotation_euler", index=1, frame=1)
        kc["tone_hole"].color[3] = 0.02
        kc["tone_hole"].keyframe_insert(data_path="color", frame=1)

    _animate_bell_throat_glow(
        cl_data["throat_core"],
        cl_data["throat_mist"],
        notes,
        fps,
        total_frames,
        default_rgb=(0.14, 0.86, 0.44),
    )
    _animate_breath_ripples(
        cl_data["ripples"],
        notes,
        fps,
        total_frames,
        travel_dist=0.17,
        default_rgb=(0.14, 0.86, 0.44),
    )

    if not notes:
        return

    cup_events: dict[int, list[dict[str, Any]]] = {i: [] for i in range(n_keys)}
    for ev in sorted(notes, key=lambda x: x["start_s"]):
        idx = int(round((ev["step"] - CLARINET_STEP_MIN) / float(CLARINET_STEP_MAX - CLARINET_STEP_MIN) * (n_keys - 1)))
        idx = max(0, min(n_keys - 1, idx))
        cup_events[idx].append(ev)
        cup_events[(idx + 1) % n_keys].append(ev)

    for kc in key_cups:
        piv = kc["pivot"]
        th = kc["tone_hole"]
        side = kc["hinge_side"]
        lift_rad = side * math.radians(34.0)
        evts = cup_events[key_cups.index(kc)]
        const_th: set[int] = {1}

        for i, ev in enumerate(evts):
            f0 = common.sec_to_frame(ev["start_s"], fps)
            f1 = min(total_frames, common.sec_to_frame(ev["end_s"], fps))
            next_f0 = common.sec_to_frame(evts[i + 1]["start_s"], fps) if i + 1 < len(evts) else total_frames + 10
            rgb = common.vivid_53edo_color(ev["step"])
            hold_end = max(f0, min(f1, next_f0 - 3))

            if f0 > 2:
                f_pre = max(2, f0 - 2)
                piv.rotation_euler[1] = 0.0
                piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_pre)
                th.color[3] = 0.02
                th.keyframe_insert(data_path="color", frame=f_pre)
                const_th.add(f_pre)

            piv.rotation_euler[1] = lift_rad
            piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f0)
            piv.keyframe_insert(data_path="rotation_euler", index=1, frame=hold_end)

            th.color = (*rgb, 0.82)
            th.keyframe_insert(data_path="color", frame=f0)
            th.color = (*rgb, 0.70)
            th.keyframe_insert(data_path="color", frame=hold_end)

            if hold_end >= f1 and f1 < total_frames:
                f_rel = min(total_frames, f1 + 3)
                piv.rotation_euler[1] = 0.0
                piv.keyframe_insert(data_path="rotation_euler", index=1, frame=f_rel)
                th.color = (*rgb, 0.02)
                th.keyframe_insert(data_path="color", frame=f_rel)
                const_th.add(f_rel)

        _set_curve_interp(piv, "rotation_euler", 1, "BEZIER")
        _set_curve_interp(th, "color", -1, "BEZIER")
        common.set_constant_segment(th, "color", -1, const_th)


def _animate_french_horn(
    hr_data: dict[str, Any],
    notes: list[dict[str, Any]],
    fps: int,
    total_frames: int,
) -> None:
    """Animate 4 rotary valve paddles + rotor caps, musical breath sway (~2.2 deg), and bell FX."""
    horn_pivot = hr_data["horn_pivot"]
    base_rx, base_ry, base_rz = hr_data["horn_base_rot"]
    paddles = hr_data["paddles"]
    rotors = hr_data["rotors"]

    horn_pivot.rotation_euler = (base_rx, base_ry, base_rz)
    horn_pivot.keyframe_insert(data_path="rotation_euler", frame=1)

    for piv in paddles:
        piv.rotation_euler = (0.0, 0.0, 0.0)
        piv.keyframe_insert(data_path="rotation_euler", index=0, frame=1)
    for rot in rotors:
        rot.rotation_euler = (0.0, 0.0, 0.0)
        rot.keyframe_insert(data_path="rotation_euler", index=1, frame=1)

    _animate_bell_throat_glow(
        hr_data["throat_core"],
        hr_data["throat_mist"],
        notes,
        fps,
        total_frames,
        default_rgb=(0.96, 0.56, 0.12),
    )
    _animate_breath_ripples(
        hr_data["ripples"],
        notes,
        fps,
        total_frames,
        travel_dist=0.23,
        default_rgb=(0.96, 0.56, 0.12),
    )

    if not notes:
        return

    sorted_notes = sorted(notes, key=lambda x: x["start_s"])
    last_sway_f = 1
    for i, ev in enumerate(sorted_notes):
        f0 = common.sec_to_frame(ev["start_s"], fps)
        f1 = min(total_frames, common.sec_to_frame(ev["end_s"], fps))
        next_f0 = common.sec_to_frame(sorted_notes[i + 1]["start_s"], fps) if i + 1 < len(sorted_notes) else total_frames + 15
        hold_end = max(f0, min(f1, next_f0 - 3))

        pc = abs(int(ev["step"])) % 15 + 1
        active_mask = [bool((pc >> b) & 1) for b in range(4)]
        if sum(active_mask) < 2:
            active_mask[0] = True
            active_mask[(pc % 3) + 1] = True

        for v_i, (piv, rot) in enumerate(zip(paddles, rotors)):
            depress = math.radians(30.0) if active_mask[v_i] else 0.0
            twist = math.radians(38.0) if active_mask[v_i] else 0.0
            if f0 > 3:
                f_pre = max(2, f0 - 2)
                piv.rotation_euler[0] = 0.0
                piv.keyframe_insert(data_path="rotation_euler", index=0, frame=f_pre)
                rot.rotation_euler[1] = 0.0
                rot.keyframe_insert(data_path="rotation_euler", index=1, frame=f_pre)
            piv.rotation_euler[0] = depress
            piv.keyframe_insert(data_path="rotation_euler", index=0, frame=f0)
            piv.keyframe_insert(data_path="rotation_euler", index=0, frame=hold_end)
            rot.rotation_euler[1] = twist
            rot.keyframe_insert(data_path="rotation_euler", index=1, frame=f0)
            rot.rotation_euler[1] = twist
            rot.keyframe_insert(data_path="rotation_euler", index=1, frame=hold_end)

            if hold_end >= f1 and f1 < total_frames and next_f0 > f1 + 3:
                f_rel = min(total_frames, f1 + 3)
                piv.rotation_euler[0] = 0.0
                piv.keyframe_insert(data_path="rotation_euler", index=0, frame=f_rel)
                rot.rotation_euler[1] = 0.0
                rot.keyframe_insert(data_path="rotation_euler", index=1, frame=f_rel)

        # Musical breath sway (~2.2 deg pitch/lift on phrase peaks)
        sway_sign = 1.0 if (i % 2 == 0) else -0.6
        f_inhale = max(last_sway_f + 1, f0 - 5)
        if f_inhale < f0 and f0 > last_sway_f + 2:
            horn_pivot.rotation_euler = (base_rx - math.radians(1.0), base_ry, base_rz)
            horn_pivot.keyframe_insert(data_path="rotation_euler", frame=f_inhale)
            last_sway_f = f_inhale

        f_peak = max(last_sway_f + 1, min(hold_end, f0 + round((hold_end - f0) * 0.45)))
        horn_pivot.rotation_euler = (
            base_rx + math.radians(2.2 * ev["vel"]),
            base_ry + math.radians(1.4 * sway_sign),
            base_rz + math.radians(1.2 * sway_sign),
        )
        horn_pivot.keyframe_insert(data_path="rotation_euler", frame=f_peak)
        last_sway_f = f_peak

        if next_f0 > f1 + 5 and f1 + 6 <= total_frames:
            f_settle = max(last_sway_f + 1, min(total_frames, f1 + 6))
            horn_pivot.rotation_euler = (base_rx, base_ry, base_rz)
            horn_pivot.keyframe_insert(data_path="rotation_euler", frame=f_settle)
            last_sway_f = f_settle

    _set_curve_interp(horn_pivot, "rotation_euler", -1, "BEZIER")
    for piv in paddles:
        _set_curve_interp(piv, "rotation_euler", 0, "BEZIER")
    for rot in rotors:
        _set_curve_interp(rot, "rotation_euler", 1, "BEZIER")


def _animate_trombone(
    tb_data: dict[str, Any],
    notes: list[dict[str, Any]],
    fps: int,
    total_frames: int,
) -> None:
    """Animate 42-deg telescoping brass U-slide with smooth BEZIER glides, fanfare lift, and bell FX."""
    slide_axis = tb_data["slide_axis"]
    base_rot_y = tb_data["slide_base_rot_y"]
    outer_slide = tb_data["outer_slide"]
    max_travel_m = 0.23  # local +X displacement along 42-deg diagonal at position=1.0

    slide_axis.rotation_euler = (0.0, base_rot_y, 0.0)
    slide_axis.keyframe_insert(data_path="rotation_euler", index=1, frame=1)
    outer_slide.location = (0.0, 0.0, 0.0)
    outer_slide.keyframe_insert(data_path="location", index=0, frame=1)

    _animate_bell_throat_glow(
        tb_data["throat_core"],
        tb_data["throat_mist"],
        notes,
        fps,
        total_frames,
        default_rgb=(0.95, 0.16, 0.22),
    )
    _animate_breath_ripples(
        tb_data["ripples"],
        notes,
        fps,
        total_frames,
        travel_dist=0.23,
        default_rgb=(0.95, 0.16, 0.22),
    )

    if not notes:
        return

    sorted_notes = sorted(notes, key=lambda x: x["start_s"])
    last_slide_f = 1
    last_lift_f = 1
    for i, ev in enumerate(sorted_notes):
        f0 = common.sec_to_frame(ev["start_s"], fps)
        f1 = min(total_frames, common.sec_to_frame(ev["end_s"], fps))
        next_f0 = common.sec_to_frame(sorted_notes[i + 1]["start_s"], fps) if i + 1 < len(sorted_notes) else total_frames + 15
        hold_end = max(f0, min(f1, next_f0 - 4))

        pos = max(0.0, min(1.0, (TROMBONE_STEP_MAX - ev["step"]) / float(TROMBONE_STEP_MAX - TROMBONE_STEP_MIN)))
        target_x = pos * max_travel_m

        if i == 0 and f0 > 7:
            f_ready = max(2, f0 - 7)
            outer_slide.location[0] = 0.0
            outer_slide.keyframe_insert(data_path="location", index=0, frame=f_ready)
            last_slide_f = f_ready

        f_arrive = max(last_slide_f + 1, f0)
        outer_slide.location[0] = target_x
        outer_slide.keyframe_insert(data_path="location", index=0, frame=f_arrive)
        last_slide_f = f_arrive

        if hold_end > last_slide_f:
            outer_slide.location[0] = target_x
            outer_slide.keyframe_insert(data_path="location", index=0, frame=hold_end)
            last_slide_f = hold_end

        if i == len(sorted_notes) - 1 and f1 + 8 < total_frames:
            f_park = min(total_frames, f1 + 8)
            outer_slide.location[0] = 0.0
            outer_slide.keyframe_insert(data_path="location", index=0, frame=f_park)
            last_slide_f = f_park

        # Gentle fanfare lift (~3.8 deg upward tilt during accented/sustained brass peaks)
        lift_deg = 2.2 + 2.0 * ev["vel"]
        f_pre_lift = max(last_lift_f + 1, f0 - 4)
        if f_pre_lift < f0 and f0 > last_lift_f + 2:
            slide_axis.rotation_euler[1] = base_rot_y
            slide_axis.keyframe_insert(data_path="rotation_euler", index=1, frame=f_pre_lift)
            last_lift_f = f_pre_lift

        f_lift_peak = max(last_lift_f + 1, min(hold_end, f0 + 4))
        slide_axis.rotation_euler[1] = base_rot_y - math.radians(lift_deg)
        slide_axis.keyframe_insert(data_path="rotation_euler", index=1, frame=f_lift_peak)
        last_lift_f = f_lift_peak

        if hold_end > last_lift_f:
            slide_axis.rotation_euler[1] = base_rot_y - math.radians(lift_deg * 0.75)
            slide_axis.keyframe_insert(data_path="rotation_euler", index=1, frame=hold_end)
            last_lift_f = hold_end

        if next_f0 > f1 + 6 and f1 + 6 <= total_frames:
            f_settle = max(last_lift_f + 1, min(total_frames, f1 + 6))
            slide_axis.rotation_euler[1] = base_rot_y
            slide_axis.keyframe_insert(data_path="rotation_euler", index=1, frame=f_settle)
            last_lift_f = f_settle

    _set_curve_interp(outer_slide, "location", 0, "BEZIER")
    _set_curve_interp(slide_axis, "rotation_euler", 1, "BEZIER")


# ---------------------------------------------------------------------------
# Stage Contract Entrypoint: build_instrument(...)
# ---------------------------------------------------------------------------

def build_instrument(
    mats: dict[str, bpy.types.Material],
    timeline: dict[str, Any],
    *,
    collection_name: str = "WindsBrassConsort",
    anchor_location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    anchor_rotation_z_deg: float = 0.0,
    anchor_scale: float = 1.0,
) -> bpy.types.Object:
    """Build & animate the 53-EDO Woodwind & Brass Consort inside collection_name."""
    consort_col = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(consort_col)

    throat_mat = _get_or_create_translucent_emission_mat(
        f"{collection_name}_BellThroatGlow",
        emission_mult=4.6,
        use_uv_grad=True,
    )
    ripple_mat = _get_or_create_translucent_emission_mat(
        f"{collection_name}_AcousticRipple",
        emission_mult=2.4,
        use_uv_grad=False,
    )

    cl_data = _build_clarinet_assembly(consort_col, mats, throat_mat, ripple_mat)
    hr_data = _build_french_horn_assembly(consort_col, mats, throat_mat, ripple_mat)
    tb_data = _build_trombone_assembly(consort_col, mats, throat_mat, ripple_mat)

    cl_notes: list[dict[str, Any]] = []
    hr_notes: list[dict[str, Any]] = []
    tb_notes: list[dict[str, Any]] = []

    for n in timeline.get("notes", []):
        tid = str(n.get("track_id", "")).lower()
        inst = str(n.get("instrument", "")).lower()
        raw_step = int(n["step"])
        if "clarinet" in tid or "clarinet" in inst or "english_horn" in tid or "english_horn" in inst:
            cl_notes.append({**n, "step": common.fold_step_to_range(raw_step, CLARINET_STEP_MIN, CLARINET_STEP_MAX)})
        elif "french_horn" in tid or "french_horn" in inst or "horn" in tid or "horn" in inst:
            hr_notes.append({**n, "step": common.fold_step_to_range(raw_step, HORN_STEP_MIN, HORN_STEP_MAX)})
        elif "trombone" in tid or "trombone" in inst or "bassoon" in tid or "bassoon" in inst:
            tb_notes.append({**n, "step": common.fold_step_to_range(raw_step, TROMBONE_STEP_MIN, TROMBONE_STEP_MAX)})
        else:
            hr_notes.append({**n, "step": common.fold_step_to_range(raw_step, HORN_STEP_MIN, HORN_STEP_MAX)})

    fps = int(timeline.get("fps", 24))
    total_frames = int(timeline.get("total_frames", 1))
    _animate_clarinet(cl_data, cl_notes, fps, total_frames)
    _animate_french_horn(hr_data, hr_notes, fps, total_frames)
    _animate_trombone(tb_data, tb_notes, fps, total_frames)

    return common.parent_collection_to_anchor(
        consort_col,
        f"{collection_name}_Anchor",
        location=anchor_location,
        rotation_z_deg=anchor_rotation_z_deg,
        scale=anchor_scale,
    )


# ---------------------------------------------------------------------------
# Standalone Showcase Scene
# ---------------------------------------------------------------------------

def _tune_studio_look(scene: bpy.types.Scene, mats: dict[str, bpy.types.Material]) -> None:
    scene.view_settings.exposure = -0.44
    if scene.use_nodes and scene.node_tree:
        for node in scene.node_tree.nodes:
            if node.type == "GLARE":
                node.threshold = 1.15

    light_tweaks = {
        "KeyLight": (540.0, 3.2),
        "FillLight": (340.0, 3.6),
        "RimLight": (600.0, 2.8),
        "TopAccent": (280.0, 3.6),
    }
    for lname, (energy, size) in light_tweaks.items():
        lobj = bpy.data.objects.get(lname)
        if lobj and lobj.data:
            lobj.data.energy = energy
            lobj.data.size = size

    ped_bsdf = mats["PedestalWood"].node_tree.nodes.get("Principled BSDF")
    if ped_bsdf is not None:
        ped_bsdf.inputs["Roughness"].default_value = 0.56
        ped_bsdf.inputs["Specular IOR Level"].default_value = 0.16
        ped_bsdf.inputs["Coat Weight"].default_value = 0.03


def build_scene(taa_samples: int = 16) -> dict[str, Any]:
    scene = common.reset_scene(fps=24, res_x=1920, res_y=1080, taa_samples=taa_samples)
    mats = common.create_studio_materials()
    common.build_concert_stage(mats, pedestal_radius=1.65, pedestal_height=PEDESTAL_Z, light_target_z=0.68)
    _tune_studio_look(scene, mats)

    timeline = common.load_score_timeline(SCORE_PATH, WAV_PATH, fps=24)
    build_instrument(mats, timeline, collection_name="WindsBrassConsort")

    total_frames = int(timeline["total_frames"])
    cam_keyframes = [
        (1, (-0.82, -3.45, 1.32)),
        (max(2, round(total_frames * 0.25)), (-0.86, -3.38, 1.30)),
        (max(3, round(total_frames * 0.65)), (0.76, -3.52, 1.36)),
        (total_frames, (0.38, -3.58, 1.34)),
    ]
    common.setup_orbit_camera(
        target_pos=(0.0, 0.0, 0.66),
        keyframes_cam_loc=cam_keyframes,
        lens_mm=34.0,
        dof_fstop=6.4,
    )
    return timeline


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    stills_only = "--stills-only" in argv
    render_vid = "--render-video" in argv

    taa = 8 if render_vid else 16
    timeline = build_scene(taa_samples=taa)
    common.save_blend(BLEND_PATH)
    print(f"[winds_brass_53edo] Saved blend: {BLEND_PATH}")

    if stills_only:
        frame_specs = [
            ("idle", 1),
            ("clarinet_hook", common.sec_to_frame(2.2, 24)),
            ("slide_mid", common.sec_to_frame(11.2, 24)),
            ("brass_fanfare", common.sec_to_frame(10.5, 24)),
        ]
        rendered = common.render_diagnostic_stills(frame_specs, OUT_DIR, "diag_winds")
        for p in rendered:
            print(f"[winds_brass_53edo] Diagnostic still: {p}")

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
