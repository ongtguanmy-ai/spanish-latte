"""Test case registry and decorator for Spanish Latte opaque-box E2E tests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, Iterable

if TYPE_CHECKING:
    from tests.e2e.helpers import TestEnv

VALID_TIERS = frozenset({1, 2, 3, 4})
VALID_FEATURES = frozenset(f"F{i}" for i in range(1, 17))

FEATURE_NAMES: dict[str, str] = {
    "F1": "Dual-Door Landing",
    "F2": "Children Track (C1-C6, 66 cards)",
    "F3": "Adult Track (A1-A6, 60 cards)",
    "F4": "Discover Mode",
    "F5": "Shared Phonics & Tricky Sounds Lab",
    "F6": "Listen & Tap Mode",
    "F7": "Match Pairs Mode",
    "F8": "Build the Phrase Mode",
    "F9": "Real-Life Mini-Dialogues",
    "F10": "Minimal Reward System (Anti-Bloat)",
    "F11": "Persistence, Dual Profiles & LATTE1. Backup/Restore",
    "F12": "Grown-Ups & Audio QA Console (check.html)",
    "F13": "Audio Fallback & SFX Resilience",
    "F14": "Responsive Mobile & Desktop Layout",
    "F15": "Accessibility & Keyboard Navigation",
    "F16": "PWA, Offline SW & Subpath Hosting",
}


class TestSkipError(RuntimeError):
    """Raised only if a test explicitly requests a skip (still non-passing)."""


@dataclass(frozen=True)
class TestCase:
    """Immutable descriptor for a single registered E2E test."""

    test_id: str
    tier: int
    features: tuple[str, ...]
    title: str
    fn: Callable[[TestEnv], None]
    tags: tuple[str, ...] = ()
    needs_subpath: str | None = None


_REGISTRY: dict[str, TestCase] = {}


def normalize_feature(raw: str) -> str:
    """Normalize a feature ID string like 'f3' -> 'F3' and validate membership."""
    feat = raw.strip().upper()
    if feat not in VALID_FEATURES:
        valid = ", ".join(sorted(VALID_FEATURES, key=lambda f: int(f[1:])))
        raise ValueError(f"Unknown feature ID {raw!r}; expected one of: {valid}")
    return feat


def register_test(tc: TestCase) -> TestCase:
    """Register a TestCase, failing fast on duplicate IDs or invalid metadata."""
    if not tc.test_id or not tc.test_id.strip():
        raise ValueError("test_id must be a non-empty string")
    if tc.test_id in _REGISTRY:
        raise ValueError(f"Duplicate test_id registered: {tc.test_id!r}")
    if tc.tier not in VALID_TIERS:
        raise ValueError(f"Invalid tier {tc.tier!r} for {tc.test_id}; expected 1..4")
    if not tc.features:
        raise ValueError(f"Test {tc.test_id} must declare at least one feature")
    for feat in tc.features:
        if feat not in VALID_FEATURES:
            raise ValueError(
                f"Invalid feature {feat!r} for {tc.test_id}; expected F1..F16"
            )
    if not tc.title or not tc.title.strip():
        raise ValueError(f"Test {tc.test_id} must have a non-empty title")
    _REGISTRY[tc.test_id] = tc
    return tc


def test(
    test_id: str,
    tier: int,
    features: Iterable[str],
    title: str,
    *,
    tags: Iterable[str] = (),
    needs_subpath: str | None = None,
) -> Callable[[Callable[[TestEnv], None]], Callable[[TestEnv], None]]:
    """Decorator registering an E2E test function in the global registry."""
    feat_tuple = tuple(normalize_feature(f) for f in features)
    tag_tuple = tuple(t.strip() for t in tags if t and t.strip())

    def decorator(fn: Callable[[TestEnv], None]) -> Callable[[TestEnv], None]:
        tc = TestCase(
            test_id=test_id.strip(),
            tier=int(tier),
            features=feat_tuple,
            title=title.strip(),
            fn=fn,
            tags=tag_tuple,
            needs_subpath=needs_subpath,
        )
        register_test(tc)
        return fn

    return decorator


def all_tests() -> list[TestCase]:
    """Return all registered tests sorted deterministically by (tier, test_id)."""
    return sorted(_REGISTRY.values(), key=lambda tc: (tc.tier, tc.test_id))


def clear_registry() -> None:
    """Clear registered tests (used only by internal harness self-tests)."""
    _REGISTRY.clear()
