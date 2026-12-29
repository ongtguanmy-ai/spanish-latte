"""Unit tests for Spanish Latte offline asset pipelines and build tool.

Uses Python stdlib unittest with mocked HTTP openers (zero live API spend).
"""

from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import build as build_tool
import generate_audio
import generate_images


def make_fake_mp3(size: int = 1600) -> bytes:
    """Return synthetic bytes with an ID3 header exceeding the 1000-byte guard."""
    header = b"ID3\x03\x00\x00\x00\x00\x00\x00"
    return header + (b"\x00" * max(0, size - len(header)))


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200, headers: dict | None = None):
        self._body = body
        self.status = status
        self.headers = headers or {}

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def make_http_error(url: str, code: int, body: str, headers: dict | None = None) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url=url,
        code=code,
        msg=f"HTTP {code}",
        hdrs=headers or {},
        fp=io.BytesIO(body.encode("utf-8")),
    )


class TestGenerateAudio(unittest.TestCase):
    def test_extract_curriculum_clips_all_291_nfc_unique(self):
        locale, clips = generate_audio.extract_curriculum_clips(REPO_ROOT)
        self.assertEqual(locale, "es-ES")
        self.assertEqual(len(clips), 291)
        ids = [c["id"] for c in clips]
        self.assertEqual(len(ids), len(set(ids)))
        total_chars = sum(len(c["text"]) for c in clips)
        self.assertEqual(total_chars, 5192)
        by_kind: dict[str, int] = {}
        for c in clips:
            by_kind[c["kind"]] = by_kind.get(c["kind"], 0) + 1
        self.assertEqual(by_kind["card"], 140)
        self.assertEqual(by_kind["minimal_pair"], 18)
        self.assertEqual(by_kind["phrase"], 18)
        self.assertEqual(by_kind["dialogue_prompt"], 23)
        self.assertEqual(by_kind["dialogue_choice"], 69)
        self.assertEqual(by_kind["dialogue_reply"], 23)
        # Phonics card uses carrierText rather than bare letter.
        ph_enie = next(c for c in clips if c["id"] == "ph_enie")
        self.assertEqual(ph_enie["text"], "eñe, niño, mañana")

    def test_validate_nfc_rejects_nfd_and_combining_marks(self):
        self.assertEqual(generate_audio.validate_nfc_text("ok_1", "café"), "café")
        with self.assertRaises(ValueError):
            generate_audio.validate_nfc_text("bad_nfd", "cafe\u0301")
        with self.assertRaises(ValueError):
            generate_audio.validate_nfc_text("bad_comb", "x\u0301")
        with self.assertRaises(ValueError):
            generate_audio.validate_nfc_text("bad_empty", "   ")

    def test_castilian_es_es_voice_ranking(self):
        voices = [
            {
                "voice_id": "v_en",
                "name": "English Narrator",
                "labels": {"language": "en", "accent": "american", "age": "middle_aged"},
                "verified_languages": [{"language": "es", "locale": "es-MX", "accent": "mexican"}],
            },
            {
                "voice_id": "v_mx",
                "name": "Mateo MX",
                "labels": {"language": "es", "accent": "mexican", "age": "young", "use_case": "conversational"},
                "verified_languages": [{"language": "es", "locale": "es-MX", "accent": "mexican"}],
            },
            {
                "voice_id": "v_es_gen",
                "name": "Sofia Spanish",
                "labels": {"language": "es", "accent": "spanish", "age": "young"},
                "verified_languages": [],
            },
            {
                "voice_id": "v_es_es_adult",
                "name": "Carmen Madrid",
                "labels": {"language": "es", "accent": "peninsular", "age": "middle_aged", "use_case": "narration"},
                "verified_languages": [{"language": "es", "locale": "es-ES", "accent": "peninsular", "model_id": "eleven_multilingual_v2"}],
            },
            {
                "voice_id": "v_es_es_barista",
                "name": "Pablo Spain",
                "labels": {"language": "es", "accent": "castilian", "age": "young", "descriptive": "friendly", "use_case": "conversational"},
                "verified_languages": [{"language": "es", "locale": "es-ES", "accent": "castilian", "model_id": "eleven_multilingual_v2"}],
            },
            {
                "voice_id": "v_es_es_child",
                "name": "Lola Spain",
                "labels": {"language": "es", "accent": "spain", "age": "young", "gender": "female", "descriptive": "bright"},
                "verified_languages": [{"language": "es", "locale": "es-ES", "accent": "peninsular", "model_id": "eleven_multilingual_v2"}],
            },
        ]
        chosen, warnings = generate_audio.select_voices(voices, model_id="eleven_multilingual_v2")
        self.assertEqual(warnings, [])
        self.assertIn(chosen["adult"]["voiceId"], {"v_es_es_adult", "v_es_es_barista", "v_es_es_child"})
        self.assertIn(chosen["barista"]["voiceId"], {"v_es_es_adult", "v_es_es_barista", "v_es_es_child"})
        self.assertIn(chosen["child"]["voiceId"], {"v_es_es_adult", "v_es_es_barista", "v_es_es_child"})
        # Distinct Castilian voices selected across all 3 roles.
        self.assertEqual(
            len({chosen["adult"]["voiceId"], chosen["barista"]["voiceId"], chosen["child"]["voiceId"]}),
            3,
        )
        # Fallback warning emitted when only LatAm voice is available.
        chosen_fb, warnings_fb = generate_audio.select_voices([voices[1]])
        self.assertEqual(chosen_fb["adult"]["voiceId"], "v_mx")
        self.assertTrue(len(warnings_fb) >= 1)

    def test_dry_run_no_tts_posts(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("ELEVENLABS_API_KEY", None)
            def fail_opener(req, timeout=30):
                raise AssertionError("Dry run without key must not perform HTTP calls")
            code = generate_audio.main(["--root", str(REPO_ROOT), "--dry-run"], opener=fail_opener)
            self.assertEqual(code, 0)

    def test_cache_skip_only_force_and_max_chars(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "js").mkdir()
            (root / "js" / "words.js").write_text(
                (REPO_ROOT / "js" / "words.js").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            fake_key = "sk_" + "testkey" * 5
            post_calls: list[dict] = []

            def fake_opener(req, timeout=30):
                url = req.full_url
                if "/v1/user/subscription" in url:
                    return FakeResponse(json.dumps({"tier": "creator", "status": "active", "character_count": 100, "character_limit": 10000}).encode())
                if "/v1/voices" in url:
                    return FakeResponse(json.dumps({"voices": [
                        {"voice_id": "v_cast", "name": "Carmen", "labels": {"language": "es", "accent": "peninsular"}}
                    ]}).encode())
                if "/v1/text-to-speech/" in url:
                    payload = json.loads(req.data.decode("utf-8"))
                    post_calls.append({"url": url, "payload": payload})
                    return FakeResponse(make_fake_mp3(1500), headers={"request-id": "req-1", "character-cost": str(len(payload["text"]))})
                raise AssertionError(f"Unexpected URL: {url}")

            with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": fake_key}):
                rc = generate_audio.main(
                    ["--root", str(root), "--only", "c1_hola,c1_adios", "--delay", "0"],
                    opener=fake_opener,
                    sleep_fn=lambda _: None,
                )
                self.assertEqual(rc, 0)
                self.assertEqual(len(post_calls), 2)
                # Default eleven_multilingual_v2 omits language_code.
                self.assertNotIn("language_code", post_calls[0]["payload"])

                manifest = json.loads((root / "audio" / "manifest.json").read_text(encoding="utf-8"))
                self.assertEqual(set(manifest["clips"].keys()), {"c1_hola", "c1_adios"})
                for cid, entry in manifest["clips"].items():
                    self.assertTrue(entry["audioUrl"].startswith("audio/"))
                    self.assertFalse(entry["audioUrl"].startswith("/"))
                    self.assertTrue((root / entry["audioUrl"]).is_file())

                # Second run hits SHA-256 cache -> 0 new POST calls.
                post_calls.clear()
                rc2 = generate_audio.main(
                    ["--root", str(root), "--only", "c1_hola,c1_adios", "--delay", "0"],
                    opener=fake_opener,
                    sleep_fn=lambda _: None,
                )
                self.assertEqual(rc2, 0)
                self.assertEqual(len(post_calls), 0)

                # --force regenerates; --max-chars stops before exceeding budget ("¡Hola!" = 6, "¡Adiós!" = 7).
                rc3 = generate_audio.main(
                    ["--root", str(root), "--only", "c1_hola,c1_adios", "--force", "--max-chars", "8", "--delay", "0"],
                    opener=fake_opener,
                    sleep_fn=lambda _: None,
                )
                self.assertEqual(rc3, 0)
                self.assertEqual(len(post_calls), 1)
                self.assertEqual(post_calls[0]["payload"]["text"], "¡Hola!")

    def test_flash_v2_5_sends_language_code_and_handles_rejection(self):
        seen_payloads: list[dict] = []

        def reject_lang_once(req, timeout=30):
            payload = json.loads(req.data.decode("utf-8"))
            seen_payloads.append(payload)
            if "language_code" in payload:
                raise make_http_error(req.full_url, 400, json.dumps({"detail": {"message": "language_code not supported"}}))
            return FakeResponse(make_fake_mp3(1200))

        audio, _meta, used_lang = generate_audio.synthesize_clip(
            api_key="sk_" + "a" * 30,
            voice_id="v1",
            text="¡Hola!",
            role="adult",
            model_id="eleven_flash_v2_5",
            output_format="mp3_44100_64",
            include_language_code=True,
            opener=reject_lang_once,
            sleep_fn=lambda _: None,
        )
        self.assertTrue(generate_audio.is_valid_mp3(audio))
        self.assertFalse(used_lang)
        self.assertEqual(seen_payloads[0].get("language_code"), "es")
        self.assertNotIn("language_code", seen_payloads[1])

    def test_401_and_quota_exceeded_abort_preserving_partial_manifest_no_key_leak(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "js").mkdir()
            (root / "js" / "words.js").write_text(
                (REPO_ROOT / "js" / "words.js").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            fake_key = "sk_" + "SUPERSECRETTOKEN999999"
            count = {"tts": 0}

            def quota_opener(req, timeout=30):
                url = req.full_url
                if "/v1/user/subscription" in url:
                    return FakeResponse(json.dumps({"character_count": 0, "character_limit": 1000}).encode())
                if "/v1/voices" in url:
                    return FakeResponse(json.dumps({"voices": [
                        {"voice_id": "v1", "name": "Carmen", "labels": {"language": "es", "accent": "peninsular"}}
                    ]}).encode())
                if "/v1/text-to-speech/" in url:
                    count["tts"] += 1
                    if count["tts"] == 1:
                        return FakeResponse(make_fake_mp3(1400))
                    raise make_http_error(
                        url,
                        401,
                        json.dumps({"detail": {"status": "quota_exceeded", "message": f"Quota exceeded for {fake_key}"}}),
                    )
                raise AssertionError(url)

            err_buf = io.StringIO()
            with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": fake_key}):
                with mock.patch("sys.stderr", err_buf):
                    rc = generate_audio.main(
                        ["--root", str(root), "--only", "c1_hola,c1_adios", "--delay", "0"],
                        opener=quota_opener,
                        sleep_fn=lambda _: None,
                    )
            self.assertEqual(rc, 2)
            self.assertNotIn(fake_key, err_buf.getvalue())
            manifest_text = (root / "audio" / "manifest.json").read_text(encoding="utf-8")
            self.assertNotIn(fake_key, manifest_text)
            manifest = json.loads(manifest_text)
            self.assertEqual(list(manifest["clips"].keys()), ["c1_hola"])
            self.assertTrue((root / "audio" / "c1_hola.mp3").is_file())

    def test_429_retries_with_backoff_and_rejects_invalid_mp3(self):
        attempts = {"n": 0}
        sleeps: list[float] = []

        def flaky_opener(req, timeout=30):
            attempts["n"] += 1
            if attempts["n"] <= 2:
                raise make_http_error(req.full_url, 429, '{"detail":"rate limited"}')
            return FakeResponse(make_fake_mp3(1300))

        audio, _meta, _ = generate_audio.synthesize_clip(
            api_key="sk_" + "z" * 24,
            voice_id="v1",
            text="Buenos días",
            role="adult",
            model_id="eleven_multilingual_v2",
            output_format="mp3_44100_64",
            include_language_code=False,
            opener=flaky_opener,
            sleep_fn=sleeps.append,
        )
        self.assertEqual(attempts["n"], 3)
        self.assertEqual(sleeps, [2.0, 4.0])
        self.assertTrue(generate_audio.is_valid_mp3(audio))

        self.assertFalse(generate_audio.is_valid_mp3(b'{"error":"bad"}'))
        self.assertFalse(generate_audio.is_valid_mp3(b"ID3" + b"\x00" * 50))
        self.assertTrue(generate_audio.is_valid_mp3(b"\xff\xfb\x90\x00" + b"\x00" * 1200))

    def test_ffmpeg_without_atempo_handled_gracefully(self):
        fake_proc = mock.Mock(stdout=" ... video_only_filter\n", stderr="")
        with mock.patch("shutil.which", return_value="/usr/bin/ffmpeg-video-only"):
            with mock.patch("subprocess.run", return_value=fake_proc):
                info = generate_audio.detect_ffmpeg_audio_filters()
        self.assertTrue(info["available"])
        self.assertFalse(info["atempo"])
        self.assertFalse(info["loudnorm"])
        self.assertFalse(generate_audio.make_slow_clip(Path("a.mp3"), Path("b.mp3"), info))
        self.assertFalse(generate_audio.normalize_clip(Path("a.mp3"), info))

    def test_normalize_raises_quiet_clip_and_keeps_original_on_failure(self):
        info = generate_audio.detect_ffmpeg_audio_filters()
        if not info["loudnorm"]:
            self.skipTest("ffmpeg with loudnorm not installed")

        def mean_volume(path):
            out = subprocess.run(
                [info["path"], "-hide_banner", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
                capture_output=True, text=True, check=True,
            ).stderr
            return float(re.search(r"mean_volume: (-?[\d.]+) dB", out).group(1))

        with tempfile.TemporaryDirectory() as tmp:
            clip = Path(tmp) / "quiet.mp3"
            subprocess.run(
                [info["path"], "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                 "-af", "volume=-25dB", "-b:a", "64k", str(clip)], check=True,
            )
            before = mean_volume(clip)
            self.assertTrue(generate_audio.normalize_clip(clip, info))
            self.assertGreater(mean_volume(clip), before + 6)

            broken = Path(tmp) / "broken.mp3"
            broken.write_bytes(b"not audio")
            self.assertFalse(generate_audio.normalize_clip(broken, info))
            self.assertEqual(broken.read_bytes(), b"not audio")


class TestGenerateImages(unittest.TestCase):
    def test_extract_art_ids_excludes_count_1_to_10(self):
        items, excluded = generate_images.extract_art_items(REPO_ROOT)
        art_ids = {it["artId"] for it in items}
        for n in range(1, 11):
            self.assertNotIn(f"count_{n}", art_ids)
            self.assertIn(f"count_{n}", excluded)
        self.assertIn("logo_latte", art_ids)
        self.assertIn("cafe_con_leche", art_ids)
        self.assertIn("scene_cafe", art_ids)
        self.assertEqual(len(items), 149)

    def test_v1beta_payload_parameters_and_header_auth(self):
        payload = generate_images.build_request_payload("Test subject", style_anchor_bytes=b"pngbytes")
        self.assertNotIn("max_output_tokens", payload)
        self.assertNotIn("maxOutputTokens", payload)
        gen = payload["generationConfig"]
        self.assertNotIn("max_output_tokens", gen)
        self.assertNotIn("maxOutputTokens", gen)
        self.assertEqual(gen["image_size"], "1K")
        self.assertEqual(gen["background"], "transparent")
        self.assertEqual(gen["mime_type"], "image/png")
        self.assertEqual(gen["thinking_level"], "minimal")
        self.assertEqual(gen["responseModalities"], ["IMAGE"])
        self.assertIn("inlineData", payload["contents"][0]["parts"][0])

        captured: dict = {}
        tiny_png = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32).decode("ascii")

        def fake_opener(req, timeout=0):
            captured["url"] = req.full_url
            captured["timeout"] = timeout
            captured["headers"] = dict(req.header_items())
            return FakeResponse(json.dumps({
                "candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/png", "data": tiny_png}}]}}]
            }).encode())

        fake_key = "AIza" + "T" * 30
        img_bytes, _mime = generate_images.generate_one_image(
            api_key=fake_key,
            model_id="gemini-nano-banana-3",
            prompt="Warm coffee cup",
            opener=fake_opener,
        )
        self.assertTrue(img_bytes.startswith(b"\x89PNG"))
        self.assertIn("/v1beta/models/gemini-nano-banana-3:generateContent", captured["url"])
        self.assertNotIn(fake_key, captured["url"])
        self.assertEqual(captured["timeout"], 300)
        hdrs_lower = {k.lower(): v for k, v in captured["headers"].items()}
        self.assertEqual(hdrs_lower.get("x-goog-api-key"), fake_key)

    def test_dry_run_no_network_calls(self):
        def fail_opener(req, timeout=0):
            raise AssertionError("Dry run must not call Gemini")
        rc = generate_images.main(["--root", str(REPO_ROOT), "--dry-run"], opener=fail_opener)
        self.assertEqual(rc, 0)

    def test_chroma_key_despiller_and_3x3_slicer(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "pictures"
            # Build a 90x90 #00FF00 sheet with a warm espresso square inside each cell.
            sheet = Image.new("RGBA", (90, 90), (0, 255, 0, 255))
            for row in range(3):
                for col in range(3):
                    for y in range(row * 30 + 10, row * 30 + 20):
                        for x in range(col * 30 + 10, col * 30 + 20):
                            sheet.putpixel((x, y), (43, 27, 18, 255))
            buf = io.BytesIO()
            sheet.save(buf, format="PNG")
            ids = [f"item_{i}" for i in range(9)]
            sliced = generate_images.slice_chroma_sheet(buf.getvalue(), ids, out_dir, key_color="green")
            self.assertEqual(len(sliced), 9)
            for info in sliced:
                self.assertTrue(info["imageUrl"].startswith("pictures/"))
                self.assertTrue(info["imageUrl"].endswith(".webp"))
                with Image.open(out_dir / Path(info["imageUrl"]).name) as im:
                    rgba = im.convert("RGBA")
                    self.assertEqual(rgba.getpixel((1, 1))[3], 0)
                    self.assertGreater(rgba.getpixel((15, 15))[3], 200)

            # Magenta key check too.
            mag = Image.new("RGBA", (10, 10), (255, 0, 255, 255))
            mag.putpixel((5, 5), (184, 71, 36, 255))
            cleaned = generate_images.despill_chroma_image(mag, key_color="magenta")
            self.assertEqual(cleaned.getpixel((0, 0))[3], 0)
            self.assertEqual(cleaned.getpixel((5, 5))[3], 255)


class TestBuildTool(unittest.TestCase):
    def _make_minimal_site(self, root: Path) -> None:
        (root / "js").mkdir(parents=True)
        (root / "audio").mkdir(parents=True)
        (root / "pictures").mkdir(parents=True)
        (root / "index.html").write_text('<!DOCTYPE html><html><body><a href="check.html">Check</a><script type="module" src="js/words.js"></script></body></html>', encoding="utf-8")
        (root / "check.html").write_text('<!DOCTYPE html><html><body><a href="index.html">Home</a></body></html>', encoding="utf-8")
        (root / "style.css").write_text("body { background: #FAF3E8; }\n", encoding="utf-8")
        (root / "manifest.webmanifest").write_text(json.dumps({
            "name": "Spanish Latte",
            "start_url": "./",
            "scope": "./",
            "icons": [{"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"}],
        }), encoding="utf-8")
        (root / "js" / "words.js").write_text(r"export const re = /[_\-\u2013\u2014]/g; export const HI = 'Hola';" + "\n", encoding="utf-8")
        (root / "audio" / "manifest.json").write_text(json.dumps({"version": 1, "clips": {}}), encoding="utf-8")
        (root / "pictures" / "manifest.json").write_text(json.dumps({"version": 1, "items": {}}), encoding="utf-8")

    def test_build_generates_relative_sw_and_skips_missing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_minimal_site(root)
            code, report = build_tool.build(root, check_only=False, strict=False)
            self.assertEqual(code, 0)
            self.assertTrue(len(report["pending"]) > 0)
            sw = (root / "sw.js").read_text(encoding="utf-8")
            self.assertIn("cache: 'reload'", sw)
            self.assertIn("new Response(blob", sw)
            self.assertIn("response.clone()", sw)
            self.assertIn("content-encoding", sw)
            self.assertIn("spanish-latte-", sw)
            for u in report["precacheUrls"]:
                self.assertFalse(u.startswith("/"))
            self.assertNotIn("js/app.js", report["precacheUrls"])

            # Strict mode fails when expected files are missing.
            code_strict, rep_strict = build_tool.build(root, check_only=True, strict=True)
            self.assertEqual(code_strict, 1)
            self.assertTrue(any("--strict" in e for e in rep_strict["errors"]))

    def test_check_only_does_not_write_sw(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_minimal_site(root)
            code, _ = build_tool.build(root, check_only=True)
            self.assertEqual(code, 0)
            self.assertFalse((root / "sw.js").exists())

    def test_detects_secret_leak_leading_slash_and_literal_em_dash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_minimal_site(root)
            fake_secret = "sk_" + "AbCdEf1234567890XyZ"
            (root / "js" / "bad.js").write_text(
                f'const k = "{fake_secret}";\nconst u = "/audio/a1.mp3";\nconst t = "hello \u2014 world";\n',
                encoding="utf-8",
            )
            (root / "index.html").write_text('<img src="/icons/icon-192.png">', encoding="utf-8")
            (root / "audio" / "manifest.json").write_text(json.dumps({
                "version": 1,
                "clips": {"bad": {"audioUrl": "/audio/missing.mp3"}},
            }), encoding="utf-8")
            code, report = build_tool.build(root, check_only=True)
            self.assertEqual(code, 1)
            joined = "\n".join(report["errors"])
            self.assertIn("potential secret leak", joined)
            self.assertIn("leading-slash local asset", joined)
            self.assertIn("forbidden literal em-dash", joined)
            self.assertIn("safe relative path", joined)


if __name__ == "__main__":
    unittest.main()
