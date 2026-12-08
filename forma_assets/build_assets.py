"""Reproducible Forma-Pipe builder, linter, renderer, and glTF exporter for Shodoritu assets."""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "out"


def _resolve_forma_cmd() -> list[str]:
    """Locate the fastest available Forma CLI executable."""
    local_bin = Path.home() / ".local/bin/forma"
    if local_bin.exists():
        return [str(local_bin)]
    cloned_mjs = Path("/tmp/forma_src/bin/forma.mjs")
    if cloned_mjs.exists():
        return ["node", str(cloned_mjs)]
    if shutil.which("forma"):
        return ["forma"]
    return ["npx", "-y", "forma-3d"]


def _fmt_pts(pts: list[tuple[float, float]]) -> str:
    return "[" + ", ".join(f"({x:.4f}, {y:.4f})" for x, y in pts) + "]"


def _fmt_pts3(pts: list[tuple[float, float, float]]) -> str:
    return "[" + ", ".join(f"({x:.4f}, {y:.4f}, {z:.4f})" for x, y, z in pts) + "]"


def _fmt_loft(secs: list[tuple[float, list[tuple[float, float]]]]) -> str:
    return "[" + ", ".join(f"({z:.4f}, {_fmt_pts(pts)})" for z, pts in secs) + "]"


def emit_bengal_pavilion() -> str:
    """Generate Forma-Pipe script for the Bengal River-Ghat Mandapa Pavilion."""

    def z_side(y: float) -> float:
        u = (y + 1.94) / (3.12 + 1.94)
        return 4.18 + 0.18 * math.sin(math.pi * max(0.0, min(1.0, u)))

    def z_rear(x: float) -> float:
        u = (x + 4.72) / 9.44
        return 4.18 + 0.56 * (math.sin(math.pi * max(0.0, min(1.0, u))) ** 1.15)

    def z_chala_at(x: float, y: float) -> float:
        return z_rear(x) if abs(y - 3.12) < 0.05 else z_side(y)

    y_side_samples = [-1.94, -1.40, -0.80, -0.20, 0.40, 1.00, 1.60, 2.32, 3.12]
    x_rear_samples = [
        -4.72, -3.92, -3.20, -2.50, -1.80, -1.10, -0.50,
        0.00, 0.50, 1.10, 1.80, 2.50, 3.20, 3.92, 4.72,
    ]
    path3 = (
        [(-4.72, y, z_side(y)) for y in y_side_samples]
        + [(x, 3.12, z_rear(x)) for x in x_rear_samples[1:]]
        + [(4.72, y, z_side(y)) for y in reversed(y_side_samples[:-1])]
    )

    def arch_intrados_pts(
        half_clear: float,
        z_sp: float,
        z_apex: float,
        n_cusp: int,
        scallop_amp: float = 0.095,
        n_seg: int = 44,
    ) -> list[tuple[float, float]]:
        pts = []
        for i in range(n_seg + 1):
            t = i / float(n_seg)
            u = -1.0 + 2.0 * t
            arch_h = 1.0 - abs(u) ** 1.55
            scallop = scallop_amp * abs(math.sin(n_cusp * math.pi * t))
            z = z_sp + (z_apex - z_sp) * arch_h - scallop
            z = max(z_sp + 0.025, z) if (0 < i < n_seg) else z_sp
            pts.append((u * half_clear, z))
        return pts

    def arch_frame_pts(
        half_clear: float,
        z_sp: float,
        z_apex: float,
        n_cusp: int,
        scallop_amp: float = 0.095,
        band_w: float = 0.080,
        n_seg: int = 44,
    ) -> list[tuple[float, float]]:
        pts = arch_intrados_pts(half_clear, z_sp, z_apex, n_cusp, scallop_amp=scallop_amp, n_seg=n_seg)
        for i in range(n_seg, -1, -1):
            t = i / float(n_seg)
            u = -1.0 + 2.0 * t
            arch_h = 1.0 - abs(u) ** 1.48
            z = z_sp + (z_apex - z_sp) * arch_h + band_w
            pts.append((u * (half_clear + band_w * 0.65), z))
        return pts

    mat_carved = 'mat("TerracottaCarved", color=(0.74, 0.34, 0.20), roughness=0.68)'
    mat_trim = 'mat("TerracottaTrim", color=(0.56, 0.23, 0.13), roughness=0.72)'

    lines = [
        "# Bengal River-Ghat Mandapa Pavilion (meters, Z-up -> glTF Y-up)",
        "# Footprint: X in [-5.20, +5.20], Y in [-2.00, +3.50], Z_min = 0.00",
        "# Grand central river portal: X in [-2.55, +2.55] completely open",
        "",
        f'_plinth_proto = revolve([(0.00, 0.00), (0.23, 0.00), (0.23, 0.11), (0.20, 0.14), (0.20, 0.22), (0.175, 0.26), (0.175, 0.34), (0.155, 0.38), (0.00, 0.38)], segs=8) | {mat_trim}',
        f'_flute_proto = loft([(0.38, [((0.158 + 0.009 * cos(16.0 * 2.0 * pi * i / 48.0)) * cos(2.0 * pi * i / 48.0), (0.158 + 0.009 * cos(16.0 * 2.0 * pi * i / 48.0)) * sin(2.0 * pi * i / 48.0)) for i in range(48)]), (2.58, [((0.138 + 0.009 * cos(16.0 * 2.0 * pi * i / 48.0)) * cos(2.0 * pi * i / 48.0), (0.138 + 0.009 * cos(16.0 * 2.0 * pi * i / 48.0)) * sin(2.0 * pi * i / 48.0)) for i in range(48)])], segs=48) | add(revolve([(0.00, 2.56), (0.142, 2.56), (0.152, 2.66), (0.190, 2.77), (0.222, 2.86), (0.210, 2.90), (0.00, 2.90)], segs=24)) | {mat_carved}',
        f'_abacus_proto = box(0.44, 0.44, 0.12, z0=2.90) | {mat_trim}',
        f'_band_proto = revolve([(0.135, 0.0), (0.175, 0.0), (0.184, 0.03), (0.175, 0.06), (0.135, 0.06)], segs=24) | {mat_trim}',
    ]

    col_coords = [
        (-4.72, 3.12), (-2.78, 3.12), (2.78, 3.12), (4.72, 3.12),
        (-4.72, 0.72), (-4.72, -1.68), (4.72, 0.72), (4.72, -1.68),
    ]
    col_pts3 = [(cx, cy, 0.0) for cx, cy in col_coords]
    band_pts3 = [(cx, cy, bz) for cx, cy in col_coords for bz in (0.76, 1.54, 2.34)]

    lines.extend([
        f'col_plinths = inst(_plinth_proto, at={_fmt_pts3(col_pts3)}, group="pavilion/columns")',
        f'col_shafts = inst(_flute_proto, at={_fmt_pts3(col_pts3)}, group="pavilion/columns")',
        f'col_abaci = inst(_abacus_proto, at={_fmt_pts3(col_pts3)}, group="pavilion/columns")',
        f'col_bands = inst(_band_proto, at={_fmt_pts3(band_pts3)}, group="pavilion/columns")',
    ])

    pier_names = []
    for idx, (cx, cy) in enumerate(col_coords):
        zc = z_chala_at(cx, cy) + 0.02
        h_pier = zc - 3.02
        lines.append(
            f'_pier_{idx} = box(0.34, 0.34, {h_pier:.4f}, z0=3.02) | move({cx:.2f}, {cy:.2f}, 0.0) | {mat_carved}'
        )
        pier_names.append(f"_pier_{idx}")

    bays = [
        ("rl", -4.72, 3.12, -2.78, 3.12, 3.02, 3.88, 5, 0.085),
        ("rc", -2.78, 3.12,  2.78, 3.12, 3.02, 4.34, 7, 0.125),
        ("rr",  2.78, 3.12,  4.72, 3.12, 3.02, 3.88, 5, 0.085),
        ("lm", -4.72, 3.12, -4.72, 0.72, 3.02, 3.92, 5, 0.085),
        ("lf", -4.72, 0.72, -4.72,-1.68, 3.02, 3.92, 5, 0.085),
        ("rm",  4.72, 3.12,  4.72, 0.72, 3.02, 3.92, 5, 0.085),
        ("rf",  4.72, 0.72,  4.72,-1.68, 3.02, 3.92, 5, 0.085),
    ]

    bay_names = []
    for name, x0, y0, x1, y1, z_sp, z_apex, n_cusp, sc_amp in bays:
        dx, dy = x1 - x0, y1 - y0
        span = math.hypot(dx, dy)
        mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        ang = math.degrees(math.atan2(dy, dx))
        half_sp = span * 0.5 - 0.16
        half_clear = half_sp - 0.08
        sp_top_pts = []
        for i in range(13):
            u = i / 12.0
            lx = (2.0 * u - 1.0) * half_sp
            px = mx + (dx / span) * lx
            py = my + (dy / span) * lx
            sp_top_pts.append((lx, z_chala_at(px, py) + 0.02))
        intra = arch_intrados_pts(half_clear, z_sp, z_apex, n_cusp, scallop_amp=sc_amp, n_seg=44)
        sp_poly = [(-half_sp, z_sp)] + intra + [(half_sp, z_sp)] + list(reversed(sp_top_pts))
        frame_poly = arch_frame_pts(half_clear, z_sp, z_apex, n_cusp, scallop_amp=sc_amp, band_w=0.080, n_seg=44)

        lines.append(
            f'_sp_{name} = extrude2d({_fmt_pts(sp_poly)}, -0.14, 0.14) | rot(90, 0, {ang:.1f}) | move({mx:.3f}, {my:.3f}, 0.0) | {mat_carved}'
        )
        lines.append(
            f'_fr_{name} = extrude2d({_fmt_pts(frame_poly)}, -0.175, 0.175) | rot(90, 0, {ang:.1f}) | move({mx:.3f}, {my:.3f}, 0.0) | {mat_trim}'
        )
        lines.append(f'_bay_{name} = _sp_{name} | add(_fr_{name})')
        bay_names.append(f"_bay_{name}")

    prof_frieze = [(-0.18, 0.00), (0.18, 0.00), (0.21, -0.12), (-0.21, -0.12)]
    prof_cornice = [(-0.22, -0.12), (0.22, -0.12), (0.35, -0.23), (-0.35, -0.23)]
    prof_roof = [(-0.37, -0.23), (0.37, -0.23), (0.37, -0.28), (0.07, -0.43), (-0.07, -0.43), (-0.37, -0.28)]
    prof_ridge = [(-0.090, -0.43), (0.090, -0.43), (0.065, -0.52), (-0.065, -0.52)]

    lines.append(f'_chala_frieze = sweep({_fmt_pts(prof_frieze)}, {_fmt_pts3(path3)}, closed=false) | {mat_carved}')
    entab_parts = ["_chala_frieze"] + pier_names + bay_names
    lines.append(
        "pavilion_entablature = "
        + " | ".join([entab_parts[0]] + [f"add({p})" for p in entab_parts[1:]])
        + ' | smooth(angle=35) | group("pavilion/arches")'
    )
    lines.append(f'chala_cornice = sweep({_fmt_pts(prof_cornice)}, {_fmt_pts3(path3)}, closed=false) | {mat_trim} | group("pavilion/roof")')
    lines.append(f'chala_roof = sweep({_fmt_pts(prof_roof)}, {_fmt_pts3(path3)}, closed=false) | {mat_carved} | group("pavilion/roof")')
    lines.append(f'chala_ridge = sweep({_fmt_pts(prof_ridge)}, {_fmt_pts3(path3)}, closed=false) | {mat_trim} | group("pavilion/roof")')

    dentil_pts = []
    for i in range(13):
        y = -1.64 + i * 0.36
        zc = z_chala_at(-4.72, y) + 0.055
        for sx in (-1, 1):
            dentil_pts.append((sx * 4.72 - sx * 0.24, y, zc))
            dentil_pts.append((sx * 4.72 + sx * 0.24, y, zc))
    for i in range(25):
        x = -4.32 + i * (8.64 / 24.0)
        zc = z_chala_at(x, 3.12) + 0.055
        dentil_pts.append((x, 3.12 - 0.24, zc))
        dentil_pts.append((x, 3.12 + 0.24, zc))

    lines.append(f'_dentil_proto = box(0.06, 0.06, 0.065, z0=0.0) | {mat_trim}')
    lines.append(f'chala_dentils = inst(_dentil_proto, at={_fmt_pts3(dentil_pts)}, group="pavilion/roof")')

    lines.append(f'_finial_proto = revolve([(0.00, 0.00), (0.055, 0.00), (0.075, 0.04), (0.045, 0.08), (0.095, 0.15), (0.080, 0.22), (0.035, 0.27), (0.042, 0.31), (0.012, 0.39), (0.00, 0.43)], segs=20) | {mat_trim}')
    finial_locs = [
        (-4.72, -1.86, z_chala_at(-4.72, -1.86) + 0.52),
        (-4.72,  3.12, z_chala_at(-4.72,  3.12) + 0.52),
        ( 0.00,  3.12, z_chala_at( 0.00,  3.12) + 0.52),
        ( 4.72,  3.12, z_chala_at( 4.72,  3.12) + 0.52),
        ( 4.72, -1.86, z_chala_at( 4.72, -1.86) + 0.52),
    ]
    lines.append(f'chala_finials = inst(_finial_proto, at={_fmt_pts3(finial_locs)}, group="pavilion/roof")')
    return "\n".join(lines) + "\n"


def emit_pierced_lantern() -> str:
    """Generate Forma-Pipe script for the carved Bengali pierced lantern."""
    return """# Carved Bengali Pierced Terracotta & Brass Lantern (~0.48 m tall, base at Z=0.0)
# Materials: TerracottaCarved (body/cap), BrassTrim (rings/finial), LanternCore (inner glowing core)

_base = revolve([
  (0.000, 0.000), (0.118, 0.000), (0.118, 0.025),
  (0.102, 0.042), (0.102, 0.062), (0.088, 0.080),
  (0.095, 0.104), (0.000, 0.104)
], segs=8)

_drum_raw = pipe(0.096, 0.074, 0.240, segs=8, z0=0.100)

def mk_arch_cut(deg) = extrude2d([
  (-0.024, 0.122), (0.024, 0.122), (0.024, 0.245),
  (0.016, 0.282), (0.000, 0.308), (-0.016, 0.282), (-0.024, 0.245)
], 0.045, 0.130) | rot(90, 0, 0) | rot(0, 0, deg)

_cuts = mk_arch_cut(22.5) | add(mk_arch_cut(67.5)) | add(mk_arch_cut(112.5)) | add(mk_arch_cut(157.5)) | add(mk_arch_cut(202.5)) | add(mk_arch_cut(247.5)) | add(mk_arch_cut(292.5)) | add(mk_arch_cut(337.5))

_drum = _drum_raw | cut(_cuts)

_lotus_cap = revolve([
  (0.000, 0.336), (0.104, 0.336), (0.128, 0.355), (0.124, 0.370),
  (0.095, 0.388), (0.068, 0.410), (0.048, 0.430), (0.000, 0.430)
], segs=8)

lantern_body = _base | add(_drum) | add(_lotus_cap) | mat("TerracottaCarved", color=(0.72, 0.32, 0.18), roughness=0.68) | smooth(angle=35)

lantern_brass_low = pipe(0.104, 0.096, 0.016, segs=8, z0=0.100) | mat("BrassTrim", color=(0.86, 0.66, 0.24), metallic=0.88, roughness=0.26) | smooth(angle=35)
lantern_brass_high = pipe(0.104, 0.096, 0.016, segs=8, z0=0.320) | mat("BrassTrim", color=(0.86, 0.66, 0.24), metallic=0.88, roughness=0.26) | smooth(angle=35)
lantern_finial = revolve([
  (0.000, 0.430), (0.042, 0.430), (0.045, 0.440),
  (0.024, 0.450), (0.032, 0.460), (0.010, 0.472), (0.000, 0.482)
], segs=16) | mat("BrassTrim", color=(0.86, 0.66, 0.24), metallic=0.88, roughness=0.26) | smooth(angle=35)

lantern_core = revolve([
  (0.000, 0.104), (0.046, 0.104), (0.056, 0.145), (0.058, 0.215),
  (0.048, 0.285), (0.030, 0.320), (0.000, 0.320)
], segs=20) | mat("LanternCore", color=(1.0, 0.78, 0.34), emissive=(1.0, 0.74, 0.28), emissive_strength=2.5, roughness=0.25) | smooth(angle=35)
"""


def emit_bhatiali_boat() -> str:
    """Generate Forma-Pipe script for the traditional Bengali wooden Bhatiali Nouka."""

    def hull_params(s: float) -> tuple[float, float, float]:
        a = abs(s)
        kz = -0.15 + 0.72 * (a ** 2.35)
        sz = 0.26 + 0.46 * (a ** 2.55)
        hb = max(0.028, 0.47 * (math.cos(0.48 * math.pi * s) ** 0.72))
        return kz, sz, hb

    def hull_section(kz: float, sz: float, hb: float, inset: float = 0.0, top_extra: float = 0.0) -> list[tuple[float, float]]:
        hb_i = max(0.012, hb - inset)
        kz_i = kz + inset * 1.15
        sz_i = sz + top_extra
        pts = []
        for k in range(11):
            ang = math.pi * k / 10.0
            wy = hb_i * math.cos(ang)
            wz = sz_i - (sz_i - kz_i) * (math.sin(ang) ** 0.85)
            pts.append((-wz, wy))
        return pts

    outer_sections = []
    for i in range(19):
        s = -1.0 + 2.0 * i / 18.0
        wx = 1.95 * s
        kz, sz, hb = hull_params(s)
        outer_sections.append((wx, hull_section(kz, sz, hb)))

    inner_sections = []
    for i in range(15):
        s = -0.84 + 1.68 * i / 14.0
        wx = 1.95 * s
        kz, sz, hb = hull_params(s)
        inner_sections.append((wx, hull_section(kz, sz, hb, inset=0.036, top_extra=0.14)))

    # Use strictly identical color/roughness per material name so glTF exports clean single material slots!
    mat_wood = 'mat("NoukaWood", color=(0.36, 0.16, 0.06), roughness=0.48)'
    mat_chhoi = 'mat("BambooChhoi", color=(0.64, 0.48, 0.22), roughness=0.68)'
    mat_brass = 'mat("BrassTrim", color=(0.86, 0.66, 0.24), metallic=0.88, roughness=0.25)'

    lines = [
        "# Traditional Bengali Wooden Bhatiali Nouka (~3.9m along X, centered at (0,0,0), waterline Z=0.0)",
        "# Materials: NoukaWood, BambooChhoi, BrassTrim",
        "",
        f'_outer_hull = loft({_fmt_loft(outer_sections)}, segs=24) | rot(0, 90, 0)',
        f'_inner_cut = loft({_fmt_loft(inner_sections)}, segs=24) | rot(0, 90, 0)',
        f'_hull = _outer_hull | cut(_inner_cut) | {mat_wood}',
    ]

    rib_xs = [-1.14, -0.76, -0.38, 0.00, 0.38, 0.76, 1.14]
    rib_exprs = []
    for idx, rx in enumerate(rib_xs):
        s = rx / 1.95
        kz, sz, hb = hull_params(s)
        rib_pts = []
        hb_out = max(0.02, hb - 0.030)
        kz_out = kz + 0.036
        hb_in = max(0.015, hb - 0.066)
        kz_in = kz + 0.072
        sz_r = sz - 0.018
        for k in range(11):
            ang = math.pi * k / 10.0
            rib_pts.append((hb_out * math.cos(ang), sz_r - (sz_r - kz_out) * (math.sin(ang) ** 0.85)))
        for k in range(10, -1, -1):
            ang = math.pi * k / 10.0
            rib_pts.append((hb_in * math.cos(ang), sz_r - (sz_r - kz_in) * (math.sin(ang) ** 0.85)))
        lines.append(
            f'_rib_{idx} = extrude2d({_fmt_pts(rib_pts)}, -0.022, 0.022) | rot(90, 0, 90) | move({rx:.3f}, 0.0, 0.0) | {mat_wood}'
        )
        rib_exprs.append(f"_rib_{idx}")

    thwart_specs = [
        ("stern", -1.16, 0.22, 0.22, 0.028),
        ("aft",   -0.64, 0.18, 0.22, 0.028),
        ("bow",    0.96, 0.20, 0.22, 0.028),
    ]
    thwart_exprs = []
    for tname, tx, tz, tw, th in thwart_specs:
        s = tx / 1.95
        kz, sz, hb = hull_params(s)
        z_check = tz - th * 0.5
        frac = max(0.0, min(0.95, (sz - z_check) / max(0.01, sz - (kz + 0.04))))
        half_y = (hb - 0.042) * math.sqrt(max(0.10, 1.0 - frac * frac))
        span_y = max(0.18, 2.0 * half_y * 0.96)
        lines.append(
            f'_thwart_{tname} = box({tw:.3f}, {span_y:.3f}, {th:.3f}, at=({tx:.3f}, 0.0, {tz:.3f})) | {mat_wood}'
        )
        thwart_exprs.append(f"_thwart_{tname}")

    lines.append(f'_brass_prow = sphere(0.036) | scale(1.1, 0.52, 1.2) | move(1.925, 0.0, 0.705) | {mat_brass}')
    lines.append(f'_brass_stern = sphere(0.036) | scale(1.1, 0.52, 1.2) | move(-1.925, 0.0, 0.705) | {mat_brass}')

    hull_add = " | ".join(["_hull"] + [f"add({r})" for r in rib_exprs + thwart_exprs + ["_brass_prow", "_brass_stern"]])
    lines.append(f'_nouka_hull_base = {hull_add}')

    chhoi_secs = []
    for i in range(9):
        wx = -0.46 + 1.10 * i / 8.0
        s = wx / 1.95
        _, sz, hb = hull_params(s)
        ry_out = hb - 0.004
        ry_in = hb - 0.034
        rz_out = 0.58 - 0.04 * abs(wx - 0.09)
        rz_in = rz_out - 0.030
        z_sp = sz + 0.001
        pts = []
        for k in range(19):
            ang = math.pi * k / 18.0
            pts.append((-(z_sp + rz_out * math.sin(ang)), ry_out * math.cos(ang)))
        for k in range(18, -1, -1):
            ang = math.pi * k / 18.0
            pts.append((-(z_sp + rz_in * math.sin(ang)), ry_in * math.cos(ang)))
        chhoi_secs.append((wx, pts))

    lines.append(f'_chhoi_shell = loft({_fmt_loft(chhoi_secs)}, segs=36) | rot(0, 90, 0) | {mat_chhoi}')

    hoop_xs = [-0.43, -0.17, 0.09, 0.35, 0.61]
    hoop_exprs = []
    for h_i, hx in enumerate(hoop_xs):
        s = hx / 1.95
        _, sz, hb = hull_params(s)
        ry_out = hb + 0.016
        ry_in = hb - 0.006
        rz_out = 0.58 - 0.04 * abs(hx - 0.09) + 0.020
        rz_in = 0.58 - 0.04 * abs(hx - 0.09) - 0.002
        z_sp = sz + 0.001
        hpts = []
        for k in range(19):
            ang = math.pi * k / 18.0
            hpts.append((ry_out * math.cos(ang), z_sp + rz_out * math.sin(ang)))
        for k in range(18, -1, -1):
            ang = math.pi * k / 18.0
            hpts.append((ry_in * math.cos(ang), z_sp + rz_in * math.sin(ang)))
        lines.append(
            f'_hoop_{h_i} = extrude2d({_fmt_pts(hpts)}, -0.016, 0.016) | rot(90, 0, 90) | move({hx:.3f}, 0.0, 0.0) | {mat_chhoi}'
        )
        hoop_exprs.append(f"_hoop_{h_i}")

    lines.append("_nouka_chhoi = _chhoi_shell | " + " | ".join(f"add({h})" for h in hoop_exprs))
    lines.append("nouka_hull = _nouka_hull_base | add(_nouka_chhoi) | smooth(angle=35)")

    lines.append(f'_oar_shaft = cyl(0.017, 1.30, segs=12, axis=x) | move(-0.35, 0.0, 0.0) | {mat_wood}')
    lines.append(f'_oar_grip = cyl(0.022, 0.11, segs=12, axis=x) | move(-1.00, 0.0, 0.0) | {mat_brass}')
    lines.append(f'_oar_blade = extrude2d([(0.26, 0.0), (0.44, 0.062), (0.80, 0.050), (0.88, 0.0), (0.80, -0.050), (0.44, -0.062)], -0.008, 0.008) | {mat_wood}')
    lines.append('nouka_oar = _oar_shaft | add(_oar_grip) | add(_oar_blade) | rot(0, 14.0, -6.0) | move(-0.62, 0.12, 0.36) | smooth(angle=35)')
    return "\n".join(lines) + "\n"


def emit_palm_frond() -> str:
    """Generate Forma-Pipe script for the ~2.4m arching pinnate coconut palm frond."""

    def rachis_pt(u: float) -> tuple[float, float, float]:
        x = 2.40 * u
        z = 0.24 * math.sin(math.pi * min(1.0, u * 0.78)) - 0.54 * (u ** 2.15)
        return x, 0.0, z

    def rachis_rad(u: float) -> float:
        return 0.032 * (1.0 - 0.82 * u)

    rachis_path = [rachis_pt(i / 14.0) for i in range(15)]
    pet_prof = [(0.026, 0.0), (0.018, 0.020), (0.0, 0.028), (-0.018, 0.020), (-0.026, 0.0), (-0.016, -0.016), (0.016, -0.016)]

    lines = [
        "# Arching ~2.4m Pinnate Coconut Palm Frond along +X from (0,0,0)",
        "# Materials: PalmRachis, PalmLeaf",
        "",
        f'_rachis = sweep({_fmt_pts(pet_prof)}, {_fmt_pts3(rachis_path)}, scale_end=0.14) | mat("PalmRachis", color=(0.30, 0.36, 0.12), roughness=0.58)',
    ]

    v_sec_base = [(-0.005, 0.000), (-0.001, 0.014), (0.007, 0.014), (0.003, 0.000), (0.007, -0.014), (-0.001, -0.014)]
    v_sec_mid = [(-0.028, 0.000), (-0.012, 0.026), (-0.004, 0.026), (-0.020, 0.000), (-0.004, -0.026), (-0.012, -0.026)]
    v_sec_tip = [(0.080, 0.000), (0.086, 0.006), (0.092, 0.006), (0.086, 0.000), (0.092, -0.006), (0.086, -0.006)]

    lines.append(
        f'_leaf_proto = loft([(0.0, {_fmt_pts(v_sec_base)}), (0.50, {_fmt_pts(v_sec_mid)}), (1.0, {_fmt_pts(v_sec_tip)})], segs=8) | rot(0, 90, 0) | mat("PalmLeaf", color=(0.11, 0.34, 0.07), roughness=0.45)'
    )

    leaf_names = []
    n_pairs = 20
    for j in range(n_pairs):
        u = 0.16 + 0.80 * (j / float(n_pairs - 1))
        rx1, _, rz1 = rachis_pt(min(1.0, u + 0.02))
        rx0, _, rz0 = rachis_pt(u)
        slope_deg = math.degrees(math.atan2(-(rz1 - rz0), max(1e-4, rx1 - rx0)))
        rr = rachis_rad(u)
        env = math.sin(math.pi * (0.08 + 0.86 * u)) ** 0.72
        l_len = 0.56 * (0.36 + 0.84 * env)
        w_scale = 0.75 + 0.50 * env
        for side_idx, side in enumerate((-1.0, 1.0)):
            u_off = u + (0.008 if side > 0 else -0.008)
            px, _, pz = rachis_pt(u_off)
            yaw = side * (56.0 - 16.0 * u)
            pitch = 12.0 + 14.0 * u + slope_deg * 0.25
            roll = side * 14.0
            py = side * (rr * 0.55)
            name = f"_leaf_{j}_{side_idx}"
            lines.append(
                f'{name} = _leaf_proto | scale({l_len:.3f}, {w_scale:.3f}, {w_scale:.3f}) | rot({roll:.1f}, {pitch:.1f}, {yaw:.1f}) | move({px:.4f}, {py:.4f}, {pz + 0.002:.4f})'
            )
            leaf_names.append(name)

    lines.append(
        "palm_frond = " + " | ".join(["_rachis"] + [f"add({n})" for n in leaf_names]) + " | decimate(faces=1900) | smooth(angle=35)"
    )
    return "\n".join(lines) + "\n"


def emit_palm_spear() -> str:
    """Generate Forma-Pipe script for the ~1.6m upright emerging palm spear."""
    spear_secs = []
    for i in range(11):
        u = i / 10.0
        z = 1.60 * u
        cx = 0.07 * (u ** 1.8)
        if u < 0.28:
            r = 0.028 * (1.0 - 0.12 * (u / 0.28))
            pts = [(cx + r * math.cos(2 * math.pi * k / 10.0), r * math.sin(2 * math.pi * k / 10.0)) for k in range(10)]
        else:
            v = (u - 0.28) / 0.72
            env = math.sin(math.pi * min(0.98, 0.15 + 0.85 * v)) ** 0.65
            r_maj = 0.056 * env * (1.0 - 0.62 * (v ** 2.2)) + 0.004 * (1.0 - v)
            r_min = 0.032 * env * (1.0 - 0.58 * (v ** 2.0)) + 0.004 * (1.0 - v)
            pts = []
            for k in range(12):
                ang = 2 * math.pi * k / 12.0
                flute = 1.0 + 0.20 * math.cos(6.0 * ang)
                pts.append((cx + r_maj * flute * math.cos(ang), r_min * flute * math.sin(ang)))
        spear_secs.append((z, pts))

    return "\n".join([
        "# Upright Folded Young Emerging Palm Spear Frond (~1.6m along +Z from (0,0,0))",
        "# Materials: PalmRachis, PalmLeaf",
        "",
        f'_spear_stalk = loft({_fmt_loft(spear_secs[:4])}, segs=12) | mat("PalmRachis", color=(0.34, 0.42, 0.14), roughness=0.55)',
        f'_spear_blade = loft({_fmt_loft(spear_secs[3:])}, segs=16) | deform("twist", axis=z, angle=24) | mat("PalmLeaf", color=(0.20, 0.46, 0.10), roughness=0.40)',
        "palm_spear = _spear_stalk | add(_spear_blade) | smooth(angle=35)",
        "",
    ])


def emit_palm_coconuts() -> str:
    """Generate Forma-Pipe script for the hanging 6-coconut cluster."""
    lines = [
        "# Hanging Coconut Cluster (6 coconuts with husks/stems, top attach origin at (0,0,0))",
        "# Materials: CoconutStem, CoconutHusk",
        "",
        '_main_stalk = cyl(0.022, 0.30, segs=12) | move(0.0, 0.0, -0.15) | mat("CoconutStem", color=(0.36, 0.26, 0.10), roughness=0.72)',
    ]
    coco_specs = [
        (0, 0.135, -0.145, 0.0,   20.0),
        (1, 0.135, -0.155, 120.0, 20.0),
        (2, 0.135, -0.145, 240.0, 20.0),
        (3, 0.125, -0.335, 60.0,  14.0),
        (4, 0.125, -0.345, 180.0, 14.0),
        (5, 0.125, -0.335, 300.0, 14.0),
    ]
    coco_prof = [
        (0.000, -0.115), (0.032, -0.100), (0.068, -0.055), (0.084, 0.000),
        (0.080,  0.055), (0.054,  0.095), (0.026,  0.110), (0.000, 0.112),
    ]
    lines.append(f'_coco_proto = revolve({_fmt_pts(coco_prof)}, segs=16) | mat("CoconutHusk", color=(0.24, 0.34, 0.09), roughness=0.46)')
    lines.append('_calyx_proto = revolve([(0.0, 0.105), (0.036, 0.105), (0.028, 0.128), (0.0, 0.132)], segs=8) | mat("CoconutStem", color=(0.36, 0.26, 0.10), roughness=0.72)')

    all_parts = ["_main_stalk"]
    for idx, r_out, cz, az_deg, tilt_deg in coco_specs:
        az = math.radians(az_deg)
        cx = r_out * math.cos(az)
        cy = r_out * math.sin(az)
        p0 = (0.0, 0.0, min(-0.02, cz + 0.15))
        p1 = (cx * 0.90, cy * 0.90, cz + 0.11)
        lines.append(f'_branch_{idx} = tube([{p0}, {p1}], r=0.011, segs=8) | mat("CoconutStem", color=(0.36, 0.26, 0.10), roughness=0.72)')
        lines.append(f'_coco_{idx} = (_coco_proto | add(_calyx_proto)) | rot(0, {tilt_deg:.1f}, {az_deg:.1f}) | move({cx:.4f}, {cy:.4f}, {cz:.4f})')
        all_parts.extend([f"_branch_{idx}", f"_coco_{idx}"])

    lines.append("palm_coconuts = " + " | ".join([all_parts[0]] + [f"add({p})" for p in all_parts[1:]]) + " | smooth(angle=35)")
    return "\n".join(lines) + "\n"


def emit_krishnachura_sprig() -> str:
    """Generate Forma-Pipe script for the ~0.65m bipinnate fern-like Krishnachura leaf sprig."""

    def main_stem_pt(u: float) -> tuple[float, float, float]:
        x = 0.65 * u
        z = 0.09 * math.sin(math.pi * min(1.0, u * 0.85)) - 0.14 * (u ** 2.2)
        return x, 0.0, z

    stem_path = [main_stem_pt(i / 6.0) for i in range(7)]
    stem_prof = [(0.007, 0.0), (0.0, 0.006), (-0.007, 0.0), (0.0, -0.006)]

    mat_stem = 'mat("KrishnachuraStem", color=(0.24, 0.20, 0.10), roughness=0.65)'
    mat_leaf = 'mat("KrishnachuraLeaf", color=(0.11, 0.42, 0.08), roughness=0.44)'

    n_pairs = 5
    rib_w = 0.015
    right_pts: list[tuple[float, float]] = [(0.0, -rib_w)]
    step = 0.72 / float(n_pairs)
    for k in range(n_pairs):
        u0 = 0.14 + 0.72 * (k / float(n_pairs))
        env = math.sin(math.pi * (0.14 + 0.76 * (k / float(n_pairs)))) ** 0.5
        span = 0.17 + 0.18 * env
        right_pts.append((u0, -rib_w))
        right_pts.append((u0 + step * 0.55, -span))
        right_pts.append((u0 + step * 0.85, -rib_w))
    tip_pts = [(0.92, -rib_w), (1.00, 0.0), (0.92, rib_w)]
    left_pts = [(x, -y) for (x, y) in reversed(right_pts)]
    pinna_poly = right_pts + tip_pts + left_pts

    lines = [
        "# Krishnachura Bipinnate Fern-Like Leaf Sprig (~0.65m along +X from (0,0,0))",
        "# Materials: KrishnachuraStem, KrishnachuraLeaf",
        "",
        f'_main_rachis = sweep({_fmt_pts(stem_prof)}, {_fmt_pts3(stem_path)}, scale_end=0.22) | {mat_stem}',
        f'_pinna_proto = extrude2d({_fmt_pts(pinna_poly)}, -0.0028, 0.0028) | {mat_leaf}',
    ]

    pinna_specs = [
        (0.20,  0.22,  62.0,  8.0,  10.0),
        (0.23,  0.22, -62.0,  8.0, -10.0),
        (0.48,  0.25,  55.0, 11.0,  12.0),
        (0.51,  0.25, -55.0, 11.0, -12.0),
        (0.75,  0.19,  46.0, 15.0,  14.0),
        (0.78,  0.19, -46.0, 15.0, -14.0),
        (0.95,  0.14,   0.0, 20.0,   0.0),
    ]

    parts = ["_main_rachis"]
    for p_i, (u, p_len, yaw_deg, pitch_deg, roll_deg) in enumerate(pinna_specs):
        ax, ay, az = main_stem_pt(u)
        w_sc = p_len * 0.90
        lines.append(
            f'_pin_{p_i} = _pinna_proto | scale({p_len:.3f}, {w_sc:.3f}, 1.0) | rot({roll_deg:.1f}, {pitch_deg:.1f}, {yaw_deg:.1f}) | move({ax:.4f}, {ay:.4f}, {az:.4f})'
        )
        parts.append(f"_pin_{p_i}")

    lines.append(
        "krishnachura_sprig = "
        + " | ".join([parts[0]] + [f"add({p})" for p in parts[1:]])
        + " | decimate(faces=780) | smooth(angle=35)"
    )
    return "\n".join(lines) + "\n"


def emit_krishnachura_blossom() -> str:
    """Generate Forma-Pipe script for the ~0.38m corymb of cupped 5-petal Krishnachura flowers."""
    mat_stem = 'mat("KrishnachuraStem", color=(0.24, 0.20, 0.10), roughness=0.65)'
    mat_crim = 'mat("KrishnachuraPetalCrimson", color=(0.86, 0.12, 0.04), roughness=0.38)'
    mat_gold = 'mat("KrishnachuraPetalGold", color=(0.98, 0.68, 0.06), roughness=0.36)'

    lines = [
        "# Krishnachura / Royal Poinciana Inflorescence (~0.38m across, twig base at (0,0,0))",
        "# Materials: KrishnachuraStem, KrishnachuraPetalCrimson, KrishnachuraPetalGold",
        "",
        f'_petal_crim = extrude2d([(0.002, 0.000), (0.022, 0.005), (0.044, 0.020), (0.062, 0.011), (0.062, -0.011), (0.044, -0.020), (0.022, -0.005)], -0.002, 0.002) | rot(0, -24, 0) | {mat_crim}',
        f'_petal_gold = extrude2d([(0.002, 0.000), (0.024, 0.006), (0.048, 0.023), (0.068, 0.013), (0.068, -0.013), (0.048, -0.023), (0.024, -0.006)], -0.002, 0.002) | rot(0, -32, 0) | {mat_gold}',
        f'_throat = cyl(0.008, 0.008, segs=6, z0=-0.002) | {mat_gold}',
        f'_stamens = (cyl(0.002, 0.046, segs=6, z0=0.0) | rot(16, 12, 0)) | add(cyl(0.002, 0.046, segs=6, z0=0.0) | rot(-14, 16, 110)) | add(cyl(0.002, 0.044, segs=6, z0=0.0) | rot(10, -18, 230)) | {mat_gold}',
        '_flower_proto = _throat | add(_stamens) | add(_petal_gold) | add(_petal_crim | rot(0, 0, 72)) | add(_petal_crim | rot(0, 0, 144)) | add(_petal_crim | rot(0, 0, 216)) | add(_petal_crim | rot(0, 0, 288))',
        f'_peduncle = tube([(0.0, 0.0, 0.0), (0.09, 0.0, 0.07), (0.17, 0.0, 0.14)], r=0.005, segs=6) | {mat_stem}',
    ]

    flower_specs = [
        ((0.10, 0.00, 0.08), (0.12, -0.11, 0.17), (35,  15, -35), 1.00),
        ((0.10, 0.00, 0.08), (0.13,  0.11, 0.16), (-35, 18,  35), 0.98),
        ((0.14, 0.00, 0.11), (0.25, -0.07, 0.21), (20,  38, -20), 1.05),
        ((0.14, 0.00, 0.11), (0.26,  0.08, 0.20), (-22, 40,  22), 1.02),
        ((0.17, 0.00, 0.14), (0.18,  0.00, 0.25), (0,   18,   0), 1.08),
        ((0.08, 0.00, 0.06), (0.04,  0.01, 0.16), (-8, -16,  15), 0.92),
    ]

    parts = ["_peduncle"]
    for idx, (pa, pf, (rx, ry, rz), sc) in enumerate(flower_specs):
        lines.append(f'_ped_{idx} = tube([{pa}, {pf}], r=0.003, segs=6) | {mat_stem}')
        lines.append(f'_fl_{idx} = _flower_proto | scale({sc:.2f}, {sc:.2f}, {sc:.2f}) | rot({rx}, {ry}, {rz}) | move({pf[0]:.3f}, {pf[1]:.3f}, {pf[2]:.3f})')
        parts.extend([f"_ped_{idx}", f"_fl_{idx}"])

    lines.append(
        "krishnachura_blossom = "
        + " | ".join([parts[0]] + [f"add({p})" for p in parts[1:]])
        + " | decimate(faces=1080) | smooth(angle=35)"
    )
    return "\n".join(lines) + "\n"


ASSETS = {
    "bengal_pavilion": emit_bengal_pavilion,
    "pierced_lantern": emit_pierced_lantern,
    "bhatiali_boat": emit_bhatiali_boat,
    "palm_frond": emit_palm_frond,
    "palm_spear": emit_palm_spear,
    "palm_coconuts": emit_palm_coconuts,
    "krishnachura_sprig": emit_krishnachura_sprig,
    "krishnachura_blossom": emit_krishnachura_blossom,
}


def build_all() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    forma_cmd = _resolve_forma_cmd()
    print(f"Using Forma CLI: {' '.join(forma_cmd)}")

    for name, emitter in ASSETS.items():
        forma_path = ROOT / f"{name}.forma"
        glb_path = OUT_DIR / f"{name}.glb"
        png_path = OUT_DIR / f"{name}_quad.png"

        forma_path.write_text(emitter(), encoding="utf-8")

        lint_res = subprocess.run(
            forma_cmd + ["lint", "--critique", str(forma_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        print(f"\n=== {name} LINT ===\n{lint_res.stdout.strip()}")
        for line in lint_res.stdout.splitlines():
            if "INTERSECTING" in line or "DISJOINT" in line:
                raise RuntimeError(f"Unintended contact finding in {name}: {line}")

        eval_res = subprocess.run(
            forma_cmd
            + [
                "eval",
                "--strict",
                "--critique",
                "--scene",
                "--size",
                "1024",
                "--out",
                str(glb_path),
                "--render",
                str(png_path),
                str(forma_path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        print(f"=== {name} EVAL ===\n{eval_res.stdout.strip()}")


if __name__ == "__main__":
    build_all()
