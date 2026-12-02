#!/usr/bin/env python3
"""Generate Round 4: Grey rounded-square background + Black Y + Gold A on refined D chassis."""
from __future__ import annotations

import os
import re
import sys
from typing import Dict, List

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
R2_DIR = os.path.abspath(os.path.join(OUT_DIR, "..", "round2-metallic"))
sys.path.insert(0, R2_DIR)
from build_round2 import render_svg, y_backing_d  # noqa: E402


def rounded_rect_d(x: float, y: float, w: float, h: float, r: float, ccw: bool = False) -> str:
    """Return closed path for rounded rectangle; ccw=True winds opposite for evenodd/nonzero holes."""
    if not ccw:
        return (
            f"M{x + r:g} {y:g} H{x + w - r:g} A{r:g} {r:g} 0 0 1 {x + w:g} {y + r:g}"
            f" V{y + h - r:g} A{r:g} {r:g} 0 0 1 {x + w - r:g} {y + h:g}"
            f" H{x + r:g} A{r:g} {r:g} 0 0 1 {x:g} {y + h - r:g}"
            f" V{y + r:g} A{r:g} {r:g} 0 0 1 {x + r:g} {y:g} Z"
        )
    return (
        f"M{x + r:g} {y:g} A{r:g} {r:g} 0 0 0 {x:g} {y + r:g}"
        f" V{y + h - r:g} A{r:g} {r:g} 0 0 0 {x + r:g} {y + h:g}"
        f" H{x + w - r:g} A{r:g} {r:g} 0 0 0 {x + w:g} {y + h - r:g}"
        f" V{y + r:g} A{r:g} {r:g} 0 0 0 {x + w - r:g} {y:g} Z"
    )


PALETTES: List[Dict[str, object]] = [
    {
        "file": "k1-mist-grey.svg",
        "title": "AnY · 浅银雾灰 × 曜黑金",
        "tile_bg": ["#E2E6E9", "#D3D8DD", "#C5CCD2"],
        "tile_rim": ["#EEF1F3", "#AEB6BE"],
        "tile_shadow": "#7E8790",
        "y_back": "#1B1E23",
        "y_lit": ["#5A6069", "#2C3037", "#16191D"],
        "y_mid": ["#333840", "#171A1F"],
        "y_dark": ["#20242A", "#0C0E11"],
        "y_stem_lit": ["#454B53", "#1F2329"],
        "y_stem_dark": ["#1A1D22", "#0B0D10"],
        "y_cap_l": "#818892",
        "y_cap_r": "#5D646E",
        "y_foot_bot": "#080A0C",
        "shadow": "#07080A",
        "a_back": "#C28D22",
        "a_lit": ["#FCE7A2", "#E3B548", "#BF8A1E"],
        "a_dark": ["#A26E14", "#684108"],
        "a_cb_top": "#FDEFB8",
        "a_cb_bot": "#5C3806",
        "a_apex_cap": "#FBEAA8",
    },
    {
        "file": "k2-warm-concrete.svg",
        "title": "AnY · 暖水泥灰 × 炭黑鎏金",
        "tile_bg": ["#D6D2CA", "#C5C0B7", "#B4AEA4"],
        "tile_rim": ["#E5E2DC", "#9B958B"],
        "tile_shadow": "#6E6960",
        "y_back": "#1A1917",
        "y_lit": ["#54514C", "#292724", "#151412"],
        "y_mid": ["#312F2C", "#161513"],
        "y_dark": ["#1F1E1C", "#0C0B0A"],
        "y_stem_lit": ["#43403C", "#1E1D1B"],
        "y_stem_dark": ["#191816", "#0B0A09"],
        "y_cap_l": "#7B7770",
        "y_cap_r": "#5A5650",
        "y_foot_bot": "#080707",
        "shadow": "#070606",
        "a_back": "#C48316",
        "a_lit": ["#FFE394", "#E8AA32", "#C48215"],
        "a_dark": ["#A4650C", "#6A3D05"],
        "a_cb_top": "#FFECA8",
        "a_cb_bot": "#5E3504",
        "a_apex_cap": "#FFEDA6",
    },
    {
        "file": "k3-brushed-aluminum.svg",
        "title": "AnY · 拉丝中灰金属 × 镜面黑金",
        "tile_bg": ["#C4CBD1", "#A8B1B9", "#919BA4"],
        "tile_rim": ["#DCE1E6", "#747E88"],
        "tile_shadow": "#4F5861",
        "y_back": "#181B20",
        "y_lit": ["#6D747E", "#30353D", "#15181C"],
        "y_mid": ["#353B43", "#15181D"],
        "y_dark": ["#1E2228", "#0A0C0F"],
        "y_stem_lit": ["#525861", "#22262C"],
        "y_stem_dark": ["#191C22", "#090B0E"],
        "y_cap_l": "#99A1AC",
        "y_cap_r": "#6F7782",
        "y_foot_bot": "#07080A",
        "shadow": "#060709",
        "a_back": "#C49326",
        "a_lit": ["#FBEFA8", "#E7BC55", "#C39125"],
        "a_dark": ["#A37317", "#694509"],
        "a_cb_top": "#FAF0BC",
        "a_cb_bot": "#5E3C07",
        "a_apex_cap": "#FAEEB6",
    },
    {
        "file": "k4-graphite-slate.svg",
        "title": "AnY · 石墨中深灰 × 深黑亮金",
        "tile_bg": ["#949CA4", "#7C848D", "#687079"],
        "tile_rim": ["#B0B8C0", "#515860"],
        "tile_shadow": "#2F353B",
        "y_back": "#171A1F",
        "y_lit": ["#7D8690", "#353B43", "#16191E"],
        "y_mid": ["#373D45", "#15181D"],
        "y_dark": ["#1D2127", "#0A0C0F"],
        "y_stem_lit": ["#5D656F", "#252A31"],
        "y_stem_dark": ["#181C21", "#090B0E"],
        "y_cap_l": "#B4BCC5",
        "y_cap_r": "#848D96",
        "y_foot_bot": "#07080A",
        "shadow": "#060709",
        "a_back": "#CC941E",
        "a_lit": ["#FFEDA8", "#F0BF4A", "#CC941F"],
        "a_dark": ["#AD7614", "#704808"],
        "a_cb_top": "#FCF2BE",
        "a_cb_bot": "#633F06",
        "a_apex_cap": "#FBF0B6",
    },
]


def wrap_grey_tile(pal: Dict[str, object]) -> str:
    inner_svg = render_svg(pal)
    defs_match = re.search(r"<defs>(.*?)</defs>", inner_svg, flags=re.S)
    body_match = re.search(r"</defs>\s*(.*)\s*</svg>$", inner_svg, flags=re.S)
    assert defs_match and body_match
    emblem_defs = defs_match.group(1).strip()
    emblem_body = body_match.group(1).strip()

    tbg = pal["tile_bg"]
    trim = pal["tile_rim"]
    rim_frame_d = rounded_rect_d(0, 0, 256, 256, 56) + " " + rounded_rect_d(2.5, 2.5, 251, 251, 53.5, ccw=True)
    y_mount_shadow = f'<path fill="{pal["tile_shadow"]}" fill-opacity="0.22" d="{y_backing_d()}" transform="translate(3.5 5)"/>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" role="img" aria-labelledby="title">
  <title id="title">{pal["title"]}</title>
  <defs>
    <linearGradient id="tile-bg" x1="20" y1="12" x2="236" y2="244" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{tbg[0]}"/>
      <stop offset="0.52" stop-color="{tbg[1]}"/>
      <stop offset="1" stop-color="{tbg[2]}"/>
    </linearGradient>
    <linearGradient id="tile-rim" x1="18" y1="14" x2="238" y2="242" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="{trim[0]}"/>
      <stop offset="1" stop-color="{trim[1]}"/>
    </linearGradient>
    {emblem_defs}
  </defs>
  <g id="grey-tile">
    <rect x="0" y="0" width="256" height="256" rx="56" fill="url(#tile-bg)"/>
    <path fill="url(#tile-rim)" fill-rule="evenodd" d="{rim_frame_d}"/>
  </g>
  <g id="emblem" transform="translate(128 126) scale(0.82) translate(-128 -127)">
    {y_mount_shadow}
    {emblem_body}
  </g>
</svg>'''


def main() -> None:
    for pal in PALETTES:
        path = os.path.join(OUT_DIR, str(pal["file"]))
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(wrap_grey_tile(pal) + "\n")
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
