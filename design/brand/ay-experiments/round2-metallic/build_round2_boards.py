#!/usr/bin/env python3
"""Build Round 2 metallic comparison & stress-test boards."""
from __future__ import annotations

import os
import re

DIR = os.path.dirname(os.path.abspath(__file__))
R1_D_PATH = os.path.abspath(os.path.join(DIR, "..", "04-chiseled-metal.svg"))
WORDMARK_PATH = os.path.abspath(os.path.join(DIR, "..", "..", "..", "..", "static", "wordmark.svg"))

VARIANTS = [
    {
        "code": "D1",
        "file": "d1-emerald-champagne.svg",
        "name": "深翠阳极铝 × 香槟金",
        "en": "Emerald Anodized × Champagne",
        "y_mat": "阳极深翠铝（冷润金属绿）",
        "a_mat": "拉丝香槟金（温润哑光金）",
        "swatches": ["#31A491", "#185B50", "#E2B555"],
        "note": "冷翠底托衬暖香槟金，保留 AnY 绿系识别的同时，提升高级硬件质感与客户端克制感。",
    },
    {
        "code": "D2",
        "file": "d2-gunmetal-copper.svg",
        "name": "枪灰黑钛 × 红铜玫瑰金",
        "en": "Gunmetal × Brushed Copper",
        "y_mat": "枪灰黑钛（深沉冷钢灰）",
        "a_mat": "红铜玫瑰金（暖紫铜光泽）",
        "swatches": ["#8696A4", "#313C46", "#E47F54"],
        "note": "硬核工业级配色，枪灰底座让铜色 A 极度突出，深色与浅色侧栏均极稳重。",
    },
    {
        "code": "D3",
        "file": "d3-cobalt-gold.svg",
        "name": "烤蓝钴钢 × 锻造琥珀金",
        "en": "Blued Cobalt × Amber Gold",
        "y_mat": "烤蓝钴钢（精密表针蓝）",
        "a_mat": "锻造琥珀金（高饱和 24K 金）",
        "swatches": ["#3E92BC", "#16405C", "#ECA32D"],
        "note": "经典精密仪器烤蓝配锻金，灰度明度对比与冷暖冲撞都非常干脆。",
    },
    {
        "code": "D4",
        "file": "d4-teal-crimson-anodized.svg",
        "name": "阳极青玉 × 绯红铜铝",
        "en": "Anodized Jade × Crimson",
        "y_mat": "阳极青玉（现版青绿金属化）",
        "a_mat": "绯红铜铝（现版朱陶金属化）",
        "swatches": ["#319F94", "#144843", "#E4593B"],
        "note": "最忠实继承现版双色基因的金属进化版：品牌识别无缝衔接，立体金属感大幅升级。",
    },
    {
        "code": "D5",
        "file": "d5-platinum-sapphire.svg",
        "name": "暖铂钛金 × 宝石蓝阳极铝",
        "en": "Warm Platinum × Sapphire",
        "y_mat": "暖铂钛金（浅金灰拉丝）",
        "a_mat": "宝石蓝阳极铝（电光钴蓝）",
        "swatches": ["#C8BFB1", "#534C43", "#3484E0"],
        "note": "反置明暗重心：浅暖铂 Y 托举高饱和宝石蓝 A，深色 UI 下金属反光尤其抢眼。",
    },
    {
        "code": "D6",
        "file": "d6-violet-brass.svg",
        "name": "烟紫阳极钛 × 精磨黄铜",
        "en": "Violet Titanium × Brass",
        "y_mat": "烟紫阳极钛（冷调靛紫金属）",
        "a_mat": "精磨黄铜（复古亮黄铜）",
        "swatches": ["#8273C6", "#342A61", "#DBAF41"],
        "note": "跳出常见开发工具蓝绿红套路，工作室仪器般的独立调性与极高品类辨识度。",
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
.page{width:1800px;padding:42px 52px 46px}
.hdr{display:flex;align-items:flex-end;justify-content:space-between;padding-bottom:22px;border-bottom:1.5px solid #DCE6E0;margin-bottom:24px}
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
                <h2>{v["name"]}</h2>
                <span class="en">{v["en"]}</span>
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
<title>AnY 客户端标志 · D 方案金属色深化</title>
<style>
""" + BASE_CSS + """
.baseline{
  display:flex;align-items:center;justify-content:space-between;gap:24px;
  background:#FFFFFF;border:1.5px solid #DCE6E0;border-radius:16px;padding:16px 24px;margin-bottom:24px;
}
.base-left{display:flex;align-items:center;gap:18px}
.base-tag{font-size:12px;font-weight:700;padding:4px 10px;border-radius:6px;background:#E2EEE9;color:#18302B;letter-spacing:.03em;flex:none}
.base-title{font-size:16px;font-weight:700;color:#18302B}
.base-diag{font-size:13.5px;color:#526B65;margin-top:3px}
.base-samples{display:flex;align-items:center;gap:12px}
.base-box{width:84px;height:84px;border-radius:12px;display:grid;place-items:center;border:1px solid #DCE6E0}
.base-box.light{background:#F2F7F4}
.base-box.dark{background:#142328;border-color:#284148}
.base-box svg{width:64px;height:64px}
.arrow{font-size:20px;font-weight:700;color:#758C86;padding:0 4px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}
.card{
  background:#FFFFFF;border:1.5px solid #DCE6E0;border-radius:18px;padding:20px 22px;
  display:flex;flex-direction:column;gap:13px;box-shadow:0 2px 10px rgba(24,48,43,.04);
}
.card-top{display:flex;align-items:flex-start;justify-content:space-between;gap:10px}
.title-wrap{display:flex;align-items:center;gap:11px}
.badge{
  width:34px;height:34px;border-radius:9px;background:#18302B;color:#FAF9F5;
  display:grid;place-items:center;font-weight:750;font-size:14px;flex:none;
}
.card h2{font-size:17px;font-weight:700;color:#18302B;line-height:1.25}
.card .en{display:block;font-size:12px;font-weight:500;color:#758C86;margin-top:2px}
.swatches{display:flex;gap:5px;padding-top:4px}
.sw{width:13px;height:13px;border-radius:50%;border:1px solid rgba(0,0,0,.1)}
.axes{display:flex;flex-wrap:wrap;gap:6px;min-height:28px;align-content:flex-start}
.ax{font-size:11.5px;color:#39524C;background:#F2F7F4;border:1px solid #DCE6E0;border-radius:6px;padding:3px 8px}
.ax b{color:#18302B;margin-right:5px;font-weight:650}
.stage-row{display:grid;grid-template-columns:1.55fr 1fr;gap:12px}
.stage{position:relative;border-radius:13px;height:224px;display:grid;place-items:center;border:1px solid #DCE6E0}
.stage.light{background:#F2F7F4}
.stage.dark{background:#142328;border-color:#284148}
.st-lbl{position:absolute;top:9px;left:11px;font-size:10.5px;font-weight:600;opacity:.65}
.stage.light .st-lbl{color:#526B65}
.stage.dark .st-lbl{color:#9BB6B4}
.mark-lg{width:176px;height:176px}
.mark-md{width:116px;height:116px}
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
.note{font-size:13px;line-height:1.5;color:#526B65;min-height:39px}
</style>
</head>
<body>
<div class="page">
  <header class="hdr">
    <div>
      <h1>AnY 客户端标志 · D 方案金属色深化（第二轮）</h1>
      <p>以 D（精工切棱）为基底：将 A 横杠上移至 y=117..130.7（底角与 Y 内斜边精准共点）、修复竖干刷丝接缝，并测试 6 组不同金属色搭配</p>
    </div>
    <div class="hdr-meta">
      <span class="pill">横杠上移 +7.3px · ∀ 下三角更通透</span>
      <span class="pill">浅色 #F2F7F4 / 深色 #142328 双实测</span>
    </div>
  </header>

  <section class="baseline">
    <div class="base-left">
      <span class="base-tag">ROUND 1 → ROUND 2</span>
      <div>
        <div class="base-title">骨架升级对照：第一轮 D 原版（04-chiseled-metal.svg）→ 第二轮 D1–D6 精修骨架</div>
        <div class="base-diag">横杠从 y=124..138 上移至 y=117..130.7，消除与 Y 内斜边的错位小台阶；竖干新增独立拉丝渐变与底衬防漏缝，A 顶端补齐 2.2px CNC 倒角反光。</div>
      </div>
    </div>
    <div class="base-samples">
      <div class="base-box light" title="第一轮 D 原版">""" + load_inline_svg(R1_D_PATH, "r1-l") + """</div>
      <span class="arrow">→</span>
      <div class="base-box light" title="第二轮横杠上移精修版">""" + load_inline_svg(os.path.join(DIR, "d4-teal-crimson-anodized.svg"), "r2-l") + """</div>
      <div class="base-box dark" title="第二轮深色环境">""" + load_inline_svg(os.path.join(DIR, "d4-teal-crimson-anodized.svg"), "r2-d") + """</div>
    </div>
  </section>

  <main class="grid">
    """ + "".join(cards_html) + """
  </main>
</div>
</body>
</html>"""
    out = os.path.join(DIR, "board-round2-overview.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def build_stress_test() -> str:
    cols = [{"code": "R1-D", "name": "原冷钛银", "path": R1_D_PATH}] + [
        {"code": v["code"], "name": v["name"].split(" × ")[0], "path": os.path.join(DIR, v["file"])}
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
<title>AnY 客户端标志 · 第二轮金属色压力测试</title>
<style>
""" + BASE_CSS + """
.row-card{
  background:#FFFFFF;border:1.5px solid #DCE6E0;border-radius:16px;padding:22px 24px;margin-bottom:22px;
}
.row-title{display:flex;align-items:baseline;justify-content:space-between;margin-bottom:16px}
.row-title h2{font-size:17px;font-weight:700;color:#18302B}
.row-title span{font-size:12.5px;color:#526B65}
.cols{display:grid;grid-template-columns:repeat(7,1fr);gap:16px;align-items:center}
.col-hd{text-align:center;font-size:13px;font-weight:700;color:#18302B;display:flex;align-items:center;justify-content:center;gap:6px;padding-bottom:8px}
.col-hd .b{font-size:11px;padding:2px 7px;border-radius:6px;background:#18302B;color:#FAF9F5}
.cell{display:flex;justify-content:center;align-items:center}
.tile-pair{display:flex;gap:12px}
.tile{width:82px;height:82px;border-radius:18px;display:grid;place-items:center;box-shadow:0 4px 12px rgba(24,48,43,.09)}
.tile.light{background:#FCFBF7;border:1.5px solid #DCE6E0}
.tile.dark{background:#132328;border:1.5px solid #284148}
.t-svg{width:56px;height:56px}
.grey-box{width:128px;height:102px;border-radius:12px;background:#F2F7F4;border:1px solid #DCE6E0;display:grid;place-items:center}
.m64{width:72px;height:72px}
.grey{filter:grayscale(1)}
.tabs{flex-direction:column;gap:10px}
.tab{width:100%;display:flex;align-items:center;gap:8px;padding:9px 11px;border-radius:10px;font-size:12px;font-weight:600}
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
      <h1>AnY 客户端标志 · 第二轮金属色压力测试</h1>
      <p>横向检验 D 原版与 D1–D6 在桌面 App 图标容器、去色灰度明度与 16px 标签页下的表现（横杠上移后下三角空间明显更开阔）</p>
    </div>
    <div class="hdr-meta">
      <span class="pill">App 图标 22% 圆角</span>
      <span class="pill">灰度明度对比 + 16px 实测</span>
    </div>
  </header>

  <section class="row-card">
    <div class="row-title">
      <h2>1 · 桌面端 App 图标容器实测（浅色 #FCFBF7 / 深色 #132328）</h2>
      <span>对比各种金属质感在 22% 圆角图标框与浅/深桌面底色上的高级感与边界清晰度</span>
    </div>
    <div class="cols" style="margin-bottom:10px">""" + col_headers + """</div>
    <div class="cols">""" + "".join(app_tiles) + """</div>
  </section>

  <section class="row-card">
    <div class="row-title">
      <h2>2 · 灰度明度分离度测试（验证金属明暗面与 A/Y 层次）</h2>
      <span>脱去色相后，D1 / D3 / D5 的 A 与 Y 明度拉开最清晰，D2 / D4 / D6 靠折面光影与投射影仍保持立体分离</span>
    </div>
    <div class="cols">""" + "".join(grey_cells) + """</div>
  </section>

  <section class="row-card" style="margin-bottom:0">
    <div class="row-title">
      <h2>3 · 16px 浏览器标签页 / 极小尺寸实测</h2>
      <span>上移横杠后，下方倒三角留白在 16×16 下更透气，但 A 上半内三角变小，可直观对比是否需要进一步放宽</span>
    </div>
    <div class="cols">""" + "".join(tab_cells) + """</div>
  </section>
</div>
</body>
</html>"""
    out = os.path.join(DIR, "board-round2-stress.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def main() -> None:
    print("Wrote", build_overview())
    print("Wrote", build_stress_test())


if __name__ == "__main__":
    main()
