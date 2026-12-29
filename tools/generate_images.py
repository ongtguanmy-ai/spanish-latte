#!/usr/bin/env python3
"""Offline Gemini Nano Banana 3 image pipeline for Spanish Latte.

Reads art IDs dynamically from js/words.js via Node, excluding count_1..count_10
(countable numbers always remain exact inline SVG). Supports style-anchor
reference images, optional 3x3 chroma-key sheet slicing via Pillow, and
SHA-256 caching in pictures/manifest.json.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

DEFAULT_MODEL = "gemini-nano-banana-3"
API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
REQUEST_TIMEOUT_SEC = 300
SAFE_ID_RE = re.compile(r"^[a-z0-9_]+$")
COUNT_ART_RE = re.compile(r"^count_([1-9]|10)$")

EXTRACT_ART_JS = r"""
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const wordsPath = path.resolve(process.argv[1], 'js', 'words.js');
const mod = await import(pathToFileURL(wordsPath).href);
const { CARDS, UNITS, DIALOGUES } = mod;

const items = new Map();
const excluded = [];

for (const c of CARDS) {
  if (!c.artId) continue;
  if (c.countValue != null || /^count_([1-9]|10)$/.test(c.artId)) {
    excluded.push(c.artId);
    continue;
  }
  if (!items.has(c.artId)) {
    items.set(c.artId, {
      artId: c.artId,
      label: c.en || c.es,
      es: c.es,
      kind: c.kind || 'card',
      unitId: c.unitId || 'shared',
    });
  }
}

for (const u of UNITS) {
  if (!u.iconId || items.has(u.iconId)) continue;
  items.set(u.iconId, {
    artId: u.iconId,
    label: `Unit cover: ${u.titleEn}`,
    es: u.titleEs,
    kind: 'unit',
    unitId: u.id,
  });
}

for (const d of DIALOGUES) {
  if (!d.sceneArtId || items.has(d.sceneArtId)) continue;
  items.set(d.sceneArtId, {
    artId: d.sceneArtId,
    label: `Dialogue scene: ${d.titleEn}`,
    es: d.titleEs,
    kind: 'scene',
    unitId: d.unitId,
  });
}

if (!items.has('logo_latte')) {
  items.set('logo_latte', {
    artId: 'logo_latte',
    label: 'Warm Spanish latte cup logo with cinnamon swirl',
    es: 'latte español',
    kind: 'brand',
    unitId: 'brand',
  });
}

console.log(JSON.stringify({ items: [...items.values()], excluded }));
"""


def redact_secret(text: str, secret: str | None) -> str:
    if not text:
        return ""
    if secret:
        text = text.replace(secret, "[REDACTED]")
    return re.sub(r"\bAIza[0-9A-Za-z_-]{20,}\b", "[REDACTED]", text)


def load_api_key(env_file: str | None = None) -> str | None:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    if env_file:
        path = Path(env_file)
        if not path.is_file():
            raise FileNotFoundError(f"Env file not found: {env_file}")
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].strip()
            if "=" not in line:
                continue
            name, value = line.split("=", 1)
            if name.strip() == "GEMINI_API_KEY":
                cleaned = value.strip().strip('"').strip("'")
                if cleaned:
                    return cleaned
    return None


def extract_art_items(root: Path) -> tuple[list[dict], list[str]]:
    """Load art IDs from js/words.js excluding count_1..count_10."""
    words_js = root / "js" / "words.js"
    if not words_js.is_file():
        raise FileNotFoundError(f"Missing curriculum file: {words_js}")
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", EXTRACT_ART_JS, str(root)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Failed to load js/words.js: {proc.stderr.strip()}")
    data = json.loads(proc.stdout)
    filtered = []
    excluded = list(data.get("excluded") or [])
    for item in data["items"]:
        art_id = str(item["artId"])
        if COUNT_ART_RE.match(art_id):
            if art_id not in excluded:
                excluded.append(art_id)
            continue
        if not SAFE_ID_RE.match(art_id):
            raise ValueError(f"Unsafe artId: {art_id!r}")
        filtered.append(item)
    return filtered, sorted(set(excluded))


def build_prompt(item: dict) -> str:
    return (
        "Warm children-book picture-card illustration for a Spanish learning app. "
        "Rounded dark espresso (#2B1B12) outlines, soft flat gouache colour fills, "
        "warm crema/cinnamon/cobalt/rose/sage palette, friendly uncluttered silhouette, "
        "zero text, zero letters, zero watermark, transparent background. "
        f"Subject: {item['label']}."
    )


def build_request_payload(
    prompt: str,
    *,
    style_anchor_bytes: bytes | None = None,
    style_anchor_mime: str = "image/png",
) -> dict:
    """Build v1beta Nano Banana 3 request payload without max_output_tokens."""
    parts: list[dict] = []
    if style_anchor_bytes is not None:
        parts.append(
            {
                "inlineData": {
                    "mimeType": style_anchor_mime,
                    "data": base64.b64encode(style_anchor_bytes).decode("ascii"),
                }
            }
        )
    parts.append({"text": prompt})
    return {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "image_size": "1K",
            "background": "transparent",
            "mime_type": "image/png",
            "thinking_level": "minimal",
        },
    }


def image_cache_hash(model_id: str, prompt: str, anchor_bytes: bytes | None) -> str:
    h = hashlib.sha256()
    h.update(f"{model_id}|{prompt}".encode("utf-8"))
    if anchor_bytes:
        h.update(b"|")
        h.update(hashlib.sha256(anchor_bytes).digest())
    return h.hexdigest()


def empty_manifest() -> dict:
    return {
        "version": 1,
        "modelId": None,
        "generatedAt": None,
        "items": {},
    }


def load_manifest(path: Path) -> dict:
    if not path.is_file():
        return empty_manifest()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return empty_manifest()
    if not isinstance(data, dict) or not isinstance(data.get("items"), dict):
        return empty_manifest()
    data.setdefault("version", 1)
    data.setdefault("modelId", None)
    data.setdefault("generatedAt", None)
    return data


def atomic_write_bytes(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(dest.parent), prefix=f".{dest.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_name, 0o644)
        os.replace(tmp_name, dest)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def atomic_write_json(dest: Path, obj: dict) -> None:
    payload = (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    atomic_write_bytes(dest, payload)


def despill_chroma_image(img, key_color: str = "green"):
    """Remove #00FF00 (green) or #FF00FF (magenta) chroma background with edge despill."""
    rgba = img.convert("RGBA")
    px = rgba.load()
    width, height = rgba.size
    mode = key_color.lower().lstrip("#")
    if mode in ("00ff00", "green"):
        for y in range(height):
            for x in range(width):
                r, g, b, a = px[x, y]
                max_rb = r if r >= b else b
                spill = g - max_rb
                if spill > 60 and g > 110:
                    px[x, y] = (r, max_rb, b, 0)
                elif spill > 15 and g > 70:
                    fade = max(0.0, min(1.0, (60.0 - spill) / 45.0))
                    px[x, y] = (r, max_rb, b, int(round(a * fade)))
    elif mode in ("ff00ff", "magenta"):
        for y in range(height):
            for x in range(width):
                r, g, b, a = px[x, y]
                min_rb = r if r <= b else b
                spill = min_rb - g
                if spill > 60 and min_rb > 110:
                    px[x, y] = (g, g, g, 0)
                elif spill > 15 and min_rb > 70:
                    fade = max(0.0, min(1.0, (60.0 - spill) / 45.0))
                    nr = min(r, g + 15)
                    nb = min(b, g + 15)
                    px[x, y] = (nr, g, nb, int(round(a * fade)))
    else:
        raise ValueError(f"Unsupported chroma key color: {key_color!r}")
    return rgba


def slice_chroma_sheet(
    sheet_bytes: bytes,
    art_ids: list[str],
    out_dir: Path,
    key_color: str = "green",
) -> list[dict]:
    """Slice a 3x3 chroma-key contact sheet into transparent WebP images."""
    if len(art_ids) > 9:
        raise ValueError("A 3x3 sheet holds at most 9 art IDs")
    try:
        from PIL import Image
    except ImportError:
        print("Notice: Pillow is not installed; cannot slice 3x3 chroma-key sheet.", file=sys.stderr)
        return []

    sheet = Image.open(io.BytesIO(sheet_bytes)).convert("RGBA")
    w, h = sheet.size
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for idx, art_id in enumerate(art_ids):
        if COUNT_ART_RE.match(art_id):
            continue
        if not SAFE_ID_RE.match(art_id):
            raise ValueError(f"Unsafe artId: {art_id!r}")
        row, col = divmod(idx, 3)
        x0 = (col * w) // 3
        x1 = ((col + 1) * w) // 3
        y0 = (row * h) // 3
        y1 = ((row + 1) * h) // 3
        cell = despill_chroma_image(sheet.crop((x0, y0, x1, y1)), key_color=key_color)
        buf = io.BytesIO()
        cell.save(buf, format="WEBP", quality=88, method=6)
        webp_bytes = buf.getvalue()
        dest = out_dir / f"{art_id}.webp"
        atomic_write_bytes(dest, webp_bytes)
        results.append(
            {
                "artId": art_id,
                "imageUrl": f"pictures/{art_id}.webp",
                "bytes": len(webp_bytes),
                "width": cell.size[0],
                "height": cell.size[1],
            }
        )
    return results


def _probe_image_dims(img_bytes: bytes) -> tuple[int | None, int | None]:
    try:
        from PIL import Image

        with Image.open(io.BytesIO(img_bytes)) as im:
            return im.size[0], im.size[1]
    except Exception:
        return None, None


def extract_image_from_response(resp_json: dict) -> tuple[bytes, str]:
    candidates = resp_json.get("candidates") or []
    for cand in candidates:
        content = cand.get("content") or {}
        for part in content.get("parts") or []:
            inline = part.get("inlineData") or part.get("inline_data")
            if isinstance(inline, dict) and inline.get("data"):
                mime = str(inline.get("mimeType") or inline.get("mime_type") or "image/png")
                return base64.b64decode(inline["data"]), mime
    raise RuntimeError("No image inlineData found in Gemini response")


def generate_one_image(
    *,
    api_key: str,
    model_id: str,
    prompt: str,
    style_anchor_bytes: bytes | None = None,
    opener=urllib.request.urlopen,
) -> tuple[bytes, str]:
    url = f"{API_BASE}/{model_id}:generateContent"
    payload = build_request_payload(prompt, style_anchor_bytes=style_anchor_bytes)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with opener(req, timeout=REQUEST_TIMEOUT_SEC) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
        return extract_image_from_response(parsed)
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        safe = redact_secret(body, api_key)[:240]
        raise RuntimeError(f"Gemini HTTP {exc.code}: {safe}") from None


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate transparent PNG/WebP illustrations via Gemini Nano Banana 3 (v1beta)."
    )
    parser.add_argument("--root", default=".", help="Project root directory (default: .)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Model ID (default: {DEFAULT_MODEL})")
    parser.add_argument("--dry-run", action="store_true", help="List art IDs without calling Gemini")
    parser.add_argument("--only", default=None, help="Comma-separated art IDs to generate")
    parser.add_argument("--max-images", type=int, default=None, help="Maximum images to generate in this run")
    parser.add_argument("--style-anchor", default=None, help="Path to reference style-anchor PNG/WebP")
    parser.add_argument("--key-color", default="green", help="Chroma key color for --sheet (green or magenta)")
    parser.add_argument("--sheet", default=None, help="Offline 3x3 chroma-key sheet image to slice into WebP")
    parser.add_argument("--sheet-ids", default=None, help="Comma-separated up to 9 art IDs for --sheet")
    parser.add_argument("--force", action="store_true", help="Regenerate cached images")
    parser.add_argument("--env-file", default=None, help="Optional .env file path (never logged)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None, *, opener=urllib.request.urlopen) -> int:
    args = parse_args(argv)
    root = Path(args.root).resolve()
    pictures_dir = root / "pictures"
    manifest_path = pictures_dir / "manifest.json"

    if args.sheet:
        if not args.sheet_ids:
            print("ERROR: --sheet requires --sheet-ids", file=sys.stderr)
            return 1
        ids = [tok.strip() for tok in args.sheet_ids.split(",") if tok.strip()]
        sheet_bytes = Path(args.sheet).read_bytes()
        sliced = slice_chroma_sheet(sheet_bytes, ids, pictures_dir, key_color=args.key_color)
        manifest = load_manifest(manifest_path)
        for info in sliced:
            manifest["items"][info["artId"]] = {
                "hash": hashlib.sha256((pictures_dir / Path(info["imageUrl"]).name).read_bytes()).hexdigest(),
                "imageUrl": info["imageUrl"],
                "bytes": info["bytes"],
                "width": info["width"],
                "height": info["height"],
            }
        manifest["generatedAt"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        atomic_write_json(manifest_path, manifest)
        print(f"Sliced {len(sliced)} WebP assets into pictures/")
        return 0

    try:
        items, excluded = extract_art_items(root)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.only:
        wanted = {tok.strip() for tok in args.only.split(",") if tok.strip()}
        bad_counts = sorted(wanted & set(excluded))
        if bad_counts:
            print(f"Notice: skipping SVG-only countable artId(s): {', '.join(bad_counts)}")
        items = [it for it in items if it["artId"] in wanted]

    anchor_bytes = None
    if args.style_anchor:
        anchor_bytes = Path(args.style_anchor).read_bytes()

    manifest = load_manifest(manifest_path)
    print(
        f"Art IDs selected: {len(items)} (excluded countable SVGs: {len(excluded)}); model={args.model}"
    )

    if args.dry_run:
        target = items[: args.max_images] if args.max_images is not None else items
        print(f"Dry run complete: would check/generate {len(target)} transparent PNGs (timeout={REQUEST_TIMEOUT_SEC}s).")
        return 0

    try:
        api_key = load_api_key(args.env_file)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if not api_key:
        print("ERROR: GEMINI_API_KEY is not set in environment.", file=sys.stderr)
        return 1

    generated = 0
    cached = 0
    for item in items:
        if args.max_images is not None and generated >= args.max_images:
            break
        prompt = build_prompt(item)
        h = image_cache_hash(args.model, prompt, anchor_bytes)
        art_id = item["artId"]
        existing = manifest["items"].get(art_id)
        out_rel = f"pictures/{art_id}.png"
        out_path = root / out_rel
        if (
            not args.force
            and isinstance(existing, dict)
            and existing.get("hash") == h
            and (root / existing.get("imageUrl", "")).is_file()
        ):
            cached += 1
            continue

        try:
            img_bytes, _mime = generate_one_image(
                api_key=api_key,
                model_id=args.model,
                prompt=prompt,
                style_anchor_bytes=anchor_bytes,
                opener=opener,
            )
        except Exception as exc:
            print(f"ERROR generating {art_id}: {redact_secret(str(exc), api_key)}", file=sys.stderr)
            return 2

        atomic_write_bytes(out_path, img_bytes)
        w, h_px = _probe_image_dims(img_bytes)
        manifest["modelId"] = args.model
        manifest["generatedAt"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        manifest["items"][art_id] = {
            "hash": h,
            "imageUrl": out_rel,
            "bytes": len(img_bytes),
            "width": w,
            "height": h_px,
        }
        atomic_write_json(manifest_path, manifest)
        generated += 1

    print(f"Done: generated={generated}, cached={cached}, total_in_manifest={len(manifest['items'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
