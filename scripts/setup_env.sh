#!/usr/bin/env bash
# Read-only, idempotent environment check for Spanish Latte.
# Safe to run repeatedly in non-interactive shells.
# Never reads, prints, or writes secret values, and never modifies ~/.bashrc.

set -euo pipefail

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  cat <<'EOF'
Usage: scripts/setup_env.sh

Checks local tooling, Playwright browsers, audio-capable ffmpeg, optional API
key presence (SET/UNSET only, never values), and core Spanish Latte repo files.
This script is read-only and makes no changes outside or inside the repository.
EOF
  exit 0
fi

if [[ $# -gt 0 ]]; then
  printf 'Unknown option: %s (use --help)\n' "$1" >&2
  exit 2
fi

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
HARD_FAIL=0

ok() { printf '[OK]       %s\n' "$1"; }
opt() { printf '[OPTIONAL] %s\n' "$1"; }
pending() { printf '[PENDING]  %s\n' "$1"; }
fail() {
  printf '[MISSING]  %s\n' "$1"
  HARD_FAIL=$((HARD_FAIL + 1))
}

printf 'Spanish Latte environment check\n'
printf 'Repo: %s\n\n' "$REPO_ROOT"

printf '== Core runtimes ==\n'
if command -v node >/dev/null 2>&1; then
  NODE_VER="$(node --version)"
  NODE_MAJOR="$(printf '%s' "$NODE_VER" | sed 's/^v\([0-9]*\).*/\1/')"
  if [[ "$NODE_MAJOR" =~ ^[0-9]+$ && "$NODE_MAJOR" -ge 20 ]]; then
    ok "node $NODE_VER ($(command -v node))"
  else
    fail "node >= 20 required (found $NODE_VER)"
  fi
else
  fail "node (>= 20) not found on PATH"
fi

if command -v npm >/dev/null 2>&1; then
  ok "npm $(npm --version) ($(command -v npm))"
else
  opt "npm not found on PATH"
fi

if command -v python3 >/dev/null 2>&1; then
  PY_VER="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")')"
  PY_OK="$(python3 -c 'import sys; print(1 if sys.version_info >= (3, 10) else 0)')"
  if [[ "$PY_OK" == "1" ]]; then
    ok "python3 $PY_VER ($(command -v python3))"
  else
    fail "python3 >= 3.10 required (found $PY_VER)"
  fi
else
  fail "python3 (>= 3.10) not found on PATH"
fi

printf '\n== Supporting CLI tools ==\n'
if command -v uv >/dev/null 2>&1; then
  ok "uv $(uv --version 2>/dev/null | head -n 1)"
else
  opt "uv not found on PATH"
fi

if command -v git >/dev/null 2>&1; then
  ok "git $(git --version | head -n 1)"
else
  opt "git not found on PATH"
fi

if command -v gh >/dev/null 2>&1; then
  # Presence check only; never read tokens or dump auth state.
  ok "gh CLI present ($(command -v gh))"
else
  opt "gh CLI not found (optional for GitHub repo tasks)"
fi

if command -v pytest >/dev/null 2>&1; then
  ok "pytest ($(command -v pytest))"
elif [[ -x /opt/pipx/bin/pytest ]]; then
  ok "pytest (/opt/pipx/bin/pytest)"
else
  opt "pytest not found (optional for Python tests)"
fi

if command -v gemini-api >/dev/null 2>&1; then
  ok "gemini-api CLI ($(command -v gemini-api))"
else
  opt "gemini-api CLI not installed (tools/generate_images.py uses Python stdlib HTTPS instead)"
fi

for util in curl sha256sum; do
  if command -v "$util" >/dev/null 2>&1; then
    ok "$util ($(command -v "$util"))"
  else
    opt "$util not found on PATH"
  fi
done

printf '\n== Python libraries & Playwright browsers ==\n'
if command -v python3 >/dev/null 2>&1; then
  if python3 -c 'import playwright' >/dev/null 2>&1; then
    PW_VER="$(python3 -c 'import importlib.metadata as m; print(m.version("playwright"))' 2>/dev/null || echo 'installed')"
    ok "python module playwright ($PW_VER)"
  else
    opt "python module playwright not installed (needed for icons.py and E2E tests)"
  fi

  if python3 -c 'import PIL' >/dev/null 2>&1; then
    PIL_VER="$(python3 -c 'import PIL; print(PIL.__version__)' 2>/dev/null || echo 'installed')"
    ok "python module Pillow ($PIL_VER)"
  else
    opt "python module Pillow not installed (needed for image slicing in generate_images.py)"
  fi
fi

PW_CACHE="${PLAYWRIGHT_BROWSERS_PATH:-/opt/ms-playwright}"
if [[ -d "$PW_CACHE" ]]; then
  CHROMIUM_DIR="$(find "$PW_CACHE" -maxdepth 1 -type d -name 'chromium-*' 2>/dev/null | head -n 1 || true)"
  if [[ -n "$CHROMIUM_DIR" ]]; then
    ok "Playwright Chromium browser cache ($CHROMIUM_DIR)"
  else
    opt "No chromium-* directory found under $PW_CACHE"
  fi
else
  opt "Playwright browser cache directory not found at $PW_CACHE"
fi

printf '\n== Audio ffmpeg capability check ==\n'
if command -v ffmpeg >/dev/null 2>&1; then
  FFMPEG_BIN="$(command -v ffmpeg)"
  if "$FFMPEG_BIN" -filters 2>/dev/null | grep -qE '\batempo\b'; then
    ok "audio-capable ffmpeg with atempo ($FFMPEG_BIN)"
  else
    opt "ffmpeg at $FFMPEG_BIN lacks the atempo audio filter (likely video-only). Runtime 0.75x slow mode uses browser preservesPitch instead."
  fi
else
  opt "no ffmpeg on PATH. Runtime 0.75x slow mode uses browser preservesPitch and does not require ffmpeg."
fi

PW_FFMPEG="$(find "${PLAYWRIGHT_BROWSERS_PATH:-/opt/ms-playwright}" -maxdepth 2 -name 'ffmpeg-linux' -type f 2>/dev/null | head -n 1 || true)"
if [[ -n "$PW_FFMPEG" ]]; then
  if "$PW_FFMPEG" -filters 2>/dev/null | grep -qE '\batempo\b'; then
    ok "Playwright ffmpeg supports atempo ($PW_FFMPEG)"
  else
    opt "Playwright $PW_FFMPEG is video-only (no atempo/MP3 codec); do not use it for audio processing."
  fi
fi

printf '\n== Shell startup guard check (read-only) ==\n'
if [[ -f "$HOME/.bashrc" ]]; then
  if grep -qE '^\s*case \$- in' "$HOME/.bashrc"; then
    ok "$HOME/.bashrc non-interactive guard detected (kept untouched; no PATH edits needed)"
  else
    ok "$HOME/.bashrc present (no guard pattern matched; kept untouched)"
  fi
else
  opt "$HOME/.bashrc not present (no action taken)"
fi

has_nonblank_env() {
  local val="$1"
  val="${val//[[:space:]]/}"
  [[ -n "$val" ]]
}

printf '\n== Optional media API keys (presence only) ==\n'
if has_nonblank_env "${ELEVENLABS_API_KEY:-}"; then
  printf '[SET]      ELEVENLABS_API_KEY (used by tools/generate_audio.py)\n'
else
  printf '[UNSET]    ELEVENLABS_API_KEY (optional; app uses browser es-ES speech fallback)\n'
fi

if has_nonblank_env "${GEMINI_API_KEY:-}"; then
  printf '[SET]      GEMINI_API_KEY (used by tools/generate_images.py)\n'
else
  printf '[UNSET]    GEMINI_API_KEY (optional; app uses built-in inline SVG art)\n'
fi

printf '\n== Core repository files ==\n'
for rel in \
  .gitignore \
  .env.example \
  .nojekyll \
  package.json \
  manifest.webmanifest \
  index.html \
  check.html \
  style.css \
  js/words.js \
  fonts/andika-latin-400-normal.woff2 \
  fonts/andika-latin-700-normal.woff2 \
  fonts/andika-latin-ext-400-normal.woff2 \
  fonts/andika-latin-ext-700-normal.woff2 \
  fonts/LICENSE-andika.txt \
  audio/manifest.json \
  pictures/manifest.json; do
  if [[ -f "$REPO_ROOT/$rel" ]]; then
    ok "$rel"
  else
    pending "$rel (not created yet or scheduled for a later milestone)"
  fi
done

printf '\n'
if [[ "$HARD_FAIL" -gt 0 ]]; then
  printf 'Result: %d core requirement(s) missing.\n' "$HARD_FAIL" >&2
  exit 1
fi

printf 'Result: Ready (all core checks passed).\n'
exit 0
