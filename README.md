# Spanish Latte

A calm, visual **Spain Spanish (`es-ES`, Castilian)** learning web app for **children** and **adults**. It uses the same zero-dependency, picture-first, sound-first, offline-first approach as `My-Phonics`, `the-panda-house`, and `why-machine`, with a minimal reward system (no coins, streaks, lives, shops, or confetti).

## Two doors

- **Children (`child`)**: Picture-first, spoken-first, and playable without reading. Starts with 2 choices (growing to 3 once a card reaches `box >= 3`), keeps syllable colours on by default, and covers greetings, colours (`marrón`), animals, snacks, numbers 1 to 10 (exact countable drawings), family, body, and nature.
- **Adult (`adult`)**: Uses the same intuitive children-style visual method rather than dense grammar drills. Adds crisp spelling with blue `el` / rose `la` gender cues, practical Spain Spanish chunks led by **Café & Spanish Latte**, optional English hints (hidden while choosing), cognates, power verb tiles (including `vosotros`), mini-dialogues, and light Latin American footnotes.

The Adult page opens with ten short **lessons** for complete beginners (`js/lesson.js`, from `#/adult/start`): six words or phrases each, heard, repeated, recognised, then said from memory.

Both doors share the **Phonics & Tricky Sounds Lab** (14 sounds covering the 5 pure vowels plus Castilian *distinción* for `z`/`ce`/`ci` as soft `th`, firmer `kh` for `j`/`ge`/`gi`, `ñ`, `ll`, `rr`, silent `h`, `g`/`gü`, and `qu`) and 9 kid-safe minimal pairs (`pero`/`perro`, `casa`/`caza`, `tasa`/`taza`, `siento`/`ciento`, and more).

## Calm progress, no clutter

Progress stays strictly on your device in separate `localStorage` slots (`sl1-child`, `sl1-adult`, and `sl1-prefs`). There are no accounts, ads, trackers, streak warnings, coins, or noisy pop-ups. You only see a quiet unit fill bar (`4 of 10 ready`), a 3-step mastery mark (`new`, `heard`, `practiced`, `ready`), soft optional chimes, and a calm completion card.

## Running locally

No install or build step is needed to serve the files. From the repo root:

```bash
npm run serve
# or
python3 -m http.server 8124
```

Open `http://localhost:8124/` in a modern browser. Use `check.html` for progress summaries, playing and flagging any of the 291 clips, microphone testing, `LATTE1.` backup/restore, and per-door reset. From the app, press and hold **Grown-ups & audio** for about a second (or focus it and press Enter).

Keyboard: arrow keys change card, Space or Enter replays, `S` plays slowly, and `1` to `4` pick an answer.

Check your local environment safely (read-only, prints `SET`/`UNSET` only for optional API keys):

```bash
bash scripts/setup_env.sh
```

## Tests and build

```bash
npm test
npm run build
```

`npm test` runs Node's built-in test runner over `tests/*.test.js`. `python3 tests/tools_test.py` checks the Python tools, and `python3 tests/e2e/run_e2e.py` runs the browser tests (see `TEST_READY.md`). Run `npm run build` after changing any app file: it runs `python3 tools/build.py` to generate the SHA-256 versioned `sw.js` and verify relative paths, copy hygiene, and zero leaked secrets.

## Optional ElevenLabs audio and Gemini Nano Banana art

API keys are **optional**. Run `bash scripts/setup_env.sh` to see live `[SET]`/`[UNSET]` status without revealing any values. Spanish Latte ships with recorded Spain Spanish voices for all 291 lines, each at normal and slow speed (`audio/`, about 8 MB). Without any keys it uses:
- **Recorded clips** first. A clip is saved on the device the first time it plays, so it also works offline afterwards. A line not yet played falls back to the browser voice when offline.
- **Browser speech (`speechSynthesis`)** in `es-ES` -> `es-MX` -> `es-419` -> `es-US` -> `es` order (with a `0.72` slow mode), only when a recording is missing or cannot load.
- **Built-in inline SVGs** for every card, unit cover, dialogue scene, phonics tile, and exact countable number (1 to 10).

If you want to generate optional assets offline later, copy `.env.example` to `.env` (gitignored) and supply your own keys:
- `ELEVENLABS_API_KEY` ([ElevenLabs API keys](https://elevenlabs.io/app/api/api-keys)) for `tools/generate_audio.py`, selecting Castilian (`es-ES`) Spanish voices and saving `1.0x` MP3s with SHA-256 caching. Add `--generate-slow` for `0.75x` clips and `--normalize` to even out loudness (both need `ffmpeg`).
- `GEMINI_API_KEY` ([Google AI Studio API keys](https://aistudio.google.com/apikey), Paid Tier recommended) for `tools/generate_images.py` (Gemini Nano Banana 3 transparent PNGs).

Never commit `.env` or place API keys inside browser code (`js/`).

## GitHub Pages deployment

Spanish Latte is ready for GitHub Pages from branch `main`, root `/`:
- `.nojekyll` disables Jekyll processing.
- `manifest.webmanifest`, `index.html`, `check.html`, `style.css`, and `sw.js` use relative paths only so subpaths such as `/spanish-latte/` resolve cleanly offline and online.

## House rules

1. Every tap responds immediately, even while audio is loading or playing.
2. Never show English while a learner is choosing a picture (ear-first comprehension).
3. The Children door never requires reading to play.
4. Never say "wrong" or flash red buzzers; gently dim, replay Spanish sound, let learners retry, and softly highlight the answer after 2 misses.
5. Keep every asset path relative and offline-safe.

## Where things live

| Path | Purpose |
|---|---|
| `index.html`, `check.html` | App shell and Grown-ups & audio QA console |
| `style.css` | Warm Spanish Latte design system and responsive layout |
| `fonts/` | Self-hosted `Andika` WOFF2 files and SIL OFL 1.1 licence |
| `js/words.js` | Castilian (`es-ES`) curriculum, phonics, minimal pairs, phrases, dialogues, pattern notes, `TOO_ALIKE` |
| `js/session.js`, `js/app.js`, `js/check.js` | Progress and lesson logic, app screens, grown-ups page |
| `js/audio.js`, `js/record.js`, `js/art.js` | Sound playback, on-device microphone echo, drawings |
| `audio/` | Recorded clips and `manifest.json` |
| `tools/`, `tests/` | Build and asset tools, unit and browser tests |
| `docs/PLAN.md` | Product, pedagogy, architecture, and milestone plan |
| `docs/LEARNINGS.md` | Reusable patterns, font/WCAG findings, and media API gotchas |
| `scripts/setup_env.sh` | Idempotent read-only environment checker |
| `manifest.webmanifest`, `.nojekyll` | Subpath-safe PWA manifest and GitHub Pages marker |

## Credits

- **Andika** font by SIL International, shared under the SIL Open Font Licence 1.1 (`fonts/LICENSE-andika.txt`).
- Inspired by `ongtguanmy-ai`'s `My-Phonics`, `the-panda-house`, and `why-machine`.