# Spanish Latte — E2E Suite Ready (`TEST_READY.md`)

**Status:** Infrastructure and all **198** opaque-box Playwright E2E tests (Tiers 1–4) are authored, compiled, CLI-verified, and smoke-tested against a temporary `mktemp -d` fixture in headless Chromium (`/opt/ms-playwright/chromium-1255`, `playwright 1.65.2`, Python `3.12.16`). Full execution against the live Spanish Latte app waits for **M5** completion.

**Dialect Override Applied (`2026-12-29T14:57:00Z`):** Targets **Spain Spanish / Castilian (`es-ES`)** across all tests:
- Web Speech fallback cascade asserts **`es-ES` -> `es-MX` -> `es-419` -> `es-US` -> `es`** (`T1-F13-03`, `T3-06`).
- Phonics Lab asserts Castilian ***distinción*** for `z` and `ce`/`ci` (soft *th* `/θ/`) and *yeísmo* for `ll` (`T2-F05-02`).
- Adult regional check expects natural Spain Spanish terms (`T2-F03-01`); A1 Café dialogue prompt matches Castilian `¿Qué te pongo hoy?` or `¿Qué te sirvo hoy?` (`T1-F09-02`).
- Zero tests assert `es-MX` as primary default locale or *seseo*.

## Verified Test Counts (`python3 tests/e2e/run_e2e.py --list`)

```text
TIER COUNTS:
  Tier 1: 84
  Tier 2: 84
  Tier 3: 20
  Tier 4: 10
FEATURE COUNTS (membership; T3/T4 span multiple features):
  F1 (Dual-Door Landing): 15
  F2 (Children Track (C1-C6, 66 cards)): 20
  F3 (Adult Track (A1-A6, 60 cards)): 19
  F4 (Discover Mode): 24
  F5 (Shared Phonics & Tricky Sounds Lab): 12
  F6 (Listen & Tap Mode): 25
  F7 (Match Pairs Mode): 13
  F8 (Build the Phrase Mode): 12
  F9 (Real-Life Mini-Dialogues): 17
  F10 (Minimal Reward System (Anti-Bloat)): 21
  F11 (Persistence, Dual Profiles & LATTE1. Backup/Restore): 41
  F12 (Grown-Ups & Audio QA Console (check.html)): 29
  F13 (Audio Fallback & SFX Resilience): 28
  F14 (Responsive Mobile & Desktop Layout): 13
  F15 (Accessibility & Keyboard Navigation): 19
  F16 (PWA, Offline SW & Subpath Hosting): 19
TOTAL MATCHED: 198 | subpath=/
```

## Ready-to-Run M5 Completion Gate Commands

```bash
# Full suite at root /
python3 tests/e2e/run_e2e.py --json-out /tmp/sl-e2e-root.json

# Full suite under GitHub Pages subpath /spanish-latte/
python3 tests/e2e/run_e2e.py --subpath /spanish-latte/ --json-out /tmp/sl-e2e-subpath.json

# Dual invocation (module mode)
python3 -m tests.e2e.run_e2e --tier 3 --subpath /spanish-latte/

# Per-tier runs
python3 tests/e2e/run_e2e.py --tier 1
python3 tests/e2e/run_e2e.py --tier 2
python3 tests/e2e/run_e2e.py --tier 3
python3 tests/e2e/run_e2e.py --tier 4

# Per-feature / targeted debugging
python3 tests/e2e/run_e2e.py --feature F13 --verbose
python3 tests/e2e/run_e2e.py --test "T1-F12-*" --fail-fast
python3 tests/e2e/run_e2e.py --list
```

## Validation Completed (Round 4 Verified)

| Check | Command / Scope | Result |
|---|---|---|
| Bytecode compilation | `python3 -m py_compile tests/e2e/*.py` | Exit `0` (`PY_COMPILE_OK`) |
| Direct CLI list | `python3 tests/e2e/run_e2e.py --list` | Exit `0`, `198` tests (`84 / 84 / 20 / 10`), `subpath=/` |
| Module CLI dry-run | `python3 -m tests.e2e.run_e2e --dry-run --tier 3` | Exit `0`, `20` tests, `subpath=/` |
| CLI negative & positive checks | 17 negative cases (`--feature "F1, , F2"`, `--feature "F1,"`, `--feature ",F2"`, `--feature " , "`, `--json-out ""`, `--json-out "   "`, `--test "   "`, `--test ""`, `--subpath` `/%2e%2e/`, `/%2f/`, `/%252f/`, `/%3f/`, `/%23/`, `/%5c/`, `/%00/`, `/spanish%20latte/`, `--tier 9`) + 3 positive cases (`/spanish%2Dlatte/` -> `/spanish-latte/`, `/caf%C3%A9/` -> `/café/`, `--feature "F1, F2"`) | Exit `0`; all 17 negative `rc=2`, all 3 positive `rc=0` |
| JS snippet syntax | `node --check` on extracted inline & builder JS | `JS_CHECKED=178 JS_ERRORS=0` |
| Targeted Round 4 regression probes | Scratch `teamwork_tmp` Playwright probes (`r4_probes.py` + `LEXER_OK`/`SCAN_CLEAN_FINAL_PASS`) covering every Wave 3 Challenger 1, Challenger 2 (D1–D5), Reviewer 1/2, and Auditor 1 item (negative catch + positive pass, incl. real `js/words.js:317` `"pay in a shop"`) | `102/102` behavioral checks PASS (`101/102` in `r4_probes.py` + `LEXER_OK`/`SCAN_CLEAN_FINAL_PASS` after TDZ fix in test fixture); scratch dir deleted |

## Note on Live-App Verification & History

- **Live app status:** M1 foundation files are on disk; M2–M5 implementation (`js/session.js`, `js/audio.js`, `js/art.js`, `js/app.js`, `js/check.js`, full build & SW) is not yet complete. Full live-app E2E execution awaits **M5** completion.
- **History note:** Prior Round 3 paused before writing `.agents/teamwork/sub_orch_e2e/test_writer_r3_handoff.md`; Round 4 supersedes that missing handoff with `.agents/teamwork/e2e_r4_writer_gen3/handoff.md`, capturing every edit, command, and verbatim test output.
- **Next step:** Run the M5 completion gate commands above once M5 lands. Re-check `T1-F06-03` full-unit Discover seeding, `T2-F12-06`/`T3-19` live clip ID delta badges, and `T1-F11-03`/`04` `LATTE1.` wrapper alignment during the M5 run.
