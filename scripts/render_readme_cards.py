#!/usr/bin/env python3
"""Render animated, self-contained SVG profile cards for PratikshaSingh04.

Everything stays <img>-safe for GitHub READMEs:
- Inline <style> with CSS @keyframes
- SMIL <animate> elements (with final values set as base attributes)
- Subsetted base64 WOFF @font-face data URIs embedded directly in each SVG
- Full @media (prefers-reduced-motion: reduce) support
- STATIC=1 env var (or --static flag) renders the exact final frame with zero animation

Theme colors, fonts, copy, tiles, and featured repos live in CONFIG below so
you can match your personal website in seconds once it's live.
"""

from __future__ import annotations

import base64
import datetime as dt
import html
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
FONTS_DIR = ROOT / "fonts"
DATA_PATH = ROOT / "data" / "contributions.json"
OUT_DIR = ROOT / "cards"

STATIC = os.environ.get("STATIC", "").strip().lower() in {"1", "true", "yes"} or "--static" in sys.argv

# ---------------------------------------------------------------------------
# CONFIG — swap these values once your personal website & brand are live
# ---------------------------------------------------------------------------
THEME: dict[str, Any] = {
    # Surfaces & ink (warm editorial paper palette)
    "bg": "#FAF8F5",
    "bg_subtle": "#F3EEE8",
    "border": "#E4DCD2",
    "border_strong": "#D3C8BC",
    "ink": "#1C1917",
    "ink_secondary": "#44403C",
    "muted": "#78716C",
    "rule": "#E7E0D7",
    # Brand accent (rose-crimson) + heatmap 5-step ramp
    "brand": "#C0265B",
    "brand_soft": "#FDF2F6",
    "brand_border": "#F2C6D6",
    "heatmap": ["#EFE9E1", "#F5C6D6", "#E37DA2", "#C0265B", "#7A1437"],
    # World / category accents
    "teal": "#0F766E",
    "teal_soft": "#F0F9F7",
    "teal_border": "#BFE3DC",
    "indigo": "#4338CA",
    "indigo_soft": "#F2F1FD",
    "indigo_border": "#CBC7F5",
    "amber": "#B45309",
    "amber_soft": "#FDF6EC",
    "amber_border": "#F0D2AA",
    # Typography families matching fonts/*.woff
    "font_serif": "'Instrument Serif', Georgia, serif",
    "font_sans": "'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    "font_mono": "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
}

PROFILE: dict[str, str] = {
    "username": "PratikshaSingh04",
    "eyebrow": "PRATIKSHASINGH04 · GITHUB PROFILE",
    "name": "Pratiksha Singh",
    "tagline": "Building explainable AI, urban digital twins, and thoughtful everyday tools.",
    "monogram": "PS",
    "meta_left": "8 projects  ·  TypeScript · Python · Java · C#",
    "meta_right": "Joined Oct 2024",
}

TILES: list[dict[str, str]] = [
    {
        "file": "tile-ai.svg",
        "index": "01",
        "kicker": "AI & ML",
        "title": "Explainable",
        "copy": "XGBoost, TreeSHAP &",
        "copy2": "Bayesian inference.",
        "link_label": "civora-ai",
        "accent": "teal",
        "delay": "0.34",
    },
    {
        "file": "tile-apps.svg",
        "index": "02",
        "kicker": "PRODUCT",
        "title": "Thoughtful",
        "copy": "Smart planners &",
        "copy2": "gamified habit tools.",
        "link_label": "ROAMIO_AI",
        "accent": "brand",
        "delay": "0.48",
    },
    {
        "file": "tile-code.svg",
        "index": "03",
        "kicker": "ARCHIVE",
        "title": "8 Projects",
        "copy": "Python, TypeScript,",
        "copy2": "Java & C# on GitHub.",
        "link_label": "all repos",
        "accent": "indigo",
        "delay": "0.62",
    },
]

FEATURED_REPOS: list[dict[str, Any]] = [
    {
        "file": "repo-civora-ai.svg",
        "name": "civora-ai",
        "lang": "TypeScript",
        "lang_color": "#3178C6",
        "desc1": "Explainable AI digital twin for urban flood",
        "desc2": "risk planning in Mumbai's K/East Ward.",
        "tags": ["FastAPI", "React", "XGBoost", "TreeSHAP"],
        "updated": "Dec 2026",
        "stars": 0,
        "accent": "teal",
        "delay": "0.88",
    },
    {
        "file": "repo-the-last-alibi.svg",
        "name": "The-Last-Alibi",
        "lang": "Python",
        "lang_color": "#3572A5",
        "desc1": "Explainable mystery detective game ranking",
        "desc2": "suspects through Bayesian evidence updates.",
        "tags": ["Bayesian", "Rule Engine", "XAI"],
        "updated": "Oct 2026",
        "stars": 0,
        "accent": "indigo",
        "delay": "1.00",
    },
    {
        "file": "repo-roamio-ai.svg",
        "name": "ROAMIO_AI",
        "lang": "HTML",
        "lang_color": "#E34C26",
        "desc1": "AI-powered day planner tailoring schedules",
        "desc2": "to mood, energy, budget, and weather.",
        "tags": ["AI Planner", "Student Tool"],
        "updated": "Mar 2026",
        "stars": 1,
        "accent": "brand",
        "delay": "1.12",
    },
    {
        "file": "repo-rosa-safepath-ai.svg",
        "name": "ROSA-SafePath-AI",
        "lang": "Python",
        "lang_color": "#3572A5",
        "desc1": "Safety-aware route planner with hazard maps,",
        "desc2": "heatmaps, OSMnx routing, and SOS logging.",
        "tags": ["Streamlit", "Folium", "OSMnx", "NetworkX"],
        "updated": "Oct 2025",
        "stars": 0,
        "accent": "amber",
        "delay": "1.24",
    },
]

# ---------------------------------------------------------------------------
# Font loading (base64 WOFF data URIs)
# ---------------------------------------------------------------------------
FONT_SPECS = [
    ("serif-400.woff", "Instrument Serif", "normal", "400"),
    ("serif-italic.woff", "Instrument Serif", "italic", "400"),
    ("sans-400.woff", "Plus Jakarta Sans", "normal", "400"),
    ("sans-600.woff", "Plus Jakarta Sans", "normal", "600"),
    ("mono-400.woff", "JetBrains Mono", "normal", "400"),
    ("mono-500.woff", "JetBrains Mono", "normal", "500"),
]

_FONT_CACHE: dict[str, str] = {}


def _font_b64(filename: str) -> str:
    if filename not in _FONT_CACHE:
        path = FONTS_DIR / filename
        if not path.is_file():
            raise FileNotFoundError(
                f"Missing subsetted font {path}. See fonts/README.md for the pyftsubset command."
            )
        _FONT_CACHE[filename] = base64.b64encode(path.read_bytes()).decode("ascii")
    return _FONT_CACHE[filename]


def font_faces(keys: set[str]) -> str:
    """Emit @font-face declarations only for the font files a given card uses."""
    rules = []
    for fname, family, style, weight in FONT_SPECS:
        if fname not in keys:
            continue
        b64 = _font_b64(fname)
        rules.append(
            f"@font-face{{"
            f"font-family:'{family}';"
            f"font-style:{style};"
            f"font-weight:{weight};"
            f"font-display:block;"
            f"src:url(data:font/woff;base64,{b64}) format('woff');"
            f"}}"
        )
    return "\n".join(rules)


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def approx_text_width(text: str, font_size: float, ratio: float = 0.61) -> float:
    return len(text) * font_size * ratio


def base_css(used_fonts: set[str], extra: str = "") -> str:
    faces = font_faces(used_fonts)
    anim_css = (
        """
@keyframes fadeUp {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}
@keyframes growY {
  from { transform: scaleY(0); opacity: 0.35; }
  to { transform: scaleY(1); opacity: 1; }
}
@keyframes pulseDot {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}
.reveal {
  opacity: 0;
  animation: fadeUp 0.55s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
.fade {
  opacity: 0;
  animation: fadeIn 0.45s ease-out forwards;
}
.pulse {
  animation: pulseDot 2.4s ease-in-out infinite;
}
"""
        if not STATIC
        else """
.reveal, .fade { opacity: 1; transform: none; }
"""
    )
    reduced_motion = """
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation: none !important;
    transition: none !important;
  }
  .reveal, .fade, .bar-anim, .cell-anim {
    opacity: 1 !important;
    transform: none !important;
  }
}
"""
    return f"""
{faces}
.serif {{ font-family: {THEME['font_serif']}; }}
.sans {{ font-family: {THEME['font_sans']}; }}
.mono {{ font-family: {THEME['font_mono']}; }}
{anim_css}
{extra}
{reduced_motion}
""".strip()


def svg_wrap(width: int, height: int, title: str, css: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">\n'
        f"<title>{esc(title)}</title>\n"
        f"<style>\n{css}\n</style>\n"
        f"{body}\n"
        f"</svg>\n"
    )


def smil_line_draw(x1: float, y1: float, x2: float, y2: float, stroke: str, stroke_width: float, begin: float, dur: float = 0.7) -> str:
    length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    if STATIC:
        return (
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round" />'
        )
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round" '
        f'stroke-dasharray="{length:.1f}" stroke-dashoffset="0">'
        f'<animate attributeName="stroke-dashoffset" from="{length:.1f}" to="0" '
        f'begin="{begin:.2f}s" dur="{dur:.2f}s" fill="freeze" '
        f'calcMode="spline" keySplines="0.22 1 0.36 1" keyTimes="0;1" />'
        f"</line>"
    )


def delay_attr(sec: float) -> str:
    return "" if STATIC else f'style="animation-delay:{sec:.2f}s"'


def accent_tokens(name: str) -> tuple[str, str, str]:
    if name == "brand":
        return THEME["brand"], THEME["brand_soft"], THEME["brand_border"]
    return THEME[name], THEME[f"{name}_soft"], THEME[f"{name}_border"]


# ---------------------------------------------------------------------------
# Card 1: Hero (typography-led, no portrait/illustration)
# ---------------------------------------------------------------------------
def render_hero() -> str:
    W, H = 880, 212
    used = {"serif-400.woff", "serif-italic.woff", "sans-400.woff", "mono-400.woff", "mono-500.woff"}
    extra = (
        """
.orbit-slow {
  transform-box: fill-box;
  transform-origin: center;
  animation: orbitSpin 42s linear infinite;
}
@keyframes orbitSpin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
"""
        if not STATIC
        else ""
    )
    css = base_css(used, extra)

    top_accent = (
        f'<rect x="0" y="0" width="{W}" height="4" fill="{THEME["brand"]}" />'
        if STATIC
        else (
            f'<rect x="0" y="0" width="{W}" height="4" fill="{THEME["brand"]}">'
            f'<animate attributeName="width" from="0" to="{W}" begin="0.02s" dur="0.75s" '
            f'fill="freeze" calcMode="spline" keySplines="0.22 1 0.36 1" keyTimes="0;1" />'
            f"</rect>"
        )
    )

    # Subtle typographic emblem on the right (keeps the hero balanced without a portrait)
    cx, cy = 772, 106
    emblem = f"""
  <g class="fade" {delay_attr(0.20)}>
    <circle cx="{cx}" cy="{cy}" r="62" fill="{THEME['brand_soft']}" stroke="{THEME['brand_border']}" stroke-width="1" />
    <g class="orbit-slow">
      <circle cx="{cx}" cy="{cy}" r="49" fill="none" stroke="{THEME['border_strong']}" stroke-width="1" stroke-dasharray="3 6" />
      <circle cx="{cx}" cy="{cy - 49}" r="3" fill="{THEME['brand']}" />
      <circle cx="{cx + 42}" cy="{cy + 25}" r="2.2" fill="{THEME['teal']}" />
      <circle cx="{cx - 42}" cy="{cy + 25}" r="2.2" fill="{THEME['indigo']}" />
    </g>
    <circle cx="{cx}" cy="{cy}" r="34" fill="{THEME['bg']}" stroke="{THEME['brand_border']}" stroke-width="1" />
    <text x="{cx}" y="{cy + 12}" text-anchor="middle" class="serif" font-size="36" fill="{THEME['brand']}" letter-spacing="-0.02em">{esc(PROFILE['monogram'])}</text>
  </g>"""

    body = f"""
  <defs>
    <clipPath id="hero-clip"><rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" /></clipPath>
    <pattern id="hero-dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1" fill="{THEME['border']}" opacity="0.55" />
    </pattern>
  </defs>
  <g clip-path="url(#hero-clip)">
    <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="{THEME['bg']}" />
    <rect x="0" y="0" width="{W}" height="{H}" fill="url(#hero-dots)" opacity="0.45" />
    {top_accent}
  </g>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{THEME['border']}" />

  <!-- Eyebrow -->
  <g class="reveal" {delay_attr(0.06)}>
    <circle cx="44" cy="48" r="3.5" fill="{THEME['brand']}" class="{'pulse' if not STATIC else ''}" />
    <text x="56" y="52" class="mono" font-size="11" font-weight="500" fill="{THEME['muted']}" letter-spacing="0.14em">{esc(PROFILE['eyebrow'])}</text>
  </g>

  <!-- Name -->
  <g class="reveal" {delay_attr(0.14)}>
    <text x="40" y="114" class="serif" font-size="60" fill="{THEME['ink']}" letter-spacing="-0.015em">{esc(PROFILE['name'])}</text>
  </g>

  <!-- One-line summary -->
  <g class="reveal" {delay_attr(0.22)}>
    <text x="42" y="144" class="sans" font-size="15.5" fill="{THEME['ink_secondary']}">{esc(PROFILE['tagline'])}</text>
  </g>

  <!-- Divider rule -->
  {smil_line_draw(40, 166, 672, 166, THEME['rule'], 1, 0.24, 0.6)}

  <!-- Quiet metadata row -->
  <g class="reveal" {delay_attr(0.28)}>
    <text x="40" y="188" class="mono" font-size="11" fill="{THEME['muted']}">{esc(PROFILE['meta_left'])}</text>
    <text x="672" y="188" text-anchor="end" class="mono" font-size="11" fill="{THEME['muted']}">{esc(PROFILE['meta_right'])}</text>
  </g>

  {emblem}
"""
    return svg_wrap(W, H, f"{PROFILE['name']} — {PROFILE['tagline']}", css, body)


# ---------------------------------------------------------------------------
# Card 2: Three linked tiles (rendered at width="32.5%" in README)
# ---------------------------------------------------------------------------
def render_tile(tile: dict[str, str]) -> str:
    W, H = 280, 158
    accent, soft, border = accent_tokens(tile["accent"])
    delay = float(tile["delay"])
    used = {"serif-400.woff", "sans-400.woff", "mono-400.woff", "mono-500.woff"}
    css = base_css(used)

    badge_text = f"{tile['index']} / {tile['kicker']}"
    bar_w = W - 40
    top_bar = (
        f'<rect x="20" y="16" width="{bar_w}" height="2.5" rx="1.25" fill="{accent}" opacity="0.22" />'
        + (
            f'<rect x="20" y="16" width="38" height="2.5" rx="1.25" fill="{accent}" />'
            if STATIC
            else (
                f'<rect x="20" y="16" width="38" height="2.5" rx="1.25" fill="{accent}">'
                f'<animate attributeName="width" from="0" to="38" begin="{delay + 0.05:.2f}s" dur="0.5s" fill="freeze" />'
                f"</rect>"
            )
        )
    )

    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="{THEME['bg']}" stroke="{THEME['border']}" />
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13.5" fill="{soft}" opacity="0.55" />
  {top_bar}

  <g class="reveal" {delay_attr(delay)}>
    <text x="20" y="42" class="mono" font-size="10.5" font-weight="500" fill="{accent}" letter-spacing="0.12em">{esc(badge_text)}</text>
    <text x="20" y="80" class="serif" font-size="36" fill="{THEME['ink']}" letter-spacing="-0.015em">{esc(tile['title'])}</text>
    <text x="20" y="102" class="sans" font-size="12.5" fill="{THEME['ink_secondary']}">{esc(tile['copy'])}</text>
    <text x="20" y="118" class="sans" font-size="12.5" fill="{THEME['ink_secondary']}">{esc(tile['copy2'])}</text>
  </g>

  <g class="reveal" {delay_attr(delay + 0.08)}>
    <line x1="20" y1="132" x2="{W - 20}" y2="132" stroke="{border}" stroke-width="1" opacity="0.7" />
    <text x="20" y="146" class="mono" font-size="10.5" font-weight="500" fill="{accent}">{esc(tile['link_label'])}</text>
    <text x="{W - 20}" y="146" text-anchor="end" class="mono" font-size="12" fill="{accent}">↗</text>
  </g>
"""
    return svg_wrap(W, H, f"{tile['kicker']}: {tile['title']} — {tile['copy']} {tile['copy2']}", css, body)


# ---------------------------------------------------------------------------
# Section header divider card
# ---------------------------------------------------------------------------
def render_section_title(eyebrow: str, heading: str, right_note: str, delay: float, mode: str = "light") -> str:
    W, H = 880, 48
    used = {"serif-italic.woff", "mono-400.woff", "mono-500.woff"}
    css = base_css(used)

    is_dark = mode == "dark"
    eyebrow_col = "#F07AA3" if is_dark else THEME["brand"]
    heading_col = "#F5F2ED" if is_dark else THEME["ink"]
    rule_col = "#3A3F47" if is_dark else THEME["border_strong"]
    note_col = "#9CA3AF" if is_dark else THEME["muted"]

    heading_x = 18 + approx_text_width(eyebrow, 10.5, 0.72)
    left_end = heading_x + approx_text_width(heading, 25, 0.38) + 18
    right_start = W - 20 - (approx_text_width(right_note, 10.5, 0.65) + 12 if right_note else 0)
    rule_end = max(left_end + 40, right_start)

    body = f"""
  <g class="reveal" {delay_attr(delay)}>
    <text x="6" y="30" class="mono" font-size="10.5" font-weight="500" fill="{eyebrow_col}" letter-spacing="0.16em">{esc(eyebrow)}</text>
    <text x="{heading_x:.1f}" y="31" class="serif" font-style="italic" font-size="25" fill="{heading_col}">{esc(heading)}</text>
  </g>
  {smil_line_draw(left_end, 26, rule_end, 26, rule_col, 1, delay + 0.08, 0.65)}
  {f'<g class="fade" {delay_attr(delay + 0.14)}><text x="{W - 6}" y="30" text-anchor="end" class="mono" font-size="10.5" fill="{note_col}">{esc(right_note)}</text></g>' if right_note else ''}
"""
    return svg_wrap(W, H, f"{eyebrow} — {heading}", css, body)


# ---------------------------------------------------------------------------
# Featured Repo Card (2×2 layout at width="49.2%" in README)
# ---------------------------------------------------------------------------
def render_repo_card(repo: dict[str, Any]) -> str:
    W, H = 432, 170
    accent, soft, border = accent_tokens(repo["accent"])
    delay = float(repo["delay"])
    used = {"serif-400.woff", "sans-400.woff", "sans-600.woff", "mono-400.woff", "mono-500.woff"}
    css = base_css(used)

    # Render tech pills dynamically
    pills_svg = []
    px = 22.0
    for tag in repo["tags"]:
        tw = max(44.0, approx_text_width(tag, 10.2, 0.62) + 16)
        pills_svg.append(
            f'<rect x="{px:.1f}" y="110" width="{tw:.1f}" height="20" rx="10" '
            f'fill="{soft}" stroke="{border}" stroke-width="0.9" />'
            f'<text x="{px + tw / 2:.1f}" y="123.5" text-anchor="middle" '
            f'class="mono" font-size="10" fill="{accent}">{esc(tag)}</text>'
        )
        px += tw + 6

    star_part = (
        f'<text x="{W - 50}" y="152" text-anchor="end" class="mono" font-size="10.5" fill="{THEME["ink_secondary"]}">★ {repo["stars"]}</text>'
        if repo.get("stars", 0) > 0
        else ""
    )

    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14" fill="{THEME['bg']}" stroke="{THEME['border']}" />
  <rect x="0.5" y="20" width="3.5" height="{H - 40}" rx="1.75" fill="{accent}" />

  <g class="reveal" {delay_attr(delay)}>
    <!-- Repo header -->
    <text x="22" y="38" class="sans" font-size="16" font-weight="600" fill="{THEME['ink']}" letter-spacing="-0.01em">{esc(repo['name'])}</text>
    <circle cx="{W - 22 - approx_text_width(repo['lang'], 10.5, 0.63) - 9:.1f}" cy="33.5" r="4" fill="{repo['lang_color']}" />
    <text x="{W - 22}" y="37" text-anchor="end" class="mono" font-size="10.5" fill="{THEME['muted']}">{esc(repo['lang'])}</text>

    <!-- Description -->
    <text x="22" y="69" class="sans" font-size="13" fill="{THEME['ink_secondary']}">{esc(repo['desc1'])}</text>
    <text x="22" y="88" class="sans" font-size="13" fill="{THEME['ink_secondary']}">{esc(repo['desc2'])}</text>

    <!-- Tags -->
    {''.join(pills_svg)}
  </g>

  <!-- Footer -->
  <g class="fade" {delay_attr(delay + 0.1)}>
    <line x1="22" y1="138" x2="{W - 22}" y2="138" stroke="{THEME['rule']}" stroke-width="1" />
    <text x="22" y="153" class="mono" font-size="10.2" fill="{THEME['muted']}">Updated {esc(repo['updated'])}</text>
    {star_part}
    <text x="{W - 22}" y="153" text-anchor="end" class="mono" font-size="11.5" font-weight="500" fill="{accent}">↗</text>
  </g>
"""
    return svg_wrap(W, H, f"{repo['name']} ({repo['lang']}): {repo['desc1']} {repo['desc2']}", css, body)


# ---------------------------------------------------------------------------
# Contribution Stats: Monthly Chart + Streak / Active / Busiest Day
# ---------------------------------------------------------------------------
def _fmt_date(iso: str | None) -> str:
    if not iso:
        return "—"
    try:
        d = dt.date.fromisoformat(iso)
        return d.strftime("%b %d").replace(" 0", " ")
    except ValueError:
        return iso


def _fmt_month_range(start_iso: str, end_iso: str) -> str:
    try:
        s = dt.date.fromisoformat(start_iso)
        e = dt.date.fromisoformat(end_iso)
        return f"{s.strftime('%b %Y')} – {e.strftime('%b %Y')}"
    except ValueError:
        return f"{start_iso} – {end_iso}"


def render_activity(data: dict[str, Any], delay: float = 1.50) -> str:
    W, H = 880, 286
    used = {"serif-400.woff", "sans-400.woff", "sans-600.woff", "mono-400.woff", "mono-500.woff"}
    extra = f"""
.bar-anim {{
  transform-box: fill-box;
  transform-origin: center bottom;
  {"animation: growY 0.6s cubic-bezier(0.22, 1, 0.36, 1) forwards; opacity: 0.35; transform: scaleY(0);" if not STATIC else ""}
}}
"""
    css = base_css(used, extra)

    total = int(data.get("total_contributions", 0))
    active_days = int(data.get("active_days", 0))
    avg_day = data.get("avg_per_active_day", 0)
    cur_streak = int(data.get("current_streak", {}).get("length", 0))
    long_streak = int(data.get("longest_streak", {}).get("length", 0))
    best_count = int(data.get("best_day", {}).get("count", 0))
    best_date = _fmt_date(data.get("best_day", {}).get("date"))
    rng_label = _fmt_month_range(data["range"]["start"], data["range"]["end"])
    monthly: list[dict[str, Any]] = list(data.get("monthly", []))[-12:]

    # 4 crisp KPI boxes
    kpis = [
        ("TOTAL", str(total), "last 12 months", THEME["brand"]),
        ("BEST STREAK", f"{long_streak}d", f"{cur_streak}d current", THEME["ink"]),
        ("ACTIVE DAYS", str(active_days), f"{avg_day} avg / day", THEME["ink"]),
        ("BUSIEST DAY", str(best_count), best_date, THEME["brand"]),
    ]
    kpi_svg = []
    kw, kgap = 198, 12
    kx0 = 26
    for i, (label, value, sub, color) in enumerate(kpis):
        x = kx0 + i * (kw + kgap)
        kpi_svg.append(
            f'<g class="reveal" {delay_attr(delay + 0.05 + i * 0.05)}>'
            f'<rect x="{x}" y="66" width="{kw}" height="62" rx="10" fill="{THEME["bg_subtle"]}" stroke="{THEME["rule"]}" />'
            f'<text x="{x + 14}" y="84" class="mono" font-size="9.5" font-weight="500" fill="{THEME["muted"]}" letter-spacing="0.12em">{esc(label)}</text>'
            f'<text x="{x + 14}" y="113" class="sans" font-size="24" font-weight="600" fill="{color}" letter-spacing="-0.02em">{esc(value)}</text>'
            f'<text x="{x + kw - 14}" y="111" text-anchor="end" class="mono" font-size="10" fill="{THEME["muted"]}">{esc(sub)}</text>'
            f"</g>"
        )

    # Monthly bars geometry
    chart_x, chart_w = 34, W - 68
    chart_top, chart_bottom = 160, 248
    chart_h = chart_bottom - chart_top
    max_val = max((int(m["total"]) for m in monthly), default=1) or 1
    peak_val = max((int(m["total"]) for m in monthly), default=0)

    # Subtle baseline & mid gridline
    grid_svg = [
        f'<line x1="{chart_x}" y1="{chart_top}" x2="{chart_x + chart_w}" y2="{chart_top}" stroke="{THEME["rule"]}" stroke-dasharray="3 4" />',
        f'<line x1="{chart_x}" y1="{chart_top + chart_h / 2:.1f}" x2="{chart_x + chart_w}" y2="{chart_top + chart_h / 2:.1f}" stroke="{THEME["rule"]}" stroke-dasharray="3 4" />',
        f'<line x1="{chart_x}" y1="{chart_bottom}" x2="{chart_x + chart_w}" y2="{chart_bottom}" stroke="{THEME["border_strong"]}" stroke-width="1" />',
    ]

    bars_svg = []
    n = len(monthly) or 1
    slot = chart_w / n
    bar_w = min(40.0, slot * 0.62)

    for i, m in enumerate(monthly):
        val = int(m["total"])
        bx = chart_x + i * slot + (slot - bar_w) / 2
        cx = bx + bar_w / 2
        b_delay = delay + 0.18 + i * 0.035

        if val > 0:
            bh = max(8.0, (val / max_val) * chart_h)
            by = chart_bottom - bh
            is_peak = val == peak_val and peak_val > 0
            fill = THEME["brand"] if is_peak else "#E59AB4"
            bars_svg.append(
                f'<rect class="bar-anim" {delay_attr(b_delay)} x="{bx:.1f}" y="{by:.1f}" '
                f'width="{bar_w:.1f}" height="{bh:.1f}" rx="4" fill="{fill}" />'
            )
            bars_svg.append(
                f'<text class="fade mono" {delay_attr(b_delay + 0.22)} x="{cx:.1f}" y="{by - 6:.1f}" '
                f'text-anchor="middle" font-size="10" font-weight="500" '
                f'fill="{THEME["brand"] if is_peak else THEME["ink_secondary"]}">{val}</text>'
            )
        else:
            # Quiet baseline dot for zero months
            bars_svg.append(
                f'<rect x="{cx - 4:.1f}" y="{chart_bottom - 3}" width="8" height="3" rx="1.5" fill="{THEME["border_strong"]}" opacity="0.65" />'
            )

        bars_svg.append(
            f'<text x="{cx:.1f}" y="{chart_bottom + 18}" text-anchor="middle" '
            f'class="mono" font-size="10" fill="{THEME["muted"]}">{esc(m["label"])}</text>'
        )

    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="{THEME['bg']}" stroke="{THEME['border']}" />

  <g class="reveal" {delay_attr(delay)}>
    <text x="26" y="38" class="serif" font-size="28" fill="{THEME['ink']}">Contributions per month</text>
    <text x="{W - 26}" y="36" text-anchor="end" class="mono" font-size="11" fill="{THEME['muted']}">{esc(rng_label)}</text>
  </g>

  {''.join(kpi_svg)}
  {''.join(grid_svg)}
  {''.join(bars_svg)}
"""
    return svg_wrap(W, H, f"Monthly contributions: {total} total, {active_days} active days, {long_streak} day best streak, busiest day {best_date} ({best_count})", css, body)


# ---------------------------------------------------------------------------
# Contribution Graph Heatmap (brand rose-crimson, VERY LAST card)
# ---------------------------------------------------------------------------
def render_heatmap(data: dict[str, Any], delay: float = 1.88) -> str:
    W, H = 880, 212
    used = {"serif-400.woff", "mono-400.woff", "mono-500.woff"}
    extra = f"""
.cell-anim {{
  {"animation: fadeIn 0.35s ease-out forwards; opacity: 0;" if not STATIC else ""}
}}
"""
    css = base_css(used, extra)

    days: list[dict[str, Any]] = sorted(data.get("days", []), key=lambda d: str(d["date"]))
    total = int(data.get("total_contributions", 0))
    ramp: list[str] = THEME["heatmap"]

    # Build Sunday-aligned week columns (GitHub convention)
    start_date = dt.date.fromisoformat(days[0]["date"])
    # Python weekday(): Mon=0..Sun=6; offset to Sunday=0..Sat=6
    lead_blanks = (start_date.weekday() + 1) % 7
    grid: list[dict[str, Any] | None] = [None] * lead_blanks + days
    while len(grid) % 7 != 0:
        grid.append(None)
    num_weeks = len(grid) // 7

    left_pad = 58
    right_pad = 26
    top_pad = 78
    avail_w = W - left_pad - right_pad
    gap = 3
    cell = (avail_w - gap * (num_weeks - 1)) / num_weeks
    cell = min(13.0, max(8.0, cell))
    pitch = cell + gap
    grid_w = num_weeks * pitch - gap
    gx0 = left_pad + (avail_w - grid_w) / 2

    # Month labels placed on the first column containing the 1st of each month (clean Jan–Dec axis)
    month_labels = []
    last_x = -999.0
    for w_idx in range(num_weeks):
        col_days = [d for d in grid[w_idx * 7 : w_idx * 7 + 7] if d is not None]
        if not col_days:
            continue
        x = gx0 + w_idx * pitch
        first_of_month = next(
            (dt.date.fromisoformat(d["date"]) for d in col_days if dt.date.fromisoformat(d["date"]).day == 1),
            None,
        )
        if first_of_month is not None and (x - last_x) >= 28:
            month_labels.append(
                f'<text x="{x:.1f}" y="{top_pad - 10}" class="mono" font-size="9.5" fill="{THEME["muted"]}">{first_of_month.strftime("%b")}</text>'
            )
            last_x = x

    # Weekday labels (Mon=1, Wed=3, Fri=5 in Sun=0 layout)
    weekday_labels = []
    for row_idx, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        y = top_pad + row_idx * pitch + cell - 1.5
        weekday_labels.append(
            f'<text x="{gx0 - 8:.1f}" y="{y:.1f}" text-anchor="end" class="mono" font-size="9.5" fill="{THEME["muted"]}">{label}</text>'
        )

    # Cells with gentle left-to-right wave stagger
    cells_svg = []
    for w_idx in range(num_weeks):
        col_delay = delay + 0.08 + (w_idx / max(num_weeks, 1)) * 0.65
        for r_idx in range(7):
            item = grid[w_idx * 7 + r_idx]
            if item is None:
                continue
            level = max(0, min(4, int(item.get("level", 0))))
            count = int(item.get("count", 0))
            fill = ramp[level]
            x = gx0 + w_idx * pitch
            y = top_pad + r_idx * pitch
            stroke = f' stroke="{THEME["border"]}" stroke-width="0.4"' if level == 0 else ""
            title = f"{item['date']}: {count} contribution{'s' if count != 1 else ''}"
            cells_svg.append(
                f'<rect class="cell-anim" {delay_attr(col_delay)} x="{x:.1f}" y="{y:.1f}" '
                f'width="{cell:.1f}" height="{cell:.1f}" rx="2.5" fill="{fill}"{stroke}>'
                f"<title>{esc(title)}</title></rect>"
            )

    # Legend (bottom right, kept neatly inside card padding)
    leg_y = top_pad + 7 * pitch + 16
    leg_x_end = gx0 + grid_w
    sw = 10
    sgap = 3
    more_w = 34
    leg_right = leg_x_end - more_w
    leg_start = leg_right - (5 * sw + 4 * sgap)
    legend_svg = [
        f'<text x="{leg_start - 7:.1f}" y="{leg_y + 8.5:.1f}" text-anchor="end" class="mono" font-size="9.5" fill="{THEME["muted"]}">Less</text>'
    ]
    for i, c in enumerate(ramp):
        stroke = f' stroke="{THEME["border"]}" stroke-width="0.5"' if i == 0 else ""
        legend_svg.append(
            f'<rect x="{leg_start + i * (sw + sgap):.1f}" y="{leg_y:.1f}" width="{sw}" height="{sw}" rx="2" fill="{c}"{stroke} />'
        )
    legend_svg.append(
        f'<text x="{leg_right + 7:.1f}" y="{leg_y + 8.5:.1f}" class="mono" font-size="9.5" fill="{THEME["muted"]}">More</text>'
    )

    gen_raw = str(data.get("generated_at", ""))[:10]
    updated_note = f"Refreshed daily  ·  {gen_raw}" if gen_raw else "Refreshed daily"

    body = f"""
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="{THEME['bg']}" stroke="{THEME['border']}" />

  <g class="reveal" {delay_attr(delay)}>
    <text x="26" y="38" class="serif" font-size="28" fill="{THEME['ink']}">Contribution graph</text>
    <rect x="{W - 180}" y="19" width="154" height="24" rx="12" fill="{THEME['brand_soft']}" stroke="{THEME['brand_border']}" />
    <text x="{W - 103}" y="35" text-anchor="middle" class="mono" font-size="10.5" font-weight="500" fill="{THEME['brand']}">{total} in the last year</text>
  </g>

  {''.join(month_labels)}
  {''.join(weekday_labels)}
  {''.join(cells_svg)}

  <g class="fade" {delay_attr(delay + 0.35)}>
    <text x="{gx0:.1f}" y="{leg_y + 8.5:.1f}" class="mono" font-size="9.5" fill="{THEME['muted']}">{esc(updated_note)}</text>
    {''.join(legend_svg)}
  </g>
"""
    return svg_wrap(W, H, f"Contribution graph for {data.get('username', PROFILE['username'])} ({total} contributions in the last year)", css, body)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> int:
    if not DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Missing contribution data at {DATA_PATH}. Run scripts/fetch_contributions.py first."
        )
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    outputs: dict[str, str] = {
        "hero.svg": render_hero(),
        "title-projects-light.svg": render_section_title("FEATURED WORK", "Selected repositories", "4 flagship builds", 0.76, "light"),
        "title-projects-dark.svg": render_section_title("FEATURED WORK", "Selected repositories", "4 flagship builds", 0.76, "dark"),
        "title-activity-light.svg": render_section_title("ACTIVITY", "The last twelve months", f"@{PROFILE['username']}", 1.38, "light"),
        "title-activity-dark.svg": render_section_title("ACTIVITY", "The last twelve months", f"@{PROFILE['username']}", 1.38, "dark"),
        "activity.svg": render_activity(data, 1.50),
        "heatmap.svg": render_heatmap(data, 1.88),
    }
    for tile in TILES:
        outputs[tile["file"]] = render_tile(tile)
    for repo in FEATURED_REPOS:
        outputs[repo["file"]] = render_repo_card(repo)

    for fname, svg in outputs.items():
        path = OUT_DIR / fname
        path.write_text(svg, encoding="utf-8")
        print(f"wrote cards/{fname} ({len(svg.encode('utf-8')):,} bytes)")

    mode = "STATIC=1 (final frame)" if STATIC else "animated"
    print(f"done: rendered {len(outputs)} SVG cards in {mode} mode")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
