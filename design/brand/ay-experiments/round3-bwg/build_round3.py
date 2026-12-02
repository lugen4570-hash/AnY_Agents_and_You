#!/usr/bin/env python3
"""Generate Round 3 Black / White / Gold metallic colorways on the refined D chassis."""
from __future__ import annotations

import os
import sys
from typing import Dict, List

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
R2_DIR = os.path.abspath(os.path.join(OUT_DIR, "..", "round2-metallic"))
sys.path.insert(0, R2_DIR)
from build_round2 import render_svg  # noqa: E402

PALETTES: List[Dict[str, object]] = [
    {
        "file": "g1-obsidian-gold.svg",
        "title": "AnY · 曜石黑金（黑钛带银棱 Y × 18K 缎金 A）",
        "y_back": "#25292E",
        "y_lit": ["#9DA5AE", "#525861", "#2C3138"],
        "y_mid": ["#4B5159", "#24282E"],
        "y_dark": ["#2F343B", "#14171B"],
        "y_stem_lit": ["#747C86", "#3A4047"],
        "y_stem_dark": ["#262A30", "#121518"],
        "y_cap_l": "#D6DCE3",
        "y_cap_r": "#A4ACB5",
        "y_foot_bot": "#0D0F12",
        "shadow": "#0A0C0F",
        "a_back": "#C08C25",
        "a_lit": ["#FAE6A2", "#E3B64E", "#C18D24"],
        "a_dark": ["#A67218", "#6C450A"],
        "a_cb_top": "#FCEEB8",
        "a_cb_bot": "#633F08",
        "a_apex_cap": "#FBEAA8",
    },
    {
        "file": "g2-blackchrome-champagne.svg",
        "title": "AnY · 黑白铬金（高反差黑白铬 Y × 香槟金 A）",
        "y_back": "#474C54",
        "y_lit": ["#EDEFF2", "#C6CCD3", "#8E969F"],
        "y_mid": ["#9BA2AB", "#484E56"],
        "y_dark": ["#373C44", "#15181D"],
        "y_stem_lit": ["#D5DAE0", "#89919A"],
        "y_stem_dark": ["#2C3138", "#121519"],
        "y_cap_l": "#F2F4F7",
        "y_cap_r": "#CBD1D8",
        "y_foot_bot": "#0E1014",
        "shadow": "#0E1115",
        "a_back": "#B98D32",
        "a_lit": ["#F7E8B6", "#DFB75E", "#BA8C2E"],
        "a_dark": ["#9A6E1C", "#66450D"],
        "a_cb_top": "#FAEFCA",
        "a_cb_bot": "#5C3D0A",
        "a_apex_cap": "#F8ECC0",
    },
    {
        "file": "g3-whitegold-obsidian.svg",
        "title": "AnY · 铂白黑金（拉丝白金 Y × 金面黑脊 A）",
        "y_back": "#918C84",
        "y_lit": ["#EFECE6", "#CFCBC3", "#A49F96"],
        "y_mid": ["#B5B0A8", "#7B766E"],
        "y_dark": ["#736E67", "#48443F"],
        "y_stem_lit": ["#D8D4CC", "#9C978E"],
        "y_stem_dark": ["#635F58", "#3E3B36"],
        "y_cap_l": "#F3F0EA",
        "y_cap_r": "#DCD8D0",
        "y_foot_bot": "#34312D",
        "shadow": "#2B2825",
        "a_back": "#403628",
        "a_lit": ["#FCE498", "#E1B140", "#BC881E"],
        "a_dark": ["#4A433B", "#1A1816"],
        "a_cb_top": "#FDECB2",
        "a_cb_bot": "#161412",
        "a_apex_cap": "#FBE8A6",
    },
    {
        "file": "g4-gold-obsidian.svg",
        "title": "AnY · 鎏金曜黑（精磨鎏金 Y × 黑曜银棱 A）",
        "y_back": "#B88625",
        "y_lit": ["#F8E5A2", "#DFB24D", "#BA8723"],
        "y_mid": ["#CD9D39", "#926616"],
        "y_dark": ["#9C6F1A", "#61400B"],
        "y_stem_lit": ["#EAC368", "#B48322"],
        "y_stem_dark": ["#825A13", "#4F3408"],
        "y_cap_l": "#F6E8B8",
        "y_cap_r": "#E6C775",
        "y_foot_bot": "#472E06",
        "shadow": "#3B2605",
        "a_back": "#24282E",
        "a_lit": ["#CBD1D8", "#656D76", "#31373F"],
        "a_dark": ["#2C3138", "#121519"],
        "a_cb_top": "#E4E8ED",
        "a_cb_bot": "#0E1014",
        "a_apex_cap": "#E8ECEF",
    },
]


def main() -> None:
    for pal in PALETTES:
        path = os.path.join(OUT_DIR, str(pal["file"]))
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(render_svg(pal) + "\n")
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
