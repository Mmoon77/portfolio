#!/usr/bin/env python3
"""Build the personal site from Markdown content. Python 3 standard library only.

Usage:
    python3 build.py          # build into dist/
    python3 build.py --serve  # build, then serve dist/ at http://localhost:8000
"""

from __future__ import annotations

import argparse
import hashlib
import html
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
STATIC = ROOT / "static"
DIST = ROOT / "dist"

NAME = "沈琦"
EMAIL = "Sq970203@gmail.com"
SITE_TITLE = "沈琦 — 机器人 / 智能硬件产品经理"
SITE_DESC = (
    "沈琦，机器人 / 智能硬件整机产品经理。做过割草机器人整机、工业软件与扫地机器人，"
    "正在寻找苏州、上海、杭州的新机会。"
)

EXPERIENCE = [
    {
        "period": "2025.03 — 2026.08",
        "company": "追觅科技",
        "role": "整机产品经理（软件产品 → 整机）",
        "desc": "项目：割草机器人 A3 双平台（A3 AWD / A3 AWD Pro）、A4 AWD。入职先做软件产品，3 个月后转整机；负责 A1 Pro、A2 迭代机型的规格与上市，评审 NPI 各阶段，推动 A3 双平台量产。",
    },
    {
        "period": "2023.09 — 2025.03",
        "company": "英孚康工业",
        "role": "软件产品兼交互",
        "desc": "项目：ICS Studio 梯形图 / SFC 功能迭代、Visual Pro 从 0 到 1。负责产品规划与交付，也承担交互方案。",
    },
    {
        "period": "2022.04 — 2023.09",
        "company": "科沃斯机器人",
        "role": "UXD → 软件产品",
        "desc": "项目：Goat G1 割草机器人、Deebot X2 旗舰交互、T30 / X2 任务与设置链路。从 UXD 转做软件产品，先做割草机器人交互，后负责地宝线。",
    },
    {
        "period": "2020.10 — 2022.03",
        "company": "麒盛科技",
        "role": "UI 设计师",
        "desc": "项目：8 款智能硬件配套软件，覆盖 iOS / Android / iPad / Web。做欧洲市场多端体验设计。",
    },
    {
        "period": "2015.09 — 2019.06",
        "company": "浙江传媒学院",
        "role": "编辑出版学 · 本科",
        "desc": "",
    },
]


# --------------------------------------------------------------------------
# Markdown (small, dependency-free subset)
# --------------------------------------------------------------------------

def parse_file(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    meta: dict[str, str] = {}
    body = text.strip()
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                for line in lines[1:i]:
                    if ":" in line:
                        key, value = line.split(":", 1)
                        meta[key.strip()] = value.strip()
                body = "\n".join(lines[i + 1:]).strip()
                break
    return meta, body


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img src="\2" alt="\1">', text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    return text


def markdown(text: str) -> str:
    lines = text.splitlines()
    out: list[str] = []
    para: list[str] = []
    i = 0

    def flush() -> None:
        nonlocal para
        if para:
            joined = " ".join(part.strip() for part in para)
            out.append(f"<p>{inline(joined)}</p>")
            para = []

    while i < len(lines):
        stripped = lines[i].strip()

        if not stripped:
            flush()
            i += 1
            continue

        if stripped.startswith("```"):
            flush()
            i += 1
            code: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(code))}</code></pre>")
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            flush()
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
            i += 1
            continue

        if re.match(r"^[-*_]{3,}$", stripped):
            flush()
            out.append("<hr>")
            i += 1
            continue

        if stripped.startswith(">"):
            flush()
            quote: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(quote))}</p></blockquote>")
            continue

        img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if img:
            flush()
            group = []
            while i < len(lines):
                m2 = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", lines[i].strip())
                if not m2:
                    break
                cap, src = m2.group(1), m2.group(2)
                group.append(
                    f'<figure class="figure"><a href="{html.escape(src)}" target="_blank" rel="noopener">'
                    f'<img src="{html.escape(src)}" alt="{html.escape(cap)}"></a>'
                    f'<figcaption>{html.escape(cap)}</figcaption></figure>'
                )
                i += 1
                while i < len(lines) and not lines[i].strip():
                    i += 1
            if len(group) > 1:
                out.append('<div class="figure-row">' + "".join(group) + "</div>")
            else:
                out.append(group[0])
            continue

        if stripped.startswith("|"):
            flush()
            rows: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            cells = [[c.strip() for c in row.strip("|").split("|")] for row in rows]
            if len(cells) >= 2 and re.fullmatch(r"[-:\s|]+", rows[1]):
                head, body_rows = cells[0], cells[2:]
            else:
                head, body_rows = cells[0], cells[1:]
            thead = "".join(f"<th>{inline(c)}</th>" for c in head)
            trs = "".join(
                "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>"
                for row in body_rows
            )
            out.append(
                '<div class="table-wrap"><table><thead><tr>'
                f"{thead}</tr></thead><tbody>{trs}</tbody></table></div>"
            )
            continue

        bullet = re.match(r"^[-*]\s+", stripped)
        if bullet:
            flush()
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                item = re.sub(r"^[-*]\s+", "", lines[i].strip())
                items.append(f"<li>{inline(item)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        ordered = re.match(r"^\d+\.\s+", stripped)
        if ordered:
            flush()
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                item = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{inline(item)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        para.append(lines[i])
        i += 1

    flush()
    return "\n".join(out)


# --------------------------------------------------------------------------
# Data loading
# --------------------------------------------------------------------------

def parse_metrics(raw: str) -> list[tuple[str, str]]:
    metrics = []
    for chunk in (raw or "").split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "|" in chunk:
            value, label = chunk.split("|", 1)
            metrics.append((value.strip(), label.strip()))
        else:
            metrics.append((chunk, ""))
    return metrics


def load_projects() -> list[dict]:
    projects = []
    for path in sorted((CONTENT / "projects").glob("*.md")):
        meta, body = parse_file(path)
        meta["slug"] = meta.get("slug", path.stem)
        meta["body_html"] = markdown(body)
        meta["metrics_list"] = parse_metrics(meta.get("metrics", ""))
        projects.append(meta)
    projects.sort(key=lambda item: int(item.get("order", 99)))
    return projects


def load_updates() -> list[dict]:
    updates = []
    for path in sorted((CONTENT / "updates").glob("*.md")):
        meta, body = parse_file(path)
        meta["slug"] = meta.get("slug", path.stem)
        meta["body_html"] = markdown(body)
        meta["date"] = meta.get("date", "2026-01-01")
        meta["display_date"] = meta["date"].replace("-", ".")
        updates.append(meta)
    updates.sort(key=lambda item: item["date"], reverse=True)
    return updates


def load_now() -> tuple[dict, str]:
    meta, body = parse_file(CONTENT / "now.md")
    return meta, markdown(body)


# --------------------------------------------------------------------------
# Shared chrome
# --------------------------------------------------------------------------

def nav(base: str) -> str:
    home = f"{base}index.html"
    links = [
        ("作品", "WORK", f"{home}#work"),
        ("经历", "CAREER", f"{home}#experience"),
        ("联系", "CONTACT", f"{home}#contact"),
    ]
    link_html = "".join(
        f'<a href="{href}"><span class="nav-en">{en}</span><span class="nav-cn">{cn}</span></a>'
        for cn, en, href in links
    )
    return f"""
<header class="nav-wrap">
  <nav class="nav" aria-label="主导航">
    <a class="brand" href="{base}index.html">
      <span class="brand-name">沈琦</span>
      <span class="brand-en">SHEN QI</span>
    </a>
    <div class="nav-links">{link_html}</div>
    <a class="btn btn-small" href="{base}assets/resume.pdf" download>简历<svg class="icon-download" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg></a>
  </nav>
</header>"""


def footer(base: str) -> str:
    return f"""
<footer class="footer">
  <div class="footer-inner">
    <div>
      <p class="footer-name">沈琦</p>
      <p class="footer-note">整机产品经理 · 机器人 / 智能硬件 · 苏州 · 上海 · 杭州</p>
    </div>
    <div class="footer-links">
      <a href="mailto:{EMAIL}">{EMAIL}</a>
      <a href="{base}assets/resume.pdf" download>简历 PDF</a>
    </div>
  </div>
  <p class="footer-copy">© 2026 沈琦 · 用 Markdown 维护，随时更新</p>
</footer>"""


def asset_version(name: str) -> str:
    """内容哈希，用作查询串，改了文件浏览器才会重新下载。"""
    try:
        return hashlib.md5((STATIC / name).read_bytes()).hexdigest()[:8]
    except OSError:
        return "0"


def page(title: str, description: str, body: str, base: str = "", body_class: str = "") -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="robots" content="noindex, nofollow">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:type" content="website">
  <link rel="icon" href="{base}favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{base}style.css?v={asset_version('style.css')}">
</head>
<body class="{body_class}">
  <a class="skip" href="#main">跳到正文</a>
  {nav(base)}
  <main id="main">
{body}
  </main>
  {footer(base)}
  <script src="{base}script.js?v={asset_version('script.js')}" defer></script>
</body>
</html>
"""


# --------------------------------------------------------------------------
# SVG covers
# --------------------------------------------------------------------------

COVERS = {
    "lawn": """
<svg viewBox="0 0 480 360" role="img" aria-label="割草机器人示意">
  <g class="c-faint" opacity=".55">
    <path d="M0 70H480M0 125H480M0 180H480M0 235H480M0 290H480" stroke-width="1"/>
  </g>
  <g opacity=".5" fill="none" stroke-width="1" class="c-line">
    <rect x="306" y="34" width="132" height="76" rx="10"/>
    <path d="M306 96h132M354 34v62M390 34v62"/>
  </g>
  <path class="c-accent" d="M34 300 C 120 300, 150 92, 250 92 S 356 232, 444 74"
        fill="none" stroke-width="2.4" stroke-dasharray="7 10" stroke-linecap="round"/>
  <circle cx="34" cy="300" r="4" class="c-accent-fill"/>
  <g class="c-fill" transform="translate(250 198)">
    <rect x="-52" y="-38" width="104" height="76" rx="18" stroke-width="1.6"/>
    <rect x="-30" y="-56" width="60" height="22" rx="11" stroke-width="1.6" class="c-fill"/>
    <circle cx="0" cy="-45" r="6" class="c-accent-fill"/>
    <rect x="-58" y="-16" width="10" height="32" rx="5" class="c-edge-fill"/>
    <rect x="48" y="-16" width="10" height="32" rx="5" class="c-edge-fill"/>
    <circle cx="-28" cy="26" r="9" fill="none" stroke-width="1.6" class="c-ink"/>
    <circle cx="28" cy="26" r="9" fill="none" stroke-width="1.6" class="c-ink"/>
  </g>
  <text x="382" y="320" class="c-text">A4 / A3 SERIES</text>
</svg>""",
    "grid": """
<svg viewBox="0 0 480 360" role="img" aria-label="工业软件示意">
  <defs>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1.2" class="c-dot"/>
    </pattern>
  </defs>
  <rect x="0" y="0" width="480" height="360" fill="url(#dots)"/>
  <g class="c-ink" fill="none" stroke-width="1.2">
    <path d="M108 128 H198 M286 128 H370 M108 232 H198 M286 232 H370 M198 128 V232 M286 128 V232"/>
  </g>
  <g class="c-fill" stroke-width="1.4">
    <rect x="34" y="96" width="88" height="54" rx="10"/>
    <rect x="34" y="210" width="88" height="54" rx="10"/>
    <rect x="360" y="96" width="88" height="54" rx="10"/>
    <rect x="360" y="210" width="88" height="54" rx="10"/>
  </g>
  <rect x="184" y="108" width="116" height="142" rx="14" class="c-fill" stroke-width="1.6"/>
  <g class="c-accent" stroke-width="1.6" fill="none">
    <rect x="204" y="130" width="76" height="26" rx="6"/>
    <path d="M204 176h76M204 194h52M204 212h64"/>
  </g>
  <g class="c-text">
    <text x="22" y="82">INPUT</text>
    <text x="366" y="82">LOGIC</text>
    <text x="362" y="340" class="c-text">ICS STUDIO</text>
  </g>
  <circle cx="242" cy="82" r="3" class="c-accent-fill"/>
</svg>""",
    "robot": """
<svg viewBox="0 0 480 360" role="img" aria-label="扫地机器人示意">
  <g class="c-line" fill="none" stroke-width="1.2">
    <path d="M46 54 H434 V306 H46 Z"/>
    <path d="M46 198 H214 M214 198 V306 M214 118 H434 M300 54 V118"/>
  </g>
  <path class="c-accent" d="M84 86 H382 V276 H84 V158 H246 V240 H330"
        fill="none" stroke-width="2" stroke-dasharray="6 9" stroke-linecap="round" opacity=".8"/>
  <g transform="translate(258 196)">
    <circle r="62" class="c-fill" stroke-width="1.6"/>
    <circle r="46" fill="none" stroke-width="1" class="c-ink" opacity=".5"/>
    <circle r="15" fill="none" stroke-width="1.4" class="c-ink"/>
    <path d="M0 -15 V-34" class="c-ink" stroke-width="1.4"/>
    <rect x="-13" y="-72" width="26" height="18" rx="9" class="c-fill" stroke-width="1.4"/>
    <circle cx="0" cy="0" r="4" class="c-accent-fill"/>
  </g>
  <text x="62" y="330" class="c-text">DEEBOT X2</text>
  <circle cx="84" cy="86" r="4" class="c-accent-fill"/>
</svg>""",
}


def cover(kind: str, extra: str = "") -> str:
    art = COVERS.get(kind, COVERS["lawn"])
    return f'<div class="cover cover--{kind} {extra}" aria-hidden="true">{art}</div>'


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------

def metric_chip(value: str, label: str) -> str:
    label_html = f"<em>{html.escape(label)}</em>" if label else ""
    return f"<span><b>{html.escape(value)}</b>{label_html}</span>"


def project_gallery(project: dict, key: str = "gallery") -> str:
    raw = project.get(key, "").strip()
    if not raw:
        return ""
    gallery_dir = project.get(f"{key}_dir", f"assets/projects/{project['slug']}")
    figures = []
    for chunk in raw.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "|" in chunk:
            src, caption = chunk.split("|", 1)
        else:
            src, caption = chunk, ""
        src = src.strip()
        caption = caption.strip()
        url = f"../{html.escape(gallery_dir)}/{html.escape(src)}"
        figures.append(
            f'<figure><a href="{url}" target="_blank" rel="noopener">'
            f'<img src="{url}" alt="{html.escape(caption)}"></a>'
            f"<figcaption>{html.escape(caption)}</figcaption></figure>"
        )
    if not figures:
        return ""
    style = project.get(f"{key}_style", "").strip()
    if style == "two":
        grid_class = "photo-grid photo-grid--two"
    elif style == "shots":
        grid_class = "photo-grid photo-grid--shots"
    else:
        grid_class = "photo-grid"
    return f'<div class="{grid_class}">{"".join(figures)}</div>'


SHORT_NAMES = {
    "dreame-lawnmower": "割草机器人 A3 / A4",
    "efcon-ics-studio": "ICS Studio",
    "ecovacs-deebot-x2": "Goat G1 / 地宝 X2",
}


def home(projects: list[dict], updates: list[dict]) -> str:
    vinyl_buttons = []
    work_slides = []
    for index, project in enumerate(projects):
        slug = html.escape(project["slug"])
        title = html.escape(project.get("title", ""))
        company = html.escape(project.get("company", ""))
        period = html.escape(project.get("period", ""))
        cover_img = project.get("cover_image")
        img_path = f"assets/projects/{slug}/{html.escape(cover_img)}" if cover_img else ""
        metrics = " / ".join(
            f"{html.escape(value)} {html.escape(label)}"
            for value, label in project["metrics_list"][:2]
        )
        active = " is-active" if index == 0 else ""
        num = f"{index + 1:02d}"
        short = SHORT_NAMES.get(project["slug"], title)
        vinyl_buttons.append(
            f"""
          <li>
            <button class="work-item{active}" type="button" data-index="{index}" aria-label="{title}">
              <span class="wi-num">{num}</span>
              <span class="wi-name">{html.escape(short)}</span>
              <span class="wi-co">{company}</span>
            </button>
          </li>"""
        )
        work_slides.append(
            f"""
        <article class="work-slide{active}" data-index="{index}">
          <div class="work-frame">
            <a class="work-frame-hit" href="projects/{slug}.html" aria-label="查看项目：{title}"></a>
            <img src="{img_path}" alt="{title}">
            <div class="work-caption">
              <h2>{title}</h2>
              <a href="projects/{slug}.html">查看项目 →</a>
            </div>
          </div>
          <div class="work-slide-meta">
            <span>{company} · {period}</span>
            <span>{metrics}</span>
          </div>
        </article>"""
        )

    stat_items = [
        ("3 款", "整机产品定义"),
        ("140%", "割草机业务同比（2026.1–5）"),
        ("84%", "同类问题反馈下降"),
        ("3 个月", "工业软件首个客户版本"),
    ]
    home_stats = "".join(
        f'<div class="home-stat"><b>{value}</b><span>{label}</span></div>'
        for value, label in stat_items
    )

    experience_rows = "".join(
        f"""
        <li>
          <span class="xp-period">{html.escape(item['period'])}</span>
          <span class="xp-company">{html.escape(item['company'])}</span>
          <span class="xp-role">{html.escape(item['role'])}</span>
          <span class="xp-desc">{html.escape(item['desc'])}</span>
        </li>"""
        for item in EXPERIENCE
    )

    update_rows = "".join(
        f"""
        <li>
          <a href="updates/{html.escape(item['slug'])}.html">
            <time datetime="{html.escape(item['date'])}">{html.escape(item['display_date'])}</time>
            <span class="u-title">{html.escape(item.get('title', ''))}</span>
            <span class="arrow" aria-hidden="true">↗</span>
          </a>
        </li>"""
        for item in updates[:3]
    )

    hud_thumbs = []
    for idx, project in enumerate(projects[:4]):
        slug = html.escape(project["slug"])
        cover_img = project.get("cover_image")
        img_path = f"assets/projects/{slug}/{html.escape(cover_img)}" if cover_img else ""
        active = " is-active" if idx == 0 else ""
        hud_thumbs.append(
            f'<a class="hud-thumb{active}" href="projects/{slug}.html" data-img="{img_path}" data-index="{idx + 1:02d}">'
            f'<img src="{img_path}" alt="">'
            f'<span>{html.escape(project.get("company", ""))}</span></a>'
        )
    hud_thumbs = "".join(hud_thumbs)

    hero_tiles = []
    for project in projects[:3]:
        slug = html.escape(project["slug"])
        cover_img = project.get("cover_image")
        img_path = f"assets/projects/{slug}/{html.escape(cover_img)}" if cover_img else ""
        hero_tiles.append(f"""
        <a class="hero-tile" href="projects/{slug}.html">
          <img src="{img_path}" alt="{html.escape(project.get('title', ''))}">
          <span class="tile-cap">
            <b>{html.escape(project.get('title', ''))}</b>
            <span>{html.escape(project.get('company', ''))} · {html.escape(project.get('period', ''))}</span>
          </span>
        </a>""")
    hero_tiles_html = "".join(hero_tiles)

    section_items = [
        ("home", "首页"),
        ("work", "作品"),
        ("experience", "经历"),
        ("contact", "联系"),
    ]
    section_dots = "".join(
        '<a href="#{0}" data-section="{0}" class="{1}" title="{2}" aria-label="{2}"></a>'.format(
            sec, "is-active" if sec == "home" else "", label
        )
        for sec, label in section_items
    )

    body = f"""
    <div class="deck">
      <section class="screen screen-home screen-hud" id="home">
        <div class="hud-bg" aria-hidden="true"></div>
        <div class="hud-photo" aria-hidden="true"></div>
        <img class="hud-portrait" src="assets/profile.png" alt="沈琦的 IP 形象">
        <div class="hud-inner">
          <div class="hud-left">
            <p class="hud-kicker">SHEN QI /// PROFILE 2026</p>
            <h1 class="hud-word">PROFILE</h1>
            <div class="hud-name">
              <img class="hud-avatar" src="assets/profile.png" alt="">
              <div>
                <span class="hud-en">SHEN QI</span>
                <strong>沈琦</strong>
              </div>
            </div>
            <p class="hud-role">求职方向：整机产品经理</p>
            <div class="hud-desc">
              八年经验，从交互设计做到整机产品。<br>
              做过割草机器人整机、工业软件和扫地机交互。
            </div>
            <ul class="hud-stats">
              <li><b>割草机器人</b><span>整机定义与量产</span></li>
              <li><b>工业软件</b><span>0→1 交付</span></li>
              <li><b>扫地机</b><span>交互重构</span></li>
              <li><b>海外验证</b><span>5 国 Beta</span></li>
            </ul>
            <p class="hud-foot">苏州 / 上海 / 杭州 · 1 个月内到岗 · <a href="mailto:{EMAIL}">邮箱</a> · <a href="assets/resume.pdf" download>简历 PDF</a></p>
          </div>
          <div class="hud-right">
            <span class="hud-coord">31.30°N<br>120.62°E</span>
          </div>
          <div class="hud-scroll">SCROLL</div>
        </div>
      </section>

      <section class="screen screen-work" id="work">
        <div class="screen-inner work-stage">
          <div class="work-rail">
            <p class="work-kicker">SHEN QI /// SELECTED WORK</p>
            <ul class="work-index" aria-label="项目切换">
              {''.join(vinyl_buttons)}
            </ul>
            <p class="work-foot">{len(projects):02d} PROJECTS · 2022—2026</p>
          </div>
          <div class="work-viewport">
            {''.join(work_slides)}
          </div>
        </div>
        <div class="work-counter"><span id="workCurrent">01</span> / {len(projects):02d}</div>
      </section>

      <section class="screen screen-experience" id="experience">
        <div class="screen-inner xp-stage">
          <header class="xp-head">
            <p class="kicker">SHEN QI /// CAREER</p>
            <h2 class="xp-title">经历</h2>
            <p class="xp-sub">从 UI、交互设计，做到机器人整机产品。八年，四家公司。</p>
          </header>
          <ol class="xp-list">
            {experience_rows}
          </ol>
        </div>
      </section>

      <section class="screen screen-contact" id="contact">
        <div class="screen-inner contact-stage">
          <p class="kicker">SHEN QI /// CONTACT</p>
          <h2 class="contact-title">有岗位，<br>或者想聊机器人。</h2>
          <p class="contact-copy">在找整机产品经理，或者想聊聊割草机器人、扫地机和工业软件，直接发邮件，或扫码加微信。</p>
          <div class="contact-grid">
            <div class="contact-cell">
              <span class="contact-label">EMAIL</span>
              <a class="contact-mail" href="mailto:{EMAIL}">{EMAIL}</a>
            </div>
            <div class="contact-cell">
              <span class="contact-label">WECHAT</span>
              <div class="contact-wechat">
                <img src="assets/wechat-qr.png" alt="微信二维码" width="96" height="96">
                <span>扫码添加</span>
              </div>
            </div>
            <div class="contact-cell">
              <span class="contact-label">BASED IN</span>
              <p>苏州 / 上海 / 杭州</p>
              <span class="contact-note">1 个月内到岗</span>
            </div>
          </div>
          <p class="contact-foot">© 2026 沈琦</p>
        </div>
      </section>
    </div>

    <nav class="section-dots" aria-label="页面导航">
      {section_dots}
    </nav>
    """
    return page(SITE_TITLE, SITE_DESC, body, base="", body_class="theme-dark deck-home")


def project_page(project: dict, projects: list[dict]) -> str:
    index = projects.index(project)
    prev_project = projects[index - 1] if index > 0 else None
    next_project = projects[index + 1] if index + 1 < len(projects) else None

    metrics = "".join(
        f"<span><b>{html.escape(value)}</b>{html.escape(label)}</span>"
        for value, label in project["metrics_list"]
    )
    body_html = project["body_html"]
    body_html = body_html.replace("<p>[[gallery]]</p>", project_gallery(project, "gallery"))
    body_html = body_html.replace("<p>[[gallery2]]</p>", project_gallery(project, "gallery2"))

    prev_html = (
        f'<a href="{html.escape(prev_project["slug"])}.html"><span>上一篇</span>← {html.escape(prev_project["title"])}</a>'
        if prev_project else ""
    )
    next_html = (
        f'<a class="next" href="{html.escape(next_project["slug"])}.html"><span>下一篇</span>{html.escape(next_project["title"])} →</a>'
        if next_project else ""
    )

    cover_img = project.get("cover_image")
    if cover_img:
        hero_html = (
            f'<div class="project-cover cover--photo" aria-hidden="true">'
            f'<img src="../assets/projects/{html.escape(project["slug"])}/{html.escape(cover_img)}" alt=""></div>'
        )
    else:
        hero_html = cover(project.get("cover", "lawn"), "project-cover")

    summary_text = project.get("summary", "").strip()
    summary_html = f'<p class="project-summary">{html.escape(summary_text)}</p>' if summary_text else ""

    body = f"""
    <article class="project">
      <header class="project-head">
        <a class="back" href="../index.html#work">← 返回作品</a>
        <p class="eyebrow">{html.escape(project.get('company', ''))} · {html.escape(project.get('role', ''))} · {html.escape(project.get('period', ''))}</p>
        <h1>{html.escape(project.get('title', ''))}</h1>
        {summary_html}
        <div class="project-metrics">{metrics}</div>
      </header>
      {hero_html}
      <div class="prose">
        {body_html}
      </div>
      <nav class="project-nav" aria-label="项目导航">
        {prev_html}
        {next_html}
      </nav>
    </article>
    """
    title = f"{project.get('title', '作品')} — 沈琦"
    return page(title, project.get("summary", SITE_DESC), body, base="../", body_class="theme-dark")


def now_page() -> str:
    meta, body_html = load_now()
    updated = meta.get("updated", "").replace("-", ".")
    body = f"""
    <article class="page">
      <header class="page-head">
        <p class="eyebrow">Now</p>
        <h1>近况</h1>
        <p class="page-meta">最近更新 {html.escape(updated)}</p>
      </header>
      <div class="page-rule"></div>
      <div class="prose">
        {body_html}
      </div>
    </article>
    """
    return page("近况 — 沈琦", "沈琦最近在做什么、关注什么。", body, base="")


def updates_index(updates: list[dict]) -> str:
    rows = "".join(
        f"""
        <li>
          <a href="{html.escape(item['slug'])}.html">
            <time datetime="{html.escape(item['date'])}">{html.escape(item['display_date'])}</time>
            <span class="u-title">{html.escape(item.get('title', ''))}</span>
            <span class="arrow" aria-hidden="true">↗</span>
          </a>
        </li>"""
        for item in updates
    )
    body = f"""
    <article class="page updates-page">
      <header class="page-head">
        <p class="eyebrow">Updates</p>
        <h1>更新</h1>
        <p class="page-meta">项目复盘、产品判断、求职进展，不定期记录。</p>
      </header>
      <div class="page-rule"></div>
      <ul class="update-list">
        {rows or '<li class="empty">还没有更新。</li>'}
      </ul>
    </article>
    """
    return page("更新 — 沈琦", "沈琦的项目复盘、产品判断与近况更新。", body, base="../")


def update_page(item: dict) -> str:
    body = f"""
    <article class="page update-page">
      <header class="page-head">
        <a class="back" href="index.html">← 全部更新</a>
        <p class="eyebrow">Update · {html.escape(item['display_date'])}</p>
        <h1>{html.escape(item.get('title', ''))}</h1>
      </header>
      <div class="page-rule"></div>
      <div class="prose">
        {item['body_html']}
      </div>
    </article>
    """
    return page(f"{item.get('title', '更新')} — 沈琦", item.get("summary", SITE_DESC), body, base="../")


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------

def build() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    projects = load_projects()
    updates = load_updates()

    (DIST / "index.html").write_text(home(projects, updates), encoding="utf-8")

    project_dir = DIST / "projects"
    project_dir.mkdir()
    for project in projects:
        (project_dir / f"{project['slug']}.html").write_text(
            project_page(project, projects), encoding="utf-8"
        )

    for item in STATIC.iterdir():
        dest = DIST / item.name
        if item.is_dir():
            shutil.copytree(item, dest)
        else:
            shutil.copy2(item, dest)

    docs = ROOT / "docs"
    if docs.exists():
        shutil.rmtree(docs)
    shutil.copytree(DIST, docs)

    print(f"Built {len(projects)} projects → {DIST} (mirrored to docs/)")


def serve() -> None:
    import http.server
    import functools

    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(DIST)
    )
    print("Serving http://localhost:8000  (Ctrl+C to stop)")
    http.server.ThreadingHTTPServer(("127.0.0.1", 8000), handler).serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve", action="store_true", help="serve dist/ after building")
    args = parser.parse_args()
    build()
    if args.serve:
        serve()
