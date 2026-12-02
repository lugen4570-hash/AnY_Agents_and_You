#!/usr/bin/env python3
"""Build Round 5 (K1 Mist Grey + Penrose Impossible Structure + High-Gloss 3D Metal) boards."""
from __future__ import annotations

import os
import re

DIR = os.path.dirname(os.path.abspath(__file__))
K1_PATH = os.path.abspath(os.path.join(DIR, "..", "round4-grey-bg", "k1-mist-grey.svg"))
WORDMARK_PATH = os.path.abspath(os.path.join(DIR, "..", "..", "..", "..", "static", "wordmark.svg"))

VARIANTS = [
    {
        "code": "P1",
        "file": "p1-penrose-extruded.svg",
        "name": "彭罗斯立体方钢",
        "en": "3D Extruded Penrose Interlock",
        "struct": "Penrose 三折 A + 左右一前一后穿插 + Y 裤裆反转",
        "gloss": "9px 等轴厚壁 + 液态黑铬反射带 + 银白锐棱",
        "note": "三维体量与不可能循环最均衡：Y 具备完整等轴厚壁与高光折面，左被 A 压住、右从 A 上跨过。",
    },
    {
        "code": "P2",
        "file": "p2-penrose-diamond.svg",
        "name": "莫比乌斯钻切",
        "en": "Mobius Diamond-Cut Black Chrome",
        "struct": "Penrose A + 莫比乌斯三折带交叉扭转",
        "gloss": "三棱镜钻切折面 + 极致黑铬高光 + 无外扩轮廓",
        "note": "外轮廓零膨胀，靠 Y 臂三道钻切镜面在裤裆处对调明暗形成莫比乌斯扭结，16px–28px 极利落。",
    },
    {
        "code": "P3",
        "file": "p3-penrose-stairs.svg",
        "name": "彭罗斯阶梯浮雕",
        "en": "Stepped Penrose-Stairs 3D Beams",
        "struct": "双阶内凹台阶 Y + 3D 挤出 Penrose 金梁 A",
        "gloss": "10px 厚重方钢 + 双阶台座 + 双层亮铬斜反射",
        "note": "最具「彭罗斯楼梯」建筑阶梯感：Y 与 A 同时拥有三维金属厚壁与平行台阶折面，App 大图标冲击力最强。",
    },
]


def load_inline_svg(path: str, prefix: str, css_class: str = "") -> str:
    raw = open(path, encoding="utf-8").read().strip()
    raw = re.sub(r"<\?xml[^>]*\?>|<!DOCTYPE[^>]*>", "", raw, flags=re.I)
    raw = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{prefix}-{m.group(1)}"', raw)
    raw = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{prefix}-{m.group(1)})", raw)
    raw = re.sub(r'(xlink:href|href)="#([^"]+)"', lambda m: f'{m.group(1)}="#{prefix}-{m.group(2)}"', raw)
    if css_class:
        raw = re.sub(r"<svg\b", f'<svg class="{css_class}"', raw, count=1)
    return raw


def load_wordmark(color: str, prefix: str) -> str:
    raw = open(WORDMARK_PATH, encoding="utf-8").read().strip()
    raw = raw.replace("#18302B", color)
    raw = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{prefix}-{m.group(1)}"', raw)
    raw = re.sub(r"<svg\b", '<svg class="wm-svg"', raw, count=1)
    return raw


BASE_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{
  background:#FAF9F5;
  color:#18302B;
  font-family:"PingFang SC","Microsoft YaHei UI","Segoe UI",system-ui,sans-serif;
  -webkit-font-smoothing:antialiased;
}
.page{width:1800px;padding:38px 52px 42px}
.hdr{display:flex;align-items:flex-end;justify-content:space-between;padding-bottom:18px;border-bottom:1.5px solid #DCE6E0;margin-bottom:22px}
.hdr h1{font-size:31px;font-weight:750;letter-spacing:-0.02em;color:#18302B}
.hdr p{margin-top:6px;font-size:14.5px;color:#526B65}
.hdr-meta{display:flex;gap:10px;align-items:center}
.pill{font-size:12.5px;font-weight:600;padding:6px 12px;border-radius:999px;background:#EDF4F0;border:1px solid #DCE6E0;color:#18302B}
"""


def build_overview() -> str:
    cards_html = []
    for i, v in enumerate(VARIANTS):
        svg_path = os.path.join(DIR, v["file"])
        cards_html.append(f"""
        <article class="card">
          <div class="card-top">
            <div class="title-wrap">
              <span class="badge">{v["code"]}</span>
              <div>
                <h2>{v["name"]}</h2>
                <span class="en">{v["en"]}</span>
              </div>
            </div>
          </div>
          <div class="axes">
            <span class="ax"><b>结构</b>{v["struct"]}</span>
            <span class="ax"><b>光泽</b>{v["gloss"]}</span>
          </div>
          <div class="stage-row">
            <div class="stage light">
              <span class="st-lbl">浅色侧栏 #F2F7F4</span>
              {load_inline_svg(svg_path, f"ov-l-{i}", "mark-lg")}
            </div>
            <div class="stage dark">
              <span class="st-lbl">深色侧栏 #142328</span>
              {load_inline_svg(svg_path, f"ov-d-{i}", "mark-md")}
            </div>
          </div>
          <div class="mid-row">
            <div class="lockups">
              <div class="lk light">
                {load_inline_svg(svg_path, f"lk-l-{i}", "mark-28")}
                {load_wordmark("#18302B", f"wm-l-{i}")}
              </div>
              <div class="lk dark">
                {load_inline_svg(svg_path, f"lk-d-{i}", "mark-28")}
                {load_wordmark("#F3F2E7", f"wm-d-{i}")}
              </div>
            </div>
            <div class="scales">
              <div class="sc">{load_inline_svg(svg_path, f"sc64-{i}", "mark-64")}<span>64px</span></div>
              <div class="sc">{load_inline_svg(svg_path, f"sc32-{i}", "mark-32")}<span>32px</span></div>
              <div class="sc">{load_inline_svg(svg_path, f"sc16-{i}", "mark-16")}<span>16px</span></div>
            </div>
          </div>
          <p class="note">{v["note"]}</p>
        </article>
        """)

    html = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>AnY 客户端标志 · 彭罗斯不可能结构 × 高光三维金属（第五轮）</title>
<style>
""" + BASE_CSS + """
.baseline{
  display:flex;align-items:center;justify-content:space-between;gap:24px;
  background:#FFFFFF;border:1.5px solid #DCE6E0;border-radius:16px;padding:15px 24px;margin-bottom:22px;
}
.base-left{display:flex;align-items:center;gap:18px}
.base-tag{font-size:12px;font-weight:700;padding:4px 10px;border-radius:6px;background:#E2EEE9;color:#18302B;letter-spacing:.03em;flex:none}
.base-title{font-size:16px;font-weight:700;color:#18302B}
.base-diag{font-size:13.5px;color:#526B65;margin-top:3px}
.base-samples{display:flex;align-items:center;gap:14px}
.base-box{width:88px;height:88px;border-radius:14px;display:grid;place-items:center;border:1px solid #DCE6E0}
.base-box.light{background:#F2F7F4}
.base-box.dark{background:#142328;border-color:#284148}
.base-box svg{width:70px;height:70px}
.arrow{font-size:22px;font-weight:700;color:#758C86;padding:0 4px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}
.card{
  background:#FFFFFF;border:1.5px solid #DCE6E0;border-radius:18px;padding:20px 22px;
  display:flex;flex-direction:column;gap:13px;box-shadow:0 2px 12px rgba(24,48,43,.04);
}
.card-top{display:flex;align-items:center;justify-content:space-between;gap:10px}
.title-wrap{display:flex;align-items:center;gap:11px}
.badge{
  width:34px;height:34px;border-radius:9px;background:#14181F;color:#FAF0C2;
  display:grid;place-items:center;font-weight:750;font-size:14px;flex:none;
}
.card h2{font-size:18px;font-weight:750;color:#18302B;line-height:1.2}
.card .en{display:block;font-size:12px;font-weight:500;color:#758C86;margin-top:2px}
.axes{display:flex;flex-direction:column;gap:6px;min-height:54px}
.ax{font-size:11.5px;color:#39524C;background:#F2F7F4;border:1px solid #DCE6E0;border-radius:6px;padding:3px 9px}
.ax b{color:#18302B;margin-right:6px;font-weight:700}
.stage-row{display:grid;grid-template-columns:1.45fr 1fr;gap:12px}
.stage{position:relative;border-radius:14px;height:256px;display:grid;place-items:center;border:1px solid #DCE6E0}
.stage.light{background:#F2F7F4}
.stage.dark{background:#142328;border-color:#284148}
.st-lbl{position:absolute;top:10px;left:12px;font-size:10.5px;font-weight:600;opacity:.68}
.stage.light .st-lbl{color:#526B65}
.stage.dark .st-lbl{color:#9BB6B4}
.mark-lg{width:206px;height:206px}
.mark-md{width:136px;height:136px}
.mid-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 0 6px;border-top:1px solid #EDF4F0;border-bottom:1px solid #EDF4F0}
.lockups{display:flex;flex-direction:column;gap:7px}
.lk{display:flex;align-items:center;gap:9px;padding:6px 11px;border-radius:9px;border:1px solid #DCE6E0}
.lk.light{background:#F2F7F4}
.lk.dark{background:#142328;border-color:#284148}
.mark-28{width:28px;height:28px;flex:none}
.wm-svg{width:54px;height:auto;display:block}
.scales{display:flex;align-items:flex-end;gap:14px}
.sc{display:flex;flex-direction:column;align-items:center;gap:5px}
.sc span{font-size:10.5px;color:#758C86;font-family:ui-monospace,Consolas,monospace}
.mark-64{width:64px;height:64px}
.mark-32{width:32px;height:32px}
.mark-16{width:16px;height:16px}
.note{font-size:13px;line-height:1.5;color:#526B65;min-height:40px}
</style>
</head>
<body>
<div class="page">
  <header class="hdr">
    <div>
      <h1>AnY 客户端标志 · K1 彭罗斯不可能结构 × 高光三维金属（第五轮）</h1>
      <p>沿用 K1 浅银雾灰铭牌 · 将 A 重构为严谨彭罗斯三折三角，Y 与 A 左右一前一后交叉互锁，并全面强化黑铬三维体量与金属光泽</p>
    </div>
    <div class="hdr-meta">
      <span class="pill">左 A 压 Y · 右 Y 压 A 互锁</span>
      <span class="pill">液态黑铬 × 18K 精磨金</span>
    </div>
  </header>

  <section class="baseline">
    <div class="base-left">
      <span class="base-tag">ROUND 4 K1 → ROUND 5</span>
      <div>
        <div class="base-title">立体度与结构升级：K1 原版（偏哑光平切棱）→ 第五轮 P1–P3（真三维厚壁 + 彭罗斯循环 + 高光黑铬）</div>
        <div class="base-diag">左斜边 A 从 Y 前面压过，右斜边 Y 从 A 前面跨过（金色右脚从下方穿出）；A 与 Y 共同构成闭环不可能空间，Y 侧壁与高光反射带显著增强三维金属体积感。</div>
      </div>
    </div>
    <div class="base-samples">
      <div class="base-box light" title="第四轮 K1 原版">""" + load_inline_svg(K1_PATH, "r4-k1") + """</div>
      <span class="arrow">→</span>
      <div class="base-box light" title="第五轮 P1 彭罗斯立体方钢">""" + load_inline_svg(os.path.join(DIR, "p1-penrose-extruded.svg"), "r5-p1-l") + """</div>
      <div class="base-box dark" title="第五轮 P1 深色环境">""" + load_inline_svg(os.path.join(DIR, "p1-penrose-extruded.svg"), "r5-p1-d") + """</div>
    </div>
  </section>

  <main class="grid">
    """ + "".join(cards_html) + """
  </main>
</div>
</body>
</html>"""
    out = os.path.join(DIR, "board-round5-overview.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def build_stress_test() -> str:
    cols = [{"code": "R4-K1", "name": "K1 原版", "path": K1_PATH}] + [
        {"code": v["code"], "name": v["name"], "path": os.path.join(DIR, v["file"])}
        for v in VARIANTS
    ]
    col_headers = "".join(f'<div class="col-hd"><span class="b">{c["code"]}</span>{c["name"]}</div>' for c in cols)

    dock_cells = []
    grey_cells = []
    tab_cells = []
    for i, c in enumerate(cols):
        p = c["path"]
        dock_cells.append(f"""
        <div class="cell">
          <div class="dock-pair">
            <div class="dock light">{load_inline_svg(p, f"dk-l-{i}", "d-svg")}</div>
            <div class="dock dark">{load_inline_svg(p, f"dk-d-{i}", "d-svg")}</div>
            <div class="dock obsidian">{load_inline_svg(p, f"dk-o-{i}", "d-svg")}</div>
          </div>
        </div>""")
        grey_cells.append(f"""
        <div class="cell">
          <div class="grey-box">{load_inline_svg(p, f"gr-{i}", "m64 grey")}</div>
        </div>""")
        tab_cells.append(f"""
        <div class="cell tabs">
          <div class="tab light">{load_inline_svg(p, f"tb-l-{i}", "m16")}<span>AnY — 会议室</span></div>
          <div class="tab dark">{load_inline_svg(p, f"tb-d-{i}", "m16")}<span>AnY — 会议室</span></div>
        </div>""")

    html = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>AnY 客户端标志 · 第五轮彭罗斯高光压力测试</title>
<style>
""" + BASE_CSS + """
.row-card{
  background:#FFFFFF;border:1.5px solid #DCE6E0;border-radius:16px;padding:22px 26px;margin-bottom:22px;
}
.row-title{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:16px}
.row-title h2{font-size:17px;font-weight:700;color:#18302B}
.row-title span{font-size:12.5px;color:#526B65}
.cols{display:grid;grid-template-columns:repeat(4,1fr);gap:24px;align-items:center}
.col-hd{text-align:center;font-size:14px;font-weight:700;color:#18302B;display:flex;align-items:center;justify-content:center;gap:7px;padding-bottom:8px}
.col-hd .b{font-size:11px;padding:2px 8px;border-radius:6px;background:#14181F;color:#FAF0C2}
.cell{display:flex;justify-content:center;align-items:center}
.dock-pair{display:flex;gap:12px}
.dock{width:92px;height:92px;border-radius:16px;display:grid;place-items:center}
.dock.light{background:#FCFBF7;border:1.5px solid #DCE6E0}
.dock.dark{background:#132328;border:1.5px solid #284148}
.dock.obsidian{background:#111316;border:1.5px solid #2A2E35}
.d-svg{width:70px;height:70px;filter:drop-shadow(0 3px 7px rgba(0,0,0,.18))}
.grey-box{width:152px;height:108px;border-radius:12px;background:#F2F7F4;border:1px solid #DCE6E0;display:grid;place-items:center}
.m64{width:78px;height:78px}
.grey{filter:grayscale(1)}
.tabs{flex-direction:column;gap:10px}
.tab{width:100%;display:flex;align-items:center;gap:8px;padding:9px 13px;border-radius:10px;font-size:12.5px;font-weight:600}
.tab.light{background:#FFFFFF;border:1px solid #DCE6E0;color:#18302B;box-shadow:0 2px 6px rgba(24,48,43,.05)}
.tab.dark{background:#192C32;border:1px solid #284148;color:#F3F2E7}
.m16{width:16px;height:16px;flex:none}
.tab span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
</style>
</head>
<body>
<div class="page">
  <header class="hdr">
    <div>
      <h1>AnY 客户端标志 · 第五轮彭罗斯高光压力测试</h1>
      <p>将「R4-K1 原版」与「P1 / P2 / P3」直接置于白 / 墨蓝 / 纯黑任务栏、去色灰度与 16px 标签页下检验三维光泽与互锁清晰度</p>
    </div>
    <div class="hdr-meta">
      <span class="pill">三底色任务栏实测</span>
      <span class="pill">高光灰度 + 16px 实测</span>
    </div>
  </header>

  <section class="row-card">
    <div class="row-title">
      <h2>1 · 直接贴放白 / 墨蓝 / 纯黑桌面与任务栏实测</h2>
      <span>明显可见 P1 / P3 的三维立体厚壁与 P2 的钻切镜面反光比 K1 原版金属体积感大幅提升</span>
    </div>
    <div class="cols" style="margin-bottom:10px">""" + col_headers + """</div>
    <div class="cols">""" + "".join(dock_cells) + """</div>
  </section>

  <section class="row-card">
    <div class="row-title">
      <h2>2 · 灰度明度分离度测试（验证彭罗斯三折面与液态黑铬反光带）</h2>
      <span>脱色后依然可见清晰的金属光带、3D 侧面与左右交叉投影层次</span>
    </div>
    <div class="cols">""" + "".join(grey_cells) + """</div>
  </section>

  <section class="row-card" style="margin-bottom:0">
    <div class="row-title">
      <h2>3 · 16px 浏览器标签页 / 侧栏极小尺寸实测</h2>
      <span>检验 16×16 实测尺寸下左右交叉穿插与 A 右脚出脚是否依然辨识明确</span>
    </div>
    <div class="cols">""" + "".join(tab_cells) + """</div>
  </section>
</div>
</body>
</html>"""
    out = os.path.join(DIR, "board-round5-stress.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def main() -> None:
    print("Wrote", build_overview())
    print("Wrote", build_stress_test())


if __name__ == "__main__":
    main()
