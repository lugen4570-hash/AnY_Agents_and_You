#!/usr/bin/env python3
"""Generate 6 controlled design experiments for the AnY collaboration logo.

Preserves the exact Y + A positional relationship of static/logo-collaboration.svg
while exploring Perspective/Spatial Depth, Material, and Color on a 256x256 canvas
with exact 60-degree equilateral geometry.
"""
from __future__ import annotations

import math
import os
from typing import List, Sequence, Tuple

Point = Tuple[float, float]
Poly = List[Point]

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
CX = 128.0
S3 = math.sqrt(3.0)

# Master 60-degree skeleton constants
Y_TOP = 40.0
Y_STEM = 190.0
Y_FOOT_TOP = 202.0
Y_FOOT_BOT = 214.0
STEM_L = 114.0
STEM_R = 142.0
FOOT_L = 100.0
FOOT_R = 156.0
W_Y = 30.0  # horizontal width of Y arm (perp thickness = 26.0)

A_TOP = 74.0
A_BOT = 170.0
A_APEX_L = 125.0
A_APEX_R = 131.0
W_A = 18.0  # horizontal width of A leg (perp thickness = 15.6)
CB_TOP = 124.0
CB_BOT = 138.0


def y_out_l(y: float) -> float:
    return STEM_L - (Y_STEM - y) / S3


def y_in_l(y: float) -> float:
    return y_out_l(y) + W_Y


def y_out_r(y: float) -> float:
    return 256.0 - y_out_l(y)


def y_in_r(y: float) -> float:
    return 256.0 - y_in_l(y)


def a_out_l(y: float) -> float:
    return A_APEX_L - (y - A_TOP) / S3


def a_in_l(y: float) -> float:
    return a_out_l(y) + W_A


def a_out_r(y: float) -> float:
    return 256.0 - a_out_l(y)


def a_in_r(y: float) -> float:
    return 256.0 - a_in_l(y)


Y_CROTCH = Y_STEM - (STEM_L + W_Y - CX) * S3  # 162.287
# Where a_in_l(y) = A_APEX_L + W_A - (y - A_TOP)/S3 meets CX:
# (y - A_TOP)/S3 = (A_APEX_L + W_A) - CX = 143 - 128 = 15 -> y = 74 + 15*S3 = 99.981
A_IN_APEX_Y = A_TOP + ((A_APEX_L + W_A) - CX) * S3


def fmt(v: float) -> str:
    s = f"{v:.1f}"
    return "0" if s == "-0.0" else s[:-2] if s.endswith(".0") else s


def path_d(poly: Sequence[Point]) -> str:
    head = f"M{fmt(poly[0][0])} {fmt(poly[0][1])}"
    rest = "".join(f"L{fmt(x)} {fmt(y)}" for x, y in poly[1:])
    return f"{head}{rest}Z"


def poly_area(poly: Sequence[Point]) -> float:
    area = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return 0.5 * area


def ensure_ccw(poly: Poly) -> Poly:
    return list(poly) if poly_area(poly) > 0 else list(reversed(poly))


def dedup_poly(poly: Poly, eps: float = 0.05) -> Poly:
    out: Poly = []
    for p in poly:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out


def clip_halfplane(poly: Poly, a: float, b: float, c: float) -> Poly:
    """Keep points where a*x + b*y + c >= 0."""
    if not poly:
        return []
    out: Poly = []
    n = len(poly)
    for i in range(n):
        p1 = poly[i]
        p2 = poly[(i + 1) % n]
        d1 = a * p1[0] + b * p1[1] + c
        d2 = a * p2[0] + b * p2[1] + c
        in1 = d1 >= -1e-7
        in2 = d2 >= -1e-7
        if in1 and in2:
            out.append(p2)
        elif in1 and not in2:
            t = d1 / (d1 - d2)
            out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
        elif not in1 and in2:
            t = d1 / (d1 - d2)
            out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
            out.append(p2)
    return out


def clip_convex(subject: Poly, clipper: Poly) -> Poly:
    """Sutherland-Hodgman clip of subject against convex clipper."""
    res = list(subject)
    clip_ccw = ensure_ccw(clipper)
    n = len(clip_ccw)
    for i in range(n):
        x1, y1 = clip_ccw[i]
        x2, y2 = clip_ccw[(i + 1) % n]
        a = -(y2 - y1)
        b = x2 - x1
        c = -a * x1 - b * y1
        res = clip_halfplane(res, a, b, c)
        if not res:
            return []
    return dedup_poly(res)


def translate(poly: Poly, dx: float, dy: float) -> Poly:
    return [(x + dx, y + dy) for x, y in poly]


def line_from_pts(p1: Point, p2: Point, keep_side_pt: Point) -> Tuple[float, float, float]:
    """Return halfplane (a, b, c) for line p1-p2 keeping keep_side_pt."""
    a = -(p2[1] - p1[1])
    b = p2[0] - p1[0]
    c = -a * p1[0] - b * p1[1]
    if a * keep_side_pt[0] + b * keep_side_pt[1] + c < 0:
        a, b, c = -a, -b, -c
    return a, b, c


def offset_line(a: float, b: float, c: float, dist: float) -> Tuple[float, float, float]:
    """Shift halfplane outward (expand kept region by dist > 0)."""
    norm = math.hypot(a, b)
    return a, b, c + dist * norm


def base_y_path_d(dx: float = 0.0, dy: float = 0.0) -> str:
    """Clean single-path Y with smooth serif fillets."""
    x = lambda v: fmt(v + dx)
    y = lambda v: fmt(v + dy)
    return (
        f"M{x(y_out_l(Y_TOP))} {y(Y_TOP)}"
        f"H{x(y_in_l(Y_TOP))}"
        f"L{x(CX)} {y(Y_CROTCH)}"
        f"L{x(y_in_r(Y_TOP))} {y(Y_TOP)}"
        f"H{x(y_out_r(Y_TOP))}"
        f"L{x(STEM_R)} {y(Y_STEM)}"
        f"V{y(Y_STEM + 6)}"
        f"Q{x(STEM_R)} {y(Y_FOOT_TOP)} {x(STEM_R + 6)} {y(Y_FOOT_TOP)}"
        f"H{x(FOOT_R)}V{y(Y_FOOT_BOT)}H{x(FOOT_L)}V{y(Y_FOOT_TOP)}"
        f"H{x(STEM_L - 6)}"
        f"Q{x(STEM_L)} {y(Y_FOOT_TOP)} {x(STEM_L)} {y(Y_STEM + 6)}"
        f"V{y(Y_STEM)}Z"
    )


def base_a_path_d(dx: float = 0.0, dy: float = 0.0) -> str:
    """Clean single-path A with evenodd triangular counter."""
    x = lambda v: fmt(v + dx)
    y = lambda v: fmt(v + dy)
    cb_l_top = a_in_l(CB_TOP)
    cb_r_top = a_in_r(CB_TOP)
    cb_l_bot = a_in_l(CB_BOT)
    cb_r_bot = a_in_r(CB_BOT)
    return (
        f"M{x(A_APEX_L)} {y(A_TOP)}"
        f"H{x(A_APEX_R)}"
        f"L{x(a_out_r(A_BOT))} {y(A_BOT)}"
        f"H{x(a_in_r(A_BOT))}"
        f"L{x(cb_r_bot)} {y(CB_BOT)}"
        f"H{x(cb_l_bot)}"
        f"L{x(a_in_l(A_BOT))} {y(A_BOT)}"
        f"H{x(a_out_l(A_BOT))}Z "
        f"M{x(CX)} {y(A_IN_APEX_Y)}"
        f"L{x(cb_l_top)} {y(CB_TOP)}"
        f"H{x(cb_r_top)}Z"
    )


def y_convex_parts() -> Tuple[Poly, Poly]:
    """Decompose Y arms into convex left and right arm quads."""
    left_arm: Poly = [
        (y_out_l(Y_TOP), Y_TOP),
        (y_in_l(Y_TOP), Y_TOP),
        (y_in_l(Y_STEM), Y_STEM),
        (STEM_L, Y_STEM),
    ]
    right_arm: Poly = [
        (y_in_r(Y_TOP), Y_TOP),
        (y_out_r(Y_TOP), Y_TOP),
        (STEM_R, Y_STEM),
        (y_in_r(Y_STEM), Y_STEM),
    ]
    return left_arm, right_arm


def a_convex_parts() -> Tuple[Poly, Poly, Poly]:
    """Decompose A into (left_leg, right_leg, crossbar_inner) with disjoint overlaps on Y."""
    left_leg: Poly = [
        (A_APEX_L, A_TOP),
        (A_APEX_L + W_A, A_TOP),
        (a_in_l(A_BOT), A_BOT),
        (a_out_l(A_BOT), A_BOT),
    ]
    right_leg: Poly = [
        (A_APEX_R - W_A, A_TOP),
        (A_APEX_R, A_TOP),
        (a_out_r(A_BOT), A_BOT),
        (a_in_r(A_BOT), A_BOT),
    ]
    crossbar: Poly = [
        (a_in_l(CB_TOP), CB_TOP),
        (a_in_r(CB_TOP), CB_TOP),
        (a_in_r(CB_BOT), CB_BOT),
        (a_in_l(CB_BOT), CB_BOT),
    ]
    return left_leg, right_leg, crossbar


def write_svg(filename: str, content: str) -> str:
    path = os.path.join(OUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content.strip() + "\n")
    return path


# ---------------------------------------------------------------------------
# Experiment 01: Interlocked Ceramic (交织釉陶)
# ---------------------------------------------------------------------------
def build_01() -> str:
    _, y_arm_r = y_convex_parts()
    y_left_zone: Poly = [
        (y_out_l(Y_TOP), Y_TOP),
        (y_in_l(Y_TOP), Y_TOP),
        (CX, Y_CROTCH),
        (CX, Y_STEM),
        (STEM_L, Y_STEM),
    ]
    y_right_zone: Poly = [
        (y_in_r(Y_TOP), Y_TOP),
        (y_out_r(Y_TOP), Y_TOP),
        (STEM_R, Y_STEM),
        (CX, Y_STEM),
        (CX, Y_CROTCH),
    ]
    a_leg_l, a_leg_r, a_cb = a_convex_parts()

    # Contact shadows cast by A (left crossing: A over Y)
    sh_parts = []
    for ap in (a_leg_l, a_cb):
        clipped = clip_convex(translate(ap, 5.5, 5.5), y_left_zone)
        if len(clipped) >= 3:
            sh_parts.append(path_d(clipped))

    # Right crossing: Y right arm bridges OVER A right leg.
    sh_y_on_a = []
    for offset in ((-5.0, -4.0), (5.0, 4.5)):
        clipped = clip_convex(translate(y_arm_r, *offset), a_leg_r)
        if len(clipped) >= 3:
            sh_y_on_a.append(path_d(clipped))
    sh_cb = clip_convex(translate(y_arm_r, -5.0, -4.0), a_cb)
    if len(sh_cb) >= 3:
        sh_y_on_a.append(path_d(sh_cb))

    # Y right-arm bridge segment around crossing y=104..164
    bridge_clip: Poly = [
        (CX, 104.0),
        (235.0, 104.0),
        (235.0, 164.0),
        (CX, 164.0),
    ]
    y_bridge_poly = clip_convex(y_right_zone, bridge_clip)

    # Opaque ceramic glaze bevel catches (no double-alpha seams)
    # Non-overlapping top bevels + inner lit bevels
    y_rims = [
        # Left top cap bevel
        [(y_out_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP) + 1.5, Y_TOP + 2.6), (y_out_l(Y_TOP) + 1.5, Y_TOP + 2.6)],
        # Left outer arm bevel (starts below top cap)
        [(y_out_l(Y_TOP) + 1.5, Y_TOP + 2.6), (y_out_l(Y_TOP) + 4.1, Y_TOP + 2.6), (STEM_L + 2.6, Y_STEM), (STEM_L, Y_STEM)],
        # Right top cap bevel
        [(y_in_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP) - 1.5, Y_TOP + 2.6), (y_in_r(Y_TOP) + 1.5, Y_TOP + 2.6)],
        # Right inner pocket lit bevel (starts below top cap)
        [(y_in_r(Y_TOP) + 1.5, Y_TOP + 2.6), (y_in_r(Y_TOP) + 4.1, Y_TOP + 2.6), (CX + 2.6, Y_CROTCH), (CX, Y_CROTCH)],
    ]
    y_bridge_rim = clip_convex(y_rims[3], bridge_clip)

    a_rims = [
        [(A_APEX_L, A_TOP), (A_APEX_R, A_TOP), (A_APEX_R + 1.2, A_TOP + 2.2), (A_APEX_L - 1.2, A_TOP + 2.2)],
        [(A_APEX_L - 1.2, A_TOP + 2.2), (A_APEX_L + 1.3, A_TOP + 2.2), (a_out_l(A_BOT) + 2.5, A_BOT), (a_out_l(A_BOT), A_BOT)],
        [(a_in_l(CB_TOP), CB_TOP), (a_in_r(CB_TOP), CB_TOP), (a_in_r(CB_TOP) - 1.2, CB_TOP + 2.1), (a_in_l(CB_TOP) + 1.2, CB_TOP + 2.1)],
    ]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-labelledby="title">
  <title id="title">AnY · 交织釉陶</title>
  <defs>
    <linearGradient id="y-glaze" x1="36" y1="40" x2="210" y2="214" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#2FA69C"/>
      <stop offset="0.55" stop-color="#268F86"/>
      <stop offset="1" stop-color="#1C726B"/>
    </linearGradient>
    <linearGradient id="a-glaze" x1="90" y1="74" x2="178" y2="170" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#F77B58"/>
      <stop offset="0.6" stop-color="#E25E3D"/>
      <stop offset="1" stop-color="#C64528"/>
    </linearGradient>
  </defs>
  <g id="y-base">
    <path fill="url(#y-glaze)" d="{base_y_path_d()}"/>
    {''.join(f'<path fill="#52C4B9" d="{path_d(p)}"/>' for p in y_rims)}
  </g>
  <g id="shadow-a-on-y">
    {''.join(f'<path fill="#0E423D" fill-opacity="0.72" d="{d}"/>' for d in sh_parts)}
  </g>
  <g id="a-layer">
    <path fill="url(#a-glaze)" fill-rule="evenodd" d="{base_a_path_d()}"/>
    {''.join(f'<path fill="#FAAC94" d="{path_d(p)}"/>' for p in a_rims)}
  </g>
  <g id="shadow-y-on-a">
    {''.join(f'<path fill="#872916" fill-opacity="0.65" d="{d}"/>' for d in sh_y_on_a)}
  </g>
  <g id="y-right-bridge">
    <path fill="url(#y-glaze)" d="{path_d(y_bridge_poly)}"/>
    <path fill="#52C4B9" d="{path_d(y_bridge_rim)}"/>
  </g>
</svg>'''


# ---------------------------------------------------------------------------
# Experiment 02: Layered Translucent Glass (叠透棱镜)
# ---------------------------------------------------------------------------
def build_02() -> str:
    y_arm_l, y_arm_r = y_convex_parts()
    a_leg_l, a_leg_r, a_cb = a_convex_parts()

    overlaps: List[Poly] = []
    for y_p in (y_arm_l, y_arm_r):
        for a_p in (a_leg_l, a_leg_r, a_cb):
            ov = clip_convex(a_p, y_p)
            if len(ov) >= 3 and abs(poly_area(ov)) > 1.0:
                overlaps.append(ov)

    # Crisp internal optical refraction edges showing Y's edges continuing inside overlaps
    refract_lines: List[Poly] = []
    l_in_strip: Poly = [(y_in_l(Y_TOP) - 1.8, Y_TOP), (y_in_l(Y_TOP), Y_TOP), (CX, Y_CROTCH), (CX - 1.8, Y_CROTCH)]
    l_out_strip: Poly = [(y_out_l(Y_TOP), Y_TOP), (y_out_l(Y_TOP) + 1.8, Y_TOP), (STEM_L + 1.8, Y_STEM), (STEM_L, Y_STEM)]
    r_in_strip: Poly = [(y_in_r(Y_TOP), Y_TOP), (y_in_r(Y_TOP) + 1.8, Y_TOP), (CX + 1.8, Y_CROTCH), (CX, Y_CROTCH)]
    r_out_strip: Poly = [(y_out_r(Y_TOP) - 1.8, Y_TOP), (y_out_r(Y_TOP), Y_TOP), (STEM_R, Y_STEM), (STEM_R - 1.8, Y_STEM)]
    for strip in (l_in_strip, l_out_strip, r_in_strip, r_out_strip):
        for a_p in (a_leg_l, a_leg_r, a_cb):
            seg = clip_convex(strip, a_p)
            if len(seg) >= 3 and abs(poly_area(seg)) > 0.5:
                refract_lines.append(seg)

    # Offset glass shadow on Y
    y_left_zone: Poly = [(y_out_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP), Y_TOP), (CX, Y_CROTCH), (CX, Y_STEM), (STEM_L, Y_STEM)]
    y_right_zone: Poly = [(y_in_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP), Y_TOP), (STEM_R, Y_STEM), (CX, Y_STEM), (CX, Y_CROTCH)]
    cast_polys = []
    for ap in (a_leg_l, a_leg_r, a_cb):
        shifted = translate(ap, 3.8, 4.2)
        for yz in (y_left_zone, y_right_zone):
            c = clip_convex(shifted, yz)
            if len(c) >= 3 and abs(poly_area(c)) > 1.0:
                cast_polys.append(c)

    # Non-overlapping glass edge specular rims
    y_glass_rims = [
        [(y_out_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP) + 1.3, Y_TOP + 2.2), (y_out_l(Y_TOP) + 1.3, Y_TOP + 2.2)],
        [(y_out_l(Y_TOP) + 1.3, Y_TOP + 2.2), (y_out_l(Y_TOP) + 3.5, Y_TOP + 2.2), (STEM_L + 2.2, Y_STEM), (STEM_L, Y_STEM)],
        [(y_in_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP) - 1.3, Y_TOP + 2.2), (y_in_r(Y_TOP) + 1.3, Y_TOP + 2.2)],
        [(y_in_r(Y_TOP) + 1.3, Y_TOP + 2.2), (y_in_r(Y_TOP) + 3.5, Y_TOP + 2.2), (CX + 2.2, Y_CROTCH), (CX, Y_CROTCH)],
    ]
    a_glass_rims = [
        [(A_APEX_L, A_TOP), (A_APEX_R, A_TOP), (A_APEX_R + 1.1, A_TOP + 2.0), (A_APEX_L - 1.1, A_TOP + 2.0)],
        [(A_APEX_L - 1.1, A_TOP + 2.0), (A_APEX_L + 1.1, A_TOP + 2.0), (a_out_l(A_BOT) + 2.2, A_BOT), (a_out_l(A_BOT), A_BOT)],
        [(a_in_l(CB_TOP), CB_TOP), (a_in_r(CB_TOP), CB_TOP), (a_in_r(CB_TOP) - 1.1, CB_TOP + 1.9), (a_in_l(CB_TOP) + 1.1, CB_TOP + 1.9)],
    ]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-labelledby="title">
  <title id="title">AnY · 叠透棱镜</title>
  <defs>
    <linearGradient id="glass-y" x1="36" y1="40" x2="210" y2="214" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#3BBDD6"/>
      <stop offset="0.55" stop-color="#2799B3"/>
      <stop offset="1" stop-color="#19768E"/>
    </linearGradient>
    <linearGradient id="glass-a" x1="88" y1="74" x2="180" y2="170" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#FB8350"/>
      <stop offset="0.6" stop-color="#EE6136"/>
      <stop offset="1" stop-color="#D64821"/>
    </linearGradient>
    <linearGradient id="glass-mix" x1="80" y1="115" x2="176" y2="160" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#5867A4"/>
      <stop offset="1" stop-color="#3B497D"/>
    </linearGradient>
  </defs>
  <g id="y-glass-plate">
    <path fill="url(#glass-y)" d="{base_y_path_d()}"/>
    {''.join(f'<path fill="#7FE1F2" d="{path_d(p)}"/>' for p in y_glass_rims)}
  </g>
  <g id="rear-refraction-shadow">
    {''.join(f'<path fill="#0E4A5C" fill-opacity="0.48" d="{path_d(p)}"/>' for p in cast_polys)}
  </g>
  <g id="a-glass-plate">
    <path fill="url(#glass-a)" fill-rule="evenodd" d="{base_a_path_d()}"/>
    {''.join(f'<path fill="#FFC2A6" d="{path_d(p)}"/>' for p in a_glass_rims)}
  </g>
  <g id="optical-intersections">
    {''.join(f'<path fill="url(#glass-mix)" d="{path_d(p)}"/>' for p in overlaps)}
    {''.join(f'<path fill="#A6C1F5" fill-opacity="0.8" d="{path_d(p)}"/>' for p in refract_lines)}
  </g>
</svg>'''


# ---------------------------------------------------------------------------
# Experiment 03: Architectural 2.5D Extruded Relief (建筑浮雕)
# ---------------------------------------------------------------------------
def extrude_walls(poly: Poly, dx: float, dy: float, right_col: str, bot_col: str) -> List[Tuple[str, Poly]]:
    pts = list(poly) if poly_area(poly) > 0 else list(reversed(poly))
    walls: List[Tuple[float, str, Poly]] = []
    n = len(pts)
    for i in range(n):
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        ex, ey = p2[0] - p1[0], p2[1] - p1[1]
        nx, ny = ey, -ex
        norm = math.hypot(nx, ny)
        if norm < 1e-6:
            continue
        nx /= norm
        ny /= norm
        dot = nx * dx + ny * dy
        if dot > 1e-4:
            col = bot_col if ny > nx * 0.45 else right_col
            quad: Poly = [p1, p2, (p2[0] + dx, p2[1] + dy), (p1[0] + dx, p1[1] + dy)]
            cx_w = sum(p[0] for p in quad) * 0.25
            cy_w = sum(p[1] for p in quad) * 0.25
            depth = cx_w * dx + cy_w * dy
            walls.append((depth, col, quad))
    walls.sort(key=lambda item: item[0], reverse=True)
    return [(col, q) for _, col, q in walls]


def build_03() -> str:
    ydx, ydy = -6.0, -5.0
    yex, yey = 12.0, 10.0
    y_poly_raw: Poly = [
        (y_out_l(Y_TOP), Y_TOP),
        (y_in_l(Y_TOP), Y_TOP),
        (CX, Y_CROTCH),
        (y_in_r(Y_TOP), Y_TOP),
        (y_out_r(Y_TOP), Y_TOP),
        (STEM_R, Y_STEM),
        (STEM_R, Y_FOOT_TOP),
        (FOOT_R, Y_FOOT_TOP),
        (FOOT_R, Y_FOOT_BOT),
        (FOOT_L, Y_FOOT_BOT),
        (FOOT_L, Y_FOOT_TOP),
        (STEM_L, Y_FOOT_TOP),
        (STEM_L, Y_STEM),
    ]
    y_front = translate(y_poly_raw, ydx, ydy)
    y_walls = extrude_walls(y_front, yex, yey, right_col="#1D6256", bot_col="#14453D")

    adx, ady = -9.5, -7.5
    aex, aey = 10.0, 8.0
    a_outer_poly: Poly = [
        (A_APEX_L, A_TOP),
        (A_APEX_R, A_TOP),
        (a_out_r(A_BOT), A_BOT),
        (a_in_r(A_BOT), A_BOT),
        (a_in_r(CB_BOT), CB_BOT),
        (a_in_l(CB_BOT), CB_BOT),
        (a_in_l(A_BOT), A_BOT),
        (a_out_l(A_BOT), A_BOT),
    ]
    a_front_outer = translate(a_outer_poly, adx, ady)
    a_walls = extrude_walls(a_front_outer, aex, aey, right_col="#B44D1B", bot_col="#7F320E")

    # Inner triangular hole of A (remains OPEN; only its visible left inner wall is drawn, clipped to hole!)
    a_hole_raw: Poly = [
        (CX, A_IN_APEX_Y),
        (a_in_r(CB_TOP), CB_TOP),
        (a_in_l(CB_TOP), CB_TOP),
    ]
    a_hole = translate(a_hole_raw, adx, ady)
    hole_left_wall_raw: Poly = [
        a_hole[0],
        a_hole[2],
        (a_hole[2][0] + aex, a_hole[2][1] + aey),
        (a_hole[0][0] + aex, a_hole[0][1] + aey),
    ]
    hole_left_wall = clip_convex(hole_left_wall_raw, a_hole)

    # Cast shadow of A onto Y front face
    y_left_zone = translate([(y_out_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP), Y_TOP), (CX, Y_CROTCH), (CX, Y_STEM), (STEM_L, Y_STEM)], ydx, ydy)
    y_right_zone = translate([(y_in_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP), Y_TOP), (STEM_R, Y_STEM), (CX, Y_STEM), (CX, Y_CROTCH)], ydx, ydy)
    a_leg_l, a_leg_r, a_cb = a_convex_parts()
    sh_a_on_y = []
    for ap in (a_leg_l, a_leg_r, a_cb):
        ap_cast = translate(ap, adx + 9.0, ady + 7.5)
        for yz in (y_left_zone, y_right_zone):
            c = clip_convex(ap_cast, yz)
            if len(c) >= 3 and abs(poly_area(c)) > 1.0:
                sh_a_on_y.append(c)

    # Crisp lit top/left chamfers (non-overlapping)
    y_chamfers = [
        translate([(y_out_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP) + 1.4, Y_TOP + 2.4), (y_out_l(Y_TOP) + 1.4, Y_TOP + 2.4)], ydx, ydy),
        translate([(y_out_l(Y_TOP) + 1.4, Y_TOP + 2.4), (y_out_l(Y_TOP) + 4.0, Y_TOP + 2.4), (STEM_L + 2.6, Y_STEM), (STEM_L, Y_STEM)], ydx, ydy),
        translate([(y_in_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP) - 1.4, Y_TOP + 2.4), (y_in_r(Y_TOP) + 1.4, Y_TOP + 2.4)], ydx, ydy),
        translate([(y_in_r(Y_TOP) + 1.4, Y_TOP + 2.4), (y_in_r(Y_TOP) + 4.0, Y_TOP + 2.4), (CX + 2.6, Y_CROTCH), (CX, Y_CROTCH)], ydx, ydy),
    ]
    a_chamfers = [
        translate([(A_APEX_L, A_TOP), (A_APEX_R, A_TOP), (A_APEX_R + 1.2, A_TOP + 2.1), (A_APEX_L - 1.2, A_TOP + 2.1)], adx, ady),
        translate([(A_APEX_L - 1.2, A_TOP + 2.1), (A_APEX_L + 1.2, A_TOP + 2.1), (a_out_l(A_BOT) + 2.4, A_BOT), (a_out_l(A_BOT), A_BOT)], adx, ady),
        translate([(a_in_l(CB_TOP), CB_TOP), (a_in_r(CB_TOP), CB_TOP), (a_in_r(CB_TOP) - 1.1, CB_TOP + 2.0), (a_in_l(CB_TOP) + 1.1, CB_TOP + 2.0)], adx, ady),
    ]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-labelledby="title">
  <title id="title">AnY · 建筑浮雕</title>
  <g id="y-extrusion-walls">
    {''.join(f'<path fill="{col}" d="{path_d(q)}"/>' for col, q in y_walls)}
  </g>
  <g id="y-front-face">
    <path fill="#2B917E" d="{path_d(y_front)}"/>
    {''.join(f'<path fill="#66C9B6" d="{path_d(p)}"/>' for p in y_chamfers)}
  </g>
  <g id="cast-shadow-a-on-y">
    {''.join(f'<path fill="#175247" d="{path_d(p)}"/>' for p in sh_a_on_y)}
  </g>
  <g id="a-extrusion-walls">
    {''.join(f'<path fill="{col}" d="{path_d(q)}"/>' for col, q in a_walls)}
    {f'<path fill="#B44D1B" d="{path_d(hole_left_wall)}"/>' if len(hole_left_wall) >= 3 else ''}
  </g>
  <g id="a-front-face">
    <path fill="#ED8244" fill-rule="evenodd" d="{base_a_path_d(adx, ady)}"/>
    {''.join(f'<path fill="#FABA87" d="{path_d(p)}"/>' for p in a_chamfers)}
  </g>
</svg>'''


# ---------------------------------------------------------------------------
# Experiment 04: Chiseled Titanium & Enamel (精工切棱)
# ---------------------------------------------------------------------------
def build_04() -> str:
    y_mid_top_l = 0.5 * (y_out_l(Y_TOP) + y_in_l(Y_TOP))
    y_mid_top_r = 0.5 * (y_out_r(Y_TOP) + y_in_r(Y_TOP))
    y_arm_hub_l = (0.5 * (y_out_l(Y_CROTCH) + y_in_l(Y_CROTCH)), Y_CROTCH)  # (113.0, 162.3)
    y_arm_hub_r = (0.5 * (y_out_r(Y_CROTCH) + y_in_r(Y_CROTCH)), Y_CROTCH)  # (143.0, 162.3)
    y_stem_hub = (CX, 177.3)  # exact 45 deg from y_arm_hub_l/r
    y_foot_hub = (CX, 208.0)

    cap_h = 3.2
    y_l_cap = [(y_out_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP) - 1.5, Y_TOP + cap_h), (y_out_l(Y_TOP) + 1.8, Y_TOP + cap_h)]
    y_r_cap = [(y_in_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP) - 1.8, Y_TOP + cap_h), (y_in_r(Y_TOP) + 1.5, Y_TOP + cap_h)]
    y_mid_cap_l = (y_mid_top_l, Y_TOP + cap_h)
    y_mid_cap_r = (y_mid_top_r, Y_TOP + cap_h)

    y_l_outer: Poly = [(y_out_l(Y_TOP), Y_TOP), y_mid_cap_l, y_arm_hub_l, y_stem_hub, (STEM_L, Y_STEM)]
    y_l_inner: Poly = [y_mid_cap_l, (y_in_l(Y_TOP), Y_TOP), (CX, Y_CROTCH), y_stem_hub, y_arm_hub_l]
    y_r_inner: Poly = [(y_in_r(Y_TOP), Y_TOP), y_mid_cap_r, y_arm_hub_r, y_stem_hub, (CX, Y_CROTCH)]
    y_r_outer: Poly = [y_mid_cap_r, (y_out_r(Y_TOP), Y_TOP), (STEM_R, Y_STEM), y_stem_hub, y_arm_hub_r]

    y_stem_l: Poly = [(STEM_L, Y_STEM), y_stem_hub, y_foot_hub, (FOOT_L, Y_FOOT_BOT), (FOOT_L, Y_FOOT_TOP), (STEM_L, Y_FOOT_TOP)]
    y_stem_r: Poly = [y_stem_hub, (STEM_R, Y_STEM), (STEM_R, Y_FOOT_TOP), (FOOT_R, Y_FOOT_TOP), (FOOT_R, Y_FOOT_BOT), y_foot_hub]
    y_foot_bot_facet: Poly = [(FOOT_L, Y_FOOT_BOT), y_foot_hub, (FOOT_R, Y_FOOT_BOT)]

    y_left_zone: Poly = [(y_out_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP), Y_TOP), (CX, Y_CROTCH), (CX, Y_STEM), (STEM_L, Y_STEM)]
    y_right_zone: Poly = [(y_in_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP), Y_TOP), (STEM_R, Y_STEM), (CX, Y_STEM), (CX, Y_CROTCH)]
    a_leg_l, a_leg_r, a_cb = a_convex_parts()
    sh_y = []
    for ap in (a_leg_l, a_leg_r, a_cb):
        shifted = translate(ap, 4.5, 5.0)
        for yz in (y_left_zone, y_right_zone):
            c = clip_convex(shifted, yz)
            if len(c) >= 3 and abs(poly_area(c)) > 1.0:
                sh_y.append(c)

    # Exact medial facets for A (with A_IN_APEX_Y = 100.0, midpoint = 87.0)
    a_apex_mid = (CX, 0.5 * (A_TOP + A_IN_APEX_Y))
    cb_mid_y = 0.5 * (CB_TOP + CB_BOT)
    t_cb = (cb_mid_y - a_apex_mid[1]) / (A_BOT - a_apex_mid[1])
    a_bot_mid_l = (0.5 * (a_out_l(A_BOT) + a_in_l(A_BOT)), A_BOT)
    a_bot_mid_r = (0.5 * (a_out_r(A_BOT) + a_in_r(A_BOT)), A_BOT)
    a_cb_hub_l = (a_apex_mid[0] + t_cb * (a_bot_mid_l[0] - a_apex_mid[0]), cb_mid_y)
    a_cb_hub_r = (256.0 - a_cb_hub_l[0], cb_mid_y)

    a_l_outer: Poly = [(A_APEX_L, A_TOP), (CX, A_TOP), a_apex_mid, a_cb_hub_l, a_bot_mid_l, (a_out_l(A_BOT), A_BOT)]
    a_l_inner_top: Poly = [a_apex_mid, (CX, A_IN_APEX_Y), (a_in_l(CB_TOP), CB_TOP), a_cb_hub_l]
    a_l_inner_bot: Poly = [a_cb_hub_l, (a_in_l(CB_BOT), CB_BOT), (a_in_l(A_BOT), A_BOT), a_bot_mid_l]
    a_r_inner_top: Poly = [a_apex_mid, a_cb_hub_r, (a_in_r(CB_TOP), CB_TOP), (CX, A_IN_APEX_Y)]
    a_r_inner_bot: Poly = [a_cb_hub_r, a_bot_mid_r, (a_in_r(A_BOT), A_BOT), (a_in_r(CB_BOT), CB_BOT)]
    a_r_outer: Poly = [(CX, A_TOP), (A_APEX_R, A_TOP), (a_out_r(A_BOT), A_BOT), a_bot_mid_r, a_cb_hub_r, a_apex_mid]
    a_cb_top_f: Poly = [(a_in_l(CB_TOP), CB_TOP), (a_in_r(CB_TOP), CB_TOP), a_cb_hub_r, a_cb_hub_l]
    a_cb_bot_f: Poly = [a_cb_hub_l, a_cb_hub_r, (a_in_r(CB_BOT), CB_BOT), (a_in_l(CB_BOT), CB_BOT)]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-labelledby="title">
  <title id="title">AnY · 精工切棱</title>
  <defs>
    <linearGradient id="ti-lit" x1="30" y1="40" x2="140" y2="214" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#E4EDF3"/>
      <stop offset="0.5" stop-color="#C5D3DE"/>
      <stop offset="1" stop-color="#98AAB8"/>
    </linearGradient>
    <linearGradient id="ti-mid" x1="50" y1="40" x2="210" y2="200" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#A8B8C6"/>
      <stop offset="1" stop-color="#6C7F8F"/>
    </linearGradient>
    <linearGradient id="ti-dark" x1="128" y1="40" x2="220" y2="214" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#687B8A"/>
      <stop offset="1" stop-color="#425462"/>
    </linearGradient>
    <linearGradient id="enamel-lit" x1="80" y1="74" x2="145" y2="170" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#FF6D4C"/>
      <stop offset="1" stop-color="#E64427"/>
    </linearGradient>
    <linearGradient id="enamel-dark" x1="120" y1="80" x2="186" y2="170" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#CA331C"/>
      <stop offset="1" stop-color="#912010"/>
    </linearGradient>
  </defs>
  <g id="y-titanium-facets">
    <path fill="url(#ti-lit)" d="{path_d(y_l_outer)}"/>
    <path fill="url(#ti-mid)" d="{path_d(y_l_inner)}"/>
    <path fill="url(#ti-lit)" d="{path_d(y_r_inner)}"/>
    <path fill="url(#ti-dark)" d="{path_d(y_r_outer)}"/>
    <path fill="url(#ti-lit)" d="{path_d(y_stem_l)}"/>
    <path fill="url(#ti-dark)" d="{path_d(y_stem_r)}"/>
    <path fill="#384A57" d="{path_d(y_foot_bot_facet)}"/>
    <path fill="#EDF3F7" d="{path_d(y_l_cap)}"/>
    <path fill="#DAE4EC" d="{path_d(y_r_cap)}"/>
  </g>
  <g id="cast-shadow-on-titanium">
    {''.join(f'<path fill="#23313C" fill-opacity="0.62" d="{path_d(p)}"/>' for p in sh_y)}
  </g>
  <g id="a-enamel-facets">
    <path fill="url(#enamel-lit)" d="{path_d(a_l_outer)}"/>
    <path fill="url(#enamel-dark)" d="{path_d(a_l_inner_top)}"/>
    <path fill="url(#enamel-dark)" d="{path_d(a_l_inner_bot)}"/>
    <path fill="url(#enamel-lit)" d="{path_d(a_r_inner_top)}"/>
    <path fill="url(#enamel-lit)" d="{path_d(a_r_inner_bot)}"/>
    <path fill="url(#enamel-dark)" d="{path_d(a_r_outer)}"/>
    <path fill="#FF8466" d="{path_d(a_cb_top_f)}"/>
    <path fill="#9E2110" d="{path_d(a_cb_bot_f)}"/>
  </g>
</svg>'''


# ---------------------------------------------------------------------------
# Experiment 05: Low-Angle Perspective Satin (仰视丝缎)
# ---------------------------------------------------------------------------
def persp_stage(pt: Point, x_foot: float = 0.92, x_top: float = 1.08, y_lift: float = 0.05) -> Point:
    """1-point low-angle architectural perspective: grounded narrower foot, wide open upper stage."""
    x, y = pt
    t = (Y_FOOT_BOT - y) / (Y_FOOT_BOT - Y_TOP)  # 0 at foot, 1 at top
    sx = x_foot + (x_top - x_foot) * t
    nx = CX + (x - CX) * sx
    ny = Y_FOOT_BOT - (Y_FOOT_BOT - y) * (1.0 + y_lift * t)
    return (nx, ny)


def persp_foreground(pt: Point) -> Point:
    """Closer foreground Z-plane for A (+5.5% scale around 128,128 and -4.5px lift)."""
    px, py = persp_stage(pt)
    return (CX + (px - CX) * 1.055, 128.0 + (py - 128.0) * 1.055 - 4.5)


def build_05() -> str:
    def py(pt: Point) -> str:
        x, y = persp_stage(pt)
        return f"{fmt(x)} {fmt(y)}"

    y_d = (
        f"M{py((y_out_l(Y_TOP), Y_TOP))}"
        f"H{fmt(persp_stage((y_in_l(Y_TOP), Y_TOP))[0])}"
        f"L{py((CX, Y_CROTCH))}"
        f"L{py((y_in_r(Y_TOP), Y_TOP))}"
        f"H{fmt(persp_stage((y_out_r(Y_TOP), Y_TOP))[0])}"
        f"L{py((STEM_R, Y_STEM))}"
        f"L{py((STEM_R, Y_STEM + 6))}"
        f"Q{py((STEM_R, Y_FOOT_TOP))} {py((STEM_R + 6, Y_FOOT_TOP))}"
        f"L{py((FOOT_R, Y_FOOT_TOP))}L{py((FOOT_R, Y_FOOT_BOT))}"
        f"L{py((FOOT_L, Y_FOOT_BOT))}L{py((FOOT_L, Y_FOOT_TOP))}"
        f"L{py((STEM_L - 6, Y_FOOT_TOP))}"
        f"Q{py((STEM_L, Y_FOOT_TOP))} {py((STEM_L, Y_STEM + 6))}"
        f"L{py((STEM_L, Y_STEM))}Z"
    )

    def pa(pt: Point) -> str:
        x, y = persp_foreground(pt)
        return f"{fmt(x)} {fmt(y)}"

    a_d = (
        f"M{pa((A_APEX_L, A_TOP))}"
        f"L{pa((A_APEX_R, A_TOP))}"
        f"L{pa((a_out_r(A_BOT), A_BOT))}"
        f"L{pa((a_in_r(A_BOT), A_BOT))}"
        f"L{pa((a_in_r(CB_BOT), CB_BOT))}"
        f"L{pa((a_in_l(CB_BOT), CB_BOT))}"
        f"L{pa((a_in_l(A_BOT), A_BOT))}"
        f"L{pa((a_out_l(A_BOT), A_BOT))}Z "
        f"M{pa((CX, A_IN_APEX_Y))}"
        f"L{pa((a_in_l(CB_TOP), CB_TOP))}"
        f"L{pa((a_in_r(CB_TOP), CB_TOP))}Z"
    )

    y_l_zone = [persp_stage(p) for p in [(y_out_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP), Y_TOP), (CX, Y_CROTCH), (CX, Y_STEM), (STEM_L, Y_STEM)]]
    y_r_zone = [persp_stage(p) for p in [(y_in_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP), Y_TOP), (STEM_R, Y_STEM), (CX, Y_STEM), (CX, Y_CROTCH)]]
    a_parts_fg = [[persp_foreground(p) for p in part] for part in a_convex_parts()]

    penumbra_paths, umbra_paths = [], []
    for ap in a_parts_fg:
        p_shift = translate(ap, 6.5, 8.5)
        u_shift = translate(ap, 3.2, 4.5)
        for yz in (y_l_zone, y_r_zone):
            cp = clip_convex(p_shift, yz)
            if len(cp) >= 3 and abs(poly_area(cp)) > 1.0:
                penumbra_paths.append(path_d(cp))
            cu = clip_convex(u_shift, yz)
            if len(cu) >= 3 and abs(poly_area(cu)) > 1.0:
                umbra_paths.append(path_d(cu))

    y_rims = [
        [persp_stage((y_out_l(Y_TOP), Y_TOP)), persp_stage((y_in_l(Y_TOP), Y_TOP)),
         persp_stage((y_in_l(Y_TOP) + 1.2, Y_TOP + 2.2)), persp_stage((y_out_l(Y_TOP) + 1.2, Y_TOP + 2.2))],
        [persp_stage((y_in_r(Y_TOP), Y_TOP)), persp_stage((y_out_r(Y_TOP), Y_TOP)),
         persp_stage((y_out_r(Y_TOP) - 1.2, Y_TOP + 2.2)), persp_stage((y_in_r(Y_TOP) + 1.2, Y_TOP + 2.2))],
    ]
    a_rims = [
        [persp_foreground((A_APEX_L, A_TOP)), persp_foreground((A_APEX_R, A_TOP)),
         persp_foreground((A_APEX_R + 1.1, A_TOP + 2.1)), persp_foreground((A_APEX_L - 1.1, A_TOP + 2.1))],
        [persp_foreground((a_in_l(CB_TOP), CB_TOP)), persp_foreground((a_in_r(CB_TOP), CB_TOP)),
         persp_foreground((a_in_r(CB_TOP) - 1.0, CB_TOP + 1.9)), persp_foreground((a_in_l(CB_TOP) + 1.0, CB_TOP + 1.9))],
    ]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-labelledby="title">
  <title id="title">AnY · 仰视丝缎</title>
  <defs>
    <linearGradient id="satin-y" x1="36" y1="32" x2="210" y2="214" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#44B2CC"/>
      <stop offset="0.52" stop-color="#2B8CA8"/>
      <stop offset="1" stop-color="#1E6886"/>
    </linearGradient>
    <linearGradient id="satin-a" x1="88" y1="64" x2="180" y2="172" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#FF975C"/>
      <stop offset="0.55" stop-color="#F26842"/>
      <stop offset="1" stop-color="#DF4632"/>
    </linearGradient>
  </defs>
  <g id="y-perspective-stage">
    <path fill="url(#satin-y)" d="{y_d}"/>
    {''.join(f'<path fill="#95E6F6" d="{path_d(p)}"/>' for p in y_rims)}
  </g>
  <g id="cast-shadow-a-on-stage">
    {''.join(f'<path fill="#144A61" fill-opacity="0.48" d="{d}"/>' for d in penumbra_paths)}
    {''.join(f'<path fill="#0D3447" fill-opacity="0.68" d="{d}"/>' for d in umbra_paths)}
  </g>
  <g id="a-foreground-satin">
    <path fill="url(#satin-a)" fill-rule="evenodd" d="{a_d}"/>
    {''.join(f'<path fill="#FFD4B2" d="{path_d(p)}"/>' for p in a_rims)}
  </g>
</svg>'''


# ---------------------------------------------------------------------------
# Experiment 06: Papercut Knock-out & Fold Creases (折纸留白)
# ---------------------------------------------------------------------------
def build_06() -> str:
    gap = 5.0
    hp_l_above = line_from_pts((a_out_l(A_BOT), A_BOT), (A_APEX_L, A_TOP), (0.0, 0.0))
    hp_l_above = offset_line(*hp_l_above, -gap)

    hp_r_above = line_from_pts((A_APEX_R, A_TOP), (a_out_r(A_BOT), A_BOT), (256.0, 0.0))
    hp_r_above = offset_line(*hp_r_above, -gap)

    y_arm_l_full: Poly = [(y_out_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP), Y_TOP), (CX, Y_CROTCH), (STEM_L, Y_STEM)]
    y_upper_l = clip_halfplane(y_arm_l_full, *hp_l_above)

    y_arm_r_full: Poly = [(y_in_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP), Y_TOP), (STEM_R, Y_STEM), (CX, Y_CROTCH)]
    y_upper_r = clip_halfplane(y_arm_r_full, *hp_r_above)

    gap_x = gap * 2.0 / S3
    y_cut_cb = CB_BOT + gap  # 143.0
    x_l_at_cb_gap = a_in_l(y_cut_cb) + gap_x
    y_l_exit = 132.0 + 0.5 * S3 * (29.0 + gap_x)
    x_l_exit = y_out_l(y_l_exit)

    p_in_l = (y_in_l(y_cut_cb), y_cut_cb)
    p_gap_l = (x_l_at_cb_gap, y_cut_cb)
    p_exit_l = (x_l_exit, y_l_exit)
    p_exit_r = (256.0 - x_l_exit, y_l_exit)
    p_gap_r = (256.0 - x_l_at_cb_gap, y_cut_cb)
    p_in_r = (256.0 - y_in_l(y_cut_cb), y_cut_cb)

    lower_y_d = (
        f"M{fmt(p_in_l[0])} {fmt(p_in_l[1])}"
        f"H{fmt(p_gap_l[0])}"
        f"L{fmt(p_exit_l[0])} {fmt(p_exit_l[1])}"
        f"L{fmt(STEM_L)} {fmt(Y_STEM)}"
        f"V{fmt(Y_STEM + 6)}"
        f"Q{fmt(STEM_L)} {fmt(Y_FOOT_TOP)} {fmt(STEM_L - 6)} {fmt(Y_FOOT_TOP)}"
        f"H{fmt(FOOT_L)}V{fmt(Y_FOOT_BOT)}H{fmt(FOOT_R)}V{fmt(Y_FOOT_TOP)}"
        f"H{fmt(STEM_R + 6)}"
        f"Q{fmt(STEM_R)} {fmt(Y_FOOT_TOP)} {fmt(STEM_R)} {fmt(Y_STEM + 6)}"
        f"V{fmt(Y_STEM)}"
        f"L{fmt(p_exit_r[0])} {fmt(p_exit_r[1])}"
        f"L{fmt(p_gap_r[0])} {fmt(p_gap_r[1])}"
        f"H{fmt(p_in_r[0])}"
        f"L{fmt(CX)} {fmt(Y_CROTCH)}Z"
    )

    # Crisp restrained origami fold creases (light from top-left):
    # 1. Right-side serif foot fold crease + slim diagonal fold along lower-right stem pocket
    y_foot_crease: Poly = [(CX, Y_FOOT_TOP), (FOOT_R, Y_FOOT_TOP), (FOOT_R, Y_FOOT_BOT), (CX, Y_FOOT_BOT)]
    # Symmetrical slim top-cut shadow sliver on lower Y shoulders (under A's crossbar)
    y_notch_l: Poly = [p_in_l, p_gap_l, (p_gap_l[0] - 2.3, y_cut_cb + 4.0), (y_in_l(y_cut_cb + 4.0), y_cut_cb + 4.0)]
    y_notch_r: Poly = [p_gap_r, p_in_r, (y_in_r(y_cut_cb + 4.0), y_cut_cb + 4.0), (p_gap_r[0] + 2.3, y_cut_cb + 4.0)]
    a_cb_crease: Poly = [(a_in_l(CB_BOT - 3.5), CB_BOT - 3.5), (a_in_r(CB_BOT - 3.5), CB_BOT - 3.5), (a_in_r(CB_BOT), CB_BOT), (a_in_l(CB_BOT), CB_BOT)]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-labelledby="title">
  <title id="title">AnY · 折纸留白</title>
  <g id="y-papercut">
    <path fill="#257567" d="{path_d(y_upper_l)}"/>
    <path fill="#257567" d="{path_d(y_upper_r)}"/>
    <path fill="#257567" d="{lower_y_d}"/>
    <path fill="#174D44" d="{path_d(y_notch_l)}"/>
    <path fill="#174D44" d="{path_d(y_notch_r)}"/>
    <path fill="#174D44" d="{path_d(y_foot_crease)}"/>
  </g>
  <g id="a-papercut">
    <path fill="#F46038" fill-rule="evenodd" d="{base_a_path_d()}"/>
    <path fill="#C43F1D" d="{path_d(a_cb_crease)}"/>
  </g>
</svg>'''


def main() -> None:
    builders = [
        ("01-interlocked-ceramic.svg", build_01),
        ("02-layered-glass.svg", build_02),
        ("03-extruded-relief.svg", build_03),
        ("04-chiseled-metal.svg", build_04),
        ("05-perspective-satin.svg", build_05),
        ("06-papercut-craft.svg", build_06),
    ]
    for name, fn in builders:
        out = write_svg(name, fn())
        print(f"Wrote {out}")


if __name__ == "__main__":
    main()
