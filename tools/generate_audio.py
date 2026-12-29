#!/usr/bin/env python3
"""Offline ElevenLabs batch TTS pipeline for Spanish Latte (Castilian es-ES).

Reads curriculum items dynamically from js/words.js via Node so js/words.js
remains the single source of truth. Never prints, logs, or writes API keys.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_MODEL = "eleven_multilingual_v2"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_64"
DEFAULT_LOCALE = "es-ES"
API_BASE = "https://api.elevenlabs.io"
SAFE_ID_RE = re.compile(r"^[a-z0-9_]+$")

# Models whose TTS endpoint accepts ISO 639-1 language_code.
MODELS_WITH_LANGUAGE_CODE = {
    "eleven_flash_v2_5",
    "eleven_turbo_v2_5",
    "eleven_v3",
    "eleven_v3_conversational",
    "eleven_v4",
    "eleven_v4_turbo",
}

# Models that reject or ignore the speed parameter (generate 1.0x MP3 only).
MODELS_NO_SPEED = {"eleven_v4", "eleven_v4_turbo"}

# Highest-value learning order when --priority-only or --max-chars is used.
PRIORITY_UNIT_ORDER = [
    "c1",
    "a1",
    "sound",
    "c4",
    "c2",
    "c3",
    "a2",
    "a3",
    "c5",
    "c6",
    "a4",
    "a5",
    "a6",
]
CORE_PRIORITY_UNITS = {"c1", "a1", "sound"}

CASTILIAN_KEYWORDS = (
    "peninsular",
    "castilian",
    "castellano",
    "spain",
    "madrid",
    "iberian",
    "european spanish",
    "spanish (spain)",
    "españa",
    "espana",
    "es-es",
)
LATAM_KEYWORDS = (
    "latin american",
    "latin america",
    "latam",
    "mexican",
    "mexico",
    "argentin",
    "colombian",
    "chilean",
    "peruvian",
    "venezuelan",
    "cuban",
    "puerto rican",
    "neutral latin",
    "es-mx",
    "es-419",
    "es-ar",
    "es-co",
    "es-cl",
    "es-pe",
    "es-us",
)

EXTRACT_JS = r"""
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const wordsPath = path.resolve(process.argv[1], 'js', 'words.js');
const mod = await import(pathToFileURL(wordsPath).href);
const { LOCALE, CARDS, MINIMAL_PAIRS, PHRASES, DIALOGUES } = mod;

const items = [];
const seen = new Set();

function pushItem(item) {
  if (!item.id || seen.has(item.id)) {
    throw new Error(`Duplicate or missing audio clip id: ${item.id}`);
  }
  seen.add(item.id);
  items.push(item);
}

for (const c of CARDS) {
  const text = c.carrierText || c.ttsText || c.es;
  pushItem({
    id: c.id,
    text,
    voice: c.voice || 'adult',
    unitId: c.unitId || 'shared',
    kind: 'card',
  });
}

for (const mp of MINIMAL_PAIRS) {
  pushItem({
    id: mp.audioIdA,
    text: mp.a,
    voice: 'adult',
    unitId: 'sound',
    kind: 'minimal_pair',
  });
  pushItem({
    id: mp.audioIdB,
    text: mp.b,
    voice: 'adult',
    unitId: 'sound',
    kind: 'minimal_pair',
  });
}

for (const p of PHRASES) {
  pushItem({
    id: p.audioId,
    text: p.es,
    voice: p.track === 'child' ? 'child' : 'adult',
    unitId: p.unitId,
    kind: 'phrase',
  });
}

for (const d of DIALOGUES) {
  const trackVoice = d.track === 'child' ? 'child' : 'adult';
  for (const t of d.turns) {
    const speakerVoice =
      t.speaker === 'barista'
        ? 'barista'
        : t.speaker === 'child_friend'
          ? 'child'
          : 'adult';
    pushItem({
      id: t.audioId,
      text: t.promptEs,
      voice: speakerVoice,
      unitId: d.unitId,
      kind: 'dialogue_prompt',
    });
    for (const ch of t.choices) {
      pushItem({
        id: ch.audioId,
        text: ch.textEs,
        voice: trackVoice,
        unitId: d.unitId,
        kind: 'dialogue_choice',
      });
      if (ch.replyAudioId && ch.replyEs) {
        pushItem({
          id: ch.replyAudioId,
          text: ch.replyEs,
          voice: speakerVoice,
          unitId: d.unitId,
          kind: 'dialogue_reply',
        });
      }
    }
  }
}

console.log(JSON.stringify({ locale: LOCALE || 'es-ES', items }));
"""


class QuotaAbortError(RuntimeError):
    """Raised on HTTP 401, 402, or quota_exceeded so caller aborts cleanly."""

    def __init__(self, message: str, status: int | None = None, code: str = ""):
        super().__init__(message)
        self.status = status
        self.code = code


class ApiError(RuntimeError):
    """Non-quota API error with redacted message."""

    def __init__(self, message: str, status: int | None = None, body: str = ""):
        super().__init__(message)
        self.status = status
        self.body = body


def redact_secret(text: str, secret: str | None) -> str:
    """Remove secret occurrences from any message before printing or logging."""
    if not text:
        return ""
    if secret:
        text = text.replace(secret, "[REDACTED]")
    return re.sub(r"\bsk_[A-Za-z0-9]{12,}\b", "[REDACTED]", text)


def load_api_key(env_file: str | None = None) -> str | None:
    """Load ELEVENLABS_API_KEY from environment or optional --env-file safely."""
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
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
            if name.strip() == "ELEVENLABS_API_KEY":
                cleaned = value.strip().strip('"').strip("'")
                if cleaned:
                    return cleaned
    return None


def validate_nfc_text(clip_id: str, raw_text: str) -> str:
    """Require non-empty UTF-8 NFC text with no raw combining marks."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError(f"Clip {clip_id}: empty ttsText")
    if not unicodedata.is_normalized("NFC", raw_text):
        raise ValueError(f"Clip {clip_id}: text is not UTF-8 NFC normalized")
    for ch in raw_text:
        if unicodedata.category(ch).startswith("M"):
            raise ValueError(
                f"Clip {clip_id}: contains raw combining mark U+{ord(ch):04X}"
            )
    return raw_text


def extract_curriculum_clips(root: Path) -> tuple[str, list[dict]]:
    """Load audio clip specs dynamically from js/words.js using node."""
    words_js = root / "js" / "words.js"
    if not words_js.is_file():
        raise FileNotFoundError(f"Missing curriculum file: {words_js}")
    proc = subprocess.run(
        ["node", "--input-type=module", "-e", EXTRACT_JS, str(root)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Failed to load js/words.js: {proc.stderr.strip()}")
    data = json.loads(proc.stdout)
    locale = data.get("locale") or DEFAULT_LOCALE
    items = []
    seen: set[str] = set()
    for raw in data["items"]:
        cid = str(raw["id"])
        if not SAFE_ID_RE.match(cid):
            raise ValueError(f"Unsafe clip id: {cid!r}")
        if cid in seen:
            raise ValueError(f"Duplicate clip id: {cid}")
        seen.add(cid)
        text = validate_nfc_text(cid, raw["text"])
        voice = raw.get("voice") or "adult"
        if voice not in ("child", "adult", "barista"):
            voice = "adult"
        items.append(
            {
                "id": cid,
                "text": text,
                "voice": voice,
                "unitId": str(raw.get("unitId") or "shared"),
                "kind": str(raw.get("kind") or "card"),
            }
        )
    return locale, items


def priority_sort_key(item: dict, index: int) -> tuple[int, int, int]:
    """Order clips by highest-value unit order, preserving in-unit order."""
    unit = item.get("unitId", "")
    rank = PRIORITY_UNIT_ORDER.index(unit) if unit in PRIORITY_UNIT_ORDER else 99
    kind_rank = {
        "card": 0,
        "minimal_pair": 1,
        "phrase": 2,
        "dialogue_prompt": 3,
        "dialogue_choice": 4,
        "dialogue_reply": 5,
    }.get(item.get("kind", ""), 9)
    return (rank, kind_rank, index)


def clip_cache_hash(model_id: str, output_format: str, voice_id: str, text: str) -> str:
    """Stable SHA-256 hash covering everything that determines the MP3 output."""
    payload = f"{model_id}|{output_format}|{voice_id}|{text}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def is_valid_mp3(data: bytes, min_bytes: int = 1001) -> bool:
    """Reject tiny/corrupt payloads, JSON/HTML errors, and non-MP3 headers."""
    if not data or len(data) < min_bytes:
        return False
    lead = data.lstrip()[:1]
    if lead in (b"{", b"[", b"<"):
        return False
    if data[:3] == b"ID3":
        return True
    if len(data) >= 2 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0:
        return True
    return False


def empty_manifest(locale: str = DEFAULT_LOCALE, output_format: str = DEFAULT_OUTPUT_FORMAT) -> dict:
    return {
        "version": 1,
        "locale": locale,
        "modelId": None,
        "outputFormat": output_format,
        "voices": {},
        "generatedAt": None,
        "totalCharacterCost": 0,
        "clips": {},
    }


def load_manifest(path: Path, locale: str = DEFAULT_LOCALE, output_format: str = DEFAULT_OUTPUT_FORMAT) -> dict:
    if not path.is_file():
        return empty_manifest(locale, output_format)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return empty_manifest(locale, output_format)
    if not isinstance(data, dict) or not isinstance(data.get("clips"), dict):
        return empty_manifest(locale, output_format)
    data.setdefault("version", 1)
    data.setdefault("locale", locale)
    data.setdefault("modelId", None)
    data.setdefault("outputFormat", output_format)
    data.setdefault("voices", {})
    data.setdefault("generatedAt", None)
    data.setdefault("totalCharacterCost", 0)
    return data


def atomic_write_bytes(dest: Path, data: bytes) -> None:
    """Write bytes atomically via temp file in destination directory."""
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


def _contains_any(haystack: str, needles: tuple[str, ...]) -> bool:
    return any(n in haystack for n in needles)


def score_voice(voice: dict, role: str, model_id: str = DEFAULT_MODEL) -> tuple[int, str]:
    """Rank ElevenLabs voices preferring genuine Spain/Castilian (es-ES)."""
    labels = voice.get("labels") or {}
    if not isinstance(labels, dict):
        labels = {}
    name = str(voice.get("name") or "")
    desc = str(voice.get("description") or "")
    accent = str(labels.get("accent") or "").lower()
    lang = str(labels.get("language") or "").lower()
    age = str(labels.get("age") or "").lower()
    gender = str(labels.get("gender") or "").lower()
    descriptive = str(labels.get("descriptive") or "").lower()
    use_case = str(labels.get("use_case") or "").lower()
    combined_primary = " ".join([accent, name.lower(), desc.lower()])
    combined_style = " ".join([descriptive, use_case, desc.lower()])

    primary_castilian = _contains_any(accent, CASTILIAN_KEYWORDS) or (
        (lang == "es" or "spanish" in combined_primary)
        and _contains_any(combined_primary, CASTILIAN_KEYWORDS)
    )
    primary_latam = _contains_any(accent, LATAM_KEYWORDS) or (
        (lang == "es" or "spanish" in combined_primary)
        and _contains_any(combined_primary, LATAM_KEYWORDS)
    )
    primary_spanish = lang == "es" or "spanish" in accent or "español" in desc.lower()

    verified_castilian = False
    verified_castilian_model = False
    verified_spanish = False
    verified_latam_only = False
    saw_es_verified = False
    saw_es_non_latam = False
    verified_list = voice.get("verified_languages") or []
    if isinstance(verified_list, list):
        for entry in verified_list:
            if not isinstance(entry, dict):
                continue
            v_lang = str(entry.get("language") or "").lower()
            v_loc = str(entry.get("locale") or "").lower()
            v_acc = str(entry.get("accent") or "").lower()
            v_mod = str(entry.get("model_id") or "").lower()
            if v_lang.startswith("es") or v_loc.startswith("es"):
                saw_es_verified = True
                verified_spanish = True
                is_cast = v_loc == "es-es" or _contains_any(v_acc, CASTILIAN_KEYWORDS)
                is_lat = v_loc in ("es-mx", "es-419", "es-ar", "es-co", "es-cl", "es-pe", "es-us") or _contains_any(
                    v_acc, LATAM_KEYWORDS
                )
                if is_cast:
                    verified_castilian = True
                    saw_es_non_latam = True
                    if v_mod == model_id.lower():
                        verified_castilian_model = True
                elif not is_lat:
                    saw_es_non_latam = True
        if saw_es_verified and not saw_es_non_latam:
            verified_latam_only = True

    score = 0
    tier = "multilingual_fallback"

    if primary_castilian:
        score += 220
        tier = "native_es_ES"
    elif primary_spanish and not primary_latam:
        score += 130
        tier = "native_es_general"
        if verified_castilian:
            score += 40
            tier = "native_es_verified_es_ES"
    elif verified_castilian and not primary_latam:
        score += 100
        tier = "verified_es_ES"
    elif primary_latam:
        score += 75
        tier = "native_es_latam"
    elif verified_spanish and not verified_latam_only:
        score += 45
        tier = "verified_es_general"
    elif verified_latam_only:
        score += 20
        tier = "verified_es_latam"

    if verified_castilian_model:
        score += 15
    if primary_latam and not primary_castilian:
        score -= 35

    hq_models = voice.get("high_quality_base_model_ids") or []
    if isinstance(hq_models, list) and model_id in hq_models:
        score += 12

    # Role suitability adjustments (smaller than dialect tier so es-ES always wins).
    if role == "child":
        if any(k in age for k in ("child", "kid")):
            score += 25
        elif "young" in age:
            score += 16
        if any(k in combined_style for k in ("friendly", "bright", "cheerful", "playful", "animated", "warm", "gentle", "young", "story")):
            score += 10
        if gender == "female":
            score += 3
    elif role == "adult":
        if any(k in age for k in ("middle", "young", "adult")):
            score += 10
        if any(k in combined_style for k in ("calm", "clear", "educational", "narration", "conversational", "informative", "warm", "pleasant")):
            score += 10
    elif role == "barista":
        if any(k in combined_style for k in ("conversational", "friendly", "warm", "cheerful", "upbeat", "social", "bright", "casual")):
            score += 14
        if "young" in age or "middle" in age:
            score += 6

    return score, tier


def select_voices(
    voices: list[dict],
    model_id: str = DEFAULT_MODEL,
    overrides: dict[str, str | None] | None = None,
) -> tuple[dict[str, dict], list[str]]:
    """Choose best voices for adult, child, and barista roles with clear warnings."""
    overrides = overrides or {}
    by_id = {str(v.get("voice_id")): v for v in voices if v.get("voice_id")}
    selected: dict[str, dict] = {}
    warnings: list[str] = []
    used_ids: set[str] = set()

    for role in ("adult", "barista", "child"):
        override_id = (overrides.get(role) or "").strip()
        if override_id:
            match = by_id.get(override_id, {"voice_id": override_id, "name": override_id, "labels": {}})
            selected[role] = {
                "voiceId": override_id,
                "name": str(match.get("name") or override_id),
                "tier": "explicit_override",
                "labels": match.get("labels") or {},
            }
            used_ids.add(override_id)
            continue

        if not voices:
            raise RuntimeError("No voices returned by ElevenLabs /v1/voices")

        ranked = []
        for v in voices:
            vid = str(v.get("voice_id") or "")
            if not vid:
                continue
            sc, tier = score_voice(v, role, model_id=model_id)
            ranked.append((sc, tier, vid, v))
        ranked.sort(key=lambda t: (t[0], t[2]), reverse=True)

        best_score, best_tier, best_id, best_voice = ranked[0]
        # Prefer a distinct voice if another candidate is in the same dialect quality band.
        chosen = (best_score, best_tier, best_id, best_voice)
        if best_id in used_ids:
            for cand in ranked[1:]:
                c_score, c_tier, c_id, c_voice = cand
                if c_id not in used_ids and c_tier == best_tier and (best_score - c_score) <= 25:
                    chosen = cand
                    break
                if c_id not in used_ids and best_tier in ("native_es_ES", "native_es_verified_es_ES", "verified_es_ES") and c_tier in ("native_es_ES", "native_es_verified_es_ES", "verified_es_ES"):
                    chosen = cand
                    break

        c_score, c_tier, c_id, c_voice = chosen
        selected[role] = {
            "voiceId": c_id,
            "name": str(c_voice.get("name") or c_id),
            "tier": c_tier,
            "score": c_score,
            "labels": c_voice.get("labels") or {},
        }
        used_ids.add(c_id)
        if "es_ES" not in c_tier:
            warnings.append(
                f"Role '{role}' fell back to '{selected[role]['name']}' ({c_tier}) because no higher-ranked Castilian (es-ES) voice was available in /v1/voices."
            )

    return selected, warnings


def http_json(
    url: str,
    api_key: str,
    timeout: int = 30,
    opener=urllib.request.urlopen,
) -> dict:
    req = urllib.request.Request(
        url,
        method="GET",
        headers={"xi-api-key": api_key, "Accept": "application/json"},
    )
    try:
        with opener(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        safe_body = redact_secret(body, api_key)
        if exc.code in (401, 402) or _looks_like_quota_error(safe_body):
            raise QuotaAbortError(
                f"ElevenLabs request rejected (HTTP {exc.code}): {_extract_error_detail(safe_body)}",
                status=exc.code,
                code=_extract_error_code(safe_body),
            ) from None
        raise ApiError(
            f"HTTP {exc.code}: {_extract_error_detail(safe_body)}",
            status=exc.code,
            body=safe_body,
        ) from None


def _looks_like_quota_error(body: str) -> bool:
    low = (body or "").lower()
    return any(tok in low for tok in ("quota_exceeded", "insufficient_credits", "character_limit"))


def _extract_error_code(body: str) -> str:
    try:
        parsed = json.loads(body)
        detail = parsed.get("detail")
        if isinstance(detail, dict):
            return str(detail.get("status") or detail.get("code") or "")
    except Exception:
        pass
    return ""


def _extract_error_detail(body: str) -> str:
    try:
        parsed = json.loads(body)
        detail = parsed.get("detail")
        if isinstance(detail, dict):
            msg = str(detail.get("message") or detail.get("status") or "")
            return msg[:240]
        if isinstance(detail, str):
            return detail[:240]
    except Exception:
        pass
    return (body or "").strip().replace("\n", " ")[:200]


def fetch_subscription(api_key: str, opener=urllib.request.urlopen) -> dict:
    data = http_json(f"{API_BASE}/v1/user/subscription", api_key, opener=opener)
    used = int(data.get("character_count") or 0)
    limit = int(data.get("character_limit") or 0)
    remaining = max(0, limit - used)
    return {
        "tier": str(data.get("tier") or "unknown"),
        "status": str(data.get("status") or "unknown"),
        "character_count": used,
        "character_limit": limit,
        "remaining": remaining,
    }


def fetch_voices(api_key: str, opener=urllib.request.urlopen) -> list[dict]:
    data = http_json(f"{API_BASE}/v1/voices", api_key, opener=opener)
    voices = data.get("voices")
    if not isinstance(voices, list):
        return []
    return voices


def build_tts_payload(
    text: str,
    model_id: str,
    role: str,
    include_language_code: bool,
) -> dict:
    payload: dict = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.52 if role == "child" else 0.58,
            "similarity_boost": 0.78,
        },
    }
    if include_language_code and model_id not in ("eleven_english_v1", "eleven_flash_v2"):
        payload["language_code"] = "es"
    # Never send speed to eleven_v4 / eleven_v4_turbo (and generate 1.0x only).
    assert "speed" not in payload or model_id not in MODELS_NO_SPEED
    return payload


def synthesize_clip(
    *,
    api_key: str,
    voice_id: str,
    text: str,
    role: str,
    model_id: str,
    output_format: str,
    include_language_code: bool,
    max_retries: int = 4,
    sleep_fn=time.sleep,
    opener=urllib.request.urlopen,
    min_mp3_bytes: int = 1001,
) -> tuple[bytes, dict, bool]:
    """Synthesize one clip with 429 backoff, quota abort, and language_code fallback.

    Returns (mp3_bytes, meta_dict, used_language_code).
    """
    query = urllib.parse.urlencode({"output_format": output_format})
    url = f"{API_BASE}/v1/text-to-speech/{urllib.parse.quote(voice_id)}?{query}"
    use_lang = include_language_code
    attempt = 0
    tried_without_lang = False

    while True:
        payload = build_tts_payload(text, model_id, role, include_language_code=use_lang)
        req = urllib.request.Request(
            url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            method="POST",
            headers={
                "xi-api-key": api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
        )
        try:
            with opener(req, timeout=60) as resp:
                audio = resp.read()
                headers = resp.headers or {}
                request_id = headers.get("request-id") or headers.get("x-request-id") or ""
                cost_hdr = headers.get("character-cost")
                try:
                    char_cost = int(cost_hdr) if cost_hdr is not None else len(text)
                except ValueError:
                    char_cost = len(text)
            if not is_valid_mp3(audio, min_bytes=min_mp3_bytes):
                raise ApiError(
                    f"Invalid MP3 payload received ({len(audio)} bytes; expected valid MP3 > {min_mp3_bytes - 1} bytes)"
                )
            return audio, {"requestId": str(request_id), "characterCost": char_cost}, use_lang
        except urllib.error.HTTPError as exc:
            raw_body = ""
            try:
                raw_body = exc.read().decode("utf-8", errors="replace")
            except Exception:
                pass
            safe_body = redact_secret(raw_body, api_key)
            detail = _extract_error_detail(safe_body)

            if exc.code in (401, 402) or _looks_like_quota_error(safe_body):
                raise QuotaAbortError(
                    f"ElevenLabs abort (HTTP {exc.code}): {detail}",
                    status=exc.code,
                    code=_extract_error_code(safe_body),
                ) from None

            if (
                exc.code in (400, 422)
                and use_lang
                and not tried_without_lang
                and "language_code" in safe_body.lower()
            ):
                use_lang = False
                tried_without_lang = True
                continue

            if exc.code == 429 and attempt < max_retries:
                retry_after = 0.0
                if exc.headers:
                    ra = exc.headers.get("Retry-After")
                    if ra:
                        try:
                            retry_after = min(30.0, max(0.5, float(ra)))
                        except ValueError:
                            retry_after = 0.0
                delay = retry_after if retry_after > 0 else float(2 ** (attempt + 1))
                attempt += 1
                sleep_fn(delay)
                continue

            if 500 <= exc.code < 600 and attempt < min(max_retries, 3):
                delay = float(2 ** attempt)
                attempt += 1
                sleep_fn(delay)
                continue

            raise ApiError(f"HTTP {exc.code}: {detail}", status=exc.code, body=safe_body) from None
        except urllib.error.URLError as exc:
            if attempt < min(max_retries, 3):
                delay = float(2 ** attempt)
                attempt += 1
                sleep_fn(delay)
                continue
            safe_reason = redact_secret(str(exc.reason), api_key)
            raise ApiError(f"Network error: {safe_reason}") from None


def detect_ffmpeg_audio_filters(ffmpeg_bin: str | None = None) -> dict:
    """Detect whether ffmpeg exists AND supports atempo/loudnorm audio filters."""
    path = ffmpeg_bin or shutil.which("ffmpeg")
    if not path:
        return {"available": False, "path": None, "atempo": False, "loudnorm": False}
    try:
        proc = subprocess.run(
            [path, "-hide_banner", "-filters"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    except Exception:
        return {"available": False, "path": path, "atempo": False, "loudnorm": False}
    has_atempo = bool(re.search(r"\batempo\b", output))
    has_loudnorm = bool(re.search(r"\bloudnorm\b", output))
    return {
        "available": True,
        "path": path,
        "atempo": has_atempo,
        "loudnorm": has_loudnorm,
    }


def make_slow_clip(src_mp3: Path, dst_mp3: Path, ffmpeg_info: dict) -> bool:
    """Generate a 0.75x pitch-preserved MP3 only when ffmpeg supports atempo."""
    if not ffmpeg_info.get("atempo"):
        return False
    return _filter_mp3(src_mp3, dst_mp3, ffmpeg_info, "atempo=0.75")


def normalize_clip(mp3: Path, ffmpeg_info: dict) -> bool:
    """Even out the loudness of one MP3 in place; the original is kept if ffmpeg fails."""
    if not ffmpeg_info.get("loudnorm"):
        return False
    return _filter_mp3(mp3, mp3, ffmpeg_info, "loudnorm=I=-16:TP=-1.5:LRA=11")


def _filter_mp3(src_mp3: Path, dst_mp3: Path, ffmpeg_info: dict, audio_filter: str) -> bool:
    if not ffmpeg_info.get("path"):
        return False
    fd, tmp_name = tempfile.mkstemp(dir=str(dst_mp3.parent), prefix=f".{dst_mp3.stem}.", suffix=".tmp.mp3")
    os.close(fd)
    try:
        proc = subprocess.run(
            [
                ffmpeg_info["path"],
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(src_mp3),
                "-filter:a",
                audio_filter,
                "-ar",
                "44100",
                "-codec:a",
                "libmp3lame",
                "-b:a",
                "64k",
                tmp_name,
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if proc.returncode != 0:
            os.unlink(tmp_name)
            return False
        data = Path(tmp_name).read_bytes()
        if not is_valid_mp3(data, min_bytes=500):
            os.unlink(tmp_name)
            return False
        os.replace(tmp_name, dst_mp3)
        return True
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        return False


def filter_clips(
    clips: list[dict],
    *,
    only: str | None = None,
    priority_only: bool = False,
) -> list[dict]:
    indexed = list(enumerate(clips))
    indexed.sort(key=lambda pair: priority_sort_key(pair[1], pair[0]))
    ordered = [c for _, c in indexed]

    if only:
        wanted = {tok.strip() for tok in only.split(",") if tok.strip()}
        ordered = [c for c in ordered if c["id"] in wanted]
        missing = sorted(wanted - {c["id"] for c in ordered})
        if missing:
            raise ValueError(f"Unknown clip id(s) in --only: {', '.join(missing)}")
    elif priority_only:
        ordered = [c for c in ordered if c["unitId"] in CORE_PRIORITY_UNITS]
    return ordered


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate Castilian (es-ES) MP3 clips via ElevenLabs with SHA-256 caching."
    )
    parser.add_argument("--root", default=".", help="Project root directory (default: .)")
    parser.add_argument("--dry-run", action="store_true", help="Plan clips and character cost without TTS calls")
    parser.add_argument("--check-only", action="store_true", help="Only run subscription and voice preflight")
    parser.add_argument("--only", default=None, help="Comma-separated clip IDs to generate")
    parser.add_argument("--priority-only", action="store_true", help="Only generate core units (c1, a1, sound)")
    parser.add_argument("--max-chars", type=int, default=None, help="Stop before exceeding this character budget")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"ElevenLabs model ID (default: {DEFAULT_MODEL})")
    parser.add_argument(
        "--output-format",
        default=DEFAULT_OUTPUT_FORMAT,
        help=f"ElevenLabs output format (default: {DEFAULT_OUTPUT_FORMAT})",
    )
    parser.add_argument("--voice-adult", default=None, help="Explicit ElevenLabs voice_id for adult role")
    parser.add_argument("--voice-child", default=None, help="Explicit ElevenLabs voice_id for child role")
    parser.add_argument("--voice-barista", default=None, help="Explicit ElevenLabs voice_id for barista role")
    parser.add_argument("--force", action="store_true", help="Regenerate cached clips even if SHA-256 matches")
    parser.add_argument("--env-file", default=None, help="Optional .env file path (values are never logged)")
    parser.add_argument("--generate-slow", action="store_true", help="Create *_slow.mp3 clips if ffmpeg supports atempo")
    parser.add_argument("--normalize", action="store_true", help="Even out the loudness of newly generated clips if ffmpeg supports loudnorm")
    parser.add_argument("--delay", type=float, default=0.05, help="Pause between API requests in seconds")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None, *, opener=urllib.request.urlopen, sleep_fn=time.sleep) -> int:
    args = parse_args(argv)
    root = Path(args.root).resolve()
    audio_dir = root / "audio"
    manifest_path = audio_dir / "manifest.json"

    try:
        locale, all_clips = extract_curriculum_clips(root)
        selected_clips = filter_clips(all_clips, only=args.only, priority_only=args.priority_only)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    total_chars = sum(len(c["text"]) for c in selected_clips)
    manifest = load_manifest(manifest_path, locale=locale, output_format=args.output_format)
    ffmpeg_info = detect_ffmpeg_audio_filters()

    print(
        f"Curriculum loaded: {len(all_clips)} total clips ({locale}); "
        f"{len(selected_clips)} selected ({total_chars} chars); model={args.model}; format={args.output_format}"
    )
    if args.generate_slow and not ffmpeg_info["atempo"]:
        print("Notice: ffmpeg with atempo filter not available; skipping *_slow.mp3 generation (browser uses 0.75x pitch-preserved playback).")
    if args.normalize and not ffmpeg_info["loudnorm"]:
        print("Notice: ffmpeg with loudnorm filter not available; skipping loudness normalization.")

    api_key = None
    try:
        api_key = load_api_key(args.env_file)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.dry_run and not api_key:
        by_voice: dict[str, int] = {}
        for c in selected_clips:
            by_voice[c["voice"]] = by_voice.get(c["voice"], 0) + 1
        print(f"Dry run (no ELEVENLABS_API_KEY set): voices needed={by_voice}")
        print(f"Estimated characters (all selected): {total_chars}")
        if args.max_chars is not None:
            budget = 0
            count = 0
            for c in selected_clips:
                if budget + len(c["text"]) > args.max_chars:
                    break
                budget += len(c["text"])
                count += 1
            print(f"Within --max-chars {args.max_chars}: {count} clips ({budget} chars)")
        return 0

    if not api_key:
        print("ERROR: ELEVENLABS_API_KEY is not set in environment.", file=sys.stderr)
        return 1

    # Live preflight: subscription quota + dynamic voice ranking.
    try:
        sub = fetch_subscription(api_key, opener=opener)
        print(
            f"Subscription preflight: tier={sub['tier']} status={sub['status']} "
            f"used={sub['character_count']} limit={sub['character_limit']} remaining={sub['remaining']}"
        )
        voices = fetch_voices(api_key, opener=opener)
        print(f"Voices fetched: {len(voices)}")
        chosen_voices, voice_warnings = select_voices(
            voices,
            model_id=args.model,
            overrides={
                "adult": args.voice_adult,
                "child": args.voice_child,
                "barista": args.voice_barista,
            },
        )
        for role, info in chosen_voices.items():
            labels = info.get("labels") or {}
            print(
                f"  Voice[{role}]: {info['name']} ({info['voiceId']}) "
                f"tier={info['tier']} accent={labels.get('accent', '')} age={labels.get('age', '')}"
            )
        for w in voice_warnings:
            print(f"  WARN: {w}")
    except QuotaAbortError as exc:
        print(f"ABORT: {redact_secret(str(exc), api_key)}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"ERROR during preflight: {redact_secret(str(exc), api_key)}", file=sys.stderr)
        return 1

    if args.check_only:
        return 0

    # Plan cache hits vs clips requiring synthesis.
    to_generate: list[dict] = []
    cached_count = 0
    for item in selected_clips:
        role = item["voice"]
        voice_id = chosen_voices[role]["voiceId"]
        h = clip_cache_hash(args.model, args.output_format, voice_id, item["text"])
        existing = manifest["clips"].get(item["id"])
        mp3_path = audio_dir / f"{item['id']}.mp3"
        if (
            not args.force
            and isinstance(existing, dict)
            and existing.get("hash") == h
            and mp3_path.is_file()
            and mp3_path.stat().st_size > 1000
        ):
            cached_count += 1
            continue
        to_generate.append({**item, "voiceId": voice_id, "hash": h})

    planned_chars = sum(len(x["text"]) for x in to_generate)
    print(f"Cache hits: {cached_count}; to generate: {len(to_generate)} ({planned_chars} chars)")

    if args.dry_run:
        if args.max_chars is not None:
            budget = 0
            count = 0
            for x in to_generate:
                if budget + len(x["text"]) > args.max_chars:
                    break
                budget += len(x["text"])
                count += 1
            print(f"Dry run with --max-chars {args.max_chars}: would generate {count} clips ({budget} chars)")
        else:
            print(f"Dry run complete: would generate {len(to_generate)} clips ({planned_chars} chars); remaining quota={sub['remaining']}")
        return 0

    audio_dir.mkdir(parents=True, exist_ok=True)
    manifest["version"] = 1
    manifest["locale"] = locale
    manifest["modelId"] = args.model
    manifest["outputFormat"] = args.output_format
    manifest["voices"] = {
        role: {
            "voiceId": info["voiceId"],
            "name": info["name"],
            "tier": info["tier"],
        }
        for role, info in chosen_voices.items()
    }

    include_lang = args.model in MODELS_WITH_LANGUAGE_CODE
    generated = 0
    chars_spent = 0
    total_cost_header = 0
    aborted = False

    for idx, item in enumerate(to_generate):
        char_len = len(item["text"])
        if args.max_chars is not None and (chars_spent + char_len) > args.max_chars:
            print(
                f"Reached --max-chars limit ({args.max_chars}); stopping cleanly after {generated} new clips ({chars_spent} chars)."
            )
            break

        try:
            mp3_bytes, meta, include_lang = synthesize_clip(
                api_key=api_key,
                voice_id=item["voiceId"],
                text=item["text"],
                role=item["voice"],
                model_id=args.model,
                output_format=args.output_format,
                include_language_code=include_lang,
                sleep_fn=sleep_fn,
                opener=opener,
            )
        except QuotaAbortError as exc:
            print(
                f"ABORT on clip {item['id']}: {redact_secret(str(exc), api_key)}. Preserving {generated} new clips & manifest.",
                file=sys.stderr,
            )
            aborted = True
            break
        except ApiError as exc:
            print(
                f"ERROR on clip {item['id']}: {redact_secret(str(exc), api_key)}. Preserving manifest and stopping.",
                file=sys.stderr,
            )
            aborted = True
            break

        rel_url = f"audio/{item['id']}.mp3"
        out_path = root / rel_url
        atomic_write_bytes(out_path, mp3_bytes)
        if args.normalize and ffmpeg_info["loudnorm"] and not normalize_clip(out_path, ffmpeg_info):
            print(f"  WARN: could not normalize {item['id']}; keeping the original loudness.")

        entry = {
            "hash": item["hash"],
            "text": item["text"],
            "voice": item["voice"],
            "audioUrl": rel_url,
            "bytes": out_path.stat().st_size,
            "characterCost": meta["characterCost"],
            "requestId": meta["requestId"],
        }
        if args.generate_slow and ffmpeg_info["atempo"]:
            slow_rel = f"audio/{item['id']}_slow.mp3"
            if make_slow_clip(out_path, root / slow_rel, ffmpeg_info):
                entry["slowUrl"] = slow_rel

        manifest["clips"][item["id"]] = entry
        manifest["generatedAt"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        manifest["totalCharacterCost"] = sum(
            int(v.get("characterCost") or 0) for v in manifest["clips"].values()
        )
        atomic_write_json(manifest_path, manifest)

        generated += 1
        chars_spent += char_len
        total_cost_header += meta["characterCost"]

        if (generated % 25 == 0) or generated == len(to_generate):
            print(f"  Progress: {generated}/{len(to_generate)} generated ({chars_spent} chars)")
        if args.delay > 0 and idx + 1 < len(to_generate):
            sleep_fn(args.delay)

    if generated == 0 and not manifest_path.is_file():
        atomic_write_json(manifest_path, manifest)

    print(
        f"Done: generated={generated}, cached={cached_count}, total_in_manifest={len(manifest['clips'])}, "
        f"chars_this_run={chars_spent}, cost_this_run={total_cost_header}"
    )
    return 2 if aborted else 0


if __name__ == "__main__":
    raise SystemExit(main())
