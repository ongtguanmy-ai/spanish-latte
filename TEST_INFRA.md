# Spanish Latte — E2E Test Infrastructure (`TEST_INFRA.md`)

Requirement-driven, opaque-box **Python Playwright** E2E suite (Tiers 1–4) verifying `PROJECT.md` and `ORIGINAL_REQUEST.md` — including the **Spain Spanish / Castilian (`es-ES`) dialect override** (`2026-12-29T14:57:00Z`). Built strictly on **Python 3.12 stdlib + preinstalled `playwright 1.65.2`** using `/opt/ms-playwright` Chromium (zero `pytest`, zero Node Playwright, zero extra browser installs, zero imports from app `js/*.js`).

## 1. Authoritative F1–F16 Feature Mapping

Uses Explorer 2's authoritative feature IDs across all Tier 1–4 test modules:

| ID | Feature | Primary Route(s) / Surface | Key Contract Anchors |
|---|---|---|---|
| **F1** | Dual-Door Landing | `#/` | Live calm workspace above fold, compact single-line header, Children/Adult doors, `sl1-prefs.lastDoor`, no login wall |
| **F2** | Children Track (C1–C6, 66 cards) | `#/child`, `#/child/<uId>/<mode>` | 6 units (`c1..c4, c6` = 10, `c5` = 16; total 66), zero reading required, Syllables ON, inline SVG countable 1–10 |
| **F3** | Adult Track (A1–A6, 60 cards) | `#/adult`, `#/adult/<uId>/<mode>` | 6 units (10 each; total 60), A1 Café & Spanish Latte flagship, Cobalt (`el`/`un`) vs Rose (`la`/`una`), self-directed jumps, A6 cognates & power verbs, `es-ES` default |
| **F4** | Discover Mode | `#/<track>/<uId>/discover` | Tap-to-hear, `1.0×`/`0.75×` Slow, Syllable & English toggles, echo-repeat local-only `MediaRecorder` mic, `new` -> `heard` |
| **F5** | Shared Phonics & Tricky Sounds Lab | `#/sound`, `#/<track>/sound` | 14 cards (5 vowels + 9 tricky sounds), minimal pair `pero` vs `perro`, Castilian *distinción* (`z`, `ce`/`ci` as soft *th*) & *yeísmo* (`ll` as *y*), NFC `pingüino` |
| **F6** | Listen & Tap Mode | `#/<track>/<uId>/listen` | Ear-first, no English during choice, Child `2 -> 3` / Adult `3 -> 4` at `box >= 3`, no `TOO_ALIKE`, gentle retry, soft highlight after 2 misses, same-visit miss guard |
| **F7** | Match Pairs Mode | `#/<track>/<uId>/match` | 4 pairs (8 tiles) Child / 6 pairs (12 tiles) Adult, no `TOO_ALIKE` on same board, gentle mismatch, `lang="es"` tiles |
| **F8** | Build the Phrase Mode | `#/<track>/<uId>/build` | Flagship A1 `Quiero un latte español con hielo, por favor.`, distractor `sin agua,`, tap-to-place, one-tap undo, full phrase audio |
| **F9** | Real-Life Mini-Dialogues | `#/<track>/<uId>/dialogue` | 6 scenarios (`a1`, `a2`, `a3`, `c1`, `c3`, `c4`), scene artwork, partner prompt (accepts Castilian `¿Qué te pongo hoy?` or `¿Qué te sirvo hoy?`), gentle `hintEn` |
| **F10** | Minimal Reward System (Anti-Bloat) | App-wide | Zero coins/gems/stars currency/streaks/hearts/shops/confetti/login walls; quiet `N of M ready` fill bars and calm completion copy |
| **F11** | Persistence, Dual Profiles & `LATTE1.` Backup/Restore | App-wide + `check.html` | Isolated `sl1-child`/`sl1-adult`/`sl1-prefs`, cross-tab safe writes, corrupt-state sanitization, `SecurityError` in-memory fallback, UTF-8 `LATTE1.` backup/restore |
| **F12** | Grown-Ups & Audio QA Console (`check.html`) | `check.html` | Keyboard-accessible link + 1.2s hold gate, dual mastery breakdown, Play/Slow + MP3 vs browser voice indicator, `"Sounds wrong"` flagging, mic kill-switch, AI prompt, double-tap reset |
| **F13** | Audio Fallback & SFX Resilience | App-wide + `check.html` | `audio/manifest.json` resilience (404/empty/corrupt/500 MP3), Web Speech cascade **`es-ES` -> `es-MX` -> `es-419` -> `es-US` -> `es`**, async `voiceschanged`, stale-cancel, timeout guard, `NotAllowedError`, `visibilitychange` |
| **F14** | Responsive Mobile & Desktop Layout | All routes | `1280×800`, `390×844`, `768×1024`, `844×390`, `320×568`, zero horizontal overflow, `>= 44×44` px touch targets, `>= 13px` text, fluid wrapping, zoom allowed |
| **F15** | Accessibility & Keyboard Navigation | All routes | `<html lang="en">`, `lang="es"` on Spanish spans, accessible names, `ArrowLeft`/`ArrowRight`/`Space`/`S`/`1–4`, `:focus-visible`, `aria-live="polite"`, `prefers-reduced-motion`, WCAG AA `>= 4.5:1` contrast, keyboard-only `check.html` flow |
| **F16** | PWA, Offline SW & Subpath Hosting (`/spanish-latte/`) | Root `/` & `/spanish-latte/` | Relative `manifest.webmanifest`, valid PNG icons `192`/`512`/`maskable`, zero leading-slash asset paths, SW activation & offline reload (`index.html`, `check.html`, deep hash), zero subpath leaks |

## 2. File Layout (`tests/e2e/`)

```text
tests/e2e/
├── __init__.py                # Package marker
├── registry.py                # TestCase, @test(...), VALID_FEATURES = F1..F16, unique ID check, deterministic (tier, test_id) sort
├── server.py                  # StaticAppServer (ThreadingHTTPServer 127.0.0.1:0, root / & subpath, leak trap, explicit MIME dict, traversal guards)
├── selectors.py               # Centralized routes, STORAGE_KEYS, BACKUP_PREFIX, PALETTE, resilient ARIA/role/label/text regexes
├── helpers.py                 # TestEnv, ConsoleTracker, fault injectors, browser API spies, LATTE1. codec, em-dash/font/tabular-nums/overflow/touch/contrast/5-layer anti-bloat/SW helpers, embedded 1x1 PNG
├── run_e2e.py                 # Dual-invocation CLI runner (sys.path strips tests/e2e/ to avoid shadowing stdlib selectors), strict exit codes, atomic JSON output
├── tier1_core_tracks.py       # 26 Tier 1 tests (F1-F5)
├── tier1_modes_audio.py       # 26 Tier 1 tests (F6-F10)
├── tier1_state_pwa_check.py   # 32 Tier 1 tests (F11-F16)
├── tier2_core_tracks.py       # 26 Tier 2 tests (F1-F5)
├── tier2_modes_audio.py       # 26 Tier 2 tests (F6-F10)
├── tier2_state_pwa_check.py   # 32 Tier 2 tests (F11-F16)
├── tier3_pairwise.py          # 20 Tier 3 cross-feature pairwise tests (T3-01..T3-20)
└── tier4_scenarios.py         # 10 Tier 4 end-to-end journey tests (T4-01..T4-10)
```

*(Dual invocation works cleanly via both `python3 tests/e2e/run_e2e.py` and `python3 -m tests.e2e.run_e2e`; `run_e2e.py` strips its script directory from `sys.path` before adding repo root so `tests/e2e/selectors.py` never shadows Python stdlib `selectors`.)*

## 3. CLI Contract & Exit Codes (`run_e2e.py`)

| Flag | Default | Behavior |
|---|---|---|
| `--tier {all,1,2,3,4}` | `all` | Filter by tier (`all` or `1`..`4`). |
| `--base-url URL` | `None` | External `http(s)` server URL (incompatible with `--root`). Preserves URL path + trailing `/` when `--subpath` is omitted so `/spanish-latte/spanish-latte/` cannot occur. |
| `--subpath PATH` | `None` | Mount subpath (falls back to `/` or `--base-url` path; normalized to leading & trailing `/` after percent-decoding; rejects `..`, `.`, `?`, `#`, `\`, `\x00`, `%2f`, whitespace/control chars). |
| `--list` / `--dry-run` | `False` | Print matched IDs, tier counts, feature membership counts, and total. Skips server, browser, and `--json-out` writes. |
| `--feature F1..F16` | all | Repeatable or comma-separated, case-insensitive (`f3` -> `F3`). Invalid or empty ID/chunk (e.g. `"F1, , F2"`) exits `2`. |
| `--test PATTERN` | `None` | Case-insensitive `fnmatch` (if `*`, `?`, `[` present) or substring match on `test_id` or `title`. Empty/whitespace-only pattern exits `2`. |
| `--root DIR` | repo root | Webroot override for ephemeral server (incompatible with `--base-url`). |
| `--fail-fast` | `False` | Stop on first non-`PASS`, mark remaining `NOT_RUN`. |
| `--timeout MS` | `10000` | Sets Playwright `expect`, action, and navigation timeouts. |
| `--json-out PATH` | `None` | Atomic UTF-8 JSON report write (`.tmp` + `os.replace`, creates parent dir; skipped on `--dry-run`; empty string exits `2`). |
| `--headed` | `False` | Launch Chromium visibly instead of headless. |
| `--verbose` | `False` | Print `[RUN ]` lines, server access logs, and full tracebacks. |

- **Exit codes**:
  - `0`: `matched >= 1` AND 100% `PASS` (`failed == errors == skipped == not_run == 0`)
  - `1`: any `FAIL`, `ERROR`, `SKIP`, or `--fail-fast` `NOT_RUN`
  - `2`: CLI validation error, `--root` + `--base-url` conflict, unknown/empty `--feature` (validated per flag occurrence and per comma-separated chunk), empty/whitespace `--test`, invalid `--base-url` (bad port, missing host, query/fragment incl. trailing `?`/`#`), invalid/encoded-traversal/whitespace/`%2f` `--subpath` (5-pass decode cap), `--json-out` empty/blank or pointing to an existing directory or under a non-directory file parent, or `0` matched tests
  - `130`: `KeyboardInterrupt` (after clean browser + server shutdown)
- **Exception ordering**: `TestSkipError` -> `SKIP`; `(AssertionError, PlaywrightTimeoutError)` -> `FAIL`; `PlaywrightError` / other `Exception` -> `ERROR` (`PlaywrightTimeoutError` caught before `PlaywrightError`). Tracebacks on `ERROR` print to stdout and persist in `--json-out` (`"traceback"`).
- **Subpath auto-mount (`needs_subpath`)**: Tests declaring `needs_subpath="/spanish-latte/"` (`T1-F16-03`, `T2-F16-02`, `T3-15`, `T3-20`) automatically spin up a dedicated `StaticAppServer(webroot, subpath="/spanish-latte/")` in ephemeral mode whenever `--subpath` differs from the required subpath (including `/` or `/other/`), guaranteeing real subpath leak/redirect checks. External `--base-url` runs on a different subpath attach an informative note.
- **Autoplay policy**: Chromium launches with `--no-sandbox` and `--disable-dev-shm-usage` only — **no** global `--autoplay-policy=no-user-gesture-required` flag, preserving realistic gesture-unlock testing.

## 4. Ephemeral Subpath Server (`server.py`)

- `StaticAppServer(webroot, subpath="/", verbose=False)` binds `ThreadingHTTPServer(("127.0.0.1", 0))` with daemon worker threads and silences benign client-disconnect `BrokenPipeError`/`ConnectionResetError` stderr tracebacks.
- Strict teardown order: `httpd.shutdown()` -> `thread.join(timeout=5.0)` -> `httpd.server_close()`.
- **Subpath leak trap**: When `subpath != "/"`, exact `path == subpath.rstrip("/")` returns `301 Location: {subpath}` preserving any `?query` string (GitHub Pages redirect parity). Any path outside `subpath` (e.g. `/js/app.js`, `/spanish-latte-other/`) appends `(method, path, 404)` to lock-protected `blocked_leaks` and returns `404`.
- **Traversal & dotfile guard**: Rejects `\x00` and `\` (`400`) and `..` segments across raw, single-, and double-decoded HTTP paths (`403`; `normalize_subpath` loops percent-decoding up to 5 passes to fixed point, builds the canonical subpath from the decoded string so `%2D` -> `-` and `%C3%A9` -> `é`, and rejects both `.`/`..`, `%2f`, `?`, `#`, `\`, `\x00`, and whitespace/control chars), rejects double slashes (`//`, both internal and leading via `raw_requestline` inspection prior to Python 3.12's `BaseHTTPRequestHandler` collapse) with `404` (note: under subpath `/spanish-latte/`, origin-form `GET //spanish-latte/` returns `404` with `leak_delta=0` after Python 3.12 path collapse, whereas abs-URI `//spanish-latte/` and `//spanish-latte` return `404` with `leak_delta=1`), enforces `candidate.is_relative_to(webroot)`, and blocks `.git`, `.agents`, and `.env*` **case-insensitively** (`404`, including symlink targets), while permitting `.nojekyll`.
- **Methods & headers**: Shares `_serve(send_body=...)` across `GET`/`HEAD`, answers `OPTIONS` with `204` + `Allow: GET, HEAD`, and rejects `POST`/`PUT`/`DELETE`/`PATCH` with `405` + `Allow: GET, HEAD`. Always emits `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`, with **no** `COOP`/`COEP` headers.
- **Explicit `MIME_TYPES`**: `.html`/`.htm` `text/html; charset=utf-8`, `.css` `text/css; charset=utf-8`, `.js`/`.mjs` `application/javascript; charset=utf-8`, `.json` `application/json; charset=utf-8`, `.webmanifest` `application/manifest+json; charset=utf-8`, `.woff2` `font/woff2`, `.svg` `image/svg+xml`, `.png` `image/png`, `.webp` `image/webp`, `.mp3` `audio/mpeg`, `.wav` `audio/wav`, `.ico` `image/x-icon`, `.txt` `text/plain; charset=utf-8`, fallback `application/octet-stream`.

## 5. Browser Contexts, Spies, Fault Injectors & Quality Helpers (`helpers.py`)

- **`ConsoleTracker`**: Attached to every page opened via `TestEnv`. Tracks `pageerror`, `console.error` (separating `msg.text` from Chromium `msg.location["url"]`), `requestfailed`, HTTP `>= 400`, and `server.blocked_leaks` delta. Rejects whitespace-only `substr` via `.strip()` across `allow_*` and `expect_fault(...)`. `expect_fault(status=... / request_failed=... / console=... / pageerror=...)` requires non-empty stripped `substr`; `resource_only=True` matches strictly against explicit Chromium resource-load errors (`Failed to load resource` / `the server responded with a status of` / `net::ERR_`) with non-empty `msg.location["url"]` containing `substr` — never falling back to `substr in text` when `url` is empty. **No global `/favicon.ico` suppression.** Checked only when the test body itself succeeds so primary errors are never masked.
- **Viewport presets**: Desktop `1280×800`, Mobile touch `390×844` (`has_touch=True, is_mobile=True`), Tablet `768×1024`, Landscape `844×390`, Narrow `320×568`, `reduced_motion="reduce"`, `service_workers="block"` for route fault-injection contexts.
- **Route fault injectors** (zero `time.sleep()` inside sync route callbacks): `inject_status`, `inject_json`, `inject_corrupt_body`, `inject_bytes`, `inject_abort`.
- **Init-script spies** (pure browser API stubs): `install_speech_spy` (configurable unordered voices defaulting to `es-ES`/`es-MX`/`es-419`/`en-GB`, async `voiceschanged`, `cancel` count, `hang_utterances` timeout guard test), `install_missing_speech`, `install_audio_context_spy` (optional `NotAllowedError` rejection), `install_media_recorder_spy` (`ok`/`deny`/`missing`), `install_throwing_storage` (throws `SecurityError` on `getItem`/`setItem`/`removeItem`/`clear`/`key`/`length`), `install_date_offset` (persists offset across `page.reload()` via `sessionStorage` without touching `localStorage`), `install_slow_fetch_control`, `install_upload_recorder`.
- **`LATTE1.` codec**: `encode_latte1(child, adult, prefs)` intentionally preserves raw UTF-8 bytes without auto-normalizing to NFC (so NFD preservation/rejection tests stay faithful). `decode_latte1(code)` rejects whitespace after `LATTE1.` (leading, internal, or trailing), validates strict unmixed base64 or base64url (`validate=True`, canonical re-encode catches non-zero unused padding bits, rejects `NaN`/`Infinity` via `parse_constant` and duplicate JSON keys via `object_pairs_hook`), and requires integer `v == 1` (`type(v) is int`, rejecting `True`/`1.0`) with dict `child`, `adult`, and `prefs` fields.
- **Em-dash check**: `check_em_dashes(page)` inspects `document.title`, visible DOM text nodes (excluding `<script>`, `<style>`, `<noscript>`, `<template>`, `<textarea>` to prevent double-reporting, `[hidden]`, `aria-hidden="true"`, hidden/opacity-0 elements), visible `<input>`/`<textarea>` values (non-password), plus visible `aria-label`/`title`/`placeholder`/`alt`, returning `ui_em_dashes` and `es_em_dashes` separately.
- **Typography & layout checks**: `check_andika_loaded` (verifies `document.fonts` loaded face + zero external Google Fonts requests), `check_tabular_nums`, `assert_no_horizontal_overflow` (`scrollWidth <= min(clientWidth, innerWidth, viewport_width) + 1px`, catching overflow even under `is_mobile=True`), `assert_min_touch_targets` (`>= 44×44` px), `assert_wcag_contrast` (anchored `parse_rgb` supporting `.5`, rejecting mixed `%`/int, clamping RGB/alpha; Canvas 2D sentinel check for `oklch()`; refuses non-solid `backgroundImage` gradients/`url(...)` including grandparent gradients beneath any ancestor with `opacity < 1`; refuses `opacity`/`brightness`/`contrast`/`invert`/`grayscale`/`hue-rotate`/`blur`/`saturate`/`sepia`/`url()` filters, non-`none` `backdrop-filter`, and non-`normal` `mix-blend-mode`; group-composites ancestor `opacity` accurately; WCAG 2.1 `0.04045` luminance formula).
- **5-layer `assert_no_reward_bloat`**:
  1. `localStorage` schema audit (inspects ALL keys, JSON payloads, nested string values like `"10 coins"`, and non-JSON string values like `"daily_streak=5"`; splits camelCase/snake_case/digit boundaries plus forbidden bigrams like `last_day`/`daily_goal`/`day_streak`; flags `c1_star`/`c1_points`/`c1_last_day` while exempting legitimate Spanish vocab IDs like `c6_estrella` and `c6_la_estrella`).
  2. UI chrome/HUD scan (`<header>`, `<nav>`, dialogs, toolbars, buttons/links, `h1`–`h3`, HUD/badge class selectors in `<main>`, fixed/sticky overlays, plus `aria-label`/`title`; does NOT skip visually rendered `aria-hidden="true"` elements; catches `Coins: (10)`, `Level 99`, `Trophy`, `Hearts`, `Sign up`, `Create an account`, `Collect coins`, `Claim reward`, `Out of energy`, bare `Shop`, and English reward tokens even inside `[lang^="es"]`).
  3. Vocabulary-safe visible prose + global visible `aria-label`/`title` check (walks visually rendered DOM including visible `aria-hidden="true"`; allows `la estrella`, `Buenos días`, `Numbers, Time & Shopping`, negated auth copy like `"No sign-in / log-in needed."`, and everyday prose `"pay in a shop"` / `"coffee shop"` in L3 only; catches `Achievements`, `Daily goal`, `Leaderboard`, `Trophy`, `Hearts`, `Level 99`, `5 ★`, `aria-label="10 coins"`, `title="3-day streak"`, streak guilt, and login walls).
  4. Confetti/particle storm check (checks active `data-confetti`/`data-particle` attributes ignoring `"false"`/`"0"` on canvases and containers, visible `<canvas>` `>= 12%` area or `>= 350×250` or banner `>= 75%` viewport span × `>= 80px`, overlay canvases `>= 10%` or `pointer-events: none`, confetti class/id names, and `fixedTiny >= 10` / `absOverlayTiny >= 10` / `absTiny >= 15` tiny `<= 48×48` elements incl. fixed `<svg>`, excluding non-overlay progress dots).
  5. Header/nav numeric/icon badge check (`a`/`button`/`p`/`span`/`div`/`b`/`strong`/`li`/`small`/`sup`/`sub`/`output` plus `svg text`; catches `.badge` inside unit links/buttons, `<span><svg/> 7d</span>`, `<span>🔥</span><span>7 days</span>`, `aria-label="Level 99"`, bare `<button>7</button>`; allows pure progress fractions `0 of 10 ready`/`practised`/`heard`/`new`, unit-labeled controls, and non-badge numbered unit/nav links like `<a href="#/adult/a1"><span>1</span><span>Café</span></a>`).
- **Leading-slash asset scanner**: `scan_static_leading_slashes` waits `networkidle` per scanned page, strips JS `//` and `/* */` comments with a string/template/regex-aware lexer, inspects HTML attributes, CSS `url(...)`, URL-bearing JSON manifest fields only (never flagging IPA `"/θ/"`), backtick template asset literals, minified no-space `import`/`export ... from`, escaping relative `import('../../outside.js')`, and extensionless `sw.js` `importScripts('/...')`.
- **SW & offline helpers**: `wait_for_sw_ready_and_controlled(page, base_url)` + `reload_offline(page)` / `goto_offline(page, url)` using `wait_until="networkidle"`. `largest_main_svg_shapes(page, min_dim=48.0)` strictly requires `r.width >= min_dim || r.height >= min_dim` (returning `0` on lone tiny icon SVGs). `strip_syllable_dots` strips middle-dot `·` (`U+00B7`) separators before word checks.
- **Embedded asset**: `TINY_PNG_BYTES` (valid 1×1 PNG) for `T4-08`/`T4-09` with zero extra fixture files on disk.

## 6. Resilient Selector Ladder & M5 Ambiguity Handling (`selectors.py`)

1. ARIA role + accessible name (`get_by_role`, `get_by_label`)
2. Semantic attributes (`aria-pressed`, `aria-live="polite"`, `a[href*="check.html"]`, `[data-clip-id]`)
3. Language & structural semantics (`[lang^="es"]`, `<header>`, `<main>`, `<textarea>`, `<svg>`/`<img>`)
4. Tolerant regexes (`RE_ADULT_DOOR` excluding `check.html`, `colou?rs?`, `0\.75\s*[x×]`, `RE_SHAMING`, `RE_PROGRESS_FRACTION`, `RE_ECHO`; note the Castilian `pongo|sirvo` café prompt matcher sits inline in `tier1_modes_audio.py:652`, not in `selectors.py`)
5. Optional `data-*` fallbacks (`[data-unit]`, `[data-choice]`, `[data-tile]`) without hard-requiring uncontracted `data-testid`s.

Key M5 adaptations:
- `T1-F06-03` / `T3-03` / `T3-04` / `T4-03` walk Discover across all cards in the target unit (C1/A1) to collect every live card ID written by the app before cloning the runtime card schema with `box: 3` (zero hardcoded guessed IDs, resilient to round shuffle order).
- `T2-F12-06` & `T3-19` verify empty-manifest baseline rows (`mp3 == 0`, `browser >= 2`), then inject mocked `audio/manifest.json` and assert per-row MP3 badge delta `>= 1` after `audio/manifest.json` response + render.
- `T2-F12-01` targets the hold-1.2s control explicitly via `page.clock.install()` + 400ms early release.

## 7. Test Count Matrix (Verified Total: **198 Unique Tests**)

### By Tier

| Tier | Description | Unique Tests |
|---|---|---|
| **Tier 1** | Happy-path contract verification (`>= 5` per feature F1–F16) | **84** |
| **Tier 2** | Boundary, fault, & corner cases (`>= 5` per feature F1–F16) | **84** |
| **Tier 3** | Cross-feature pairwise integration (`T3-01`..`T3-20`) | **20** |
| **Tier 4** | Real-world end-to-end journeys (`T4-01`..`T4-10`) | **10** |
| **Total** | | **198** |

### By Feature (Membership Counts — T3/T4 and multi-feature T1/T2 tests span multiple IDs)

| Feature | Tier 1 | Tier 2 | Tier 3 | Tier 4 | Total Membership |
|---|---|---|---|---|---|
| **F1** Dual-Door Landing | 5 | 6 | 2 | 2 | 15 |
| **F2** Children Track (C1–C6, 66 cards) | 7 | 8 | 2 | 3 | 20 |
| **F3** Adult Track (A1–A6, 60 cards) | 6 | 7 | 2 | 4 | 19 |
| **F4** Discover Mode | 8 | 8 | 4 | 4 | 24 |
| **F5** Shared Phonics & Tricky Sounds Lab | 5 | 5 | 1 | 1 | 12 |
| **F6** Listen & Tap Mode | 8 | 9 | 4 | 4 | 25 |
| **F7** Match Pairs Mode | 6 | 5 | 1 | 1 | 13 |
| **F8** Build the Phrase Mode | 5 | 5 | 1 | 1 | 12 |
| **F9** Real-Life Mini-Dialogues | 5 | 8 | 1 | 3 | 17 |
| **F10** Minimal Reward System (Anti-Bloat) | 10 | 7 | 1 | 3 | 21 |
| **F11** Persistence, Dual Profiles & `LATTE1.` | 12 | 17 | 6 | 6 | 41 |
| **F12** Grown-Ups & Audio QA Console (`check.html`) | 9 | 11 | 4 | 5 | 29 |
| **F13** Audio Fallback & SFX Resilience | 10 | 9 | 6 | 3 | 28 |
| **F14** Responsive Mobile & Desktop Layout | 5 | 6 | 2 | 0 | 13 |
| **F15** Accessibility & Keyboard Navigation | 7 | 8 | 2 | 2 | 19 |
| **F16** PWA, Offline SW & Subpath Hosting | 5 | 6 | 4 | 4 | 19 |
