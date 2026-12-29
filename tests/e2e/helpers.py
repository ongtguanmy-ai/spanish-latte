"""Opaque-box Playwright helpers, spies, fault injectors, validators, and TestEnv."""

from __future__ import annotations

import base64
import contextlib
import json
import re
import unicodedata
import urllib.parse
from dataclasses import dataclass, field
from typing import Any, Iterator

from playwright.sync_api import Browser, BrowserContext, Locator, Page, Route, expect

from tests.e2e.selectors import (
    BACKUP_PREFIX,
    CHECK_LINK_CSS,
    RE_ADULT_DOOR,
    RE_CHECK_LINK,
    RE_CHILD,
    RE_PLAY,
    RE_SHAMING,
    STORAGE_KEYS,
)
from tests.e2e.server import StaticAppServer

# Valid 1x1 opaque warm cream PNG (#FAF3E8), embedded directly for zero external fixtures.
_TINY_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8"
    "9PnbfwAI+APpL9N2swAAAABJRU5ErkJggg=="
)
TINY_PNG_BYTES: bytes = base64.b64decode(_TINY_PNG_B64)
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

# Standard viewport presets
VIEWPORT_DESKTOP = {"width": 1280, "height": 800}
VIEWPORT_MOBILE = {"width": 390, "height": 844}
VIEWPORT_TABLET = {"width": 768, "height": 1024}
VIEWPORT_LANDSCAPE = {"width": 844, "height": 390}
VIEWPORT_NARROW = {"width": 320, "height": 568}

# Layer 1: Forbidden reward/gamification keys in localStorage JSON (exact & split snake/camel tokens)
_FORBIDDEN_STORAGE_KEYS = frozenset({
    "coin", "coins", "gem", "gems", "star", "stars", "currency", "purse", "wallet",
    "spent", "streak", "dailystreak", "streakcount", "lastday", "heart", "hearts",
    "life", "lives", "energy", "xp", "point", "points", "score", "highscore",
    "shop", "wardrobe", "store", "inventory", "sticker", "stickers", "chart",
    "bench", "trophy", "trophies", "badge", "badges", "leaderboard", "rank",
    "loot", "wheel", "spin", "confetti", "login", "account", "token",
    "reward", "rewards", "ticket", "tickets", "achievement", "achievements",
})
_FORBIDDEN_COMPOUND_KEYS = frozenset({
    "dailystreak", "streakcount", "lastday", "highscore", "dailygoal", "daystreak",
})
_FORBIDDEN_TOKEN_BIGRAMS = frozenset({
    ("last", "day"),
    ("daily", "streak"),
    ("daily", "goal"),
    ("high", "score"),
    ("streak", "count"),
    ("day", "streak"),
})
_EXPLICIT_REWARD_CARD_TOKENS = frozenset({
    "coin", "coins", "gem", "gems", "star", "stars", "point", "points", "score",
    "currency", "purse", "wallet",
    "streak", "dailystreak", "streakcount", "heart", "hearts", "life", "lives",
    "energy", "xp", "highscore", "shop", "wardrobe", "sticker", "stickers",
    "trophy", "trophies", "badge", "badges", "leaderboard", "loot", "wheel",
    "confetti", "login", "account", "token", "reward", "rewards", "ticket",
    "tickets", "achievement", "achievements",
})
_CARD_ID_RE = re.compile(r"^[cap][a-z0-9]*_([a-z0-9_]+)$", re.I)
_RESOURCE_CONSOLE_RE = re.compile(
    r"Failed to load resource|the server responded with a status of|net::ERR_",
    re.I,
)
_RE_RAW_STORAGE_REWARD = re.compile(
    r"(?:(?:^|[^a-zA-Z])(?:coins?|gems?|xp|streak|hearts?|lives|energy|rewards?|stars?|points?)\s*[:=]\s*\d+(?![a-zA-Z])|"
    r"(?:^|[^a-zA-Z0-9])\d+\s*(?:coins?|gems?|xp|stars?|hearts?|lives|points?)(?![a-zA-Z]))",
    re.I,
)

# Layer 2 & 3: Anti-reward-bloat UI patterns (context-aware, avoiding Spanish vocab false positives)
_RE_CHROME_COUNTER = re.compile(
    r"(?:\b\d+\s*(?:coins?|gems?|stars?|xp|pts|points?|hearts?|lives|energy|tickets?|stickers?|rewards?)\b|"
    r"\b(?:coins?|gems?|stars?|xp|pts|points?|hearts?|lives|energy|tickets?|stickers?|rewards?)(?:[\s:=#(\[-]*[:=#(\[-][\s:=#(\[-]*|\s+)\d+(?!\s*(?:of|/)\s*\d+)\b|"
    r"\blevel\s+\d+\b)",
    re.I,
)
_RE_CHROME_UNAMBIGUOUS_EN = re.compile(
    r"(?:\b\d+\s*(?:coins?|gems?|stars?|xp|pts|points?|hearts?|lives|energy|tickets?|stickers?|rewards?)\b|"
    r"\b(?:coins?|gems?|stars?|xp|pts|points?|hearts?|lives|energy|tickets?|stickers?|rewards?)(?:[\s:=#(\[-]*[:=#(\[-][\s:=#(\[-]*|\s+)\d+(?!\s*(?:of|/)\s*\d+)\b|"
    r"\b\d+\s*[★⭐]|[★⭐]\s*\d+|[★⭐]{2,}|"
    r"\blevel\s+\d+\b|"
    r"\b\d+\s*-?\s*day\s+streak\b|\bstreak\b|\bdaily\s+goal\b|\bshop\b|\bwardrobe\b|"
    r"\bloot\s+wheel\b|\bspin\s+to\s+win\b|\bsticker\s+chart\b|\btoy\s+bench\b|"
    r"\bachievements?\b|\bleaderboards?\b|\brankings?\b|\bhigh\s+scores?\b|"
    r"\btroph(?:y|ies)\b|\bhearts\b|\bbuy\s+now\b|"
    r"\bsign[- ]?in\b|\blog[- ]?in\b|\bsign[- ]?up\b|\bcreate\s+an?\s+account\b|"
    r"\bcollect\s+coins?\b|\bclaim\s+rewards?\b|\bunlock\s+rewards?\b|"
    r"\bout\s+of\s+energy\b|\benergy\s+refill\b)",
    re.I,
)
_RE_STREAK = re.compile(
    r"(?:\b\d+\s*-?\s*day\s+streak\b|\bday\s+streak\b|\bstreak\b|"
    r"\blost\s+your\s+streak\b|\bkeep\s+your\s+streak\b|\bdaily\s+goal\b|"
    r"\bmissed\s+a\s+day\b)",
    re.I,
)
_RE_FORBIDDEN_CHROME = re.compile(
    r"\b(?:shop|wardrobe|store|buy\s+now|sticker\s+chart|toy\s+bench|"
    r"loot\s+wheel|spin\s+to\s+win|trophy\s+case|troph(?:y|ies)|achievements?|"
    r"leaderboards?|rankings?|high\s+scores?|daily\s+goal|hearts|"
    r"sign[- ]?in|log[- ]?in|sign[- ]?up|create\s+an?\s+account|"
    r"collect\s+coins?|claim\s+rewards?|unlock\s+rewards?|"
    r"out\s+of\s+energy|energy\s+refill)\b",
    re.I,
)
_RE_PROSE_STAR_CURRENCY = re.compile(
    r"(?:\b\d+\s*/\s*\d+\s*stars?\b|\bearn(?:ed)?\s+\d*\s*stars?\b|"
    r"\b\d+\s*stars?\b|\b\d+\s*[★⭐]|[★⭐]\s*\d+|[★⭐]{2,})",
    re.I,
)
_NEG_AUTH_NOUN = r"(?:login|log[- ]?in|account|sign[- ]?in|sign[- ]?up|logging\s+in)"
_RE_NEGATIVE_LOGIN_PHRASE = re.compile(
    rf"\b(?:no|without|zero)\s+(?:a\s+|any\s+)?{_NEG_AUTH_NOUN}"
    rf"(?:\s*(?:,|/|or|and)\s*(?:a\s+|any\s+)?{_NEG_AUTH_NOUN})*"
    r"(?:\s+(?:required|needed|necessary|walls?))?\b",
    re.I,
)
# Exempt everyday curriculum prose such as js/words.js:317 ("pay in a shop") and "coffee shop"
# in L3 prose only (never in L2 buttons/nav/chrome or gamified phrases like "reward shop").
_RE_BENIGN_SHOP_PHRASE = re.compile(
    r"\b(?:pay(?:ing)?\s+in\s+a\s+shop|(?:in|at|to)\s+a\s+(?:coffee\s+)?shop|coffee\s+shop)\b",
    re.I,
)
_RE_STREAK_GUILT = re.compile(
    r"\b(?:streak|lost\s+your\s+streak|missed\s+a\s+day|out\s+of\s+hearts|"
    r"out\s+of\s+lives|out\s+of\s+energy|try\s+again\s+tomorrow|come\s+back\s+tomorrow)\b",
    re.I,
)


def strip_syllable_dots(text: str) -> str:
    """Remove middle-dot syllable separators ('·' / U+00B7) for plain word matching."""
    return (text or "").replace("\u00b7", "")


def _split_key_tokens(key_str: str) -> list[str]:
    """Split camelCase, snake_case, kebab-case, dotted, and letter/digit key boundaries into lowercase tokens."""
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", key_str)
    spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", spaced)
    spaced = re.sub(r"([a-zA-Z])(\d)", r"\1_\2", spaced)
    spaced = re.sub(r"(\d)([a-zA-Z])", r"\1_\2", spaced)
    return [tok for tok in re.split(r"[^a-zA-Z0-9]+", spaced.lower()) if tok]


def url_for(base_url: str, rel_path: str = "") -> str:
    """Resolve a relative path or hash route safely under base_url (subpath-aware)."""
    base = base_url if base_url.endswith("/") else base_url + "/"
    if not rel_path or rel_path == "./":
        return base
    if rel_path.startswith("#"):
        return base + rel_path
    return urllib.parse.urljoin(base, rel_path.lstrip("/"))


def is_nfc(text: str) -> bool:
    """Return True iff text is strictly UTF-8 NFC normalized."""
    return unicodedata.is_normalized("NFC", text)


def encode_latte1(child: dict[str, Any], adult: dict[str, Any], prefs: dict[str, Any]) -> str:
    """Encode child/adult/prefs payload into a LATTE1. base64 string.

    Intentionally preserves raw UTF-8 bytes without auto-normalizing to NFC so
    tests can explicitly verify NFD input preservation or rejection behavior.
    """
    payload = {"v": 1, "child": child, "adult": adult, "prefs": prefs}
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return BACKUP_PREFIX + base64.b64encode(raw).decode("ascii")


def _reject_json_constant(val: str) -> Any:
    raise ValueError(f"Decoded LATTE1 payload contains non-standard JSON constant {val!r}")


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError(f"Decoded LATTE1 payload contains duplicate JSON key {key!r}")
        obj[key] = val
    return obj


def decode_latte1(code: str) -> dict[str, Any]:
    """Strictly decode a LATTE1. base64/base64url backup string and validate its v=1 schema."""
    if not isinstance(code, str) or not code.startswith(BACKUP_PREFIX):
        raise ValueError(f"Backup code must start with {BACKUP_PREFIX!r}")
    b64 = code[len(BACKUP_PREFIX):]
    if not b64:
        raise ValueError("Backup code body is empty")
    if any(ch.isspace() for ch in b64):
        raise ValueError("Backup code body must not contain whitespace")
    if not re.fullmatch(r"[A-Za-z0-9+/=_-]+", b64):
        raise ValueError("Backup code contains invalid base64 characters")
    if "=" in b64 and not re.fullmatch(r"[A-Za-z0-9+/_-]+={1,2}", b64):
        raise ValueError("Backup code has malformed base64 padding")
    has_std = bool(re.search(r"[+/]", b64))
    has_url = bool(re.search(r"[-_]", b64))
    if has_std and has_url:
        raise ValueError("Backup code mixes standard (+/) and URL-safe (-_) base64 alphabets")
    norm = b64.replace("-", "+").replace("_", "/")
    if len(norm) % 4 == 1:
        raise ValueError("Backup code has invalid base64 length")
    if "=" not in norm:
        norm += "=" * ((-len(norm)) % 4)
    raw = base64.b64decode(norm, validate=True)
    # Canonical re-encode rejects non-zero unused trailing padding bits.
    if base64.b64encode(raw).decode("ascii") != norm:
        raise ValueError("Backup code has non-canonical base64 padding bits")
    data = json.loads(
        raw.decode("utf-8"),
        parse_constant=_reject_json_constant,
        object_pairs_hook=_reject_duplicate_json_keys,
    )
    if not isinstance(data, dict):
        raise ValueError("Decoded LATTE1 payload must be a JSON object")
    ver = data.get("v")
    if type(ver) is not int or ver != 1:
        raise ValueError(f"Decoded LATTE1 payload must have integer v == 1, got {ver!r}")
    for key in ("child", "adult", "prefs"):
        if key not in data or not isinstance(data[key], dict):
            raise ValueError(f"Decoded LATTE1 payload missing dict field {key!r}")
    return data


def _clean_allow_substr(substr: str, context: str, *, required: bool = False) -> str:
    if not isinstance(substr, str):
        raise ValueError(f"{context} substr must be a string")
    cleaned = substr.strip()
    if required and not cleaned:
        raise ValueError(f"{context} requires a non-empty, non-whitespace substr")
    if substr and not cleaned:
        raise ValueError(f"{context} substr must not be whitespace-only")
    return cleaned


def _allow_matches(
    rule: dict[str, Any],
    *,
    kind: str,
    text: str,
    url: str = "",
    status: int | None = None,
) -> bool:
    if rule["kind"] != kind:
        return False
    if kind == "status" and rule["status"] is not None and rule["status"] != status:
        return False
    substr = rule["substr"].strip()
    if kind == "console" and rule.get("resource_only"):
        if not substr:
            return False
        if not _RESOURCE_CONSOLE_RE.search(text):
            return False
        if not url:
            return False
        return substr in url
    if substr:
        haystack = f"{text} {url}".strip() if url else text
        if substr not in haystack:
            return False
    return True


_BENIGN_ABORT_RE = re.compile(r"\.(?:mp3|png|webp|svg|ico|woff2?|css|js|json)$", re.I)

# Served in place of audio/manifest.json unless a test asks for recorded_audio=True, so tests that
# read window.__speechLog exercise the Web Speech fallback whatever recordings the repo ships.
EMPTY_AUDIO_MANIFEST = '{"version":1,"locale":"es-ES","clips":{}}'


@dataclass
class ConsoleTracker:
    """Captures pageerror, console.error, requestfailed, HTTP >= 400, and subpath leaks."""

    server: StaticAppServer | None = None
    leak_cursor: int = 0
    _events: list[dict[str, Any]] = field(default_factory=list)
    _allows: list[dict[str, Any]] = field(default_factory=list)
    _attached_ids: set[int] = field(default_factory=set)

    def __post_init__(self) -> None:
        if self.server is not None and self.leak_cursor == 0:
            self.leak_cursor = self.server.leak_count()

    def attach(self, page: Page) -> None:
        pid = id(page)
        if pid in self._attached_ids:
            return
        self._attached_ids.add(pid)

        def on_pageerror(err: Any) -> None:
            msg = str(err)
            if self._is_allowed(kind="pageerror", text=msg):
                return
            self._events.append({"kind": "pageerror", "message": msg})

        def on_console(msg: Any) -> None:
            if msg.type != "error":
                return
            txt = msg.text
            loc = msg.location or {}
            loc_url = loc.get("url", "") if isinstance(loc, dict) else ""
            if self._is_allowed(kind="console", text=txt, url=loc_url):
                return
            self._events.append({"kind": "console", "message": txt, "url": loc_url})

        def on_request_failed(req: Any) -> None:
            failure = req.failure or "failed"
            url = req.url
            # A page change cancels in-flight icon/audio/picture downloads. That is normal browser
            # behaviour, not a fault; genuinely missing files still surface as HTTP >= 400.
            if "ERR_ABORTED" in failure and _BENIGN_ABORT_RE.search(urllib.parse.urlsplit(url).path):
                return
            combined = f"{url} :: {failure}"
            if self._is_allowed(kind="requestfailed", text=combined, url=url):
                return
            self._events.append({"kind": "requestfailed", "url": url, "message": failure})

        def on_response(resp: Any) -> None:
            status = resp.status
            if status < 400:
                return
            url = resp.url
            if self._is_allowed(kind="status", text=url, url=url, status=status):
                return
            self._events.append({"kind": "status", "status": status, "url": url})

        page.on("pageerror", on_pageerror)
        page.on("console", on_console)
        page.on("requestfailed", on_request_failed)
        page.on("response", on_response)

    def _is_allowed(
        self,
        *,
        kind: str,
        text: str,
        url: str = "",
        status: int | None = None,
    ) -> bool:
        return any(
            _allow_matches(r, kind=kind, text=text, url=url, status=status)
            for r in self._allows
        )

    def allow_status(self, status: int | None = None, substr: str = "") -> None:
        cleaned = _clean_allow_substr(substr, "allow_status", required=False)
        self._allows.append({"kind": "status", "status": status, "substr": cleaned, "resource_only": False})

    def allow_console(self, substr: str = "", *, resource_only: bool = False) -> None:
        cleaned = _clean_allow_substr(substr, "allow_console", required=resource_only)
        self._allows.append({"kind": "console", "status": None, "substr": cleaned, "resource_only": resource_only})

    def allow_request_failed(self, substr: str = "") -> None:
        cleaned = _clean_allow_substr(substr, "allow_request_failed", required=False)
        self._allows.append({"kind": "requestfailed", "status": None, "substr": cleaned, "resource_only": False})

    def allow_pageerror(self, substr: str = "") -> None:
        cleaned = _clean_allow_substr(substr, "allow_pageerror", required=False)
        self._allows.append({"kind": "pageerror", "status": None, "substr": cleaned, "resource_only": False})

    @contextlib.contextmanager
    def expect_fault(
        self,
        *,
        substr: str = "",
        status: int | None = None,
        console: bool = False,
        request_failed: bool = False,
        pageerror: bool = False,
    ) -> Iterator[None]:
        cleaned = _clean_allow_substr(
            substr,
            "expect_fault(status=... / request_failed=... / console=... / pageerror=...)",
            required=(status is not None or request_failed or console or pageerror),
        )
        added: list[dict[str, Any]] = []
        if status is not None:
            added.append({"kind": "status", "status": status, "substr": cleaned, "resource_only": False})
            # Allow only Chromium's matching resource-load console message, never arbitrary JS errors.
            added.append({"kind": "console", "status": None, "substr": cleaned, "resource_only": True})
        if console:
            added.append({"kind": "console", "status": None, "substr": cleaned, "resource_only": False})
        if request_failed:
            added.append({"kind": "requestfailed", "status": None, "substr": cleaned, "resource_only": False})
            added.append({"kind": "console", "status": None, "substr": cleaned, "resource_only": True})
        if pageerror:
            added.append({"kind": "pageerror", "status": None, "substr": cleaned, "resource_only": False})
        self._allows.extend(added)
        try:
            yield
        finally:
            for item in added:
                with contextlib.suppress(ValueError):
                    self._allows.remove(item)

    def blocked_leaks(self) -> list[tuple[str, str, int]]:
        if self.server is None:
            return []
        return self.server.snapshot_leaks(self.leak_cursor)

    def entries(self) -> list[dict[str, Any]]:
        return list(self._events)

    def format_issues(self) -> list[str]:
        issues: list[str] = []
        for ev in self._events:
            kind = ev["kind"]
            if kind == "status":
                issues.append(f"HTTP {ev['status']} on {ev['url']}")
            elif kind == "requestfailed":
                issues.append(f"Request failed on {ev['url']}: {ev['message']}")
            elif kind == "console":
                loc = f" ({ev['url']})" if ev.get("url") else ""
                issues.append(f"Console error: {ev['message']}{loc}")
            else:
                issues.append(f"Page error: {ev['message']}")
        leaks = self.blocked_leaks()
        if leaks:
            issues.append(f"Subpath leaks detected: {leaks}")
        return issues

    def assert_clean(self) -> None:
        issues = self.format_issues()
        if issues:
            raise AssertionError("Unexpected runtime/network issues:\n  - " + "\n  - ".join(issues))


class TestEnv:
    """Per-test execution context managing isolated BrowserContexts and ConsoleTracker."""

    def __init__(
        self,
        *,
        browser: Browser,
        base_url: str,
        subpath: str,
        timeout_ms: int,
        server: StaticAppServer | None = None,
        webroot: Any = None,
    ) -> None:
        self.browser = browser
        self.base_url = base_url if base_url.endswith("/") else base_url + "/"
        self.subpath = subpath
        self.timeout_ms = timeout_ms
        self.server = server
        self.webroot = webroot
        self.tracker = ConsoleTracker(server=server)
        self._contexts: list[BrowserContext] = []
        self._default_context: BrowserContext | None = None
        self._default_page: Page | None = None
        self._notes: list[str] = []

    def note(self, text: str) -> None:
        self._notes.append(text)

    @property
    def notes(self) -> list[str]:
        return list(self._notes)

    def url(self, rel_path: str = "") -> str:
        return url_for(self.base_url, rel_path)

    def new_context(
        self,
        *,
        viewport: dict[str, int] | None = None,
        has_touch: bool = False,
        is_mobile: bool = False,
        reduced_motion: str | None = None,
        service_workers: str = "allow",
        permissions: list[str] | None = None,
        locale: str = "en-GB",
        extra_init_scripts: list[str] | None = None,
        recorded_audio: bool = False,
    ) -> BrowserContext:
        kwargs: dict[str, Any] = {
            "viewport": viewport or VIEWPORT_DESKTOP,
            "locale": locale,
            "has_touch": has_touch,
            "is_mobile": is_mobile,
            "service_workers": service_workers,
        }
        if reduced_motion is not None:
            kwargs["reduced_motion"] = reduced_motion
        if permissions is not None:
            kwargs["permissions"] = permissions
        ctx = self.browser.new_context(**kwargs)
        ctx.set_default_timeout(self.timeout_ms)
        ctx.set_default_navigation_timeout(max(self.timeout_ms, 15000))
        if extra_init_scripts:
            for script in extra_init_scripts:
                ctx.add_init_script(script)
        if not recorded_audio:
            ctx.route(
                "**/audio/manifest.json",
                lambda route: route.fulfill(
                    status=200, content_type="application/json", body=EMPTY_AUDIO_MANIFEST
                ),
            )
        self._contexts.append(ctx)
        return ctx

    def open_page(
        self,
        *,
        context: BrowserContext | None = None,
        viewport: dict[str, int] | None = None,
        has_touch: bool = False,
        is_mobile: bool = False,
        reduced_motion: str | None = None,
        service_workers: str = "allow",
        permissions: list[str] | None = None,
        locale: str = "en-GB",
        extra_init_scripts: list[str] | None = None,
        recorded_audio: bool = False,
    ) -> tuple[BrowserContext, Page]:
        ctx = context or self.new_context(
            viewport=viewport,
            has_touch=has_touch,
            is_mobile=is_mobile,
            reduced_motion=reduced_motion,
            service_workers=service_workers,
            permissions=permissions,
            locale=locale,
            extra_init_scripts=extra_init_scripts,
            recorded_audio=recorded_audio,
        )
        pg = ctx.new_page()
        pg.set_default_timeout(self.timeout_ms)
        self.tracker.attach(pg)
        return ctx, pg

    @property
    def context(self) -> BrowserContext:
        if self._default_context is None:
            self._default_context = self.new_context()
        return self._default_context

    @property
    def page(self) -> Page:
        if self._default_page is None:
            _, self._default_page = self.open_page(context=self.context)
        return self._default_page

    def close_all(self) -> None:
        for ctx in reversed(self._contexts):
            with contextlib.suppress(Exception):
                ctx.close()
        self._contexts.clear()
        self._default_context = None
        self._default_page = None


# ---------------------------------------------------------------------------
# Route fault injectors (never call time.sleep inside sync route callbacks!)
# ---------------------------------------------------------------------------

def inject_status(
    target: BrowserContext | Page,
    glob_pattern: str,
    status: int = 404,
    body: str = "",
    content_type: str = "text/plain; charset=utf-8",
) -> None:
    def handler(route: Route) -> None:
        route.fulfill(status=status, body=body, content_type=content_type)

    target.route(glob_pattern, handler)


def inject_json(
    target: BrowserContext | Page,
    glob_pattern: str,
    payload: Any,
    status: int = 200,
) -> None:
    body = json.dumps(payload, ensure_ascii=False)

    def handler(route: Route) -> None:
        route.fulfill(
            status=status,
            body=body,
            content_type="application/json; charset=utf-8",
        )

    target.route(glob_pattern, handler)


def inject_corrupt_body(
    target: BrowserContext | Page,
    glob_pattern: str,
    raw_body: str = "{bad-json",
    content_type: str = "application/json; charset=utf-8",
) -> None:
    def handler(route: Route) -> None:
        route.fulfill(status=200, body=raw_body, content_type=content_type)

    target.route(glob_pattern, handler)


def inject_bytes(
    target: BrowserContext | Page,
    glob_pattern: str,
    data: bytes,
    content_type: str,
    status: int = 200,
) -> None:
    def handler(route: Route) -> None:
        route.fulfill(status=status, body=data, content_type=content_type)

    target.route(glob_pattern, handler)


def inject_abort(
    target: BrowserContext | Page,
    glob_pattern: str,
    error_code: str = "failed",
) -> None:
    def handler(route: Route) -> None:
        route.abort(error_code)

    target.route(glob_pattern, handler)


# ---------------------------------------------------------------------------
# Init-script spies (opaque-box browser API stubs)
# ---------------------------------------------------------------------------

def build_speech_spy_script(
    *,
    voices: list[dict[str, str]] | None = None,
    delayed_voices: list[dict[str, str]] | None = None,
    delay_ms: int = 250,
    hang_utterances: bool = False,
    fail_utterances: bool = False,
) -> str:
    """Return an init script providing a controllable window.speechSynthesis spy."""
    initial_voices = voices if voices is not None else [
        {"name": "English UK", "lang": "en-GB"},
        {"name": "Spanish MX", "lang": "es-MX"},
        {"name": "Spanish 419", "lang": "es-419"},
        {"name": "Spanish ES", "lang": "es-ES"},
    ]
    if delayed_voices is not None:
        initial_voices = []
    cfg = json.dumps({
        "initialVoices": initial_voices,
        "delayedVoices": delayed_voices,
        "delayMs": delay_ms,
        "hang": hang_utterances,
        "fail": fail_utterances,
    })
    return f"""
(() => {{
  const cfg = {cfg};
  let currentVoices = (cfg.initialVoices || []).map(v => ({{
    name: v.name,
    lang: v.lang,
    voiceURI: v.name,
    localService: true,
    default: false,
  }}));
  const listeners = new Set();
  const log = [];
  let cancelCount = 0;
  let speaking = false;

  window.__speechLog = log;
  window.__speechCancels = () => cancelCount;
  window.__setSpeechVoices = (list) => {{
    currentVoices = list.map(v => ({{
      name: v.name,
      lang: v.lang,
      voiceURI: v.name,
      localService: true,
      default: false,
    }}));
    window.__emitVoicesChanged();
  }};

  function FakeUtterance(text) {{
    this.text = String(text ?? "");
    this.lang = "";
    this.rate = 1;
    this.pitch = 1;
    this.volume = 1;
    this.voice = null;
    this.onstart = null;
    this.onend = null;
    this.onerror = null;
  }}

  const fakeSynth = {{
    paused: false,
    pending: false,
    get speaking() {{ return speaking; }},
    onvoiceschanged: null,
    getVoices() {{ return currentVoices.slice(); }},
    addEventListener(type, fn) {{
      if (type === "voiceschanged" && typeof fn === "function") listeners.add(fn);
    }},
    removeEventListener(type, fn) {{
      listeners.delete(fn);
    }},
    cancel() {{
      cancelCount += 1;
      speaking = false;
      for (const entry of log) {{
        if (!entry.ended) entry.canceled = true;
      }}
    }},
    pause() {{ this.paused = true; }},
    resume() {{ this.paused = false; }},
    speak(u) {{
      const entry = {{
        text: String(u?.text ?? ""),
        lang: String(u?.lang ?? ""),
        rate: Number(u?.rate ?? 1),
        pitch: Number(u?.pitch ?? 1),
        voiceName: u?.voice?.name ?? null,
        voiceLang: u?.voice?.lang ?? null,
        canceled: false,
        ended: false,
        ts: Date.now(),
      }};
      log.push(entry);
      speaking = true;
      if (typeof u?.onstart === "function") {{
        setTimeout(() => {{ try {{ u.onstart(new Event("start")); }} catch (_) {{}} }}, 0);
      }}
      if (cfg.hang) return;
      setTimeout(() => {{
        if (entry.canceled) return;
        entry.ended = true;
        speaking = false;
        if (cfg.fail) {{
          if (typeof u?.onerror === "function") {{
            try {{ u.onerror({{ error: "synthesis-failed", utterance: u }}); }} catch (_) {{}}
          }}
        }} else if (typeof u?.onend === "function") {{
          try {{ u.onend(new Event("end")); }} catch (_) {{}}
        }}
      }}, 25);
    }},
  }};

  window.__emitVoicesChanged = () => {{
    const ev = new Event("voiceschanged");
    if (typeof fakeSynth.onvoiceschanged === "function") {{
      try {{ fakeSynth.onvoiceschanged(ev); }} catch (_) {{}}
    }}
    for (const fn of Array.from(listeners)) {{
      try {{ fn(ev); }} catch (_) {{}}
    }}
  }};

  try {{
    Object.defineProperty(window, "SpeechSynthesisUtterance", {{
      value: FakeUtterance,
      configurable: true,
      writable: true,
    }});
    Object.defineProperty(window, "speechSynthesis", {{
      value: fakeSynth,
      configurable: true,
      writable: true,
    }});
  }} catch (_) {{}}

  if (cfg.delayedVoices) {{
    setTimeout(() => {{
      window.__setSpeechVoices(cfg.delayedVoices);
    }}, cfg.delayMs);
  }}
}})();
"""


def install_speech_spy(target: BrowserContext | Page, **kwargs: Any) -> None:
    target.add_init_script(build_speech_spy_script(**kwargs))


def install_missing_speech(target: BrowserContext | Page) -> None:
    target.add_init_script("""
(() => {
  try {
    Object.defineProperty(window, "speechSynthesis", {
      value: undefined,
      configurable: true,
      writable: true,
    });
  } catch (_) {}
})();
""")


def install_audio_context_spy(target: BrowserContext | Page, *, reject_resume: bool = False) -> None:
    reject_js = "true" if reject_resume else "false"
    target.add_init_script(f"""
(() => {{
  const spy = {{
    created: 0,
    resumed: 0,
    decoded: 0,
    buffersStarted: 0,
    playbackRates: [],
    oscillators: 0,
    errors: [],
  }};
  window.__audioSpy = spy;
  const OrigAC = window.AudioContext || window.webkitAudioContext;
  if (!OrigAC) return;
  class SpyAudioContext extends OrigAC {{
    constructor(...args) {{
      super(...args);
      spy.created += 1;
    }}
    resume() {{
      spy.resumed += 1;
      if ({reject_js}) {{
        const err = new DOMException("Audio autoplay blocked", "NotAllowedError");
        spy.errors.push(err.name);
        return Promise.reject(err);
      }}
      return super.resume();
    }}
    // A blocked context stays suspended; headless Chromium would otherwise report "running".
    get state() {{ return {reject_js} ? "suspended" : super.state; }}
    decodeAudioData(buf, ok, fail) {{
      spy.decoded += 1;
      return super.decodeAudioData(buf, ok, fail);
    }}
    createBufferSource() {{
      const node = super.createBufferSource();
      const origStart = node.start.bind(node);
      node.start = (...args) => {{
        spy.buffersStarted += 1;
        spy.playbackRates.push(node.playbackRate ? node.playbackRate.value : 1);
        return origStart(...args);
      }};
      return node;
    }}
    createOscillator() {{
      spy.oscillators += 1;
      return super.createOscillator();
    }}
  }}
  window.AudioContext = SpyAudioContext;
  if ("webkitAudioContext" in window) window.webkitAudioContext = SpyAudioContext;
}})();
""")


def install_media_recorder_spy(target: BrowserContext | Page, *, mode: str = "ok") -> None:
    """Stub MediaRecorder/getUserMedia for 'ok', 'deny', or 'missing' profiles."""
    if mode == "missing":
        target.add_init_script("""
(() => {
  window.__micSpy = { getUserMediaCalls: 0, started: 0, stopped: 0, mode: "missing" };
  try {
    Object.defineProperty(navigator, "mediaDevices", { value: undefined, configurable: true });
  } catch (_) {}
  try {
    Object.defineProperty(window, "MediaRecorder", { value: undefined, configurable: true });
  } catch (_) {}
})();
""")
        return

    deny_js = "true" if mode == "deny" else "false"
    target.add_init_script(f"""
(() => {{
  const spy = {{ getUserMediaCalls: 0, started: 0, stopped: 0, dataAvailable: 0, mode: {json.dumps(mode)} }};
  window.__micSpy = spy;

  const fakeStream = {{
    getTracks() {{ return [{{ stop() {{}}, kind: "audio" }}]; }},
    getAudioTracks() {{ return [{{ stop() {{}}, kind: "audio" }}]; }},
  }};

  const fakeDevices = {{
    getUserMedia(constraints) {{
      spy.getUserMediaCalls += 1;
      if ({deny_js}) {{
        return Promise.reject(new DOMException("Permission denied", "NotAllowedError"));
      }}
      return Promise.resolve(fakeStream);
    }},
  }};

  class FakeMediaRecorder {{
    static isTypeSupported() {{ return true; }}
    constructor(stream, opts) {{
      this.stream = stream;
      this.mimeType = (opts && opts.mimeType) || "audio/webm";
      this.state = "inactive";
      this.ondataavailable = null;
      this.onstop = null;
      this.onerror = null;
      this._listeners = {{}};
    }}
    addEventListener(type, fn) {{
      (this._listeners[type] ||= []).push(fn);
    }}
    removeEventListener(type, fn) {{
      this._listeners[type] = (this._listeners[type] || []).filter(f => f !== fn);
    }}
    _emit(type, ev) {{
      const prop = this["on" + type];
      if (typeof prop === "function") prop(ev);
      for (const fn of (this._listeners[type] || []).slice()) fn(ev);
    }}
    start() {{
      this.state = "recording";
      spy.started += 1;
    }}
    stop() {{
      if (this.state === "inactive") return;
      this.state = "inactive";
      spy.stopped += 1;
      const bytes = new Uint8Array([0x1a, 0x45, 0xdf, 0xa3, 0x01, 0x02, 0x03, 0x04]);
      const blob = new Blob([bytes], {{ type: this.mimeType }});
      spy.dataAvailable += 1;
      this._emit("dataavailable", {{ data: blob }});
      this._emit("stop", new Event("stop"));
    }}
  }}

  try {{
    Object.defineProperty(navigator, "mediaDevices", {{ value: fakeDevices, configurable: true }});
  }} catch (_) {{}}
  try {{
    Object.defineProperty(window, "MediaRecorder", {{ value: FakeMediaRecorder, configurable: true }});
  }} catch (_) {{}}
}})();
""")


def install_throwing_storage(target: BrowserContext | Page) -> None:
    target.add_init_script("""
(() => {
  const err = () => new DOMException("Storage disabled in private mode", "SecurityError");
  Storage.prototype.getItem = function() { throw err(); };
  Storage.prototype.setItem = function() { throw err(); };
  Storage.prototype.removeItem = function() { throw err(); };
  Storage.prototype.clear = function() { throw err(); };
  Storage.prototype.key = function() { throw err(); };
  try {
    Object.defineProperty(Storage.prototype, "length", {
      get() { throw err(); },
      configurable: true,
    });
  } catch (_) {}
})();
""")


def install_date_offset(target: BrowserContext | Page, offset_ms: int = 0) -> None:
    """Install a shifted Date constructor whose offset persists in sessionStorage across reloads."""
    target.add_init_script(f"""
(() => {{
  const SS_KEY = "__sl_e2e_date_offset_ms";
  const OrigDate = Date;
  let offset = {int(offset_ms)};
  try {{
    const saved = window.sessionStorage.getItem(SS_KEY);
    if (saved !== null && Number.isFinite(Number(saved))) {{
      offset = Number(saved);
    }} else {{
      window.sessionStorage.setItem(SS_KEY, String(offset));
    }}
  }} catch (_) {{}}

  const writeOffset = (val) => {{
    const n = Number(val) || 0;
    offset = n;
    try {{ window.sessionStorage.setItem(SS_KEY, String(n)); }} catch (_) {{}}
  }};

  window.__setDateOffsetMs = writeOffset;
  try {{
    Object.defineProperty(window, "__dateOffsetMs", {{
      get() {{ return offset; }},
      set(val) {{ writeOffset(val); }},
      configurable: true,
    }});
  }} catch (_) {{
    window.__dateOffsetMs = offset;
  }}

  function ShiftedDate(...args) {{
    const activeOffset = (typeof window.__dateOffsetMs === "number") ? window.__dateOffsetMs : offset;
    if (!(this instanceof ShiftedDate)) {{
      return new OrigDate(OrigDate.now() + activeOffset).toString();
    }}
    if (args.length === 0) {{
      return new OrigDate(OrigDate.now() + activeOffset);
    }}
    return new OrigDate(...args);
  }}
  ShiftedDate.prototype = OrigDate.prototype;
  ShiftedDate.now = () => {{
    const activeOffset = (typeof window.__dateOffsetMs === "number") ? window.__dateOffsetMs : offset;
    return OrigDate.now() + activeOffset;
  }};
  ShiftedDate.parse = OrigDate.parse.bind(OrigDate);
  ShiftedDate.UTC = OrigDate.UTC.bind(OrigDate);
  Object.setPrototypeOf(ShiftedDate, OrigDate);
  window.Date = ShiftedDate;
}})();
""")


def install_slow_fetch_control(target: BrowserContext | Page, url_substr: str) -> None:
    """Wrap window.fetch so matching URLs wait until window.__releaseSlowFetch() is called."""
    substr_json = json.dumps(url_substr)
    target.add_init_script(f"""
(() => {{
  const origFetch = window.fetch.bind(window);
  const waiters = [];
  window.__pendingSlowFetches = 0;
  window.__releaseSlowFetch = () => {{
    while (waiters.length) {{
      const fn = waiters.shift();
      fn();
    }}
  }};
  window.fetch = (input, init) => {{
    const url = typeof input === "string" ? input : (input && input.url) || "";
    if (url.includes({substr_json})) {{
      window.__pendingSlowFetches += 1;
      return new Promise((resolve, reject) => {{
        waiters.push(() => {{
          window.__pendingSlowFetches -= 1;
          origFetch(input, init).then(resolve, reject);
        }});
      }});
    }}
    return origFetch(input, init);
  }};
}})();
""")


def install_upload_recorder(target: BrowserContext | Page) -> None:
    target.add_init_script("""
(() => {
  const uploads = [];
  window.__outboundUploads = uploads;
  const origFetch = window.fetch.bind(window);
  window.fetch = (input, init) => {
    const method = ((init && init.method) || (input && input.method) || "GET").toUpperCase();
    const url = typeof input === "string" ? input : (input && input.url) || "";
    if (method === "POST" || method === "PUT" || method === "PATCH") {
      uploads.push({ api: "fetch", method, url });
    }
    return origFetch(input, init);
  };
  if (navigator.sendBeacon) {
    const origBeacon = navigator.sendBeacon.bind(navigator);
    navigator.sendBeacon = (url, data) => {
      uploads.push({ api: "sendBeacon", method: "POST", url: String(url) });
      return origBeacon(url, data);
    };
  }
  const origOpen = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function(method, url, ...rest) {
    const m = String(method || "GET").toUpperCase();
    if (m === "POST" || m === "PUT" || m === "PATCH") {
      uploads.push({ api: "xhr", method: m, url: String(url) });
    }
    return origOpen.call(this, method, url, ...rest);
  };
})();
""")


# ---------------------------------------------------------------------------
# Storage & color utilities
# ---------------------------------------------------------------------------

def get_storage_json(page: Page, key: str) -> Any:
    raw = page.evaluate("k => localStorage.getItem(k)", key)
    if raw is None:
        return None
    return json.loads(raw)


def set_storage_json(page: Page, key: str, value: Any) -> None:
    raw = json.dumps(value, ensure_ascii=False)
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [key, raw])


def get_all_storage_keys(page: Page) -> list[str]:
    return list(page.evaluate("() => Object.keys(localStorage).sort()"))


def _parse_rgb_channel(tok: str) -> int:
    if tok.endswith("%"):
        val = float(tok[:-1]) * 2.55
    else:
        val = float(tok)
    return max(0, min(255, int(round(val))))


def _parse_rgb_alpha(raw_a: str | None) -> float:
    if raw_a is None:
        return 1.0
    val = float(raw_a[:-1]) / 100.0 if raw_a.endswith("%") else float(raw_a)
    return max(0.0, min(1.0, val))


def parse_rgb(css_color: str) -> tuple[int, int, int, float] | None:
    """Parse legacy rgb(r, g, b[, a]) and CSS Color 4 rgb(r g b [/ a]) strings including % channels."""
    s = (css_color or "").strip()
    num_tok = r"(?:\d+(?:\.\d+)?|\.\d+)%?"
    m = re.fullmatch(
        rf"rgba?\(\s*({num_tok})\s*,\s*({num_tok})\s*,\s*({num_tok})"
        rf"(?:\s*,\s*({num_tok}))?\s*\)",
        s,
        re.I,
    )
    if m is None:
        m = re.fullmatch(
            rf"rgba?\(\s*({num_tok})\s+({num_tok})\s+({num_tok})"
            rf"(?:\s*/\s*({num_tok}))?\s*\)",
            s,
            re.I,
        )
    if m is None:
        return None
    rgb_toks = (m.group(1), m.group(2), m.group(3))
    pct_flags = [t.endswith("%") for t in rgb_toks]
    if any(pct_flags) and not all(pct_flags):
        return None
    r, g, b = (_parse_rgb_channel(t) for t in rgb_toks)
    a = _parse_rgb_alpha(m.group(4))
    return r, g, b, a


def is_harsh_red(css_color: str) -> bool:
    """Return True for harsh buzzer reds (e.g. rgb(255,0,0), rgb(254,0,0), #dc2626), not calm rose #A83B4A."""
    rgba = parse_rgb(css_color)
    if rgba is None or rgba[3] <= 0.1:
        return False
    r, g, b, _ = rgba
    return r >= 190 and (r - g) >= 80 and (r - b) >= 80


def rgb_manhattan(a: tuple[int, int, int], b: tuple[int, int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def _srgb_channel_lum(val: int) -> float:
    c = val / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def wcag_contrast_ratio(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    l1 = 0.2126 * _srgb_channel_lum(fg[0]) + 0.7152 * _srgb_channel_lum(fg[1]) + 0.0722 * _srgb_channel_lum(fg[2])
    l2 = 0.2126 * _srgb_channel_lum(bg[0]) + 0.7152 * _srgb_channel_lum(bg[1]) + 0.0722 * _srgb_channel_lum(bg[2])
    bright, dark = (l1, l2) if l1 >= l2 else (l2, l1)
    return (bright + 0.05) / (dark + 0.05)


def assert_wcag_contrast(locator: Locator, min_ratio: float = 4.5, label: str = "") -> float:
    """Compute effective fg/bg contrast ratio handling Color 4, oklch, gradients, and ancestor opacity."""
    info = locator.first.evaluate("""
el => {
  const cv = document.createElement("canvas");
  cv.width = 1;
  cv.height = 1;
  const ctx = cv.getContext("2d", { willReadFrequently: true });

  function parseColor(str) {
    const s = (str || "").trim();
    if (!s || s === "transparent") return [0, 0, 0, 0];
    let m = s.match(/^rgba?\\(\\s*((?:\\d+(?:\\.\\d+)?|\\.\\d+))\\s*,\\s*((?:\\d+(?:\\.\\d+)?|\\.\\d+))\\s*,\\s*((?:\\d+(?:\\.\\d+)?|\\.\\d+))(?:\\s*,\\s*((?:\\d+(?:\\.\\d+)?|\\.\\d+)%?))?\\s*\\)$/i);
    if (m) {
      const a = m[4] === undefined ? 1 : (m[4].endsWith("%") ? Number(m[4].slice(0, -1)) / 100 : Number(m[4]));
      return [Math.max(0, Math.min(255, Number(m[1]))), Math.max(0, Math.min(255, Number(m[2]))), Math.max(0, Math.min(255, Number(m[3]))), Math.max(0, Math.min(1, a))];
    }
    m = s.match(/^rgba?\\(\\s*((?:\\d+(?:\\.\\d+)?|\\.\\d+))\\s+((?:\\d+(?:\\.\\d+)?|\\.\\d+))\\s+((?:\\d+(?:\\.\\d+)?|\\.\\d+))(?:\\s*\\/\\s*((?:\\d+(?:\\.\\d+)?|\\.\\d+)%?))?\\s*\\)$/i);
    if (m) {
      const a = m[4] === undefined ? 1 : (m[4].endsWith("%") ? Number(m[4].slice(0, -1)) / 100 : Number(m[4]));
      return [Math.max(0, Math.min(255, Number(m[1]))), Math.max(0, Math.min(255, Number(m[2]))), Math.max(0, Math.min(255, Number(m[3]))), Math.max(0, Math.min(1, a))];
    }
    // Resolve modern CSS Color 4 formats (oklch, oklab, color(), hsl, etc.) via Canvas 2D with sentinel check
    ctx.fillStyle = "#010203";
    ctx.fillStyle = s;
    const f1 = ctx.fillStyle;
    ctx.fillStyle = "#fefdfc";
    ctx.fillStyle = s;
    const f2 = ctx.fillStyle;
    if (f1 === "#010203" && f2 === "#fefdfc") {
      return null;
    }
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  }

  function blend(top, bottom) {
    const a = top[3];
    return [
      top[0] * a + bottom[0] * (1 - a),
      top[1] * a + bottom[1] * (1 - a),
      top[2] * a + bottom[2] * (1 - a),
    ];
  }

  const chain = [];
  let cur = el;
  while (cur && cur.nodeType === 1) {
    const st = getComputedStyle(cur);
    chain.push({ el: cur, st });
    cur = cur.parentElement;
  }
  chain.reverse(); // root -> el

  // Reject non-trivial CSS filters, backdrop-filters, and blend modes on el or any ancestor
  for (let i = chain.length - 1; i >= 0; i--) {
    const { st } = chain[i];
    const filt = st.filter || "none";
    if (filt !== "none" && /\\b(?:opacity|brightness|contrast|invert|grayscale|hue-rotate|blur|saturate|sepia|url)\\s*\\(/i.test(filt)) {
      return { error: "CSS filter prevents exact solid contrast calculation: " + filt.slice(0, 80) };
    }
    const bfilt = st.backdropFilter || st.webkitBackdropFilter || "none";
    if (bfilt !== "none") {
      return { error: "CSS backdrop-filter prevents exact solid contrast calculation: " + bfilt.slice(0, 80) };
    }
    const blendMode = st.mixBlendMode || "normal";
    if (blendMode !== "normal") {
      return { error: "CSS mix-blend-mode prevents exact solid contrast calculation: " + blendMode };
    }
  }
  for (let i = chain.length - 1; i >= 0; i--) {
    const { st } = chain[i];
    const bgImg = st.backgroundImage || "none";
    const bgParsed = parseColor(st.backgroundColor);
    if (bgParsed === null) {
      return { error: "Unparseable backgroundColor: " + st.backgroundColor };
    }
    if (bgImg !== "none" && /gradient|url\\(/i.test(bgImg)) {
      return { error: "Non-solid backgroundImage prevents exact solid contrast calculation: " + bgImg.slice(0, 80) };
    }
    const hasAncestorOpacity = chain.slice(0, i).some(n => Number(n.st.opacity) < 0.999);
    if (bgParsed[3] >= 0.999 && Number(st.opacity) >= 0.999 && !hasAncestorOpacity) break;
  }

  const fgRaw = parseColor(getComputedStyle(el).color);
  if (fgRaw === null) {
    return { error: "Unparseable foreground color: " + getComputedStyle(el).color };
  }

  // Group-composite ancestor opacity accurately over backdrop
  function compositeFrom(index, backdrop) {
    const { st } = chain[index];
    const op = Math.max(0, Math.min(1, Number(st.opacity)));
    const bgRaw = parseColor(st.backgroundColor) || [0, 0, 0, 0];
    const bgHere = bgRaw[3] > 0 ? blend(bgRaw, backdrop) : backdrop;
    if (index === chain.length - 1) {
      const fgHere = blend(fgRaw, bgHere);
      return {
        fg: [
          fgHere[0] * op + backdrop[0] * (1 - op),
          fgHere[1] * op + backdrop[1] * (1 - op),
          fgHere[2] * op + backdrop[2] * (1 - op),
        ],
        bg: [
          bgHere[0] * op + backdrop[0] * (1 - op),
          bgHere[1] * op + backdrop[1] * (1 - op),
          bgHere[2] * op + backdrop[2] * (1 - op),
        ],
      };
    }
    const inner = compositeFrom(index + 1, bgHere);
    return {
      fg: [
        inner.fg[0] * op + backdrop[0] * (1 - op),
        inner.fg[1] * op + backdrop[1] * (1 - op),
        inner.fg[2] * op + backdrop[2] * (1 - op),
      ],
      bg: [
        inner.bg[0] * op + backdrop[0] * (1 - op),
        inner.bg[1] * op + backdrop[1] * (1 - op),
        inner.bg[2] * op + backdrop[2] * (1 - op),
      ],
    };
  }

  const res = compositeFrom(0, [255, 255, 255]);
  return {
    fg: res.fg.map(Math.round),
    bg: res.bg.map(Math.round),
    text: (el.innerText || "").slice(0, 60),
  };
}
""")
    assert "error" not in info, (
        f"WCAG contrast check could not evaluate{f' ({label})' if label else ''}: {info['error']}"
    )
    ratio = wcag_contrast_ratio(tuple(info["fg"]), tuple(info["bg"]))
    assert ratio >= min_ratio, (
        f"WCAG contrast too low{f' ({label})' if label else ''}: "
        f"{ratio:.2f}:1 < {min_ratio:.2f}:1 (fg={info['fg']}, bg={info['bg']}, text={info['text']!r})"
    )
    return ratio


# ---------------------------------------------------------------------------
# Quality, copy, typography, geometry, and anti-reward-bloat checks
# ---------------------------------------------------------------------------

def check_em_dashes(page: Page) -> dict[str, list[dict[str, str]]]:
    """Scan visible DOM text nodes, <title>, input values, and a11y attributes, separating lang='es'."""
    return page.evaluate(r"""
() => {
  const ui = [];
  const es = [];
  const SKIP_TAGS = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE"]);

  function isHidden(el) {
    if (!el || el.nodeType !== 1) return false;
    if (SKIP_TAGS.has(el.tagName)) return true;
    if (el.getAttribute("aria-hidden") === "true") return true;
    if (el.hasAttribute("hidden")) return true;
    const style = getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden") return true;
    if (Number(style.opacity) === 0) return true;
    return false;
  }

  function ancestorHidden(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      if (isHidden(cur)) return true;
      cur = cur.parentElement;
    }
    return false;
  }

  function isSpanish(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const lang = (cur.getAttribute("lang") || "").trim().toLowerCase();
      if (lang) return lang.startsWith("es");
      cur = cur.parentElement;
    }
    return false;
  }

  if ((document.title || "").includes("\u2014")) {
    ui.push({ kind: "title", tag: "title", snippet: document.title.trim().slice(0, 120) });
  }

  const walker = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) {
    const val = node.nodeValue || "";
    if (!val.includes("\u2014")) continue;
    const parent = node.parentElement;
    if (!parent || parent.tagName === "TEXTAREA" || ancestorHidden(parent)) continue;
    const rec = { kind: "text", tag: parent.tagName.toLowerCase(), snippet: val.trim().slice(0, 120) };
    (isSpanish(parent) ? es : ui).push(rec);
  }

  const ATTRS = ["aria-label", "title", "placeholder", "alt"];
  for (const el of document.querySelectorAll("[aria-label],[title],[placeholder],[alt]")) {
    if (ancestorHidden(el)) continue;
    for (const attr of ATTRS) {
      const val = el.getAttribute(attr);
      if (val && val.includes("\u2014")) {
        const rec = { kind: `attr:${attr}`, tag: el.tagName.toLowerCase(), snippet: val.trim().slice(0, 120) };
        (isSpanish(el) ? es : ui).push(rec);
      }
    }
  }

  for (const el of document.querySelectorAll("input, textarea")) {
    const t = (el.getAttribute("type") || "text").toLowerCase();
    if (t === "hidden" || t === "password") continue;
    if (ancestorHidden(el)) continue;
    const val = el.value || "";
    if (val.includes("\u2014")) {
      const rec = { kind: "value", tag: el.tagName.toLowerCase(), snippet: val.trim().slice(0, 120) };
      (isSpanish(el) ? es : ui).push(rec);
    }
  }

  return { ui_em_dashes: ui, es_em_dashes: es };
}
""")


def assert_no_ui_em_dashes(page: Page) -> None:
    res = check_em_dashes(page)
    assert not res["ui_em_dashes"], (
        f"Forbidden em-dash (U+2014) found in visible English UI copy: {res['ui_em_dashes']}"
    )


def check_andika_loaded(
    page: Page,
    *,
    external_requests: list[str] | None = None,
    require_bold: bool = False,
) -> list[dict[str, str]]:
    """Verify self-hosted Andika FontFace loaded via document.fonts."""
    faces: list[dict[str, str]] = page.evaluate("""
async () => {
  await document.fonts.ready;
  const out = [];
  for (const f of document.fonts) {
    if (/andika/i.test(f.family || "")) {
      out.push({ family: f.family, weight: String(f.weight), status: f.status });
    }
  }
  return out;
}
""")
    loaded = [f for f in faces if f["status"] == "loaded"]
    assert loaded, f"Expected self-hosted Andika font to be loaded; saw faces={faces}"
    if require_bold:
        assert any(f["weight"] in ("700", "bold") for f in loaded), (
            f"Expected Andika weight 700 loaded; saw loaded={loaded}"
        )
    if external_requests is not None:
        bad = [u for u in external_requests if "fonts.googleapis.com" in u or "fonts.gstatic.com" in u]
        assert not bad, f"Unexpected external Google Fonts requests: {bad}"
    return loaded


def check_tabular_nums(locator: Locator, label: str = "") -> str:
    val = locator.first.evaluate("el => getComputedStyle(el).fontVariantNumeric")
    assert "tabular-nums" in (val or ""), (
        f"Expected font-variant-numeric containing 'tabular-nums'"
        f"{f' on {label}' if label else ''}; got {val!r}"
    )
    return val


def assert_no_horizontal_overflow(page: Page, tolerance_px: float = 1.0, label: str = "") -> None:
    metrics = page.evaluate("""
() => ({
  scrollWidth: document.documentElement.scrollWidth,
  clientWidth: document.documentElement.clientWidth,
  innerWidth: window.innerWidth,
})
""")
    vp = page.viewport_size
    vp_w = vp["width"] if vp and vp.get("width") else None
    candidates = [w for w in (metrics["clientWidth"], metrics["innerWidth"], vp_w) if w and w > 0]
    effective_width = min(candidates) if candidates else metrics["innerWidth"]
    limit = effective_width + tolerance_px
    assert metrics["scrollWidth"] <= limit, (
        f"Horizontal overflow{f' on {label}' if label else ''}: "
        f"scrollWidth={metrics['scrollWidth']} > effectiveWidth={effective_width} "
        f"(clientWidth={metrics['clientWidth']}, innerWidth={metrics['innerWidth']}, "
        f"viewportWidth={vp_w}, tol={tolerance_px})"
    )


def assert_min_touch_targets(
    page: Page,
    selector: str = "button, a[href], [role='button']",
    min_px: float = 44.0,
    allow_inline_prose_links: bool = False,
) -> None:
    violations = page.evaluate("""
([sel, minPx, allowInline]) => {
  const out = [];
  for (const el of document.querySelectorAll(sel)) {
    const style = getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || Number(style.opacity) === 0) continue;
    if (allowInline && el.tagName === "A" && el.closest("p, li") && style.display === "inline") continue;
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 && rect.height === 0) continue;
    // Skip sr-only visually hidden accessible links
    if (rect.width <= 2 && rect.height <= 2 && style.overflow === "hidden") continue;
    if (rect.width + 0.5 < minPx || rect.height + 0.5 < minPx) {
      out.push({
        tag: el.tagName.toLowerCase(),
        text: (el.innerText || el.getAttribute("aria-label") || "").trim().slice(0, 40),
        w: Math.round(rect.width * 10) / 10,
        h: Math.round(rect.height * 10) / 10,
      });
    }
  }
  return out;
}
""", [selector, min_px, allow_inline_prose_links])
    assert not violations, (
        f"Interactive controls smaller than {min_px}x{min_px}px: {violations}"
    )


def _has_forbidden_bigram(tokens: list[str]) -> bool:
    return any((tokens[i], tokens[i + 1]) in _FORBIDDEN_TOKEN_BIGRAMS for i in range(len(tokens) - 1))


def _walk_reward_keys(obj: Any, path: str, hits: list[str]) -> None:
    if isinstance(obj, dict):
        for key, val in obj.items():
            key_str = str(key)
            if path.endswith(".cards"):
                m = _CARD_ID_RE.match(key_str)
                if m:
                    suffix_tokens = _split_key_tokens(m.group(1))
                    if not (
                        (set(suffix_tokens) & _EXPLICIT_REWARD_CARD_TOKENS)
                        or _has_forbidden_bigram(suffix_tokens)
                    ):
                        # Exempt legitimate Spanish curriculum card IDs such as c6_estrella / c6_la_estrella
                        _walk_reward_keys(val, f"{path}.{key_str}", hits)
                        continue
            low = key_str.lower()
            compact = re.sub(r"[^a-z0-9]+", "", low)
            tokens = _split_key_tokens(key_str)
            if (
                low in _FORBIDDEN_STORAGE_KEYS
                or compact in _FORBIDDEN_COMPOUND_KEYS
                or any(tok in _FORBIDDEN_STORAGE_KEYS for tok in tokens)
                or _has_forbidden_bigram(tokens)
            ):
                hits.append(f"{path}.{key_str}")
            _walk_reward_keys(val, f"{path}.{key_str}", hits)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _walk_reward_keys(item, f"{path}[{idx}]", hits)
    elif isinstance(obj, str):
        if m_val := _RE_RAW_STORAGE_REWARD.search(obj):
            hits.append(f"{path}={m_val.group(0)!r}")


def assert_no_reward_bloat(
    page: Page,
    *,
    check_storage: bool = True,
    check_chrome: bool = True,
    check_prose: bool = True,
    check_confetti: bool = True,
    check_header_badges: bool = True,
) -> None:
    """5-layer anti-reward-bloat verification avoiding curriculum and hidden-DOM false positives."""
    violations: list[str] = []

    # Layer 1: localStorage schema audit (inspect ALL keys, JSON payloads, nested strings, and non-JSON values)
    if check_storage:
        storage_dump: dict[str, str] = page.evaluate("""
() => {
  const out = {};
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i);
    if (k !== null) out[k] = localStorage.getItem(k);
  }
  return out;
}
""")
        allowed_keys = set(STORAGE_KEYS.values())
        for key, raw in storage_dump.items():
            key_tokens = _split_key_tokens(key)
            key_compact = re.sub(r"[^a-z0-9]+", "", key.lower())
            if key not in allowed_keys:
                if (
                    key.lower().startswith("sl")
                    or key_compact in _FORBIDDEN_COMPOUND_KEYS
                    or any(tok in _FORBIDDEN_STORAGE_KEYS for tok in key_tokens)
                    or _has_forbidden_bigram(key_tokens)
                ):
                    violations.append(f"L1 unexpected localStorage key: {key!r}")
                    continue
            try:
                parsed = json.loads(raw) if raw is not None else None
            except json.JSONDecodeError:
                if isinstance(raw, str) and (m_raw := _RE_RAW_STORAGE_REWARD.search(raw)):
                    violations.append(f"L1 forbidden reward value in non-JSON storage {key!r}: {m_raw.group(0)!r}")
                continue
            key_hits: list[str] = []
            _walk_reward_keys(parsed, key, key_hits)
            for h in key_hits:
                violations.append(f"L1 forbidden reward key/value in storage: {h}")

    # Layer 2: UI chrome, HUD, and <main> HUD/badge scan (visually rendered elements, incl. aria-hidden!)
    if check_chrome:
        chrome_items: list[dict[str, str]] = page.evaluate("""
() => {
  function ancestorHidden(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      if (cur.hasAttribute("hidden")) return true;
      const st = getComputedStyle(cur);
      if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) === 0) return true;
      cur = cur.parentElement;
    }
    return false;
  }
  function visibleText(el, stripEs) {
    const parts = [];
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const parent = node.parentElement;
      if (!parent || ancestorHidden(parent)) continue;
      if (["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE"].includes(parent.tagName)) continue;
      if (stripEs) {
        let cur = parent;
        let isEs = false;
        while (cur && cur.nodeType === 1) {
          const lang = (cur.getAttribute("lang") || "").trim().toLowerCase();
          if (lang) { isEs = lang.startsWith("es"); break; }
          cur = cur.parentElement;
        }
        if (isEs) continue;
      }
      const v = (node.nodeValue || "").trim();
      if (v) parts.push(v);
    }
    return parts.join(" ").replace(/\\s+/g, " ").trim();
  }

  const selectors = [
    "header", "nav", "[role='dialog']", "dialog", "[role='toolbar']",
    "button", "a[href]", "h1", "h2", "h3",
    "[class*='hud' i]", "[class*='streak' i]", "[class*='coin' i]",
    "[class*='reward' i]", "[class*='gem' i]", "[class*='heart' i]",
    "[class*='xp' i]", "[class*='shop' i]", "[class*='wallet' i]",
    "[class*='currency' i]", "[class*='score' i]", "[data-hud]", "[data-reward]",
  ];
  const seen = new Set();
  const out = [];
  for (const sel of selectors) {
    for (const el of document.querySelectorAll(sel)) {
      if (seen.has(el) || ancestorHidden(el)) continue;
      seen.add(el);
      const nonEs = visibleText(el, true);
      const full = visibleText(el, false);
      const a11y = [el.getAttribute("aria-label") || "", el.getAttribute("title") || ""].filter(Boolean).join(" ").trim();
      if (nonEs || full || a11y) out.push({ nonEs, full, a11y });
    }
  }
  for (const el of document.querySelectorAll("div, section, aside")) {
    if (seen.has(el) || ancestorHidden(el)) continue;
    const st = getComputedStyle(el);
    if (st.position === "fixed" || st.position === "sticky") {
      seen.add(el);
      const nonEs = visibleText(el, true);
      const full = visibleText(el, false);
      const a11y = [el.getAttribute("aria-label") || "", el.getAttribute("title") || ""].filter(Boolean).join(" ").trim();
      if (nonEs || full || a11y) out.push({ nonEs, full, a11y });
    }
  }
  return out;
}
""")
        for item in chrome_items:
            non_es = item["nonEs"]
            full = item["full"]
            a11y = item["a11y"]
            if non_es and _RE_CHROME_COUNTER.search(non_es):
                violations.append(f"L2 HUD reward counter in chrome: {non_es!r}")
            elif full and _RE_CHROME_UNAMBIGUOUS_EN.search(_RE_NEGATIVE_LOGIN_PHRASE.sub("", full)):
                violations.append(f"L2 unambiguous English reward/login chrome: {full!r}")
            if non_es and _RE_STREAK.search(non_es):
                violations.append(f"L2 streak widget/text in chrome: {non_es!r}")
            scrubbed = _RE_NEGATIVE_LOGIN_PHRASE.sub("", non_es)
            if scrubbed and _RE_FORBIDDEN_CHROME.search(scrubbed):
                violations.append(f"L2 forbidden reward/login chrome label: {non_es!r}")
            if a11y:
                scrubbed_a11y = _RE_NEGATIVE_LOGIN_PHRASE.sub("", a11y)
                if _RE_CHROME_COUNTER.search(a11y) or _RE_STREAK.search(a11y) or _RE_FORBIDDEN_CHROME.search(scrubbed_a11y) or _RE_CHROME_UNAMBIGUOUS_EN.search(scrubbed_a11y):
                    violations.append(f"L2 forbidden reward/login aria-label/title in chrome: {a11y!r}")

    # Layer 3: Vocabulary-safe visible prose + global visible aria-label/title check
    if check_prose:
        prose_info: dict[str, Any] = page.evaluate("""
() => {
  const body = document.body;
  if (!body) return { nonEs: "", full: "", a11y: [] };
  function ancestorHidden(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      if (cur.hasAttribute("hidden")) return true;
      const st = getComputedStyle(cur);
      if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) === 0) return true;
      cur = cur.parentElement;
    }
    return false;
  }
  function isSpanish(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const lang = (cur.getAttribute("lang") || "").trim().toLowerCase();
      if (lang) return lang.startsWith("es");
      cur = cur.parentElement;
    }
    return false;
  }
  const nonEsParts = [];
  const fullParts = [];
  const walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) {
    const parent = node.parentElement;
    if (!parent || ancestorHidden(parent)) continue;
    if (["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE"].includes(parent.tagName)) continue;
    const v = (node.nodeValue || "").trim();
    if (!v) continue;
    fullParts.push(v);
    if (!isSpanish(parent)) nonEsParts.push(v);
  }
  const a11y = [];
  for (const el of body.querySelectorAll("[aria-label], [title]")) {
    if (ancestorHidden(el)) continue;
    const val = [el.getAttribute("aria-label") || "", el.getAttribute("title") || ""].filter(Boolean).join(" ").trim();
    if (val) a11y.push(val);
  }
  return {
    nonEs: nonEsParts.join(" ").replace(/\\s+/g, " ").trim(),
    full: fullParts.join(" ").replace(/\\s+/g, " ").trim(),
    a11y,
  };
}
""")
        non_es_prose = prose_info["nonEs"]
        full_prose = prose_info["full"]
        if m := _RE_CHROME_COUNTER.search(non_es_prose):
            violations.append(f"L3 reward counter in visible prose: {m.group(0)!r}")
        if m := _RE_PROSE_STAR_CURRENCY.search(non_es_prose):
            violations.append(f"L3 star currency/rating pattern in prose: {m.group(0)!r}")
        if m := _RE_STREAK_GUILT.search(non_es_prose):
            violations.append(f"L3 streak/guilt/hearts pattern in prose: {m.group(0)!r}")
        scrubbed_prose = _RE_BENIGN_SHOP_PHRASE.sub("", _RE_NEGATIVE_LOGIN_PHRASE.sub("", non_es_prose))
        if m := _RE_FORBIDDEN_CHROME.search(scrubbed_prose):
            violations.append(f"L3 forbidden reward/login copy in visible prose: {m.group(0)!r}")
        scrubbed_full = _RE_BENIGN_SHOP_PHRASE.sub("", _RE_NEGATIVE_LOGIN_PHRASE.sub("", full_prose))
        if m := _RE_CHROME_UNAMBIGUOUS_EN.search(scrubbed_full):
            violations.append(f"L3 unambiguous English reward/login copy in visible DOM: {m.group(0)!r}")
        for a11y_val in prose_info["a11y"]:
            scrubbed_a = _RE_NEGATIVE_LOGIN_PHRASE.sub("", a11y_val)
            if (
                _RE_CHROME_COUNTER.search(a11y_val)
                or _RE_STREAK.search(a11y_val)
                or _RE_FORBIDDEN_CHROME.search(scrubbed_a)
                or _RE_CHROME_UNAMBIGUOUS_EN.search(scrubbed_a)
            ):
                violations.append(f"L3 forbidden reward/login aria-label/title in DOM: {a11y_val!r}")
        if page.locator("input[type='password']:visible").count() > 0:
            violations.append("L3 password/login input wall detected")

    # Layer 4: No confetti canvas, confetti container, or particle storm
    if check_confetti:
        confetti_info = page.evaluate("""
() => {
  const vw = window.innerWidth || 1;
  const vh = window.innerHeight || 1;
  const viewArea = vw * vh;
  function isHidden(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      if (cur.hasAttribute("hidden")) return true;
      const st = getComputedStyle(cur);
      if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) === 0) return true;
      cur = cur.parentElement;
    }
    return false;
  }
  function hasActiveFlag(el, attr) {
    if (!el.hasAttribute(attr)) return false;
    const v = (el.getAttribute(attr) || "").trim().toLowerCase();
    return v !== "false" && v !== "0";
  }
  const badCanvases = [];
  for (const c of document.querySelectorAll("canvas")) {
    if (isHidden(c)) continue;
    const st = getComputedStyle(c);
    const r = c.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    const area = r.width * r.height;
    const isOverlay = st.position === "fixed" || st.position === "absolute";
    const attrFlag = hasActiveFlag(c, "data-confetti") || hasActiveFlag(c, "data-particle");
    const meta = ((typeof c.className === "string" ? c.className : "") + " " + (c.id || "")).toLowerCase();
    if (
      attrFlag ||
      area >= viewArea * 0.12 ||
      (r.width >= 350 && r.height >= 250) ||
      (r.width >= vw * 0.75 && r.height >= 80) ||
      (r.height >= vh * 0.75 && r.width >= 80) ||
      (isOverlay && (area >= viewArea * 0.10 || st.pointerEvents === "none")) ||
      /confetti|particle|sparkle|firework/.test(meta)
    ) {
      badCanvases.push({ w: Math.round(r.width), h: Math.round(r.height), pos: st.position });
    }
  }
  const badContainers = [];
  for (const el of document.querySelectorAll("[data-confetti], [data-particle]")) {
    if (el.tagName.toLowerCase() === "canvas" || isHidden(el)) continue;
    if (hasActiveFlag(el, "data-confetti") || hasActiveFlag(el, "data-particle")) {
      badContainers.push(el.tagName.toLowerCase());
    }
  }
  let fixedTiny = 0;
  let absOverlayTiny = 0;
  let absTiny = 0;
  for (const el of document.querySelectorAll("body *")) {
    const tag = el.tagName.toLowerCase();
    if (tag !== "svg" && el.closest("svg")) continue;
    if (el.matches("button, a, input, select, label")) continue;
    if (isHidden(el)) continue;
    const st = getComputedStyle(el);
    if (st.position === "fixed" || st.position === "absolute") {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.width <= 48 && r.height > 0 && r.height <= 48) {
        if (st.position === "fixed") {
          fixedTiny += 1;
        } else {
          const inProgress = Boolean(el.closest("[role='progressbar'], [class*='progress' i], [data-progress], [class*='dot' i]"));
          if (!inProgress) {
            if (st.pointerEvents === "none") absOverlayTiny += 1;
            absTiny += 1;
          }
        }
      }
    }
  }
  return { badCanvases, badContainers, fixedTiny, absOverlayTiny, absTiny };
}
""")
        if confetti_info["badCanvases"]:
            violations.append(f"L4 overlay/confetti <canvas> detected: {confetti_info['badCanvases']}")
        if confetti_info["badContainers"]:
            violations.append(f"L4 confetti/particle container detected: {confetti_info['badContainers']}")
        if (
            confetti_info["fixedTiny"] >= 10
            or confetti_info["absOverlayTiny"] >= 10
            or confetti_info["absTiny"] >= 15
        ):
            violations.append(
                "L4 particle storm detected: "
                f"fixedTiny={confetti_info['fixedTiny']}, absOverlayTiny={confetti_info['absOverlayTiny']}, absTiny={confetti_info['absTiny']}"
            )

    # Layer 5: Unexpected numeric/icon pill badge inside <header>/<nav>
    if check_header_badges:
        bad_badges: list[str] = page.evaluate("""
() => {
  const out = [];
  const emojiSrc = "(?:[\\u2600-\\u27BF\\uFE0F\\u200D]|\\uD83C[\\uDC00-\\uDFFF]|\\uD83D[\\uDC00-\\uDFFF]|\\uD83E[\\uDC00-\\uDFFF]|[★⭐🔥🪙💎❤♥⚡🏆🎯])";
  const badgeRe = new RegExp(`^\\\\d+$|^${emojiSrc}+\\\\s*\\\\d+(?:\\\\s*days?|d)?$|^\\\\d+(?:\\\\s*days?|d)?\\\\s*${emojiSrc}+$`, "i");
  const svgBadgeRe = /^\\d+(?:\\s*days?|d)?$/i;
  const daysOnlyRe = /^\\d+(?:\\s*days?|d)$/i;
  const emojiOnlyRe = new RegExp(`^${emojiSrc}+$`);
  const pureFractionRe = /^\\s*\\d+\\s*(?:of|\\/)\\s*\\d+(?:\\s+(?:ready|done|cards?|complete|practis(?:ed|ing)|practic(?:ed|ing)|heard|new))?\\s*$/i;
  const unitLabelRe = /\\b(?:unit|lesson|step|turn|card|page|pair|choice)\\s*\\d+\\b/i;
  const forbiddenLblRe = /\\b(?:level|streak|coins?|gems?|stars?|xp|hearts?|lives)\\s*\\d+\\b/i;
  const badgeClsRe = /badge|streak|coin|reward|level|xp|heart/i;
  const unitHrefRe = /#\\/(?:child|adult)\\/(?:[ca]\\d+|sound)/i;

  function clsStr(el) {
    return el && typeof el.className === "string" ? el.className : "";
  }
  function visuallyHidden(el) {
    let cur = el;
    while (cur && cur.nodeType === 1) {
      if (cur.hasAttribute("hidden")) return true;
      const st = getComputedStyle(cur);
      if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) === 0) return true;
      cur = cur.parentElement;
    }
    return false;
  }

  for (const el of document.querySelectorAll("header [aria-label], header [title], nav [aria-label], nav [title]")) {
    if (visuallyHidden(el)) continue;
    const lbl = (el.getAttribute("aria-label") || el.getAttribute("title") || "").trim();
    if (forbiddenLblRe.test(lbl)) {
      out.push("aria-label=" + JSON.stringify(lbl));
    }
  }

  for (const svgTxt of document.querySelectorAll("header svg text, nav svg text")) {
    if (visuallyHidden(svgTxt)) continue;
    const t = (svgTxt.textContent || "").trim();
    if (t && svgBadgeRe.test(t) && !pureFractionRe.test(t)) {
      out.push("svg:text=" + t);
    }
  }

  const sel = [
    "a", "button", "p", "span", "div", "b", "strong", "li", "small", "sup", "sub", "output",
  ].flatMap(tag => [`header ${tag}`, `nav ${tag}`]).join(", ");

  for (const el of document.querySelectorAll(sel)) {
    if (visuallyHidden(el)) continue;
    const t = (el.textContent || "").trim().replace(/\\s+/g, " ");
    if (!t) continue;
    const selfCls = clsStr(el);
    const hasBadgeCls = badgeClsRe.test(selfCls);
    const kids = Array.from(el.children);
    const hasSvgChild = kids.some(k => k.tagName.toLowerCase() === "svg");
    const hasNonSvgChild = kids.some(k => k.tagName.toLowerCase() !== "svg");
    if (hasNonSvgChild) {
      if (hasBadgeCls && svgBadgeRe.test(t) && !pureFractionRe.test(t)) {
        out.push(t + " inside ." + selfCls.slice(0, 40));
      }
      continue;
    }
    const prev = el.previousElementSibling;
    const prevIsIconOrEmoji = Boolean(
      prev && (prev.tagName.toLowerCase() === "svg" || emojiOnlyRe.test((prev.textContent || "").trim()))
    );
    const isBadge = (
      badgeRe.test(t)
      || (hasSvgChild && svgBadgeRe.test(t))
      || (hasBadgeCls && svgBadgeRe.test(t))
      || (daysOnlyRe.test(t) && prevIsIconOrEmoji)
    );
    if (!isBadge) continue;
    if (pureFractionRe.test(t)) continue;
    const parent = el.parentElement;
    const ptxt = parent
      ? Array.from(parent.childNodes)
          .map(n => (n.textContent || "").trim())
          .filter(Boolean)
          .join(" ")
          .replace(/\\s+/g, " ")
          .trim()
      : "";
    if (!hasBadgeCls && pureFractionRe.test(ptxt)) continue;
    // Allow labeled unit/step button like <button aria-label="Unit 1"><span>1</span></button> (never .badge!)
    if (!hasBadgeCls && parent && (parent.tagName === "BUTTON" || parent.tagName === "A")) {
      const lbl = (parent.getAttribute("aria-label") || parent.getAttribute("title") || "").trim();
      if (forbiddenLblRe.test(lbl)) {
        out.push(t + " inside " + lbl);
        continue;
      }
      if (unitLabelRe.test(lbl || ptxt)) continue;
      // Allow numbered unit/nav link like <a href="#/adult/a1"><span>1</span><span>Café</span></a>
      if (parent.tagName === "A") {
        const href = (parent.getAttribute("href") || "").trim();
        const sibWord = Array.from(parent.children).some(k => k !== el && /[A-Za-zÀ-ÿ]{2,}/.test((k.textContent || "").trim()));
        if (unitHrefRe.test(href) && sibWord && !badgeClsRe.test(clsStr(parent))) {
          continue;
        }
      }
    }
    if (!hasBadgeCls && (el.tagName === "BUTTON" || el.tagName === "A")) {
      const selfLbl = (el.getAttribute("aria-label") || el.getAttribute("title") || "").trim();
      if (!forbiddenLblRe.test(selfLbl) && unitLabelRe.test(selfLbl)) continue;
    }
    out.push(t + " inside " + ptxt.slice(0, 40));
  }
  return out;
}
""")
        for b in bad_badges:
            violations.append(f"L5 suspicious numeric badge in header/nav: {b}")

    assert not violations, "Anti-reward-bloat contract violated:\n  - " + "\n  - ".join(violations)


# ---------------------------------------------------------------------------
# Service Worker & offline helpers
# ---------------------------------------------------------------------------

def wait_for_sw_ready_and_controlled(
    page: Page,
    base_url: str,
    *,
    timeout_ms: int = 15000,
) -> dict[str, Any]:
    """Load base_url, wait for active SW, reload once if needed so page is controlled."""
    page.goto(base_url, wait_until="load")
    # wait_for_function treats a returned Promise as true straight away, so read the state synchronously.
    page.evaluate("() => { navigator.serviceWorker.ready.then(r => { window.__swReg = r; }); }")
    page.wait_for_function(
        "() => Boolean(window.__swReg && window.__swReg.active && window.__swReg.active.state === 'activated')",
        timeout=timeout_ms,
    )
    info = page.evaluate("""
async () => {
  const reg = await navigator.serviceWorker.ready;
  return {
    scope: reg.scope,
    state: reg.active ? reg.active.state : null,
    controlled: Boolean(navigator.serviceWorker.controller),
  };
}
""")
    if not info["controlled"]:
        page.reload(wait_until="load")
        page.wait_for_function(
            "() => Boolean(navigator.serviceWorker && navigator.serviceWorker.controller)",
            timeout=timeout_ms,
        )
        info["controlled"] = True
    return info


def reload_offline(page: Page, *, timeout_ms: int = 15000) -> None:
    """Reload while offline using wait_until='networkidle' to avoid abrupt teardown aborts."""
    page.reload(wait_until="networkidle", timeout=timeout_ms)


def goto_offline(page: Page, url: str, *, timeout_ms: int = 15000) -> None:
    page.goto(url, wait_until="networkidle", timeout=timeout_ms)


# ---------------------------------------------------------------------------
# Common resilient UI helpers
# ---------------------------------------------------------------------------

def goto_route(page: Page, base_url: str, rel_path: str = "", *, wait_until: str = "load") -> None:
    target = url_for(base_url, rel_path)
    page.goto(target, wait_until=wait_until)
    page.locator("body").wait_for(state="visible")
    # Both pages stamp the hash they have finished drawing, so tests never read a half-drawn view.
    page.wait_for_function(
        "() => Array.from(document.querySelectorAll('[data-route]')).some(e => e.dataset.route === (location.hash || '#/'))"
    )


def click_child_door(page: Page) -> None:
    candidates = page.locator("main a, main button, main [role='button'], header a, header button")
    target = candidates.filter(has_text=RE_CHILD).first
    expect(target).to_be_visible()
    target.click()


def click_adult_door(page: Page) -> None:
    candidates = page.locator(
        "main a:not([href*='check.html']), main button, main [role='button'], "
        "header a:not([href*='check.html']), header button"
    )
    target = candidates.filter(has_text=RE_ADULT_DOOR).first
    expect(target).to_be_visible()
    target.click()


def click_check_link(page: Page) -> None:
    """Open check.html the way a grown-up does with a mouse: press and hold the link."""
    direct = page.locator(CHECK_LINK_CSS)
    if direct.count() > 0 and direct.first.is_visible():
        box = direct.first.bounding_box()
        assert box is not None
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.down()
        try:
            page.wait_for_url("**/check.html*")
        finally:
            page.mouse.up()
        return
    fallback = page.get_by_role("link", name=RE_CHECK_LINK).or_(
        page.get_by_role("button", name=RE_CHECK_LINK)
    )
    expect(fallback.first).to_be_visible()
    fallback.first.click()


def get_visible_body_text(page: Page) -> str:
    return str(page.evaluate("() => (document.body && document.body.innerText) || ''"))


def extract_lang_es_texts(page: Page) -> list[str]:
    return list(page.evaluate("""
() => {
  const out = [];
  for (const el of document.querySelectorAll('[lang^="es"]')) {
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden") continue;
    const t = (el.innerText || el.textContent || "").trim();
    if (t) out.push(t);
  }
  return out;
}
"""))


def count_drawable_svg_shapes(locator: Locator) -> int:
    return int(locator.first.evaluate("""
el => {
  const svg = el.tagName.toLowerCase() === "svg" ? el : el.querySelector("svg");
  if (!svg) return 0;
  return svg.querySelectorAll("path, circle, ellipse, rect, polygon, line, polyline").length;
}
"""))


def assert_gentle_no_shaming(text: str, context_label: str = "") -> None:
    match = RE_SHAMING.search(text or "")
    assert match is None, (
        f"Shaming/negative wording violates House Rule 4"
        f"{f' ({context_label})' if context_label else ''}: matched {match.group(0)!r} in {text!r}"
    )


def ensure_playback_triggered(page: Page) -> int:
    """Return speech log count, clicking prominent Play if auto-play did not fire yet."""
    count = int(page.evaluate("() => (window.__speechLog || []).length"))
    if count > 0:
        return count
    play_btn = page.get_by_role("button", name=RE_PLAY).first
    expect(play_btn).to_be_visible()
    play_btn.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    return int(page.evaluate("() => (window.__speechLog || []).length"))


def get_speech_log(page: Page) -> list[dict[str, Any]]:
    return list(page.evaluate("() => (window.__speechLog || []).slice()"))


def clear_speech_log(page: Page) -> None:
    page.evaluate("() => { if (Array.isArray(window.__speechLog)) window.__speechLog.length = 0; }")


def assert_all_visible_images_and_svgs_valid(page: Page) -> None:
    broken = page.evaluate("""
() => {
  const issues = [];
  for (const img of document.querySelectorAll("img")) {
    const st = getComputedStyle(img);
    if (st.display === "none" || st.visibility === "hidden") continue;
    if (!img.complete || img.naturalWidth === 0) {
      issues.push("broken img: " + (img.getAttribute("src") || "<no src>"));
    }
  }
  for (const svg of document.querySelectorAll("svg")) {
    const st = getComputedStyle(svg);
    if (st.display === "none" || st.visibility === "hidden") continue;
    const r = svg.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const shapes = svg.querySelectorAll("path, circle, ellipse, rect, polygon, line, polyline").length;
    if (shapes < 1) {
      issues.push("empty svg (" + Math.round(r.width) + "x" + Math.round(r.height) + ")");
    }
  }
  return issues;
}
""")
    assert not broken, f"Invalid/broken artwork detected: {broken}"


def get_live_region_text(page: Page) -> str:
    return str(page.evaluate("""
() => {
  const els = document.querySelectorAll('[aria-live="polite"], [role="status"]');
  return Array.from(els).map(e => (e.textContent || "").trim()).filter(Boolean).join(" | ");
}
"""))


def is_color_cobalt(rgba: tuple[int, int, int, float] | None) -> bool:
    return rgba is not None and rgba[3] > 0.1 and rgba[2] > rgba[0] + 15


def is_color_rose(rgba: tuple[int, int, int, float] | None) -> bool:
    return rgba is not None and rgba[3] > 0.1 and rgba[0] > rgba[2] + 15


def same_origin(url_a: str, url_b: str) -> bool:
    """Return True iff two HTTP(S) URLs share exact scheme and netloc."""
    pa = urllib.parse.urlsplit(url_a)
    pb = urllib.parse.urlsplit(url_b)
    return (pa.scheme, pa.netloc) == (pb.scheme, pb.netloc)


def largest_main_svg_shapes(page: Page, *, min_dim: float = 48.0) -> int:
    """Count drawable shapes in the largest visible illustration <svg> inside <main> meeting min_dim."""
    return int(page.evaluate("""
(minDim) => {
  const root = document.querySelector("main") || document.body;
  let best = null;
  let bestArea = 0;
  for (const svg of root.querySelectorAll("svg")) {
    const st = getComputedStyle(svg);
    if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) === 0) continue;
    const r = svg.getBoundingClientRect();
    const area = r.width * r.height;
    if (area > bestArea && (r.width >= minDim || r.height >= minDim)) {
      best = svg;
      bestArea = area;
    }
  }
  if (!best) return 0;
  // Number cards mark each countable dot, so decorative shine strokes are not counted.
  const dots = best.querySelectorAll(".count-dot").length;
  if (dots) return dots;
  return best.querySelectorAll("path, circle, ellipse, rect, polygon, line, polyline").length;
}
""", min_dim))


_URL_KEYS_IN_MANIFEST = frozenset({
    "start_url", "scope", "src", "href", "audiourl", "slowurl", "imageurl", "url", "icon",
})
_JS_REGEX_PREFIX_KEYWORDS = frozenset({
    "return", "throw", "case", "in", "of", "typeof", "void", "delete",
    "new", "else", "yield", "await", "do", "export", "default",
})
_ES_IMPORT_RE = re.compile(
    r"""(?:^|[;\n\r\s}])import\s*['"]([^'"]+)['"]"""
    r"""|(?:^|[;\n\r\s}])(?:import|export)(?:\s+|(?=[{*]))[^'"`;]*?\bfrom\s*['"]([^'"]+)['"]"""
    r"""|\bimport\(\s*['"`]([^'"`]+)['"`]\s*\)"""
)
_SW_IMPORT_SCRIPTS_RE = re.compile(r"""\bimportScripts\s*\(([^)]*)\)""")
_SW_QUOTED_ABS_RE = re.compile(r"""(?P<q>['"`])(/[^'"`\r\n]+)(?P=q)""")


def _strip_js_comments(src: str) -> str:
    """Strip // and /* */ JS comments while preserving strings, template literals, and regex literals."""
    out: list[str] = []
    n = len(src)
    i = 0
    can_start_regex = True
    # Track template literal brace nesting so comments inside ${...} are stripped cleanly.
    template_brace_depths: list[int] = []

    def _consume_template_chunk(start_idx: int) -> int:
        nonlocal can_start_regex
        j = start_idx
        while j < n:
            ch = src[j]
            if ch == "\\" and j + 1 < n:
                out.append(src[j : j + 2])
                j += 2
                continue
            if ch == "`":
                out.append("`")
                can_start_regex = False
                return j + 1
            if ch == "$" and j + 1 < n and src[j + 1] == "{":
                out.append("${")
                template_brace_depths.append(0)
                can_start_regex = True
                return j + 2
            out.append(ch)
            j += 1
        return j

    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""

        # Line comment
        if ch == "/" and nxt == "/":
            i += 2
            while i < n and src[i] not in ("\n", "\r"):
                i += 1
            out.append(" ")
            continue

        # Block comment (preserve newlines for layout)
        if ch == "/" and nxt == "*":
            i += 2
            while i < n and not (src[i] == "*" and i + 1 < n and src[i + 1] == "/"):
                if src[i] == "\n":
                    out.append("\n")
                i += 1
            i = min(n, i + 2)
            out.append(" ")
            continue

        # Single- or double-quoted string literal
        if ch in ("'", '"'):
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                c = src[i]
                if c == "\\" and i + 1 < n:
                    out.append(src[i : i + 2])
                    i += 2
                    continue
                out.append(c)
                i += 1
                if c == quote:
                    break
            can_start_regex = False
            continue

        # Template literal start
        if ch == "`":
            out.append("`")
            i = _consume_template_chunk(i + 1)
            continue

        # Brace tracking for ${...} inside template literals
        if template_brace_depths:
            if ch == "{":
                template_brace_depths[-1] += 1
            elif ch == "}":
                if template_brace_depths[-1] == 0:
                    template_brace_depths.pop()
                    out.append("}")
                    i = _consume_template_chunk(i + 1)
                    continue
                template_brace_depths[-1] -= 1

        # Regex literal heuristic
        if ch == "/" and can_start_regex:
            out.append(ch)
            i += 1
            in_char_class = False
            while i < n:
                c = src[i]
                if c == "\\" and i + 1 < n:
                    out.append(src[i : i + 2])
                    i += 2
                    continue
                if c == "[":
                    in_char_class = True
                elif c == "]":
                    in_char_class = False
                elif c == "/" and not in_char_class:
                    out.append(c)
                    i += 1
                    while i < n and src[i].isalpha():
                        out.append(src[i])
                        i += 1
                    break
                elif c in ("\n", "\r"):
                    break
                out.append(c)
                i += 1
            can_start_regex = False
            continue

        # Identifiers / keywords
        if ch.isalpha() or ch in ("_", "$"):
            start = i
            i += 1
            while i < n and (src[i].isalnum() or src[i] in ("_", "$")):
                i += 1
            ident = src[start:i]
            out.append(ident)
            can_start_regex = ident in _JS_REGEX_PREFIX_KEYWORDS
            continue

        # Numbers
        if ch.isdigit():
            start = i
            i += 1
            while i < n and (src[i].isalnum() or src[i] in (".", "_")):
                i += 1
            out.append(src[start:i])
            can_start_regex = False
            continue

        out.append(ch)
        if not ch.isspace():
            can_start_regex = ch in "=([,{;:?!&|^~+-*%<>"
        i += 1

    return "".join(out)


def _canonical_rel_under_base(base_url: str, raw_url: str, *, context_url: str | None = None) -> str | None:
    """Resolve raw_url relative to context_url/base_url and return canonical relative path, or None if external."""
    base = base_url if base_url.endswith("/") else base_url + "/"
    base_parts = urllib.parse.urlsplit(base)
    resolved = urllib.parse.urljoin(context_url or base, raw_url)
    res_parts = urllib.parse.urlsplit(resolved)
    if (res_parts.scheme, res_parts.netloc) != (base_parts.scheme, base_parts.netloc):
        return None
    if not res_parts.path.startswith(base_parts.path):
        return None
    return res_parts.path[len(base_parts.path):]


def find_leading_slash_manifest_urls(data: Any, path: str = "$") -> list[str]:
    """Inspect only URL-bearing fields in JSON manifests (never IPA text like '/θ/')."""
    bad: list[str] = []
    if isinstance(data, dict):
        for k, v in data.items():
            kl = str(k).lower()
            child_path = f"{path}.{k}"
            if kl in _URL_KEYS_IN_MANIFEST and isinstance(v, str):
                s = v.strip()
                if s.startswith("/") and not s.startswith("//"):
                    bad.append(f"{child_path}={s!r}")
            else:
                bad.extend(find_leading_slash_manifest_urls(v, child_path))
    elif isinstance(data, list):
        for i, item in enumerate(data):
            bad.extend(find_leading_slash_manifest_urls(item, f"{path}[{i}]"))
    return bad


def scan_static_leading_slashes(page: Page, base_url: str, *, pages: tuple[str, ...] = ("", "check.html")) -> list[str]:
    """Scan HTML attrs, CSS url(...), manifests, linked JS + ES-module imports, and sw.js for leading-slash refs."""
    issues: list[str] = []
    css_urls: set[str] = set()
    js_queue: list[str] = []
    js_seen: set[str] = set()

    def _enqueue_js(rel_path: str) -> None:
        canon = _canonical_rel_under_base(base_url, rel_path)
        if canon and canon not in js_seen:
            js_seen.add(canon)
            js_queue.append(canon)

    for page_path in pages:
        goto_route(page, base_url, page_path, wait_until="networkidle")
        found = page.evaluate("""
() => {
  const bad = [];
  const css = [];
  const js = [];
  for (const el of document.querySelectorAll("script[src], link[href], img[src], source[src]")) {
    const val = el.getAttribute("src") || el.getAttribute("href") || "";
    if (val.startsWith("/") && !val.startsWith("//")) bad.push(val);
    if (el.tagName === "LINK" && /stylesheet/i.test(el.getAttribute("rel") || "") && val && !val.startsWith("http") && !val.startsWith("//")) {
      css.push(val);
    }
    if (el.tagName === "SCRIPT" && val && !val.startsWith("http") && !val.startsWith("//")) {
      js.push(val);
    }
  }
  return { bad, css, js };
}
""")
        for val in found["bad"]:
            issues.append(f"{page_path or 'index.html'}: {val}")
        for raw_css in found["css"]:
            if raw_css.startswith("/"):
                continue
            canon_css = _canonical_rel_under_base(base_url, raw_css)
            if canon_css:
                css_urls.add(canon_css)
        for raw_js in found["js"]:
            if raw_js.startswith("/"):
                continue
            _enqueue_js(raw_js)

    # Scan canonicalized CSS url(/...)
    css_urls.add("style.css")
    for rel_css in sorted(css_urls):
        r = page.request.get(url_for(base_url, rel_css))
        if r.status == 200:
            txt = r.text()
            for m in re.finditer(r"""url\(\s*['"]?(/[^/'")][^'")]*)['"]?\s*\)""", txt):
                issues.append(f"{rel_css}: url({m.group(1)})")

    # Scan JSON manifests (URL-bearing keys only; skip malformed JSON safely)
    for mpath in ("manifest.webmanifest", "audio/manifest.json", "pictures/manifest.json"):
        r = page.request.get(url_for(base_url, mpath))
        if r.status == 200:
            try:
                data = r.json()
            except ValueError:
                continue
            for hit in find_leading_slash_manifest_urls(data):
                issues.append(f"{mpath}: {hit}")

    # Scan linked JS modules (comment-stripped), recursively following relative ES-module imports, plus sw.js
    _enqueue_js("sw.js")
    asset_lit_re = re.compile(
        r"""(?P<q>['"`])(/[A-Za-z0-9_./-]+(?:\$\{[^}]*\}[A-Za-z0-9_./-]*)*\.(?:html|css|js|mjs|json|webmanifest|woff2?|svg|png|webp|mp3|wav))(?P=q)"""
    )
    base_norm = base_url if base_url.endswith("/") else base_url + "/"
    base_parts = urllib.parse.urlsplit(base_norm)
    while js_queue:
        rel_js = js_queue.pop(0)
        cur_url = url_for(base_url, rel_js)
        r = page.request.get(cur_url)
        if r.status != 200:
            continue
        code = _strip_js_comments(r.text())
        for m in asset_lit_re.finditer(code):
            issues.append(f"{rel_js}: {m.group(2)!r}")
        if rel_js == "sw.js":
            for m_sw in _SW_IMPORT_SCRIPTS_RE.finditer(code):
                for m_arg in _SW_QUOTED_ABS_RE.finditer(m_sw.group(1)):
                    val = m_arg.group(2)
                    if not val.startswith("//"):
                        issues.append(f"{rel_js}: importScripts {val!r}")
        else:
            for m_imp in _ES_IMPORT_RE.finditer(code):
                imp = (m_imp.group(1) or m_imp.group(2) or m_imp.group(3) or "").strip()
                if not imp or imp.startswith(("http://", "https://", "//", "data:")):
                    continue
                if imp.startswith("/"):
                    issues.append(f"{rel_js}: import {imp!r}")
                    continue
                resolved = urllib.parse.urljoin(cur_url, imp)
                res_parts = urllib.parse.urlsplit(resolved)
                if (
                    (res_parts.scheme, res_parts.netloc) == (base_parts.scheme, base_parts.netloc)
                    and not res_parts.path.startswith(base_parts.path)
                ):
                    issues.append(f"{rel_js}: escaping import {imp!r} -> {res_parts.path!r}")
                    continue
                child_rel = _canonical_rel_under_base(base_url, imp, context_url=cur_url)
                if child_rel and child_rel not in js_seen and child_rel.endswith((".js", ".mjs")):
                    js_seen.add(child_rel)
                    js_queue.append(child_rel)

    # Deduplicate preserving order
    return list(dict.fromkeys(issues))
