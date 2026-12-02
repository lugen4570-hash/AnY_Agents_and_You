#!/usr/bin/env python3
"""Build Round 4 (Grey Background + Black Y + Gold A) comparison & stress-test boards."""
from __future__ import annotations

import os
import re

DIR = os.path.dirname(os.path.abspath(__file__))
G1_PATH = os.path.abspath(os.path.join(DIR, "..", "round3-bwg", "g1-obsidian-gold.svg"))
WORDMARK_PATH = os.path.abspath(os.path.join(DIR, "..", "..", "..", "..", "static", "wordmark.svg"))

VARIANTS = [
    {
        "code": "K1",
        "file": "k1-mist-grey.svg",
        "name": "浅银雾灰 × 曜黑金",
        "en": "Mist Grey · Obsidian Y · 18K Gold A",
        "bg_mat": "冷调浅银雾灰（#E2E6E9 → #C5CCD2）",
        "fg_mat": "曜石黑 Y × 18K 缎金 A",
        "swatches": ["#D3D8DD", "#16191D", "#E3B548"],
        "note": "最高反差读数：浅雾灰把黑 Y 与缎金 A 托得最干脆，16px 极小尺寸和浅/深侧栏表现最轻盈明晰。",
    },
    {
        "code": "K2",
        "file": "k2-warm-concrete.svg",
        "name": "暖水泥灰 × 炭黑鎏金",
        "en": "Warm Concrete · Jet Y · 24K Gold A",
        "bg_mat": "暖建筑水泥灰（#D6D2CA → #B4AEA4）",
        "fg_mat": "炭黑 Y × 24K 暖金 A",
        "swatches": ["#C5C0B7", "#151412", "#E8AA32"],
        "note": "最有温度的灰金关系：暖灰与 AnY 纸白界面（#FCFBF7）天然协调，24K 暖金更有高级文具与工艺品气质。",
    },
    {
        "code": "K3",
        "file": "k3-brushed-aluminum.svg",
        "name": "拉丝中灰金属 × 镜面黑金",
        "en": "Brushed Aluminum · Piano Y · Champagne A",
        "bg_mat": "拉丝阳极银灰（#C4CBD1 → #919BA4）",
        "fg_mat": "镜面黑钛 Y × 香槟金 A",
        "swatches": ["#A8B1B9", "#15181C", "#E7BC55"],
        "note": "浅色与深色桌面之间最平衡的中灰金属铭牌：金属斜拉丝底纹 + 2.5px 倒角边框，桌面 App 图标质感最强。",
    },
    {
        "code": "K4",
        "file": "k4-graphite-slate.svg",
        "name": "石墨中深灰 × 深黑亮金",
        "en": "Graphite Slate · Silver-Edge Black Y · Gold A",
        "bg_mat": "工业石墨中深灰（#949CA4 → #687079）",
        "fg_mat": "亮银棱黑 Y × 高光鎏金 A",
        "swatches": ["#7C848D", "#16191E", "#F0BF4A"],
        "note": "最沉稳的重工业器械感：中深灰底压低背景存在感，让高光金 A 成为绝对焦点，靠银白切棱守住黑 Y 边界。",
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
            <span class="ax"><b>灰底</b>{v["bg_mat"]}</span>
            <span class="ax"><b>徽章</b>{v["fg_mat"]}</span>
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
<title>AnY 客户端标志 · 灰底 × 黑 Y × 金 A（第四轮）</title>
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
  width:34px;height:34px;border-radius:9px;background:#16191D;color:#FAF9F5;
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
.mark-lg{width:196px;height:196px}
.mark-md{width:150px;height:150px}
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
      <h1>AnY 客户端标志 · 灰底 × 黑 Y × 金 A（第四轮）</h1>
      <p>以精修 D 骨架为核心，内置 22% 圆角金属灰底牌（含 2.5px 倒角包边与贴合接触影），测试 4 组不同灰阶与冷暖平衡</p>
    </div>
    <div class="hdr-meta">
      <span class="pill">灰底容器 · 黑 Y · 金 A</span>
      <span class="pill">浅色 #F2F7F4 / 深色 #142328 双实测</span>
    </div>
  </header>

  <main class="grid">
    """ + "".join(cards_html) + """
  </main>
</div>
</body>
</html>"""
    out = os.path.join(DIR, "board-round4-overview.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def build_stress_test() -> str:
    cols = [{"code": "R3-G1", "name": "无灰底曜黑金", "path": G1_PATH}] + [
        {"code": v["code"], "name": v["name"].split(" × ")[0], "path": os.path.join(DIR, v["file"])}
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
<title>AnY 客户端标志 · 灰底黑金压力测试</title>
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
.col-hd .b{font-size:11px;padding:2px 7px;border-radius:6px;background:#16191D;color:#FAF9F5}
.cell{display:flex;justify-content:center;align-items:center}
.dock-pair{display:flex;gap:10px}
.dock{width:86px;height:86px;border-radius:16px;display:grid;place-items:center}
.dock.light{background:#FCFBF7;border:1.5px solid #DCE6E0}
.dock.dark{background:#132328;border:1.5px solid #284148}
.dock.obsidian{background:#111316;border:1.5px solid #2A2E35}
.d-svg{width:64px;height:64px;filter:drop-shadow(0 3px 6px rgba(0,0,0,.16))}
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
      <h1>AnY 客户端标志 · 灰底黑金压力测试</h1>
      <p>将「无灰底 G1」与「灰底 K1–K4」直接放置在浅白、墨蓝与纯黑桌面任务栏上对比，检验边界分离、三阶灰度与 16px 清晰度</p>
    </div>
    <div class="hdr-meta">
      <span class="pill">直接贴放三底色任务栏</span>
      <span class="pill">三阶灰度明度 + 16px 实测</span>
    </div>
  </header>

  <section class="row-card">
    <div class="row-title">
      <h2>1 · 直接贴放白 / 墨蓝 / 纯黑桌面与任务栏实测（无需外部容器）</h2>
      <span>加上灰底后，黑 Y 与金 A 在纯黑、墨蓝和纯白界面上都能瞬间统一边界，再无暗底融边问题</span>
    </div>
    <div class="cols" style="margin-bottom:10px">""" + col_headers + """</div>
    <div class="cols">""" + "".join(dock_cells) + """</div>
  </section>

  <section class="row-card">
    <div class="row-title">
      <h2>2 · 灰度明度分离度测试（验证 灰底 / 黑 Y / 金 A 三阶梯明度）</h2>
      <span>K1 / K2 / K3 在灰底、黑 Y、亮金 A 之间拉出了清晰的三阶灰度落差</span>
    </div>
    <div class="cols">""" + "".join(grey_cells) + """</div>
  </section>

  <section class="row-card" style="margin-bottom:0">
    <div class="row-title">
      <h2>3 · 16px 浏览器标签页 / 极小尺寸实测</h2>
      <span>检验 16×16 缩略尺寸下灰底内黑 Y 与金 A 是否清晰可辨</span>
    </div>
    <div class="cols">""" + "".join(tab_cells) + """</div>
  </section>
</div>
</body>
</html>"""
    out = os.path.join(DIR, "board-round4-stress.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def main() -> None:
    print("Wrote", build_overview())
    print("Wrote", build_stress_test())


if __name__ == "__main__":
    main()
