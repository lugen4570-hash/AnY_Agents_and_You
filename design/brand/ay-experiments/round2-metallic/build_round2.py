#!/usr/bin/env python3
"""Generate Round 2 metallic colorways on the refined D (chiseled-metal) chassis.

Geometry updates from Round 1 04-chiseled-metal.svg:
- Raised A crossbar (y = 117.0 .. 130.7) so A's crossbar bottom aligns flush with
  Y's inner V-pocket edges at (109.8, 130.7) and (146.2, 130.7), opening up the lower
  inverted quantifier counter.
- Dedicated vertical brushed gradients for Y's stem facets + solid backing silhouettes
  under facets to eliminate subpixel anti-aliasing seams.
- Crisp 2.2px machined bevel cap on A's apex.
"""
from __future__ import annotations

import math
import os
from typing import Dict, List, Sequence, Tuple

Point = Tuple[float, float]
Poly = List[Point]

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
CX = 128.0
S3 = math.sqrt(3.0)

# Master 60-degree Y skeleton
Y_TOP = 40.0
Y_STEM = 190.0
Y_FOOT_TOP = 202.0
Y_FOOT_BOT = 214.0
STEM_L = 114.0
STEM_R = 142.0
FOOT_L = 100.0
FOOT_R = 156.0
W_Y = 30.0

# Refined A skeleton with raised crossbar
A_TOP = 74.0
A_BOT = 170.0
A_APEX_L = 125.0
A_APEX_R = 131.0
W_A = 17.5
CB_TOP = 117.0
CB_BOT = 130.7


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
A_IN_APEX_Y = A_TOP + ((A_APEX_L + W_A) - CX) * S3  # 99.115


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


def y_backing_d() -> str:
    return (
        f"M{fmt(y_out_l(Y_TOP))} {fmt(Y_TOP)}"
        f"H{fmt(y_in_l(Y_TOP))}"
        f"L{fmt(CX)} {fmt(Y_CROTCH)}"
        f"L{fmt(y_in_r(Y_TOP))} {fmt(Y_TOP)}"
        f"H{fmt(y_out_r(Y_TOP))}"
        f"L{fmt(STEM_R)} {fmt(Y_STEM)}"
        f"V{fmt(Y_FOOT_TOP)}"
        f"H{fmt(FOOT_R)}V{fmt(Y_FOOT_BOT)}H{fmt(FOOT_L)}V{fmt(Y_FOOT_TOP)}"
        f"H{fmt(STEM_L)}V{fmt(Y_STEM)}Z"
    )


def a_backing_d() -> str:
    return (
        f"M{fmt(A_APEX_L)} {fmt(A_TOP)}"
        f"H{fmt(A_APEX_R)}"
        f"L{fmt(a_out_r(A_BOT))} {fmt(A_BOT)}"
        f"H{fmt(a_in_r(A_BOT))}"
        f"L{fmt(a_in_r(CB_BOT))} {fmt(CB_BOT)}"
        f"H{fmt(a_in_l(CB_BOT))}"
        f"L{fmt(a_in_l(A_BOT))} {fmt(A_BOT)}"
        f"H{fmt(a_out_l(A_BOT))}Z "
        f"M{fmt(CX)} {fmt(A_IN_APEX_Y)}"
        f"L{fmt(a_in_l(CB_TOP))} {fmt(CB_TOP)}"
        f"H{fmt(a_in_r(CB_TOP))}Z"
    )


PALETTES: List[Dict[str, object]] = [
    {
        "file": "d1-emerald-champagne.svg",
        "title": "AnY · 深翠阳极铝 × 香槟金",
        "y_back": "#1D695D",
        "y_lit": ["#6AD6C4", "#31A491", "#1F7B6C"],
        "y_mid": ["#2E9281", "#1B665A"],
        "y_dark": ["#207063", "#12473E"],
        "y_stem_lit": ["#45B4A1", "#237E6F"],
        "y_stem_dark": ["#185B50", "#0E3C35"],
        "y_cap_l": "#A4EAE0",
        "y_cap_r": "#74D0C2",
        "y_foot_bot": "#0C332C",
        "shadow": "#0A2A24",
        "a_back": "#B98324",
        "a_lit": ["#F7DF9A", "#E2B555", "#C38E2C"],
        "a_dark": ["#A8741E", "#754B0E"],
        "a_cb_top": "#FCE8AE",
        "a_cb_bot": "#6D440B",
        "a_apex_cap": "#FAE6AA",
    },
    {
        "file": "d2-gunmetal-copper.svg",
        "title": "AnY · 枪灰黑钛 × 红铜玫瑰金",
        "y_back": "#53626E",
        "y_lit": ["#BAC7D2", "#8696A4", "#62727F"],
        "y_mid": ["#788895", "#51606C"],
        "y_dark": ["#505F6B", "#313C46"],
        "y_stem_lit": ["#98A8B5", "#6B7C8A"],
        "y_stem_dark": ["#414E59", "#28323B"],
        "y_cap_l": "#D5DFE7",
        "y_cap_r": "#B0BECC",
        "y_foot_bot": "#232C34",
        "shadow": "#1B232A",
        "a_back": "#BD5630",
        "a_lit": ["#FDBB97", "#E47F54", "#C65B33"],
        "a_dark": ["#AB4724", "#732911"],
        "a_cb_top": "#FFCBA9",
        "a_cb_bot": "#68230D",
        "a_apex_cap": "#FFD0B2",
    },
    {
        "file": "d3-cobalt-gold.svg",
        "title": "AnY · 烤蓝钴钢 × 锻造琥珀金",
        "y_back": "#245D80",
        "y_lit": ["#8CD0EC", "#3E92BC", "#266D94"],
        "y_mid": ["#3E87AE", "#246185"],
        "y_dark": ["#276082", "#16405C"],
        "y_stem_lit": ["#56A4CA", "#2A7298"],
        "y_stem_dark": ["#1E4E6D", "#12344C"],
        "y_cap_l": "#BBE5F6",
        "y_cap_r": "#8AC9E4",
        "y_foot_bot": "#0F2F45",
        "shadow": "#0C283B",
        "a_back": "#C87A14",
        "a_lit": ["#FFE28A", "#ECA32D", "#CC7E16"],
        "a_dark": ["#AF630C", "#783D06"],
        "a_cb_top": "#FFECA6",
        "a_cb_bot": "#6E3705",
        "a_apex_cap": "#FFEDAC",
    },
    {
        "file": "d4-teal-crimson-anodized.svg",
        "title": "AnY · 阳极青玉 × 绯红铜铝",
        "y_back": "#1F6D66",
        "y_lit": ["#74D8CC", "#319F94", "#207970"],
        "y_mid": ["#339288", "#1F665F"],
        "y_dark": ["#216D66", "#144843"],
        "y_stem_lit": ["#48B4A9", "#247E75"],
        "y_stem_dark": ["#1A5B54", "#0F3D38"],
        "y_cap_l": "#AFEBE3",
        "y_cap_r": "#80D7CD",
        "y_foot_bot": "#0D3632",
        "shadow": "#0B302C",
        "a_back": "#C03B22",
        "a_lit": ["#FFA082", "#E4593B", "#C53D24"],
        "a_dark": ["#A82D18", "#731A0C"],
        "a_cb_top": "#FFB59D",
        "a_cb_bot": "#6A160A",
        "a_apex_cap": "#FFBBA4",
    },
    {
        "file": "d5-platinum-sapphire.svg",
        "title": "AnY · 暖铂钛金 × 宝石蓝阳极铝",
        "y_back": "#8F8578",
        "y_lit": ["#EBE4D8", "#C8BFB1", "#9F9587"],
        "y_mid": ["#B8AEA2", "#847B70"],
        "y_dark": ["#7B7267", "#534C43"],
        "y_stem_lit": ["#D4CCC0", "#A69D90"],
        "y_stem_dark": ["#6A6157", "#474038"],
        "y_cap_l": "#F4EFE6",
        "y_cap_r": "#DFD7CA",
        "y_foot_bot": "#3D3730",
        "shadow": "#332E28",
        "a_back": "#1D5FB5",
        "a_lit": ["#80C8FF", "#3484E0", "#1F60B7"],
        "a_dark": ["#1C56A0", "#11376E"],
        "a_cb_top": "#9FD6FF",
        "a_cb_bot": "#0E2F5E",
        "a_apex_cap": "#A8DBFF",
    },
    {
        "file": "d6-violet-brass.svg",
        "title": "AnY · 烟紫阳极钛 × 精磨黄铜",
        "y_back": "#53458F",
        "y_lit": ["#C4B9EC", "#8273C6", "#5D4F9E"],
        "y_mid": ["#7C6DB9", "#54478C"],
        "y_dark": ["#53468A", "#342A61"],
        "y_stem_lit": ["#9688D4", "#6658A8"],
        "y_stem_dark": ["#463A78", "#2B2252"],
        "y_cap_l": "#DDD7F6",
        "y_cap_r": "#B9ADE8",
        "y_foot_bot": "#251D47",
        "shadow": "#1F183D",
        "a_back": "#B58720",
        "a_lit": ["#FCE598", "#DBAF41", "#B68821"],
        "a_dark": ["#9C7117", "#6B4A0B"],
        "a_cb_top": "#FDECA8",
        "a_cb_bot": "#614208",
        "a_apex_cap": "#FDEEB0",
    },
]


def render_svg(pal: Dict[str, object]) -> str:
    y_mid_top_l = 0.5 * (y_out_l(Y_TOP) + y_in_l(Y_TOP))
    y_mid_top_r = 0.5 * (y_out_r(Y_TOP) + y_in_r(Y_TOP))
    y_arm_hub_l = (0.5 * (y_out_l(Y_CROTCH) + y_in_l(Y_CROTCH)), Y_CROTCH)
    y_arm_hub_r = (0.5 * (y_out_r(Y_CROTCH) + y_in_r(Y_CROTCH)), Y_CROTCH)
    y_stem_hub = (CX, 177.3)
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

    # Cast shadow from A (with raised crossbar) onto Y arms
    y_left_zone: Poly = [(y_out_l(Y_TOP), Y_TOP), (y_in_l(Y_TOP), Y_TOP), (CX, Y_CROTCH), (CX, Y_STEM), (STEM_L, Y_STEM)]
    y_right_zone: Poly = [(y_in_r(Y_TOP), Y_TOP), (y_out_r(Y_TOP), Y_TOP), (STEM_R, Y_STEM), (CX, Y_STEM), (CX, Y_CROTCH)]
    a_leg_l: Poly = [(A_APEX_L, A_TOP), (A_APEX_L + W_A, A_TOP), (a_in_l(A_BOT), A_BOT), (a_out_l(A_BOT), A_BOT)]
    a_leg_r: Poly = [(A_APEX_R - W_A, A_TOP), (A_APEX_R, A_TOP), (a_out_r(A_BOT), A_BOT), (a_in_r(A_BOT), A_BOT)]
    a_cb: Poly = [(a_in_l(CB_TOP), CB_TOP), (a_in_r(CB_TOP), CB_TOP), (a_in_r(CB_BOT), CB_BOT), (a_in_l(CB_BOT), CB_BOT)]

    sh_y = []
    for ap in (a_leg_l, a_leg_r, a_cb):
        shifted = translate(ap, 4.5, 5.0)
        for yz in (y_left_zone, y_right_zone):
            c = clip_convex(shifted, yz)
            if len(c) >= 3 and abs(poly_area(c)) > 1.0:
                sh_y.append(c)

    # A facets with crisp 2.2px machined top-cap bevel
    a_cap_h = 2.2
    a_cap_y = A_TOP + a_cap_h
    a_apex_cap: Poly = [(A_APEX_L, A_TOP), (A_APEX_R, A_TOP), (a_out_r(a_cap_y), a_cap_y), (a_out_l(a_cap_y), a_cap_y)]
    a_apex_mid = (CX, 0.5 * (A_TOP + A_IN_APEX_Y))
    cb_mid_y = 0.5 * (CB_TOP + CB_BOT)
    t_cb = (cb_mid_y - a_apex_mid[1]) / (A_BOT - a_apex_mid[1])
    a_bot_mid_l = (0.5 * (a_out_l(A_BOT) + a_in_l(A_BOT)), A_BOT)
    a_bot_mid_r = (0.5 * (a_out_r(A_BOT) + a_in_r(A_BOT)), A_BOT)
    a_cb_hub_l = (a_apex_mid[0] + t_cb * (a_bot_mid_l[0] - a_apex_mid[0]), cb_mid_y)
    a_cb_hub_r = (256.0 - a_cb_hub_l[0], cb_mid_y)

    a_l_outer: Poly = [(a_out_l(a_cap_y), a_cap_y), (CX, a_cap_y), a_apex_mid, a_cb_hub_l, a_bot_mid_l, (a_out_l(A_BOT), A_BOT)]
    a_l_inner_top: Poly = [a_apex_mid, (CX, A_IN_APEX_Y), (a_in_l(CB_TOP), CB_TOP), a_cb_hub_l]
    a_l_inner_bot: Poly = [a_cb_hub_l, (a_in_l(CB_BOT), CB_BOT), (a_in_l(A_BOT), A_BOT), a_bot_mid_l]
    a_r_inner_top: Poly = [a_apex_mid, a_cb_hub_r, (a_in_r(CB_TOP), CB_TOP), (CX, A_IN_APEX_Y)]
    a_r_inner_bot: Poly = [a_cb_hub_r, a_bot_mid_r, (a_in_r(A_BOT), A_BOT), (a_in_r(CB_BOT), CB_BOT)]
    a_r_outer: Poly = [(CX, a_cap_y), (a_out_r(a_cap_y), a_cap_y), (a_out_r(A_BOT), A_BOT), a_bot_mid_r, a_cb_hub_r, a_apex_mid]
    a_cb_top_f: Poly = [(a_in_l(CB_TOP), CB_TOP), (a_in_r(CB_TOP), CB_TOP), a_cb_hub_r, a_cb_hub_l]
    a_cb_bot_f: Poly = [a_cb_hub_l, a_cb_hub_r, (a_in_r(CB_BOT), CB_BOT), (a_in_l(CB_BOT), CB_BOT)]

    yl = pal["y_lit"]
    ym = pal["y_mid"]
    yd = pal["y_dark"]
    ysl = pal["y_stem_lit"]
    ysd = pal["y_stem_dark"]
    al = pal["a_lit"]
    ad = pal["a_dark"]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-labelledby="title">
  <title id="title">{pal["title"]}</title>
  <defs>
    <linearGradient id="m-lit" x1="28" y1="40" x2="145" y2="205" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{yl[0]}"/>
      <stop offset="0.48" stop-color="{yl[1]}"/>
      <stop offset="1" stop-color="{yl[2]}"/>
    </linearGradient>
    <linearGradient id="m-mid" x1="45" y1="40" x2="180" y2="195" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{ym[0]}"/>
      <stop offset="1" stop-color="{ym[1]}"/>
    </linearGradient>
    <linearGradient id="m-dark" x1="128" y1="40" x2="225" y2="210" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{yd[0]}"/>
      <stop offset="1" stop-color="{yd[1]}"/>
    </linearGradient>
    <linearGradient id="m-stem-lit" x1="100" y1="176" x2="128" y2="214" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{ysl[0]}"/>
      <stop offset="1" stop-color="{ysl[1]}"/>
    </linearGradient>
    <linearGradient id="m-stem-dark" x1="128" y1="176" x2="156" y2="214" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{ysd[0]}"/>
      <stop offset="1" stop-color="{ysd[1]}"/>
    </linearGradient>
    <linearGradient id="a-lit" x1="76" y1="74" x2="145" y2="170" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{al[0]}"/>
      <stop offset="0.48" stop-color="{al[1]}"/>
      <stop offset="1" stop-color="{al[2]}"/>
    </linearGradient>
    <linearGradient id="a-dark" x1="115" y1="78" x2="186" y2="170" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{ad[0]}"/>
      <stop offset="1" stop-color="{ad[1]}"/>
    </linearGradient>
  </defs>
  <g id="y-metallic-facets">
    <path fill="{pal["y_back"]}" d="{y_backing_d()}"/>
    <path fill="url(#m-lit)" d="{path_d(y_l_outer)}"/>
    <path fill="url(#m-mid)" d="{path_d(y_l_inner)}"/>
    <path fill="url(#m-lit)" d="{path_d(y_r_inner)}"/>
    <path fill="url(#m-dark)" d="{path_d(y_r_outer)}"/>
    <path fill="url(#m-stem-lit)" d="{path_d(y_stem_l)}"/>
    <path fill="url(#m-stem-dark)" d="{path_d(y_stem_r)}"/>
    <path fill="{pal["y_foot_bot"]}" d="{path_d(y_foot_bot_facet)}"/>
    <path fill="{pal["y_cap_l"]}" d="{path_d(y_l_cap)}"/>
    <path fill="{pal["y_cap_r"]}" d="{path_d(y_r_cap)}"/>
  </g>
  <g id="cast-shadow-on-y">
    {''.join(f'<path fill="{pal["shadow"]}" fill-opacity="0.62" d="{path_d(p)}"/>' for p in sh_y)}
  </g>
  <g id="a-metallic-facets">
    <path fill="{pal["a_back"]}" fill-rule="evenodd" d="{a_backing_d()}"/>
    <path fill="url(#a-lit)" d="{path_d(a_l_outer)}"/>
    <path fill="url(#a-dark)" d="{path_d(a_l_inner_top)}"/>
    <path fill="url(#a-dark)" d="{path_d(a_l_inner_bot)}"/>
    <path fill="url(#a-lit)" d="{path_d(a_r_inner_top)}"/>
    <path fill="url(#a-lit)" d="{path_d(a_r_inner_bot)}"/>
    <path fill="url(#a-dark)" d="{path_d(a_r_outer)}"/>
    <path fill="{pal["a_cb_top"]}" d="{path_d(a_cb_top_f)}"/>
    <path fill="{pal["a_cb_bot"]}" d="{path_d(a_cb_bot_f)}"/>
    <path fill="{pal["a_apex_cap"]}" d="{path_d(a_apex_cap)}"/>
  </g>
</svg>'''


def main() -> None:
    for pal in PALETTES:
        path = os.path.join(OUT_DIR, str(pal["file"]))
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(render_svg(pal) + "\n")
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
