#!/usr/bin/env python3
"""Static site generator for epastech.ir.

Reads content/*.json and templates/*.html, then writes the finished website to
dist/. Only the Python standard library is used.

Usage:
    python build.py                        # site served from the root of a domain
    python build.py --base-path /my-repo   # site served from user.github.io/my-repo
"""

from __future__ import annotations

import argparse
import datetime
import functools
import hashlib
import html
import json
import math
import posixpath
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

PROJECT_DIR = Path(__file__).resolve().parent
CONTENT_DIR = PROJECT_DIR / "content"
TEMPLATE_DIR = PROJECT_DIR / "templates"
STATIC_DIR = PROJECT_DIR / "static"
OUTPUT_DIR = PROJECT_DIR / "dist"

DEFAULT_SHARE_IMAGE = "assets/img/og-image.jpg"
PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
LATIN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TOKEN_PATTERN = re.compile(r"\{\{\{\s*([\w.-]+)\s*\}\}\}|\{\{\s*([\w.-]+)\s*\}\}")
LATIN_PARENTHESES_PATTERN = re.compile(r"\([A-Za-z0-9][A-Za-z0-9&+./,\- ]*\)")
STYLESHEET_PATH = "assets/css/main.css"
STYLESHEET_IMAGE_PATTERN = re.compile(r'url\("(\.\./img/[^"?#)]+)"\)')

ICON_PATHS = {
    "activity": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "arrow-left": '<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "close": '<path d="M18 6 6 18M6 6l12 12"/>',
    "cpu": (
        '<rect x="5" y="5" width="14" height="14" rx="2"/>'
        '<rect x="9.5" y="9.5" width="5" height="5" rx="1"/>'
        '<path d="M9 2v3M15 2v3M9 19v3M15 19v3M19 9h3M19 15h3M2 9h3M2 15h3"/>'
    ),
    "download": (
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
        '<path d="m7 10 5 5 5-5"/><path d="M12 15V3"/>'
    ),
    "headset": (
        '<path d="M3 18v-6a9 9 0 0 1 18 0v6"/>'
        '<path d="M21 19a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3z"/>'
        '<path d="M3 19a2 2 0 0 0 2 2h1a2 2 0 0 0 2-2v-3a2 2 0 0 0-2-2H3z"/>'
    ),
    "instagram": (
        '<rect x="2" y="2" width="20" height="20" rx="5"/>'
        '<circle cx="12" cy="12" r="4"/><path d="M17.5 6.5h.01"/>'
    ),
    "layers": (
        '<path d="m12 2 10 5-10 5L2 7l10-5z"/>'
        '<path d="m2 12 10 5 10-5"/><path d="m2 17 10 5 10-5"/>'
    ),
    "lens": (
        '<path d="M11 3.5c3 3.5 3 13.5 0 17c-3-3.5-3-13.5 0-17z"/>'
        '<path d="M2 8h6.6M2 12h6.8M2 16h6.6"/>'
        '<path d="M13.3 8 22 12l-8.7 4M13.4 12H22"/>'
    ),
    "link": (
        '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/>'
        '<path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>'
    ),
    "linkedin": (
        '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-7a6 6 0 0 1 6-6z"/>'
        '<rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/>'
    ),
    "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
    "map-pin": (
        '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0z"/>'
        '<circle cx="12" cy="10" r="3"/>'
    ),
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "monitor": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "package": (
        '<path d="m16.5 9.4-9-5.2"/><path d="M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8'
        'a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4a2 2 0 0 0 1-1.7z"/><path d="M3.3 7 12 12l8.7-5"/><path d="M12 22V12"/>'
    ),
    "phone": (
        '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6'
        "A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8"
        "a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4"
        'c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>'
    ),
    "photon": (
        '<path d="M2 12c1.2-4.5 2.6-4.5 3.8 0s2.6 4.5 3.8 0 2.6-4.5 3.8 0 2.6 4.5 3.8 0"/>'
        '<path d="M17.2 12H22"/><path d="m19.5 9.5 2.5 2.5-2.5 2.5"/>'
    ),
    "prism": (
        '<path d="M10.5 4.5 3 18.5h15z"/><path d="M1 14.2 6.3 12.4"/>'
        '<path d="M14.6 12 22.5 9.4"/><path d="M15.6 14h6.9"/><path d="M16.7 16 22.5 18.6"/>'
    ),
    "router": (
        '<rect x="2" y="14" width="20" height="7" rx="2"/><path d="M6 17.5h.01M10 17.5h.01"/>'
        '<path d="M16 14v-4"/><path d="M13.2 7.5a4 4 0 0 1 5.6 0"/><path d="M10.8 5a7.4 7.4 0 0 1 10.4 0"/>'
    ),
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "send": '<path d="m22 2-7 20-4-9-9-4 20-7z"/><path d="M22 2 11 13"/>',
    "server": (
        '<rect x="2" y="3" width="20" height="7" rx="2"/><rect x="2" y="14" width="20" height="7" rx="2"/>'
        '<path d="M6 6.5h.01M6 17.5h.01"/>'
    ),
    "target": (
        '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/>'
        '<circle cx="12" cy="12" r="2"/>'
    ),
}

SOCIAL_ICONS = {
    "telegram": "send",
    "instagram": "instagram",
    "linkedin": "linkedin",
    "bale": "message",
    "eitaa": "message",
}


class BuildError(Exception):
    """A problem in the content files that must be fixed before publishing."""


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------

def escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def to_persian_digits(text: object) -> str:
    return str(text).translate(PERSIAN_DIGITS)


def to_latin_digits(text: object) -> str:
    return str(text).translate(LATIN_DIGITS)


def rich_text(text: object) -> str:
    """Escaped text for a Persian paragraph that contains English in parentheses.

    A phrase such as "(Industrial PC & Mini PC)" is marked as left-to-right, so its
    parentheses stay on the correct sides even when the phrase wraps onto two lines.
    """
    source = str(text)
    parts = []
    position = 0
    for match in LATIN_PARENTHESES_PATTERN.finditer(source):
        parts.append(escape(source[position:match.start()]))
        parts.append(f'<span dir="ltr">{escape(match.group(0))}</span>')
        position = match.end()
    parts.append(escape(source[position:]))
    return "".join(parts)


def gregorian_to_jalali(year: int, month: int, day: int) -> tuple[int, int, int]:
    """Convert a Gregorian date to the Solar Hijri (Jalali) calendar."""
    days_before_month = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    leap_reference_year = year + 1 if month > 2 else year
    days = (
        355666
        + 365 * year
        + (leap_reference_year + 3) // 4
        - (leap_reference_year + 99) // 100
        + (leap_reference_year + 399) // 400
        + day
        + days_before_month[month - 1]
    )
    jalali_year = -1595 + 33 * (days // 12053)
    days %= 12053
    jalali_year += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jalali_year += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jalali_month = 1 + days // 31
        jalali_day = 1 + days % 31
    else:
        jalali_month = 7 + (days - 186) // 30
        jalali_day = 1 + (days - 186) % 30
    return jalali_year, jalali_month, jalali_day


def icon(name: str) -> str:
    if name not in ICON_PATHS:
        known = ", ".join(sorted(ICON_PATHS))
        raise BuildError(f"unknown icon '{name}'. Available icons: {known}")
    return (
        '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true" focusable="false">{ICON_PATHS[name]}</svg>'
    )


def is_external(url: str) -> bool:
    return url.startswith(("http://", "https://"))


@functools.lru_cache(maxsize=None)
def static_file_version(relative_path: str) -> str:
    """Short fingerprint of a file in static/ (empty when there is no such file)."""
    file_path = STATIC_DIR / relative_path
    if not file_path.is_file():
        return ""
    return hashlib.sha1(file_path.read_bytes()).hexdigest()[:8]


def with_version(url: str, relative_path: str) -> str:
    """Add ?v=<fingerprint of the file> to a URL.

    The address then changes whenever the file changes, so browsers and the CDN
    stop showing the old picture as soon as a picture has been replaced.
    """
    version = static_file_version(relative_path)
    return f"{url}?v={version}" if version else url


def asset_url(root: str, path: str) -> str:
    """URL of a file inside static/ (with its fingerprint), or an external URL unchanged."""
    if is_external(path):
        return path
    relative_path = path.lstrip("/")
    return with_version(root + quote(relative_path), relative_path)


def fingerprint_stylesheet_images() -> None:
    """Give the pictures used by the built stylesheet their ?v=<fingerprint> as well."""
    stylesheet = OUTPUT_DIR / STYLESHEET_PATH
    stylesheet_folder = posixpath.dirname(STYLESHEET_PATH)

    def add_version(match: re.Match) -> str:
        reference = match.group(1)
        relative_path = posixpath.normpath(posixpath.join(stylesheet_folder, reference))
        return f'url("{with_version(reference, relative_path)}")'

    # Bytes in, bytes out: line endings stay exactly as they are.
    source = stylesheet.read_bytes().decode("utf-8")
    stylesheet.write_bytes(STYLESHEET_IMAGE_PATTERN.sub(add_version, source).encode("utf-8"))


# --------------------------------------------------------------------------
# Content loading and validation
# --------------------------------------------------------------------------

def load_json(file_name: str) -> dict:
    path = CONTENT_DIR / file_name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise BuildError(f"content/{file_name} does not exist") from error
    except json.JSONDecodeError as error:
        raise BuildError(
            f"content/{file_name} is not valid JSON "
            f"(line {error.lineno}, column {error.colno}): {error.msg}"
        ) from error


def require_static_file(path: str, label: str) -> None:
    if is_external(path):
        return
    if not (STATIC_DIR / path.lstrip("/")).is_file():
        raise BuildError(f"{label}: file 'static/{path}' does not exist")


def validate_site(site: dict) -> None:
    base_url = str(site.get("baseUrl", ""))
    if not base_url.startswith("https://"):
        raise BuildError("site.json: 'baseUrl' must start with https://")
    company = site.get("company", {})
    for key in ("name", "legalName", "shortName", "englishName", "slogan", "description", "logo"):
        if not str(company.get(key, "")).strip():
            raise BuildError(f"site.json: company.{key} is required")
    require_static_file(company["logo"], "site.json, company.logo")
    if company.get("wordmark"):
        require_static_file(company["wordmark"], "site.json, company.wordmark")

    hero = site["home"]["hero"]
    require_static_file(hero["image"], "site.json, home.hero.image")
    require_static_file(hero["imageSmall"], "site.json, home.hero.imageSmall")
    for tile in site["home"]["fields"]["tiles"]:
        require_static_file(tile["image"], f"site.json, field tile '{tile.get('id', '')}'")
    require_static_file(site["aboutPage"]["logoImage"], "site.json, aboutPage.logoImage")
    if not site.get("capabilities", {}).get("items"):
        raise BuildError("site.json: capabilities.items must list at least one item")


def validate_catalog(catalog: dict) -> None:
    category_ids = [category.get("id") for category in catalog.get("categories", [])]
    if not category_ids or len(set(category_ids)) != len(category_ids):
        raise BuildError("products.json: categories need unique 'id' values")

    seen_slugs = set()
    for index, product in enumerate(catalog.get("products", []), start=1):
        label = f"products.json, product #{index}"
        for key in ("slug", "name", "category", "summary", "image"):
            if not str(product.get(key, "")).strip():
                raise BuildError(f"{label}: '{key}' is required")

        slug = product["slug"]
        label = f"products.json, product '{slug}'"
        if not SLUG_PATTERN.match(slug):
            raise BuildError(
                f"{label}: slug may contain only lowercase English letters, digits and hyphens"
            )
        if slug in seen_slugs:
            raise BuildError(f"{label}: slug is used by more than one product")
        seen_slugs.add(slug)

        if product["category"] not in category_ids:
            raise BuildError(f"{label}: category '{product['category']}' is not defined")

        for image in [product["image"], *product.get("gallery", [])]:
            require_static_file(image, label)
        if product.get("datasheet"):
            require_static_file(product["datasheet"], label)

        for row in product.get("specs", []):
            if not isinstance(row, list) or len(row) != 2:
                raise BuildError(f"{label}: every spec must be a [name, value] pair")


# --------------------------------------------------------------------------
# Templates
# --------------------------------------------------------------------------

def lookup(context: dict, dotted_key: str, template_name: str) -> object:
    value = context
    for part in dotted_key.split("."):
        if not isinstance(value, dict) or part not in value:
            raise BuildError(f"templates/{template_name}: value '{dotted_key}' is missing")
        value = value[part]
    return value


def render_template(template_name: str, context: dict) -> str:
    """Fill {{ escaped.text }} and {{{ raw.html }}} tokens of a template."""
    source = (TEMPLATE_DIR / template_name).read_text(encoding="utf-8")

    def replace_token(match: re.Match) -> str:
        raw_key, text_key = match.group(1), match.group(2)
        if raw_key:
            return str(lookup(context, raw_key, template_name))
        return escape(lookup(context, text_key, template_name))

    return TOKEN_PATTERN.sub(replace_token, source)


# --------------------------------------------------------------------------
# Inline artwork
# --------------------------------------------------------------------------

def png_size(relative_path: str) -> tuple[int, int]:
    """Pixel size of a PNG in static/ (read from its header), for width/height attributes."""
    header = (STATIC_DIR / relative_path).read_bytes()[:24]
    return int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")


def hero_light() -> str:
    """Animated light for the home page photo.

    Glowing photons travel along traces and via rows that are visible in the picture.
    Coordinates are in the photo's 900 x 600 frame, and the SVG is fitted exactly like the
    photo (cover, centred), so the two stay aligned at every screen size.
    """
    paths = {
        "via-row": (
            "M73 303L88 333 108 367 127 400 145 443 166 473 211 488 267 502 313 497 358 479 "
            "470 433 553 400 633 368 713 337"
        ),
        "long-trace": "M60 210L105 300 205 510 250 600",
        "pour-top": "M152 203L305 135 342 140 388 182 450 172",
        "pour-lower": "M450 400L700 304 760 302 828 323 900 298",
        "pour-corner": "M693 0L756 100 792 113 900 70",
    }
    # (path, seconds for one run, start offsets in seconds)
    photons = [
        ("via-row", 12, (0, 4, 8)),
        ("long-trace", 9, (1.5, 6)),
        ("pour-top", 8, (0.8, 4.8)),
        ("pour-lower", 9, (2.2, 6.7)),
        ("pour-corner", 7, (0.4, 3.9)),
    ]
    comet = [(10, 1.0, 0.0), (7, 0.5, 0.12), (5, 0.28, 0.24)]  # radius, opacity, lag in seconds

    path_markup = "\n    ".join(f'<path id="hl-{name}" d="{data}"/>' for name, data in paths.items())
    circles = []
    for name, duration, offsets in photons:
        for offset in offsets:
            for radius, opacity, lag in comet:
                begin = lag - offset - duration  # always negative: already under way at load
                circles.append(
                    f'<circle r="{radius}" fill="url(#hl-photon)" opacity="{opacity}">'
                    f'<animateMotion dur="{duration}s" begin="{begin:g}s" repeatCount="indefinite">'
                    f'<mpath href="#hl-{name}"/></animateMotion></circle>'
                )
    circle_markup = "\n    ".join(circles)
    return f"""<svg class="hero-light" viewBox="0 0 900 600" preserveAspectRatio="xMidYMid slice" focusable="false" data-smil>
  <defs>
    <radialGradient id="hl-photon">
      <stop offset="0" stop-color="#fff"/>
      <stop offset=".22" stop-color="#ffe3fc" stop-opacity=".95"/>
      <stop offset=".55" stop-color="#e58bdc" stop-opacity=".4"/>
      <stop offset="1" stop-color="#a04598" stop-opacity="0"/>
    </radialGradient>
    {path_markup}
  </defs>
  <g class="hero-photons">
    {circle_markup}
  </g>
</svg>"""


def sine_path(start_x: float, end_x: float, center_y: float, amplitude: float, wavelength: float) -> str:
    """Sine wave drawn from start_x toward end_x (start_x > end_x)."""
    points = []
    x = start_x
    while x >= end_x:
        y = center_y + amplitude * math.sin(2 * math.pi * (start_x - x) / wavelength)
        points.append(f"{x:g} {y:.1f}")
        x -= 4
    return "M" + "L".join(points)


def square_path(start_x: float, end_x: float, center_y: float, amplitude: float, period: float) -> str:
    """Square wave drawn from start_x toward end_x (start_x > end_x)."""
    commands = [f"M{start_x:g} {center_y + amplitude:g}"]
    x = start_x
    going_up = True
    while x > end_x:
        commands.append(f"h{-period / 2:g}")
        commands.append(f"v{-2 * amplitude:g}" if going_up else f"v{2 * amplitude:g}")
        going_up = not going_up
        x -= period / 2
    return "".join(commands)


def wave_art() -> str:
    """Optical sine waves entering a converter and leaving as digital pulses."""
    rows = [
        {"y": 104, "color": "#f5a9ec", "wavelength": 44, "amplitude": 22, "period": 40},
        {"y": 186, "color": "#d28be0", "wavelength": 64, "amplitude": 26, "period": 60},
        {"y": 268, "color": "#ab9bf0", "wavelength": 92, "amplitude": 22, "period": 88},
    ]
    optical, electrical, ports = [], [], []
    for index, row in enumerate(rows):
        sine = sine_path(480, 256, row["y"], row["amplitude"], row["wavelength"])
        square = square_path(224, -8, row["y"], 15, row["period"])
        delay = f" flow-delay-{index}" if index else ""
        optical.append(
            f'<path d="{sine}" stroke="{row["color"]}" stroke-width="2.4"/>'
            f'<path class="flow flow-wave{delay}" d="{sine}" stroke="#fff" stroke-opacity=".9" stroke-width="2.4"/>'
        )
        electrical.append(
            f'<path d="{square}" stroke="#f3d3ef" stroke-opacity=".45" stroke-width="2.2"/>'
            f'<path class="flow flow-wave{delay}" d="{square}" stroke="#ffffff" stroke-width="2.2"/>'
        )
        ports.append(f'<circle cx="240" cy="{row["y"]}" r="4.5" fill="#fff"/>')

    optical_markup = "\n    ".join(optical)
    electrical_markup = "\n    ".join(electrical)
    ports_markup = "\n  ".join(ports)
    return f"""<svg class="wave-art" viewBox="0 0 480 360" fill="none" focusable="false">
  <defs>
    <linearGradient id="wa-fade-gradient" x1="0" y1="0" x2="480" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#fff" stop-opacity="0"/>
      <stop offset=".16" stop-color="#fff"/>
      <stop offset=".84" stop-color="#fff"/>
      <stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
    <mask id="wa-fade" maskUnits="userSpaceOnUse" x="0" y="0" width="480" height="360">
      <rect width="480" height="360" fill="url(#wa-fade-gradient)"/>
    </mask>
    <linearGradient id="wa-converter" x1="0" y1="52" x2="0" y2="320" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#d877cf"/>
      <stop offset=".5" stop-color="#a04598"/>
      <stop offset="1" stop-color="#7c52a0"/>
    </linearGradient>
    <radialGradient id="wa-glow" cx="240" cy="186" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(240 186) scale(64 176) translate(-240 -186)">
      <stop offset="0" stop-color="#c76abf" stop-opacity=".55"/>
      <stop offset="1" stop-color="#c76abf" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <g mask="url(#wa-fade)" stroke-linecap="round" stroke-linejoin="round">
    {optical_markup}
    {electrical_markup}
  </g>
  <ellipse cx="240" cy="186" rx="64" ry="176" fill="url(#wa-glow)"/>
  <rect x="224" y="52" width="32" height="268" rx="16" fill="url(#wa-converter)"/>
  {ports_markup}
  <text x="368" y="34" text-anchor="middle" font-size="13" font-weight="600" fill="#fff" fill-opacity=".62">سیگنال نوری</text>
  <text x="112" y="34" text-anchor="middle" font-size="13" font-weight="600" fill="#fff" fill-opacity=".62">سیگنال الکتریکی</text>
</svg>"""


# --------------------------------------------------------------------------
# Contact details
# --------------------------------------------------------------------------

def phone_href(number: str) -> str:
    digits = re.sub(r"[^\d+]", "", to_latin_digits(number))
    if digits.startswith("00"):
        digits = "+" + digits[2:]
    elif digits.startswith("0"):
        digits = "+98" + digits[1:]
    return f"tel:{digits}"


def phone_display(number: str) -> str:
    return f'<span dir="ltr">{escape(to_persian_digits(number))}</span>'


def normalized_phones(contact: dict) -> list[dict]:
    phones = []
    for phone in contact.get("phones", []):
        if isinstance(phone, str):
            phone = {"label": "تلفن", "number": phone}
        number = str(phone.get("number", "")).strip()
        if number:
            phones.append({"label": phone.get("label") or "تلفن", "number": number})
    return phones


def build_contact_entries(contact: dict) -> list[dict]:
    """Contact details that are filled in, as {icon, label, html} entries."""
    entries = []
    for phone in normalized_phones(contact):
        link = f'<a href="{escape(phone_href(phone["number"]))}">{phone_display(phone["number"])}</a>'
        entries.append({"icon": "phone", "label": phone["label"], "html": link})

    email = str(contact.get("email", "")).strip()
    if email:
        link = f'<a href="mailto:{escape(email)}" dir="ltr">{escape(email)}</a>'
        entries.append({"icon": "mail", "label": "ایمیل", "html": link})

    address = str(contact.get("address", "")).strip()
    if address:
        text = f"<span>{escape(address)}</span>"
        postal_code = str(contact.get("postalCode", "")).strip()
        if postal_code:
            text += f'<small>کد پستی: {phone_display(postal_code)}</small>'
        entries.append({"icon": "map-pin", "label": "نشانی", "html": text})

    hours = str(contact.get("hours", "")).strip()
    if hours:
        entries.append({"icon": "clock", "label": "ساعات کاری", "html": f"<span>{escape(hours)}</span>"})
    return entries


# --------------------------------------------------------------------------
# Site generator
# --------------------------------------------------------------------------

class SiteGenerator:
    def __init__(self, site: dict, catalog: dict, base_path: str) -> None:
        self.site = site
        self.company = site["company"]
        self.contact = site.get("contact", {})
        self.is_draft = bool(site.get("draft", False))
        self.base_url = site["baseUrl"].rstrip("/")
        cleaned_base_path = base_path.strip().strip("/")
        self.base_path = f"/{cleaned_base_path}" if cleaned_base_path else ""

        self.categories = {category["id"]: category for category in catalog["categories"]}
        self.products = catalog.get("products", [])
        self.contact_entries = build_contact_entries(self.contact)
        self.phones = normalized_phones(self.contact)

        self.today = datetime.date.today()
        jalali_year = gregorian_to_jalali(self.today.year, self.today.month, self.today.day)[0]
        self.year_label = to_persian_digits(jalali_year)
        self.asset_version = self.compute_asset_version()
        self.sitemap_paths: list[str] = []

    # ----- shared pieces --------------------------------------------------

    @staticmethod
    def compute_asset_version() -> str:
        # Read from the built files: the stylesheet in dist/ already carries the
        # fingerprints of its pictures, so replacing a picture changes this value too.
        digest = hashlib.sha1()
        for relative_path in (STYLESHEET_PATH, "assets/js/main.js"):
            digest.update((OUTPUT_DIR / relative_path).read_bytes())
        return digest.hexdigest()[:8]

    @staticmethod
    def urls(root: str) -> dict:
        return {
            "home": root or "./",
            "products": f"{root}products/",
            "about": f"{root}about/",
            "contact": f"{root}contact/",
        }

    def common_context(self, root: str, section: str) -> dict:
        urls = self.urls(root)
        menu = [
            ("home", "خانه"),
            ("products", "محصولات"),
            ("about", "درباره ما"),
            ("contact", "تماس با ما"),
        ]
        nav_items, footer_links = [], []
        for key, label in menu:
            current = ' aria-current="page"' if key == section else ""
            nav_items.append(f'<li><a href="{urls[key]}"{current}>{label}</a></li>')
            footer_links.append(f'<li><a href="{urls[key]}">{label}</a></li>')

        if self.contact_entries:
            footer_contact = "\n".join(
                f'<li>{icon(entry["icon"])}<span>{entry["html"]}</span></li>'
                for entry in self.contact_entries
            )
        else:
            footer_contact = "<li>اطلاعات تماس به‌زودی تکمیل می‌شود.</li>"

        draft_banner = ""
        if self.is_draft:
            draft_banner = (
                '<div class="draft-banner" role="note">'
                "نسخه پیش‌نمایش — محتوای سایت در حال تکمیل است."
                "</div>"
            )

        cta_phone_button = ""
        if self.phones:
            first_phone = self.phones[0]["number"]
            cta_phone_button = (
                f'<a class="btn btn-ghost" href="{escape(phone_href(first_phone))}">'
                f'{icon("phone")} {phone_display(first_phone)}</a>'
            )

        logo_width, logo_height = png_size(self.company["logo"])
        brand_logo = (
            f'<img class="logo-mark" src="{escape(asset_url(root, self.company["logo"]))}" alt="" '
            f'width="{logo_width}" height="{logo_height}">'
        )
        footer_wordmark = ""
        if self.company.get("wordmark"):
            wordmark_width, wordmark_height = png_size(self.company["wordmark"])
            footer_wordmark = (
                f'<img class="brand-wordmark" src="{escape(asset_url(root, self.company["wordmark"]))}" '
                f'alt="{escape(self.company["shortName"])}" width="{wordmark_width}" height="{wordmark_height}">'
            )

        context = {
            "root": root,
            "asset_version": self.asset_version,
            "company": self.company,
            "home": self.site["home"],
            "nav": urls,
            "nav_items": "\n".join(nav_items),
            "footer_links": "\n".join(footer_links),
            "footer_contact": footer_contact,
            "capabilities": self.site["capabilities"],
            "brand_logo": brand_logo,
            "footer_wordmark": footer_wordmark,
            "icon": {name: icon(name) for name in ICON_PATHS},
            "year": self.year_label,
            "domain": self.base_url.split("://", 1)[1],
            "draft_banner": draft_banner,
            "cta_phone_button": cta_phone_button,
        }
        context["cta_band"] = render_template("partials/cta.html", context)
        return context

    def page_banner(self, context: dict, title: str, lead: str, crumbs: list[tuple]) -> str:
        items = []
        for label, href in crumbs:
            if href:
                items.append(f'<li><a href="{escape(href)}">{escape(label)}</a></li>')
            else:
                items.append(f'<li aria-current="page">{escape(label)}</li>')
        banner_context = dict(context)
        banner_context["banner"] = {"title": title}
        banner_context["breadcrumb_items"] = "\n".join(items)
        banner_context["banner_lead"] = f"<p>{escape(lead)}</p>" if lead else ""
        return render_template("partials/page-banner.html", banner_context)

    def breadcrumb_json_ld(self, crumbs: list[tuple]) -> dict:
        """crumbs: (label, site path) pairs, e.g. ("محصولات", "products")."""
        elements = []
        for position, (label, path) in enumerate(crumbs, start=1):
            elements.append({
                "@type": "ListItem",
                "position": position,
                "name": label,
                "item": self.absolute_url(path),
            })
        return {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": elements,
        }

    def organization_json_ld(self) -> dict:
        data = {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": self.company["legalName"],
            "alternateName": [
                self.company["name"],
                self.company["englishName"],
                self.company["shortName"],
            ],
            "slogan": self.company["slogan"],
            "url": self.absolute_url(""),
            "logo": f"{self.base_url}/assets/img/favicon-192.png",
            "description": self.company["description"],
        }
        if self.phones:
            data["telephone"] = phone_href(self.phones[0]["number"]).removeprefix("tel:")
        email = str(self.contact.get("email", "")).strip()
        if email:
            data["email"] = email
        address = str(self.contact.get("address", "")).strip()
        if address:
            data["address"] = {
                "@type": "PostalAddress",
                "streetAddress": address,
                "addressCountry": "IR",
            }
            postal_code = str(self.contact.get("postalCode", "")).strip()
            if postal_code:
                data["address"]["postalCode"] = to_latin_digits(postal_code)
        social_urls = [item["url"] for item in self.contact.get("social", []) if item.get("url")]
        if social_urls:
            data["sameAs"] = social_urls
        return data

    def absolute_url(self, path: str) -> str:
        cleaned = path.strip("/")
        return f"{self.base_url}/{cleaned}/" if cleaned else f"{self.base_url}/"

    def field_tiles(self, urls: dict, root: str) -> str:
        tiles = []
        for index, tile in enumerate(self.site["home"]["fields"]["tiles"]):
            tile_id = tile.get("id", "")
            href = urls["products"]
            if tile_id in self.categories:
                href = f"{urls['products']}?cat={quote(tile_id)}"
            tiles.append(
                f'<article class="field-tile reveal" style="--reveal-delay: {index * 90}ms">\n'
                f'  <img src="{escape(asset_url(root, tile["image"]))}" alt="" width="1100" height="688" '
                'loading="lazy" decoding="async">\n'
                f'  <h3><a href="{href}">{escape(tile["title"])}</a></h3>\n'
                f'  <span class="card-link" aria-hidden="true">محصولات این حوزه {icon("arrow-left")}</span>\n'
                "</article>"
            )
        return "\n".join(tiles)

    def capability_items(self) -> str:
        return "\n".join(
            f'<li class="reveal" style="--reveal-delay: {(index % 3) * 90}ms">'
            f'<span class="icon-badge icon-badge-soft">{icon(item["icon"])}</span>'
            f'<span>{rich_text(item["text"])}</span></li>'
            for index, item in enumerate(self.site["capabilities"]["items"])
        )

    def category_badge(self, product: dict) -> str:
        category = self.categories[product["category"]]
        return (
            f'<span class="badge" data-cat="{escape(category["id"])}">'
            f'{escape(category["title"])}</span>'
        )

    def product_card(self, product: dict, root: str, heading: str, index: int) -> str:
        category_title = self.categories[product["category"]]["title"]
        model = str(product.get("model", "")).strip()
        model_html = f'<p class="product-model" dir="ltr">{escape(model)}</p>' if model else ""
        search_text = " ".join([product["name"], model, product["summary"], category_title])
        href = f"{root}products/{product['slug']}/"
        return (
            f'<article class="product-card reveal" data-product '
            f'data-category="{escape(product["category"])}" '
            f'data-search-text="{escape(search_text)}" '
            f'style="--reveal-delay: {(index % 3) * 90}ms">\n'
            '  <div class="product-media">\n'
            f'    <img src="{escape(asset_url(root, product["image"]))}" alt="{escape(product["name"])}" '
            'width="800" height="600" loading="lazy" decoding="async">\n'
            "  </div>\n"
            '  <div class="product-body">\n'
            f"    {self.category_badge(product)}\n"
            f'    <{heading} class="product-title"><a href="{href}">{escape(product["name"])}</a></{heading}>\n'
            f"    {model_html}\n"
            f'    <p class="product-summary">{escape(product["summary"])}</p>\n'
            f'    <span class="card-link" aria-hidden="true">مشاهده جزئیات {icon("arrow-left")}</span>\n'
            "  </div>\n"
            "</article>"
        )

    # ----- writing --------------------------------------------------------

    def write_page(
        self,
        *,
        path: str,
        template: str,
        title: str,
        description: str,
        context: dict,
        json_ld: list[dict] | None = None,
        og_type: str = "website",
        share_image: str = DEFAULT_SHARE_IMAGE,
        output_file: str = "index.html",
        indexable: bool = True,
    ) -> None:
        if self.is_draft or not indexable:
            robots_meta = '<meta name="robots" content="noindex, nofollow">'
        else:
            robots_meta = '<meta name="robots" content="index, follow">'

        scripts = []
        for data in json_ld or []:
            payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
            scripts.append(f'<script type="application/ld+json">{payload}</script>')

        share_image_path = share_image.lstrip("/")
        page_context = dict(context)
        page_context["page"] = {
            "title": title,
            "description": description,
            "canonical": self.absolute_url(path),
            "og_type": og_type,
            "og_image": with_version(f"{self.base_url}/{share_image_path}", share_image_path),
            "robots_meta": robots_meta,
            "json_ld": "\n  ".join(scripts),
        }
        page_context["content"] = render_template(template, page_context)
        document = render_template("base.html", page_context)

        target = OUTPUT_DIR / path / output_file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(document, encoding="utf-8", newline="\n")
        if indexable:
            self.sitemap_paths.append(path)

    def write_home(self) -> None:
        root = ""
        context = self.common_context(root, "home")
        hero = self.site["home"]["hero"]
        featured = [product for product in self.products if product.get("featured")]
        if not featured:
            featured = self.products
        context.update({
            "hero_image": asset_url(root, hero["image"]),
            "hero_image_small": asset_url(root, hero["imageSmall"]),
            "hero_light": hero_light(),
            "field_tiles": self.field_tiles(context["nav"], root),
            "capability_items": self.capability_items(),
            "featured_cards": "\n".join(
                self.product_card(product, root, "h3", index)
                for index, product in enumerate(featured[:3])
            ),
            "about_approach": rich_text(self.site["aboutPage"]["approach"]),
            "wave_art": wave_art(),
        })
        self.write_page(
            path="",
            template="home.html",
            title=f'{self.company["name"]} | {self.company["englishName"]}',
            description=self.company["description"],
            context=context,
            json_ld=[self.organization_json_ld()],
        )

    def write_products(self) -> None:
        root = "../"
        page = self.site["productsPage"]
        context = self.common_context(root, "products")
        chips = ['<button class="chip" type="button" data-filter="all" aria-pressed="true">همه</button>']
        for category in self.categories.values():
            chips.append(
                f'<button class="chip" type="button" data-filter="{escape(category["id"])}" '
                f'aria-pressed="false">{escape(category["title"])}</button>'
            )
        context.update({
            "page_banner": self.page_banner(
                context, page["title"], page["lead"],
                [("خانه", context["nav"]["home"]), (page["title"], None)],
            ),
            "filter_chips": "\n".join(chips),
            "product_cards": "\n".join(
                self.product_card(product, root, "h2", index)
                for index, product in enumerate(self.products)
            ),
        })
        self.write_page(
            path="products",
            template="products.html",
            title=f'{page["title"]} | {self.company["name"]}',
            description=page["lead"],
            context=context,
            json_ld=[self.breadcrumb_json_ld([("خانه", ""), (page["title"], "products")])],
        )

    def write_product(self, product: dict) -> None:
        root = "../../"
        path = f"products/{product['slug']}"
        context = self.common_context(root, "products")
        urls = context["nav"]
        products_title = self.site["productsPage"]["title"]

        images = [product["image"], *product.get("gallery", [])]
        gallery_thumbs = ""
        if len(images) > 1:
            buttons = []
            for index, image in enumerate(images):
                image_url = escape(asset_url(root, image))
                current = "true" if index == 0 else "false"
                label = f"تصویر {to_persian_digits(index + 1)}"
                buttons.append(
                    f'<button type="button" data-gallery-thumb data-src="{image_url}" '
                    f'aria-current="{current}" aria-label="{label}">'
                    f'<img src="{image_url}" alt="" width="96" height="96" loading="lazy"></button>'
                )
            gallery_thumbs = '<div class="gallery-thumbs">' + "".join(buttons) + "</div>"

        model = str(product.get("model", "")).strip()
        product_model = f'<span class="product-model" dir="ltr">{escape(model)}</span>' if model else ""

        product_features = ""
        if product.get("features"):
            feature_items = "\n".join(
                f"<li>{icon('check')}<span>{escape(feature)}</span></li>"
                for feature in product["features"]
            )
            product_features = f'<ul class="check-list">\n{feature_items}\n</ul>'

        actions = []
        email = str(self.contact.get("email", "")).strip()
        if email:
            subject = quote(f"استعلام محصول: {product['name']}")
            inquiry_href = f"mailto:{escape(email)}?subject={subject}"
        else:
            inquiry_href = urls["contact"]
        actions.append(
            f'<a class="btn btn-dark" href="{inquiry_href}">{icon("message")} استعلام قیمت</a>'
        )
        if self.phones:
            first_phone = self.phones[0]["number"]
            actions.append(
                f'<a class="btn btn-outline" href="{escape(phone_href(first_phone))}">'
                f'{icon("phone")} {phone_display(first_phone)}</a>'
            )
        datasheet = str(product.get("datasheet", "")).strip()
        if datasheet:
            actions.append(
                f'<a class="btn btn-outline" href="{escape(asset_url(root, datasheet))}" '
                f'target="_blank" rel="noopener">{icon("download")} دریافت کاتالوگ</a>'
            )

        detail_blocks = []
        if product.get("description"):
            paragraphs = "\n".join(f"<p>{escape(text)}</p>" for text in product["description"])
            detail_blocks.append(
                f'<div class="prose reveal"><h2 class="block-title">معرفی محصول</h2>\n{paragraphs}</div>'
            )
        if product.get("specs"):
            rows = "\n".join(
                f'<tr><th scope="row">{escape(name)}</th><td>{escape(value)}</td></tr>'
                for name, value in product["specs"]
            )
            detail_blocks.append(
                '<div class="reveal"><h2 class="block-title">مشخصات فنی</h2>\n'
                f'<table class="spec-table"><tbody>\n{rows}\n</tbody></table></div>'
            )
        product_details = ""
        if detail_blocks:
            product_details = '<div class="product-details">\n' + "\n".join(detail_blocks) + "\n</div>"

        related = [
            other for other in self.products
            if other["category"] == product["category"] and other["slug"] != product["slug"]
        ][:3]
        related_section = ""
        if related:
            cards = "\n".join(
                self.product_card(other, root, "h3", index) for index, other in enumerate(related)
            )
            related_section = (
                '<section class="section section-soft">\n  <div class="container">\n'
                '    <header class="section-head reveal">\n'
                '      <p class="eyebrow">محصولات مرتبط</p>\n'
                '      <h2 class="section-title">محصولات دیگر این دسته</h2>\n'
                "    </header>\n"
                f'    <div class="grid grid-3">\n{cards}\n</div>\n'
                "  </div>\n</section>"
            )

        context.update({
            "page_banner": self.page_banner(
                context, product["name"], "",
                [
                    ("خانه", urls["home"]),
                    (products_title, urls["products"]),
                    (product["name"], None),
                ],
            ),
            "product": {
                "name": product["name"],
                "summary": product["summary"],
                "image_url": asset_url(root, product["image"]),
            },
            "gallery_thumbs": gallery_thumbs,
            "product_badge": self.category_badge(product),
            "product_model": product_model,
            "product_features": product_features,
            "product_actions": "\n".join(actions),
            "product_details": product_details,
            "related_section": related_section,
        })

        image = product["image"]
        can_share_image = not is_external(image) and not image.lower().endswith(".svg")
        self.write_page(
            path=path,
            template="product.html",
            title=f'{product["name"]} | {self.company["name"]}',
            description=product["summary"],
            context=context,
            og_type="article",
            share_image=image if can_share_image else DEFAULT_SHARE_IMAGE,
            json_ld=[self.breadcrumb_json_ld([
                ("خانه", ""),
                (products_title, "products"),
                (product["name"], path),
            ])],
        )

    def write_about(self) -> None:
        root = "../"
        page = self.site["aboutPage"]
        context = self.common_context(root, "about")
        context.update({
            "about": page,
            "page_banner": self.page_banner(
                context, page["heading"], page["subheading"],
                [("خانه", context["nav"]["home"]), (page["title"], None)],
            ),
            "about_intro": "\n".join(f"<p>{rich_text(text)}</p>" for text in page["intro"]),
            "about_logo": asset_url(root, page["logoImage"]),
            "capability_items": self.capability_items(),
            "about_approach": rich_text(page["approach"]),
            "vision_paragraphs": "\n".join(
                f"<p>{rich_text(text)}</p>" for text in page["vision"]["paragraphs"]
            ),
        })
        self.write_page(
            path="about",
            template="about.html",
            title=f'{page["title"]} | {self.company["name"]}',
            description=page["intro"][0],
            context=context,
            json_ld=[self.breadcrumb_json_ld([("خانه", ""), (page["title"], "about")])],
        )

    def write_contact(self) -> None:
        root = "../"
        page = self.site["contactPage"]
        context = self.common_context(root, "contact")

        if self.contact_entries:
            cards = "\n".join(
                '<div class="contact-card reveal">\n'
                f'  <span class="icon-badge">{icon(entry["icon"])}</span>\n'
                f'  <div><h2>{escape(entry["label"])}</h2><p>{entry["html"]}</p></div>\n'
                "</div>"
                for entry in self.contact_entries
            )
            contact_cards = f'<div class="contact-grid">\n{cards}\n</div>'
        else:
            contact_cards = '<p class="notice">اطلاعات تماس به‌زودی در این صفحه قرار می‌گیرد.</p>'

        buttons = []
        whatsapp = re.sub(r"\D", "", phone_href(str(self.contact.get("whatsapp", ""))))
        if whatsapp:
            buttons.append(
                f'<a class="btn btn-outline" href="https://wa.me/{whatsapp}" target="_blank" '
                f'rel="noopener">{icon("message")} واتساپ</a>'
            )
        for item in self.contact.get("social", []):
            if not item.get("url"):
                continue
            icon_name = SOCIAL_ICONS.get(str(item.get("type", "")).lower(), "link")
            label = item.get("label") or item.get("type") or "پیوند"
            buttons.append(
                f'<a class="btn btn-outline" href="{escape(item["url"])}" target="_blank" '
                f'rel="noopener">{icon(icon_name)} {escape(label)}</a>'
            )
        map_url = str(self.contact.get("mapUrl", "")).strip()
        if map_url:
            buttons.append(
                f'<a class="btn btn-dark" href="{escape(map_url)}" target="_blank" '
                f'rel="noopener">{icon("map-pin")} مشاهده روی نقشه</a>'
            )
        contact_actions = ""
        if buttons:
            contact_actions = '<div class="contact-actions reveal">\n' + "\n".join(buttons) + "\n</div>"

        contact_form = ""
        form_url = str(self.contact.get("formEmbedUrl", "")).strip()
        if form_url:
            contact_form = (
                '<div class="form-embed reveal">\n'
                '  <h2 class="block-title">ارسال پیام</h2>\n'
                f'  <iframe src="{escape(form_url)}" title="فرم تماس" loading="lazy"></iframe>\n'
                "</div>"
            )

        context.update({
            "page_banner": self.page_banner(
                context, page["title"], page["lead"],
                [("خانه", context["nav"]["home"]), (page["title"], None)],
            ),
            "contact_cards": contact_cards,
            "contact_actions": contact_actions,
            "contact_form": contact_form,
        })
        self.write_page(
            path="contact",
            template="contact.html",
            title=f'{page["title"]} | {self.company["name"]}',
            description=page["lead"],
            context=context,
            json_ld=[self.breadcrumb_json_ld([("خانه", ""), (page["title"], "contact")])],
        )

    def write_not_found(self) -> None:
        # GitHub Pages serves 404.html for any missing URL, at any depth, so
        # this page alone uses absolute links.
        root = f"{self.base_path}/"
        context = self.common_context(root, "")
        self.write_page(
            path="",
            template="404.html",
            title=f'صفحه پیدا نشد | {self.company["name"]}',
            description="صفحه مورد نظر پیدا نشد.",
            context=context,
            output_file="404.html",
            indexable=False,
        )

    def write_sitemap_and_robots(self) -> None:
        last_modified = self.today.isoformat()
        entries = "\n".join(
            f"  <url><loc>{escape(self.absolute_url(path))}</loc><lastmod>{last_modified}</lastmod></url>"
            for path in self.sitemap_paths
        )
        sitemap = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{entries}\n"
            "</urlset>\n"
        )
        (OUTPUT_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8", newline="\n")

        robots = f"User-agent: *\nAllow: /\n\nSitemap: {self.base_url}/sitemap.xml\n"
        (OUTPUT_DIR / "robots.txt").write_text(robots, encoding="utf-8", newline="\n")

    def write_all(self) -> None:
        self.write_home()
        self.write_products()
        for product in self.products:
            self.write_product(product)
        self.write_about()
        self.write_contact()
        self.write_not_found()
        self.write_sitemap_and_robots()


def build(base_path: str = "") -> int:
    """Build the whole site into dist/ and return the number of HTML pages."""
    site = load_json("site.json")
    catalog = load_json("products.json")
    validate_site(site)
    validate_catalog(catalog)

    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    shutil.copytree(STATIC_DIR, OUTPUT_DIR)
    fingerprint_stylesheet_images()

    SiteGenerator(site, catalog, base_path).write_all()
    return len(list(OUTPUT_DIR.rglob("*.html")))


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the epastech.ir website into dist/.")
    parser.add_argument(
        "--base-path",
        default="",
        help="URL path the site is served from, e.g. /my-repo (empty for a domain root)",
    )
    arguments = parser.parse_args()
    try:
        page_count = build(arguments.base_path)
    except BuildError as error:
        print(f"Build failed: {error}", file=sys.stderr)
        return 1
    print(f"Built {page_count} pages into {OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
