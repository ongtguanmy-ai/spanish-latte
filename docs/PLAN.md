# Spanish Latte Plan

A calm, visual, dual-door **Spain Spanish (`es-ES`, Castilian)** learning web app for both **children** and **adults**. Built in the same zero-dependency HTML5, CSS3, ES-module, offline-first PWA spirit as `My-Phonics`, `the-panda-house`, and `why-machine`.

## 1. Product Goals

- **Children-style learning for everyone**: Adults learn faster when ideas start with clear pictures, real sound, colour-coded beats, and zero grammar jargon. Spanish Latte applies that exact picture-first, sound-first approach to both doors.
- **Two doors, one calm roof**:
  - **Children door (`child`)**: Picture-first, spoken-first, zero reading needed to play, 2 choices (growing to 3 once a card reaches `box >= 3`), short visits, syllable colours on by default, and an optional echo-repeat microphone.
  - **Adult door (`adult`)**: Same intuitive clarity, plus crisp spelling with blue `el` / rose `la` gender cues, practical everyday chunks led by **A1 Café & Spanish Latte**, optional English toggle (hidden during choices), Cognates Bridge, Power Verb Tiles (including `vosotros`), 3 choices (growing to 4), self-directed unit jumps, and light Latin American comparison notes.
- **Target dialect: Spain Spanish / Castilian (`es-ES`)**:
  - Peninsular *distinción*: `z` and `c` before `e`/`i` sound like a soft English `th` (as in *think*).
  - Firmer Castilian `j` and `g` before `e`/`i` (`kh`, like Scottish *loch*).
  - Modern *yeísmo* (`ll` shares the gentle `y` sound).
  - Natural Peninsular vocabulary and phrasing: *zumo* (juice), *marrón* (brown), *todo recto* (straight ahead), *la reserva* (booking), *el móvil* (mobile phone), *vale* (okay), *¿qué te pongo?* (what can I get you?), *cortado* / *café bombón*, euros, and *vosotros* where informal plural applies.
  - Light optional Latin American footnotes appear sparingly in Adult notes only where genuinely helpful.
- **British English (`en-GB`) UI copy**: Warm, plain English, zero em-dashes, no shaming language.

## 2. Minimal Reward Contract

Spanish Latte stays intentionally quiet so learners focus on hearing, understanding, and using Spanish.

- **Not built here**: coins, gems, star currency, shops, wardrobes, sticker charts, daily streak counters, streak guilt, lives/hearts timers, loot wheels, confetti blasts, trophy pop-ups, leaderboards, or login walls.
- **Included instead**:
  - Quiet unit fill bar (`4 of 10 ready`).
  - Calm 3-step mastery mark derived from Leitner spaced repetition (`new`, `heard`, `practiced`, `ready`), always paired with plain text labels.
  - Gentle tactile press feedback and soft optional synthesized chimes (with a mute toggle).
  - Understated completion card (`"Unit ready. Try Café next?"`).

## 3. Pedagogy & Curriculum (`js/words.js`)

| Group | Units | Cards | Highlights |
|---|---|---:|---|
| Children (`c1` to `c6`) | 6 | 66 | Hello & Feelings, Colours & Rainbow (`marrón`), Animals at the Zoo, Yummy Fruit & Snacks (`el agua` feminine exception, *zumo* note), Count to Ten & Family (`count_1` to `count_10` exact SVGs), Body, Nature & Move |
| Adult (`a1` to `a6`) | 6 | 60 | Café & Spanish Latte (flagship), Greetings & Small Talk, Everyday Survival Chunks (`vale`, `el baño` / `los servicios`), Numbers/Time/Shopping, Getting Around & Travel (`todo recto`, `la reserva`), Instant Patterns & Cognates (`-ción`, `-dad`, `-mente`, `-al`, Power Verbs) |
| Shared Phonics (`sound`) | 1 lab | 14 | 5 pure vowels (`a e i o u`) + 9 tricky sounds (`ñ`, `ll`, `rr`, `j`, silent `h`, `c` with *distinción*, `g`/`gü`, `qu`, `z` with *distinción*) |

Extra curriculum layers:
- **9 minimal pairs** (`pero`/`perro`, `caro`/`carro`, `casa`/`caza`, `tasa`/`taza`, `siento`/`ciento`, `si`/`sí`, `hola`/`ola`, `esta`/`está`, `el`/`él`).
- **18 Lego phrase puzzles** spanning all 12 units (9 child, 9 adult).
- **6 real-life mini-dialogues** (`dlg_a1` Order a Spanish Latte with `¿Qué te pongo hoy?` and euros, `dlg_a2` Meet a Friend with Lucía, `dlg_a3` Ask for Help using `vosotros`, `dlg_c1` Say Hello, `dlg_c3` At the Zoo, `dlg_c4` Snack Time with *zumo*).
- **7 visual pattern notes** (`gender_o_a`, `verb_tiles` with `vosotros`, `cognate_cion`, `cognate_dad`, `cognate_mente`, `cognate_al`, `accent_beat`).
- **64 `TOO_ALIKE` confusable guards** verified feasible in every unit so listening rounds and matching boards never pit look-alike or sound-alike cards together.

House rules across every mode:
1. Every tap responds immediately, even while audio is loading or playing.
2. Never show English while a learner is choosing a picture (ear-first comprehension).
3. The Children door never requires reading to play.
4. Never say "wrong" or flash red buzzers; gently dim, replay Spanish audio, allow instant retry, and softly highlight the answer after 2 misses.
5. Keep all paths relative (`./`, `fonts/...`, `audio/...`, `pictures/...`) so GitHub Pages subpaths like `/spanish-latte/` work cleanly.

## 4. Zero-Dependency PWA Architecture

- **Frontend**: Vanilla HTML5, CSS3, ES modules (`"type": "module"`). No bundler, no framework, no runtime npm packages.
- **Fonts**: Self-hosted SIL OFL `Andika` (400 and 700, `latin` and `latin-ext` WOFF2s), `font-display: swap`.
- **Design system**: Warm daylight crema (`#FAF3E8`, `#FFF9F0` child, `#F7F1E7` adult), espresso ink (`#2B1B12`), cinnamon (`#B84724`), cobalt `el` (`#1F5E8C`), rose `la` (`#A83B4A`), sage ready (`#2F6B48`), caramel accent (`#B87A14` non-text or espresso text only; `#8A5808` for AA text and white-on-fill).
- **Persistence**: Independent `localStorage` slots (`sl1-child`, `sl1-adult`, `sl1-prefs`) with in-memory fallback, defensive `readState()`, and portable `LATTE1.` copy/paste backup and restore on `check.html`.
- **Offline caching**: `tools/build.py` generates a SHA-256 versioned `sw.js` with relative scope handling and offline navigation fallback.

## 5. Graceful Media Pipelines

API keys are optional, and `scripts/setup_env.sh` prints live `[SET]`/`[UNSET]` status without revealing values. The app is designed to work completely without API keys and upgrade cleanly if keys are added later:

- **Audio**:
  - Default live runtime: browser `window.speechSynthesis` preferring `es-ES` -> `es-MX` -> `es-419` -> `es-US` -> `es` (`voiceschanged` safe, `rate=0.72` slow mode, `0.95` normal).
  - Optional upgrade (`tools/generate_audio.py` with `ELEVENLABS_API_KEY`): preflights `GET /v1/user/subscription`, selects Castilian (`es-ES`) Spanish voices from `GET /v1/voices`, writes single `1.0x` MP3s with SHA-256 caching in `audio/manifest.json` (`291` unique clips, `5,192` characters: `140` cards / `1,435` chars, `18` minimal-pair clips / `69` chars, `18` phrases / `566` chars, `23` dialogue prompts / `672` chars, `69` dialogue choices / `1,751` chars, and `23` dialogue replies / `699` chars). Slow mode (`0.75x`) uses pitch-preserved playback (`preservesPitch = true`) at runtime.
- **Visuals**:
  - Default live runtime: bespoke warm espresso-outlined inline SVGs (`js/art.js`) covering 100% of cards, unit covers, dialogue scenes, phonics tiles, and exact countable numbers (`count_1` to `count_10`, always SVG so counts never drift).
  - Optional upgrade (`tools/generate_images.py` with Paid-Tier `GEMINI_API_KEY`): calls Gemini Nano Banana 3 on `v1beta` with transparent PNG output and SHA-256 caching in `pictures/manifest.json`.
  - Built-in Antigravity `generate_image` may also be used optionally for hero or unit-cover illustrations later without requiring `GEMINI_API_KEY`, while keeping 100% inline SVG fallback coverage.

## 6. Milestones

| Milestone | Deliverable Summary |
|---|---|
| **M1** | Repo hygiene (`.gitignore`, `.env.example`, `.nojekyll`, `manifest.webmanifest`, `package.json`), self-hosted `Andika` fonts, `style.css` design system, `index.html` & `check.html` shells, complete `es-ES` `js/words.js`, `docs/PLAN.md`, `docs/LEARNINGS.md`, `scripts/setup_env.sh`, `README.md`. |
| **M2** | Pure learning engine (`js/session.js`), Web Audio + Web Speech `es-ES` fallback + synth SFX (`js/audio.js`), local-only mic echo recorder (`js/record.js`), `tests/words.test.js`, `tests/session.test.js`. |
| **M3** | Cohesive warm inline SVG library (`js/art.js`) covering all `158` art IDs in `js/words.js` (`140` card + `12` unit + `6` dialogue scene), plus `logo_latte` (`159`), plus optional `unit_sound` (`160` if added in M3), with `pictures/manifest.json` hook and `tools/icons.py` generating `icons/*.png`. |
| **M4** | Offline asset CLIs (`tools/generate_audio.py`, `tools/generate_images.py`), subpath-safe build/SW generator (`tools/build.py`), empty starter manifests (`audio/manifest.json`, `pictures/manifest.json`), `sw.js`, mocked `tests/tools_test.py`. |
| **M5** | Full dual-door UI (`js/app.js`) across all 6 modes + pattern cards, Grown-ups & Audio QA console (`js/check.js`), `tests/assets.test.js`, keyboard and responsive verification. |
| **E2E** | Independent Python Playwright suite (`tests/e2e/`) covering Tiers 1 to 4 against `ORIGINAL_REQUEST.md` and `PROJECT.md`. |
| **Final** | Pass 100% of E2E Tiers 1 to 4, then run white-box Tier 5 adversarial hardening and whole-project audit. |
