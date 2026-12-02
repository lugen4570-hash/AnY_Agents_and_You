#!/usr/bin/env python3
"""Build Round 3 Black / White / Gold comparison & stress-test boards."""
from __future__ import annotations

import os
import re

DIR = os.path.dirname(os.path.abspath(__file__))
R1_D_PATH = os.path.abspath(os.path.join(DIR, "..", "04-chiseled-metal.svg"))
WORDMARK_PATH = os.path.abspath(os.path.join(DIR, "..", "..", "..", "..", "static", "wordmark.svg"))

VARIANTS = [
    {
        "code": "G1",
        "file": "g1-obsidian-gold.svg",
        "name": "曜石黑金",
        "en": "Obsidian Black × 18K Satin Gold",
        "y_mat": "PVD 曜石黑钛（带银白切棱）",
        "a_mat": "18K 缎面黄金",
        "swatches": ["#14171B", "#D6DCE3", "#E3B64E"],
        "note": "最经典的黑金主从：黑钛 Y 以冷银斜棱在深色背景稳稳立住轮廓，18K 缎金 A 居正中提亮视觉焦点。",
    },
    {
        "code": "G2",
        "file": "g2-blackchrome-champagne.svg",
        "name": "黑白铬金",
        "en": "High-Contrast Black Chrome × Champagne",
        "y_mat": "高反差黑白铬（亮银受光 × 钢琴黑背光）",
        "a_mat": "拉丝香槟金",
        "swatches": ["#EDEFF2", "#15181D", "#DFB75E"],
        "note": "真正同时集齐白、黑、金三色张力：受光面极亮银白、暗面沉入钢琴黑，浅色与深色 UI 都不丢边。",
    },
    {
        "code": "G3",
        "file": "g3-whitegold-obsidian.svg",
        "name": "铂白黑金",
        "en": "Brushed White Gold × Gold-Obsidian A",
        "y_mat": "拉丝珍珠白金（石墨灰暗棱托底）",
        "a_mat": "鎏金受光 × 黑曜背光双拼",
        "swatches": ["#EFECE6", "#1A1816", "#E1B140"],
        "note": "轻奢明快取向：温润铂白 Y 托举金黑双色精雕 A，在浅色端优雅克制、深色端呈现高级雕塑感。",
    },
    {
        "code": "G4",
        "file": "g4-gold-obsidian.svg",
        "name": "鎏金曜黑",
        "en": "Brushed Gold Y × Obsidian Silver A",
        "y_mat": "精磨鎏金（温润拉丝金）",
        "a_mat": "黑曜石 × 亮银顶棱",
        "swatches": ["#DFB24D", "#121519", "#E4E8ED"],
        "note": "主从反转：大面积鎏金 Y 作底座承载冷峻的黑曜银棱 A，像一枚精密腕表表扣徽章，极具权威感。",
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
.page{width:1800px;padding:40px 52px 44px}
.hdr{display:flex;align-items:flex-end;justify-content:space-between;padding-bottom:20px;border-bottom:1.5px solid #DCE6E0;margin-bottom:24px}
.hdr h1{font-size:32px;font-weight:750;letter-spacing:-0.02em;color:#18302B}
.hdr p{margin-top:6px;font-size:15px;color:#526B65}
.hdr-meta{display:flex;gap:10px;align-items:center}
.pill{font-size:12.5px;font-weight:600;padding:6px 12px;border-radius:999px;background:#EDF4F0;border:1px solid #DCE6E0;color:#18302B}
"""


def build_overview() -> str:
    cards_html = []
    for i, v in enumerate(VARIANTS):
        svg_path = os.path.join(DIR, v["file"])
        swatches = "".join(f'<span class="sw" style="background:{c}" title="{c}"></span>' for c in v["swatches"])
        cards_html.append(f"""
        <article class="card">
          <div class="card-top">
            <div class="title-wrap">
              <span class="badge">{v["code"]}</span>
              <div>
                <h2>{v["name"]} <span class="en">{v["en"]}</span></h2>
              </div>
            </div>
            <div class="swatches">{swatches}</div>
          </div>
          <div class="axes">
            <span class="ax"><b>Y</b>{v["y_mat"]}</span>
            <span class="ax"><b>A</b>{v["a_mat"]}</span>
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
<title>AnY 客户端标志 · 黑白金金属色深化</title>
<style>
""" + BASE_CSS + """
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:26px}
.card{
  background:#FFFFFF;border:1.5px solid #DCE6E0;border-radius:18px;padding:22px 26px;
  display:flex;flex-direction:column;gap:14px;box-shadow:0 2px 12px rgba(24,48,43,.04);
}
.card-top{display:flex;align-items:center;justify-content:space-between;gap:12px}
.title-wrap{display:flex;align-items:center;gap:12px}
.badge{
  width:34px;height:34px;border-radius:9px;background:#14171B;color:#FAF9F5;
  display:grid;place-items:center;font-weight:750;font-size:14px;flex:none;
}
.card h2{font-size:20px;font-weight:750;color:#18302B;line-height:1.2}
.card .en{font-size:13px;font-weight:500;color:#758C86;margin-left:8px}
.swatches{display:flex;gap:6px}
.sw{width:14px;height:14px;border-radius:50%;border:1px solid rgba(0,0,0,.14)}
.axes{display:flex;flex-wrap:wrap;gap:8px;min-height:28px;align-content:flex-start}
.ax{font-size:12px;color:#39524C;background:#F2F7F4;border:1px solid #DCE6E0;border-radius:6px;padding:4px 10px}
.ax b{color:#18302B;margin-right:6px;font-weight:700}
.stage-row{display:grid;grid-template-columns:1.35fr 1fr;gap:14px}
.stage{position:relative;border-radius:14px;height:252px;display:grid;place-items:center;border:1px solid #DCE6E0}
.stage.light{background:#F2F7F4}
.stage.dark{background:#142328;border-color:#284148}
.st-lbl{position:absolute;top:10px;left:12px;font-size:11px;font-weight:600;opacity:.68}
.stage.light .st-lbl{color:#526B65}
.stage.dark .st-lbl{color:#9BB6B4}
.mark-lg{width:204px;height:204px}
.mark-md{width:154px;height:154px}
.mid-row{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:10px 0 6px;border-top:1px solid #EDF4F0;border-bottom:1px solid #EDF4F0}
.lockups{display:flex;gap:10px}
.lk{display:flex;align-items:center;gap:9px;padding:7px 13px;border-radius:10px;border:1px solid #DCE6E0}
.lk.light{background:#F2F7F4}
.lk.dark{background:#142328;border-color:#284148}
.mark-28{width:28px;height:28px;flex:none}
.wm-svg{width:56px;height:auto;display:block}
.scales{display:flex;align-items:flex-end;gap:16px}
.sc{display:flex;flex-direction:column;align-items:center;gap:5px}
.sc span{font-size:10.5px;color:#758C86;font-family:ui-monospace,Consolas,monospace}
.mark-64{width:64px;height:64px}
.mark-32{width:32px;height:32px}
.mark-16{width:16px;height:16px}
.note{font-size:13.5px;line-height:1.55;color:#526B65;min-height:40px}
</style>
</head>
<body>
<div class="page">
  <header class="hdr">
    <div>
      <h1>AnY 客户端标志 · 黑白金金属色深化（第三轮）</h1>
      <p>沿用精修 D 骨架（横杠上移 y=117..130.7 · 竖干独立刷丝 · 无缝底衬），围绕「黑 / 白 / 金」三元色展开 4 组主从关系探索</p>
    </div>
    <div class="hdr-meta">
      <span class="pill">精工切棱 D 基底</span>
      <span class="pill">浅色 #F2F7F4 / 深色 #142328 双实测</span>
    </div>
  </header>

  <main class="grid">
    """ + "".join(cards_html) + """
  </main>
</div>
</body>
</html>"""
    out = os.path.join(DIR, "board-round3-overview.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def build_stress_test() -> str:
    cols = [{"code": "R1-D", "name": "原冷钛银 × 焰红", "path": R1_D_PATH}] + [
        {"code": v["code"], "name": v["name"], "path": os.path.join(DIR, v["file"])}
        for v in VARIANTS
    ]
    col_headers = "".join(f'<div class="col-hd"><span class="b">{c["code"]}</span>{c["name"]}</div>' for c in cols)

    app_tiles = []
    grey_cells = []
    tab_cells = []
    for i, c in enumerate(cols):
        p = c["path"]
        app_tiles.append(f"""
        <div class="cell">
          <div class="tile-pair">
            <div class="tile light">{load_inline_svg(p, f"tile-l-{i}", "t-svg")}</div>
            <div class="tile dark">{load_inline_svg(p, f"tile-d-{i}", "t-svg")}</div>
            <div class="tile obsidian">{load_inline_svg(p, f"tile-o-{i}", "t-svg")}</div>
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
<title>AnY 客户端标志 · 黑白金压力测试</title>
<style>
""" + BASE_CSS + """
.row-card{
  background:#FFFFFF;border:1.5px solid #DCE6E0;border-radius:16px;padding:22px 26px;margin-bottom:22px;
}
.row-title{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:16px}
.row-title h2{font-size:17px;font-weight:700;color:#18302B}
.row-title span{font-size:12.5px;color:#526B65}
.cols{display:grid;grid-template-columns:repeat(5,1fr);gap:20px;align-items:center}
.col-hd{text-align:center;font-size:13.5px;font-weight:700;color:#18302B;display:flex;align-items:center;justify-content:center;gap:7px;padding-bottom:8px}
.col-hd .b{font-size:11px;padding:2px 7px;border-radius:6px;background:#14171B;color:#FAF9F5}
.cell{display:flex;justify-content:center;align-items:center}
.tile-pair{display:flex;gap:12px}
.tile{width:82px;height:82px;border-radius:18px;display:grid;place-items:center;box-shadow:0 4px 12px rgba(24,48,43,.09)}
.tile.light{background:#FCFBF7;border:1.5px solid #DCE6E0}
.tile.dark{background:#132328;border:1.5px solid #284148}
.tile.obsidian{background:#111316;border:1.5px solid #2A2E35}
.t-svg{width:56px;height:56px}
.grey-box{width:140px;height:104px;border-radius:12px;background:#F2F7F4;border:1px solid #DCE6E0;display:grid;place-items:center}
.m64{width:74px;height:74px}
.grey{filter:grayscale(1)}
.tabs{flex-direction:column;gap:10px}
.tab{width:100%;display:flex;align-items:center;gap:8px;padding:9px 12px;border-radius:10px;font-size:12.5px;font-weight:600}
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
      <h1>AnY 客户端标志 · 黑白金压力测试</h1>
      <p>横向对比 R1-D 与 G1–G4 在三种桌面图标容器（白/墨蓝/纯黑）、去色灰度明度与 16px 标签页下的表现</p>
    </div>
    <div class="hdr-meta">
      <span class="pill">三底色 App 图标实测</span>
      <span class="pill">灰度明度分离 + 16px 实测</span>
    </div>
  </header>

  <section class="row-card">
    <div class="row-title">
      <h2>1 · 桌面端 App 图标容器实测（浅色 #FCFBF7 / 客户端深色 #132328 / 纯黑 #111316）</h2>
      <span>重点观察 G1 黑钛与 G3 铂白在极端纯黑、纯白图标框中的边缘反光是否完整</span>
    </div>
    <div class="cols" style="margin-bottom:10px">""" + col_headers + """</div>
    <div class="cols">""" + "".join(app_tiles) + """</div>
  </section>

  <section class="row-card">
    <div class="row-title">
      <h2>2 · 灰度明度分离度测试（验证黑/白/金三色明度落差）</h2>
      <span>G1、G2、G4 在完全去色后 A 与 Y 依然保持高反差立体分离</span>
    </div>
    <div class="cols">""" + "".join(grey_cells) + """</div>
  </section>

  <section class="row-card" style="margin-bottom:0">
    <div class="row-title">
      <h2>3 · 16px 浏览器标签页 / 侧栏极小尺寸实测</h2>
      <span>检验 16×16 真实尺寸下金/黑/白轮廓与中心三角镂空的清晰度</span>
    </div>
    <div class="cols">""" + "".join(tab_cells) + """</div>
  </section>
</div>
</body>
</html>"""
    out = os.path.join(DIR, "board-round3-stress.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def main() -> None:
    print("Wrote", build_overview())
    print("Wrote", build_stress_test())


if __name__ == "__main__":
    main()
