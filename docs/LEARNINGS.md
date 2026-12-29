# Spanish Latte Learnings

Reusable conventions, empirical gotchas, and media-pipeline notes distilled from `My-Phonics`, `the-panda-house`, `why-machine`, and local VM checks.

## 1. Patterns Inherited from Sibling Apps

- **Zero-dependency static PWA**: Plain HTML5, CSS3, ES modules (`"type": "module"`), `.nojekyll`, and relative `./` paths in `manifest.webmanifest`, `index.html`, `style.css`, and `sw.js` let GitHub Pages serve from subpaths (such as `/spanish-latte/`) without a bundler.
- **Dual-door architecture**: Borrowed from `the-panda-house` (`small`/`big` doors) and `why-machine` (two independent profiles). Storing `sl1-child` and `sl1-adult` separately keeps progress clean on shared family devices.
- **Defensive state & portable backup**: `readState()` drops unknown keys, `NaN`, or malformed values silently without crashing. Backup codes (`LATTE1.<base64-utf8>`) copy and paste cleanly across devices with zero servers or accounts.
- **Tactile daylight UI**: Rounded espresso-ink borders and lip shadows feel warm and legible for children; calming border weight (`1.5px`) and tint (`#8A7160`) keeps the Adult door crisp and editorial without inventing a second layout.
- **Grown-ups & audio QA page (`check.html`)**: Inherited from `the-panda-house`. Adding a normal keyboard-focusable link alongside the 1.2s press-and-hold gesture ensures desktop adult learners and keyboard users can reach settings effortlessly.
- **House tone**: British English (`en-GB`: `colour`, `practise`, `toilet`, `favourite`, `licence`), short friendly sentences, zero em-dashes or spaced en-dashes, and zero shaming feedback (`wrong` / red buzzers).
- **Anti-bloat rule**: Calm progress bars and 3-step Leitner mastery marks beat coins, streaks, and confetti for sustained learning.

## 2. Self-Hosted `Andika` Font Gotchas

Verified empirically with Chromium CDP `CSS.getPlatformFontsForNode` against the 4 SIL OFL 1.1 WOFF2 files copied from `ongtguanmy-ai/the-panda-house`:

- **Uncomposable combining diacritics fall back due to trimmed `unicode-range`**: `fc-query` confirms `U+0301`, `U+0303`, `U+0304`, `U+0308`, and `U+0329` **are** present in all 4 raw WOFF2 cmaps. However, uncomposable sequences such as `x\u0301` fall back (e.g., to `Liberation Serif` in Chromium) because `style.css`'s `unicode-range` omits `U+0300-036F`. Chromium/HarfBuzz composes standard Spanish NFD sequences (such as `a\u0301`) back into `Andika` during shaping, though **UTF-8 NFC remains mandatory** for storage, TTS, and string matching so every platform and comparison behaves identically.
- **Horizontal arrows `←` (`U+2190`) and `→` (`U+2192`) are missing**: They fall back to a monospace system font. Use inline SVG chevrons/arrows for navigation buttons instead of Unicode arrow characters.
- **`latin-ext` must appear before `latin` in `style.css`**: CSS Fonts checks the last matching `@font-face` first for overlapping codepoints (`U+0100`, `U+0178`, `U+02BC`). Listing `latin-ext` first ensures pure Spanish pages download only `andika-latin-400` and `andika-latin-700` (~38.7 KB total) and leave both 81 KB `latin-ext` files unloaded.
- **Trimmed `unicode-range`**: `U+2215` (plus `U+2190` and `U+2192`) are genuinely absent from the raw `latin` WOFF2s (`andika-latin-400-normal.woff2` and `andika-latin-700-normal.woff2`). `U+0304`, `U+0308`, and `U+0329` are present in the raw cmaps but deliberately omitted from `style.css`'s `latin` `unicode-range` (keeping `U+0300-036F` out because Spanish text is strictly NFC).
- **Tabular digits**: `11111` and `88888` already share equal widths in Andika, and we still apply `font-variant-numeric: tabular-nums` to protect fallback fonts.

## 3. WCAG 2.1/2.2 Colour Contrast & UI Gotchas

- **Caramel `#B87A14` fails AA for text**:
  - `#B87A14` on crema `#FAF3E8` is `3.27:1` (fails `4.5:1` normal text).
  - White `#FFFFFF` on `#B87A14` is `3.60:1` (fails `4.5:1` normal text).
  - **Fix**: Use `--caramel-fill: #B87A14` strictly for non-text accents or backgrounds paired with espresso ink `#2B1B12` (`4.60:1`). Use **`--caramel-ink: #8A5808`** for accessible text (`5.47:1` on crema, `6.03:1` on white) and white-text button fills (`6.03:1`).
- **Calmed Adult borders & cinnamon rule**: `#D7C7B2` is only `1.47:1` on `#F7F1E7` (fine for decorative divider rules, fails WCAG 1.4.11 UI boundaries). Use **`#8A7160`** (`4.05:1` on adult background, `4.55:1` on white) for Adult borders, and **`--border-ui: #8F7868`** (`3.48:1` minimum on `--surface-soft` and `3.01:1` on `--track-bg`, passing WCAG 1.4.11 `>= 3.0:1`) for controls, progress tracks, and hollow mastery dots. Also note `--cinnamon: #B84724` is `4.44:1` on `--surface-soft` (use for fills/borders only, and `--cinnamon-deep: #9B3A1B` at `5.84:1` min for text).
- **Feminine exception `el agua`**: `card.article` is `'el'` while `card.gender` is `'f'`. Always bind Cobalt (`#1F5E8C`) vs Rose (`#A83B4A`) styling to `card.gender`, never `card.article`.
- **Syllable check trap**: When verifying `syllables[]`, strip a single leading article (`el`/`la`/`un`/`una`) before collapsing spaces and join `syllables` with `''` (never `' '`), so words starting with syllable `la` (like `lata`) are not stripped by mistake.
- **Motion and contrast hygiene**: Never use `transition: all`, never set global `animation-duration: 0.01ms`, never lock `html`/`body` with `overflow-x: hidden`, avoid fixed heights on text containers, and include `@media (forced-colors: active)` fallbacks because `box-shadow` and background fills vanish in Windows High Contrast.

## 4. Castilian (`es-ES`) Dialect Notes

- Prefer Spain vocabulary and phrasing: `marrón` (not `café` for brown), `el zumo` (not `jugo`), `todo recto` (not `todo derecho`), `la reserva` (not `reservación`), `el móvil` (not `celular`), `vale`, `¿qué te pongo?`, `un cortado`, `un café bombón`, euros, and `vosotros` (`habláis`, `coméis`, `vivís`).
- Phonetic guides and Phonics Lab follow **Castilian *distinción***: `z` and `ce`/`ci` use soft unvoiced `th` (as in *think*), `j` and `ge`/`gi` use firmer `kh` (like Scottish *loch*), and `ll` uses modern *yeísmo* (`y`).
- Web Speech voice fallback order: `es-ES` -> `es-MX` -> `es-419` -> `es-US` -> `es`.
- Carrier phrases for bare phonics consonants (`eñe, niño, mañana`, `erre, perro, correr`, `zeta, zumo, azul, azúcar`) prevent TTS engines from pronouncing clipped or anglicised isolated letters.

## 5. Local Environment Gotchas

- **Playwright `ffmpeg-linux` is video-only**: `/opt/ms-playwright/ffmpeg-1013/ffmpeg-linux` is compiled with `--disable-everything` (no MP3/AAC encoders, no `atempo` or `loudnorm` audio filters). Always test `ffmpeg -filters | grep -q '\batempo\b'` before treating `ffmpeg` as audio-capable. Do not wire Playwright's binary into `tools/generate_audio.py`.
- **Keep `~/.bashrc`'s `case $- in` guard intact**: Non-interactive shells rely on that guard to skip interactive prompts. Tool directories (`/opt/nvm/current/bin`, `/opt/pyenv/shims`, `/opt/pipx/bin`, `/opt/antigravity/bin`) are already on `PATH` here, so `scripts/setup_env.sh` stays read-only and never mutates `~/.bashrc`.
- **Python packages**: `Pillow` and `playwright` are pre-installed; `requests`, `httpx`, `elevenlabs`, and `google-genai` are not. Offline CLIs in `tools/` should use Python stdlib `urllib.request` + `Pillow` for zero extra installs.

## 6. Dec 2026 Media API Gotchas

### ElevenLabs (for `tools/generate_audio.py`)
- **`eleven_v4` has no `speed` parameter**: Do not send `speed` in requests to `eleven_v4`. Stick to `eleven_multilingual_v2` / `eleven_flash_v2_5` where supported, and generate **one `1.0x` MP3 per clip**; runtime Slow mode (`0.75x`) uses pitch-preserved playback (`preservesPitch = true`).
- **`401 quota_exceeded` abort**: Stop the batch cleanly on `401` or `quota_exceeded` without retrying, and use bounded backoff on `429`.
- **Prefer Castilian (`es-ES`) voices**: Inspect `GET /v1/voices` dynamically and favour voices tagged for Spain/Castilian Spanish (`es-ES` accent or locale), passing `language_code: "es"` and NFC text.
- **Preflight first**: Run `GET /v1/user/subscription` and support `--dry-run`, `--only`, and `--max-chars` so users always see exact character cost before spending credits.

### Gemini Nano Banana 3 (for `tools/generate_images.py`)
- **Endpoint & format**: Use `v1beta` with `image_size: "1K"`, `background: "transparent"`, `mime_type: "image/png"`, and `thinking_level: "minimal"` (if supported by the chosen Nano Banana 3 endpoint variant).
- **Do not set `max_output_tokens`**: Omit it on image-generation requests so responses are never truncated or rejected.
- **Long timeout**: Set HTTP timeout to `300s`; image synthesis can run slowly under load.
- **Paid Tier recommended**: Nano Banana 3 image generation requires Paid Tier `GEMINI_API_KEY` billing; free keys typically fail quota checks.
- **Keep exact SVG counts**: Never replace `count_1` to `count_10` with generated images, because image models can draw the wrong number of objects.
- **Never expose keys in the browser**: Both `ELEVENLABS_API_KEY` and `GEMINI_API_KEY` live exclusively in local env vars / `.env` (gitignored) for offline `tools/*.py` runs.
