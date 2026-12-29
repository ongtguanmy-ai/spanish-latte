#!/usr/bin/env python3
"""Render Spanish Latte PWA app icons from js/art.js (logo_latte) using Playwright Chromium.

Outputs:
  icons/icon-180.png           (180x180, Apple touch icon, full crema #FAF3E8 backdrop)
  icons/icon-192.png           (192x192, standard PWA icon)
  icons/icon-512.png           (512x512, standard PWA icon)
  icons/icon-maskable-512.png  (512x512, maskable icon with safe-zone padding)
"""

from __future__ import annotations

import json
import struct
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ICONS_DIR = ROOT / "icons"
CREMA = "#FAF3E8"
CINNAMON = "#B84724"

ICON_SPECS = [
    {"filename": "icon-180.png", "size": 180, "padding_pct": 6.0, "framed": False},
    {"filename": "icon-192.png", "size": 192, "padding_pct": 7.0, "framed": True},
    {"filename": "icon-512.png", "size": 512, "padding_pct": 7.0, "framed": True},
    {"filename": "icon-maskable-512.png", "size": 512, "padding_pct": 16.0, "framed": False},
]


def extract_logo_svg() -> str:
    """Import renderArtSvg('logo_latte') directly from js/art.js via Node."""
    script = (
        "import { renderArtSvg } from './js/art.js';"
        "process.stdout.write(renderArtSvg('logo_latte', { decorative: true }));"
    )
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    svg = proc.stdout.strip()
    if not svg.startswith("<svg") or not svg.endswith("</svg>"):
        raise RuntimeError(f"Unexpected SVG output from js/art.js: {svg[:120]!r}")
    return svg


def build_icon_html(svg: str, size: int, padding_pct: float, framed: bool) -> str:
    pad_px = round(size * (padding_pct / 100.0), 2)
    border_width = max(2, round(size * 0.025))
    radius = round(size * 0.20)
    frame_css = (
        f"box-shadow: inset 0 0 0 {border_width}px {CINNAMON}; border-radius: {radius}px;"
        if framed
        else ""
    )
    return (
        "<!doctype html>"
        "<html lang='en'>"
        "<head><meta charset='utf-8'>"
        "<style>"
        f"* {{ box-sizing: border-box; margin: 0; padding: 0; }}"
        f"html, body {{ width: {size}px; height: {size}px; background: {CREMA}; overflow: hidden; }}"
        f".canvas {{ width: {size}px; height: {size}px; display: flex; align-items: center; "
        f"justify-content: center; padding: {pad_px}px; background: {CREMA}; {frame_css} }}"
        ".canvas svg { width: 100%; height: 100%; display: block; }"
        "</style></head>"
        f"<body><div class='canvas'>{svg}</div></body></html>"
    )


def verify_png_dimensions(path: Path, expected_size: int) -> None:
    data = path.read_bytes()
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a valid PNG file")
    width, height = struct.unpack(">II", data[16:24])
    if width != expected_size or height != expected_size:
        raise ValueError(
            f"{path} dimensions {width}x{height} != expected {expected_size}x{expected_size}"
        )


def generate_icons() -> list[dict[str, object]]:
    svg = extract_logo_svg()
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, object]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for spec in ICON_SPECS:
                size = int(spec["size"])
                filename = str(spec["filename"])
                out_path = ICONS_DIR / filename
                page = browser.new_page(
                    viewport={"width": size, "height": size},
                    device_scale_factor=1,
                )
                try:
                    html = build_icon_html(
                        svg,
                        size=size,
                        padding_pct=float(spec["padding_pct"]),
                        framed=bool(spec["framed"]),
                    )
                    page.set_content(html, wait_until="load")
                    page.screenshot(path=str(out_path), type="png", omit_background=False)
                finally:
                    page.close()

                verify_png_dimensions(out_path, size)
                results.append(
                    {
                        "file": f"icons/{filename}",
                        "size": f"{size}x{size}",
                        "bytes": out_path.stat().st_size,
                    }
                )
        finally:
            browser.close()

    return results


def main() -> int:
    results = generate_icons()
    print(json.dumps({"ok": True, "icons": results}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
