"""Centralized opaque-box selectors, routes, storage keys, tokens, and regex matchers."""

from __future__ import annotations

import re

# Contracted persistence keys & backup prefix (PROJECT.md § 4.2)
STORAGE_KEYS: dict[str, str] = {
    "child": "sl1-child",
    "adult": "sl1-adult",
    "prefs": "sl1-prefs",
}
BACKUP_PREFIX = "LATTE1."

# Contracted design tokens (PROJECT.md § 2 #3)
PALETTE: dict[str, str] = {
    "crema": "#FAF3E8",
    "espresso": "#2B1B12",
    "cinnamon": "#B84724",
    "cobalt": "#1F5E8C",  # masculine el/un
    "rose": "#A83B4A",    # feminine la/una
    "sage": "#2F6B48",    # action / ready
}

# Contracted hash routes & pages (PROJECT.md § 4.7)
ROUTE_LANDING = "#/"
ROUTE_CHILD = "#/child"
ROUTE_ADULT = "#/adult"
ROUTE_SOUND = "#/sound"
PAGE_CHECK = "check.html"

CHILD_UNITS = ("c1", "c2", "c3", "c4", "c5", "c6")
ADULT_UNITS = ("a1", "a2", "a3", "a4", "a5", "a6")
CHILD_DIALOGUE_UNITS = ("c1", "c3", "c4")
ADULT_DIALOGUE_UNITS = ("a1", "a2", "a3")
ALL_DIALOGUE_ROUTES = (
    "#/adult/a1/dialogue",
    "#/adult/a2/dialogue",
    "#/adult/a3/dialogue",
    "#/child/c1/dialogue",
    "#/child/c3/dialogue",
    "#/child/c4/dialogue",
)

# Expected card counts (PROJECT.md § 2 #4, #5, #6)
CHILD_UNIT_TOTALS: dict[str, int] = {
    "c1": 10,
    "c2": 10,
    "c3": 10,
    "c4": 10,
    "c5": 16,
    "c6": 10,
}
ADULT_UNIT_TOTALS: dict[str, int] = {
    "a1": 10,
    "a2": 10,
    "a3": 10,
    "a4": 10,
    "a5": 10,
    "a6": 10,
}
CHILD_TOTAL_CARDS = 66
ADULT_TOTAL_CARDS = 60
PHONICS_TOTAL_CARDS = 14

# Key responsive routes
KEY_ROUTES: tuple[str, ...] = (
    "#/",
    "#/child",
    "#/adult",
    "#/sound",
    "#/adult/a1/discover",
    "#/adult/a1/listen",
    "#/adult/a1/match",
    "#/adult/a1/build",
    "#/adult/a1/dialogue",
    "check.html",
)

# Canonical resilient regex matchers (Explorer 2 § 4.2 + § 4.3)
RE_CHILD = re.compile(r"\b(children|child|kids?)\b", re.I)
RE_ADULT_DOOR = re.compile(r"^\s*(adult|adults)\b|\badult\s+(door|track|mode)\b", re.I)
RE_BRAND = re.compile(r"spanish\s+latte", re.I)

# Header / shell controls
RE_UNITS = re.compile(r"\b(units?|topics?|all\s+units|home)\b", re.I)
RE_CHIMES = re.compile(r"\b(chimes?|sound|sfx|mute|unmute)\b", re.I)
RE_CHECK_LINK = re.compile(
    r"\b(grown[- ]?ups?|parents?|settings|audio\s*qa|progress|check)\b", re.I
)
RE_HOLD_GATE = re.compile(r"hold|press\s*(?:and|&)\s*hold", re.I)
CHECK_LINK_CSS = 'a[href*="check.html"]'

# Unit titles (tolerant of British/US colour spelling)
UNIT_TITLE_PATTERNS: dict[str, re.Pattern[str]] = {
    "c1": re.compile(r"hello\s*(&|and)\s*feelings", re.I),
    "c2": re.compile(r"colou?rs?\s*(&|and)\s*rainbow", re.I),
    "c3": re.compile(r"animals\s+at\s+the\s+zoo", re.I),
    "c4": re.compile(r"yummy\s+fruit\s*(&|and)\s*snacks", re.I),
    "c5": re.compile(r"count\s+to\s+ten\s*(&|and)\s*family", re.I),
    "c6": re.compile(r"body,?\s*nature\s*(&|and)\s*move", re.I),
    "a1": re.compile(r"caf[eé]\s*(&|and)\s*spanish\s+latte", re.I),
    "a2": re.compile(r"greetings\s*(&|and)\s*small\s+talk", re.I),
    "a3": re.compile(r"everyday\s+survival", re.I),
    "a4": re.compile(r"numbers,?\s*time\s*(&|and)\s*shopping", re.I),
    "a5": re.compile(r"getting\s+around\s*(&|and)\s*travel", re.I),
    "a6": re.compile(r"instant\s+patterns\s*(&|and)\s*cognates", re.I),
}

# Practice modes
RE_MODE_DISCOVER = re.compile(r"\b(discover|explore|learn|cards)\b", re.I)
RE_MODE_SOUND = re.compile(r"\b(sound\s*lab|phonics|tricky\s*sounds|sounds)\b", re.I)
RE_MODE_LISTEN = re.compile(r"\b(listen\s*(?:&|and)?\s*tap|listen)\b", re.I)
RE_MODE_MATCH = re.compile(r"\b(match\s*pairs?|match)\b", re.I)
RE_MODE_BUILD = re.compile(r"\b(build(?:\s+the)?\s+phrase|build|sentence)\b", re.I)
RE_MODE_DIALOGUE = re.compile(r"\b(mini[- ]?dialogues?|dialogues?|chat|apply\s+it)\b", re.I)

# Discover / playback controls
RE_PLAY = re.compile(r"\b(play|listen|hear|speak|replay)\b", re.I)
RE_SLOW = re.compile(r"(?:\bslow\b|0\.75\s*[x×]|turtle)", re.I)
RE_SYLLABLES = re.compile(r"\b(syllables?|syllable\s+colou?rs?)\b", re.I)
RE_ENGLISH_TOGGLE = re.compile(r"\b(?:hide|show)?\s*english\b", re.I)
RE_ECHO = re.compile(r"\b(echo|record|repeat|say\s+it|mic)\b", re.I)
RE_NEXT = re.compile(r"\b(next|forward|continue)\b", re.I)
# "Say it back" is the microphone button, not the previous-card button.
RE_PREV = re.compile(r"\b(prev|previous|(?<!say it )back)\b", re.I)
RE_CHECK_ANSWER = re.compile(r"\b(check|submit|verify|done)\b", re.I)
RE_UNDO = re.compile(r"\b(undo|remove|clear\s+last)\b", re.I)
RE_REPLAY_ROUND = re.compile(r"\b(replay|try\s+again|play\s+again|new\s+round|again)\b", re.I)

# check.html controls
RE_FLAG_WRONG = re.compile(r"\b(sounds?\s+wrong|flagged|unflag|flag|report)\b", re.I)
RE_EXPORT = re.compile(r"\b(export|copy\s+backup|backup\s+code|make\s+backup|generate\s+backup)\b", re.I)
RE_RESTORE = re.compile(r"\b(restore|import|load\s+backup)\b", re.I)
RE_RESET = re.compile(r"\b(reset|clear|wipe|erase)\b", re.I)
RE_MIC_KILL = re.compile(r"\b(mic|microphone|echo)\b", re.I)
RE_BACK_APP = re.compile(r"\b(back|home|spanish\s+latte|app|return)\b", re.I)

# Gentle retry negative check (House Rule 4)
RE_SHAMING = re.compile(
    r"\b(wrong|incorrect|nope|bad|fail(?:ed)?|try\s+again\s+later|game\s+over)\b",
    re.I,
)

# Progress regex ("0 of 10 ready", "0 / 10", "0/10")
RE_PROGRESS_FRACTION = re.compile(r"(\d+)\s*(?:of|/)\s*(\d+)", re.I)

# Known A1 English glosses for English-leak audits during Listen & Tap
A1_ENGLISH_GLOSSES: tuple[str, ...] = (
    "coffee with milk",
    "condensed milk",
    "with ice",
    "without sugar",
    "to go",
    "how much",
    "the bill",
    "spanish latte",
    "cinnamon",
)

# Common English glosses for C1/C2/C3 Listen leak checks
CHILD_ENGLISH_GLOSSES: tuple[str, ...] = (
    "hello",
    "goodbye",
    "happy",
    "sad",
    "angry",
    "sleepy",
    "red",
    "blue",
    "yellow",
    "green",
    "pink",
    "purple",
)

# Known TOO_ALIKE pairs (normalized lowercase)
TOO_ALIKE_PAIRS: tuple[tuple[str, str], ...] = (
    ("rojo", "rosa"),
    ("mamá", "papá"),
    ("pero", "perro"),
    ("la mano", "el agua"),
)

# Spanish numbers 1..10
SPANISH_NUMBERS_1_10: tuple[str, ...] = (
    "uno",
    "dos",
    "tres",
    "cuatro",
    "cinco",
    "seis",
    "siete",
    "ocho",
    "nueve",
    "diez",
)

# Phonics lab required entries
PHONICS_VOWELS: tuple[str, ...] = ("a", "e", "i", "o", "u")
PHONICS_TRICKY: tuple[str, ...] = ("ñ", "ll", "rr", "j", "h", "c", "g", "qu", "z")
