#!/usr/bin/env python3
"""Build Round 6 (Strong Penrose Weave + Elevated Slim-Leg/Thick-Bar A + Silvered-Glass Plaque) boards."""
from __future__ import annotations

import os
import re

DIR = os.path.dirname(os.path.abspath(__file__))
P1_PATH = os.path.abspath(os.path.join(DIR, "..", "round5-penrose-gloss", "p1-penrose-extruded.svg"))
WORDMARK_PATH = os.path.abspath(os.path.join(DIR, "..", "..", "..", "..", "static", "wordmark.svg"))

VARIANTS = [
    {
        "code": "S1",
        "file": "s1-penrose-weave-glass.svg",
        "name": "彭罗斯四交织 × 镀银玻璃",
        "en": "4-Crossing Penrose Weave × Silvered Glass",
        "struct": "A 上移 + 细斜边 + 18px 宽横柱 · 左右四重一上一下互锁",
        "glass": "天然矿石镀银镜面玻璃（5.5px 双倒角冷反光 + 斜高光）",
        "note": "结构与日常清晰度最佳平衡：左腿压 Y、左横柱钻过 Y 下；右横柱压 Y、右腿钻过 Y 下，彭罗斯感一眼即明。",
    },
    {
        "code": "S2",
        "file": "s2-penrose-tribar-mirror.svg",
        "name": "彭罗斯三折环 × 蓝调镜面玻",
        "en": "Flush Penrose Tri-Bar × Sapphire Mirror",
        "struct": "A 上移 + 细斜边 + 齐边 18px 横柱 · 二重穿插 + 强三阶折面",
        "glass": "冷钴蓝边折射镀银镜面（强对比亮银镜底）",
        "note": "横柱齐平 Y 外沿，轮廓最紧凑，靠 A 三阶明暗折叠与深青古铜暗面打造极强 16px–32px 辨识度。",
    },
    {
        "code": "S3",
        "file": "s3-penrose-escher-crystal.svg",
        "name": "埃舍尔立体锁 × 厚晶镀银牌",
        "en": "3D Extruded Escher Lock × Thick Crystal",
        "struct": "A 上移 + 19px 3D 挤出长横柱 + 平行阶梯 Y · 四重互锁",
        "glass": "6.8px 加厚晶面双倒角 + 抛光拉丝银背板 + 透玻深影",
        "note": "三维体积感与晶体厚重感拉满：A 与 Y 同时拥有真实金属厚壁，像嵌在厚银镜玻璃徽章里的机械结构。",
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
            <span class="ax"><b>构型</b>{v["struct"]}</span>
            <span class="ax"><b>底标</b>{v["glass"]}</span>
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
<title>AnY 客户端标志 · 强彭罗斯结构 × 镀银玻璃底标（第六轮）</title>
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
  width:34px;height:34px;border-radius:9px;background:#14181F;color:#FAF1C4;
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
      <h1>AnY 客户端标志 · 强彭罗斯结构 × 镀银玻璃底标（第六轮）</h1>
      <p>A 整体上移 + 斜腿减细 + 横柱加粗加长，并采用「倒角晶体玻璃 + 背面镀银镜面」双层质感，强化彭罗斯三折面与四重上下穿插</p>
    </div>
    <div class="hdr-meta">
      <span class="pill">A 上移 14px · 细斜腿 · 宽厚横柱</span>
      <span class="pill">镀银镜面玻璃底标</span>
    </div>
  </header>

  <section class="baseline">
    <div class="base-left">
      <span class="base-tag">ROUND 5 P1 → ROUND 6</span>
      <div>
        <div class="base-title">结构与材质升级：R5-P1（雾灰平底 + 常规 A）→ 第六轮 S1–S3（四重彭罗斯互锁 + 镀银玻璃镜底）</div>
        <div class="base-diag">横柱加粗至 18–19px 并穿出 Y 外沿，解锁「左腿上/左横柱下、右横柱上/右腿下」的四重不可能互锁；A 三折明暗拉开至亮金/正金/深古铜三阶，底板升级为镀银镜面厚玻璃。</div>
      </div>
    </div>
    <div class="base-samples">
      <div class="base-box light" title="第五轮 P1">""" + load_inline_svg(P1_PATH, "r5-p1") + """</div>
      <span class="arrow">→</span>
      <div class="base-box light" title="第六轮 S1 彭罗斯四交织 × 镀银玻璃">""" + load_inline_svg(os.path.join(DIR, "s1-penrose-weave-glass.svg"), "r6-s1-l") + """</div>
      <div class="base-box dark" title="第六轮 S1 深色环境">""" + load_inline_svg(os.path.join(DIR, "s1-penrose-weave-glass.svg"), "r6-s1-d") + """</div>
    </div>
  </section>

  <main class="grid">
    """ + "".join(cards_html) + """
  </main>
</div>
</body>
</html>"""
    out = os.path.join(DIR, "board-round6-overview.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def build_stress_test() -> str:
    cols = [{"code": "R5-P1", "name": "上轮 P1 对比", "path": P1_PATH}] + [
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
<title>AnY 客户端标志 · 第六轮镀银玻璃压力测试</title>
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
.col-hd .b{font-size:11px;padding:2px 8px;border-radius:6px;background:#14181F;color:#FAF1C4}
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
      <h1>AnY 客户端标志 · 第六轮镀银玻璃压力测试</h1>
      <p>横向对比「上轮 P1」与「S1 / S2 / S3」在白/墨蓝/纯黑任务栏、去色灰度与 16px 标签页下的彭罗斯折叠与玻璃银镜效果</p>
    </div>
    <div class="hdr-meta">
      <span class="pill">三底色任务栏实测</span>
      <span class="pill">灰度折面 + 16px 实测</span>
    </div>
  </header>

  <section class="row-card">
    <div class="row-title">
      <h2>1 · 直接贴放白 / 墨蓝 / 纯黑桌面与任务栏实测</h2>
      <span>镀银玻璃倒角边缘在纯白、墨蓝与纯黑界面中都能折射出独立物理边界</span>
    </div>
    <div class="cols" style="margin-bottom:10px">""" + col_headers + """</div>
    <div class="cols">""" + "".join(dock_cells) + """</div>
  </section>

  <section class="row-card">
    <div class="row-title">
      <h2>2 · 灰度明度分离度测试（验证彭罗斯三阶折面与玻璃倒角）</h2>
      <span>脱去色相后，加粗横柱的三阶明暗与四重穿插对比上轮明显更强烈</span>
    </div>
    <div class="cols">""" + "".join(grey_cells) + """</div>
  </section>

  <section class="row-card" style="margin-bottom:0">
    <div class="row-title">
      <h2>3 · 16px 浏览器标签页 / 侧栏极小尺寸实测</h2>
      <span>检验 A 上移 + 加粗横柱后在 16×16 像素下的中心镂空与穿插识别度</span>
    </div>
    <div class="cols">""" + "".join(tab_cells) + """</div>
  </section>
</div>
</body>
</html>"""
    out = os.path.join(DIR, "board-round6-stress.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


def main() -> None:
    print("Wrote", build_overview())
    print("Wrote", build_stress_test())


if __name__ == "__main__":
    main()
