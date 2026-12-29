"""Tier 1 (happy-path) E2E tests for F6-F10: Listen, Match, Build, Dialogues, Anti-Bloat."""

from __future__ import annotations

import re

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect

from tests.e2e.helpers import (
    TestEnv,
    assert_gentle_no_shaming,
    assert_no_reward_bloat,
    clear_speech_log,
    ensure_playback_triggered,
    extract_lang_es_texts,
    get_live_region_text,
    get_speech_log,
    get_storage_json,
    get_visible_body_text,
    goto_route,
    install_audio_context_spy,
    install_speech_spy,
    is_harsh_red,
    is_nfc,
    set_storage_json,
)
from tests.e2e.registry import test
from tests.e2e.selectors import (
    A1_ENGLISH_GLOSSES,
    ALL_DIALOGUE_ROUTES,
    CHILD_ENGLISH_GLOSSES,
    RE_CHECK_ANSWER,
    RE_CHIMES,
    RE_NEXT,
    RE_PLAY,
    RE_PREV,
    RE_PROGRESS_FRACTION,
    RE_SLOW,
    RE_UNDO,
    ROUTE_ADULT,
    ROUTE_CHILD,
    ROUTE_LANDING,
    STORAGE_KEYS,
)


def _listen_choices(page: Page):
    explicit = page.locator("main button[data-choice], main [role='group'] button[data-card-id]")
    if explicit.count() > 0:
        return explicit
    return page.locator("main button:not([aria-label*='play' i]):not([aria-label*='slow' i]):not([aria-label*='replay' i])").filter(
        has_not_text=re.compile(r"^(play|slow|replay|next|back|units?|listen|0\.75)", re.I)
    )


def _wait_listen_choices(page: Page, expected_count: int | None = None):
    """Auto-retrying wait for Listen & Tap choice buttons to mount after navigation or reload."""
    explicit = page.locator("main button[data-choice], main [role='group'] button[data-card-id]")
    fallback = page.locator(
        "main button:not([aria-label*='play' i]):not([aria-label*='slow' i]):not([aria-label*='replay' i])"
    ).filter(
        has_not_text=re.compile(r"^(play|slow|replay|next|back|units?|listen|0\.75)", re.I)
    )
    # Give explicit [data-choice] buttons a brief mount window before falling back to generic buttons.
    try:
        explicit.first.wait_for(state="visible", timeout=1500)
        choices = explicit
    except PlaywrightTimeoutError:
        expect(explicit.or_(fallback).first).to_be_visible()
        choices = explicit if explicit.count() > 0 else fallback
    if expected_count is not None:
        expect(choices).to_have_count(expected_count)
    return choices


def _match_tiles(page: Page):
    explicit = page.locator("main button[data-tile], main button[data-match-id]")
    if explicit.count() > 0:
        return explicit
    return page.locator("main button").filter(
        has_not_text=re.compile(r"^(new\s+round|replay|units?|back|next|play\s+again|home)$", re.I)
    )


_ES_STOP_WORDS = frozenset({"el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "al", "y", "o", "en"})


def _normalize_es_tokens(text: str) -> list[str]:
    clean = re.sub(r"[¿¡.,!?;:\"'()\-·/]", " ", (text or "").lower())
    return [tok for tok in clean.split() if len(tok) >= 2 and tok not in _ES_STOP_WORDS]


def _match_spoken_choice_idx(choices, spoken_text: str) -> int | None:
    """Return index of the uniquely best-matching choice for spoken_text, or None if visual/ambiguous."""
    spoken_clean = re.sub(r"[¿¡.,!?;:\"'()\-·/]", " ", (spoken_text or "").lower()).strip()
    spoken_tokens = set(_normalize_es_tokens(spoken_text))
    if not spoken_tokens:
        return None

    labels: list[tuple[str, set[str]]] = []
    for i in range(choices.count()):
        el = choices.nth(i)
        raw = ((el.get_attribute("aria-label") or "") + " " + el.inner_text()).strip()
        cleaned = re.sub(r"[¿¡.,!?;:\"'()\-·/]", " ", raw.lower()).strip()
        labels.append((cleaned, set(_normalize_es_tokens(raw))))

    if not any(toks for _, toks in labels):
        return None

    # Prefer exact normalized match first
    exact_hits = [i for i, (cleaned, _) in enumerate(labels) if cleaned == spoken_clean or (el_toks := labels[i][1]) == spoken_tokens]
    if len(exact_hits) == 1:
        return exact_hits[0]

    # Otherwise score by token overlap ratio (must uniquely beat runner-up)
    scored: list[tuple[tuple[int, float], int]] = []
    for i, (_, toks) in enumerate(labels):
        if not toks:
            continue
        overlap = len(toks & spoken_tokens)
        if overlap == 0:
            continue
        ratio = overlap / max(len(toks), len(spoken_tokens))
        scored.append(((overlap, ratio), i))
    if not scored:
        return None
    scored.sort(reverse=True)
    if len(scored) >= 2 and scored[0][0] == scored[1][0]:
        return None
    return scored[0][1]


def _clone_card_shape_with_box(state: dict, target_box: int) -> dict:
    cards = state.get("cards", {})
    assert cards, "Expected app to write at least 1 card progress entry before cloning schema"
    sample_id = next(iter(cards))
    template = dict(cards[sample_id])
    template["box"] = target_box
    for key in list(template.keys()):
        if key in ("due", "nextVisit", "dueVisit"):
            template[key] = 0
        elif key == "missed":
            template[key] = False
        elif key == "wins":
            template[key] = max(2, target_box)
    return template


def _discover_unit_card_ids_and_promote(
    page: Page,
    base_url: str,
    storage_key: str,
    discover_route: str,
    target_box: int = 3,
    min_expected_cards: int = 10,
) -> dict:
    """Walk Discover playing every card so localStorage holds all real unit card IDs, then promote all to target_box."""
    goto_route(page, base_url, discover_route)
    # Reload guarantees zero stale DOM (e.g. prior Listen Play button) and completed manifest fetches.
    page.reload(wait_until="networkidle")
    expect(
        page.get_by_role("button", name=RE_NEXT).or_(page.get_by_role("button", name=RE_PREV)).first
    ).to_be_visible()
    next_btn = page.get_by_role("button", name=RE_NEXT).first
    for _ in range(12):
        clear_speech_log(page)
        ensure_playback_triggered(page)
        st = get_storage_json(page, storage_key) or {}
        if len(st.get("cards", {})) >= min_expected_cards:
            break
        if next_btn.count() > 0 and next_btn.is_visible() and next_btn.is_enabled():
            # Join ALL main [lang^='es'] nodes so a static <h1 lang="es"> unit title never stalls the wait.
            prev_es = " | ".join(extract_lang_es_texts(page)).strip()
            next_btn.click()
            if prev_es:
                try:
                    page.wait_for_function(
                        "prev => { const sig = Array.from(document.querySelectorAll(\"main [lang^='es']\")).map(e => (e.innerText || '').trim()).filter(Boolean).join(' | '); return Boolean(sig && sig !== prev); }",
                        arg=prev_es,
                        timeout=3000,
                    )
                except PlaywrightTimeoutError:
                    break
        else:
            break

    live = get_storage_json(page, storage_key)
    assert isinstance(live, dict) and live.get("cards"), (
        f"Expected Discover on {discover_route} to record real card IDs in {storage_key}, got {live!r}"
    )
    assert len(live["cards"]) >= min_expected_cards, (
        f"Expected Discover on {discover_route} to record >= {min_expected_cards} real card IDs in "
        f"{storage_key}, got {len(live['cards'])}: {sorted(live['cards'].keys())}"
    )
    tpl = _clone_card_shape_with_box(live, target_box=target_box)
    for cid in list(live["cards"].keys()):
        entry = dict(tpl)
        if "id" in entry:
            entry["id"] = cid
        live["cards"][cid] = entry
    set_storage_json(page, storage_key, live)
    return live


# ---------------------------------------------------------------------------
# F6 — Listen & Tap Mode
# ---------------------------------------------------------------------------

@test("T1-F06-01", 1, ("F6",), "Child Listen & Tap presents exactly 2 choices for new cards, ear-first")
def t1_f06_01(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/listen")

    choices = _listen_choices(page)
    expect(choices.first).to_be_visible()
    assert choices.count() == 2, f"Expected 2 Child choices on new card, got {choices.count()}"

    texts = " ".join(choices.all_inner_texts()).lower()
    for gloss in CHILD_ENGLISH_GLOSSES:
        assert not re.search(rf"\b{re.escape(gloss)}\b", texts), (
            f"English gloss {gloss!r} revealed on Child Listen choice: {texts!r}"
        )
    ensure_playback_triggered(page)


@test("T1-F06-02", 1, ("F6",), "Adult Listen & Tap presents exactly 3 choices for new cards, ear-first")
def t1_f06_02(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")

    choices = _listen_choices(page)
    expect(choices.first).to_be_visible()
    assert choices.count() == 3, f"Expected 3 Adult choices on new card, got {choices.count()}"

    texts = " ".join(choices.all_inner_texts()).lower()
    for gloss in A1_ENGLISH_GLOSSES:
        assert gloss not in texts, f"English gloss {gloss!r} leaked on Adult Listen choice: {texts!r}"

    expect(page.get_by_role("button", name=RE_PLAY).first).to_be_visible()
    expect(page.get_by_role("button", name=RE_SLOW).first).to_be_visible()


@test("T1-F06-03", 1, ("F6", "F11"), "Choice expansion: Child 2->3 and Adult 3->4 once cards reach box >= 3")
def t1_f06_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)

    # Walk Child C1 Discover to collect all real live card IDs, then promote every card in C1 to box 3.
    _discover_unit_card_ids_and_promote(page, env.base_url, STORAGE_KEYS["child"], "#/child/c1/discover", target_box=3)
    goto_route(page, env.base_url, "#/child/c1/listen")
    page.reload(wait_until="networkidle")
    _wait_listen_choices(page, expected_count=3)

    # Walk Adult A1 Discover to collect all real live card IDs, then promote every card in A1 to box 3.
    _discover_unit_card_ids_and_promote(page, env.base_url, STORAGE_KEYS["adult"], "#/adult/a1/discover", target_box=3)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    page.reload(wait_until="networkidle")
    _wait_listen_choices(page, expected_count=4)


@test("T1-F06-04", 1, ("F6", "F10"), "Correct answer gives calm positive confirmation and advances step")
def t1_f06_04(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)

    choices = _listen_choices(page)
    expect(choices.first).to_be_visible()
    spoken_before = get_speech_log(page)[-1]["text"]
    body_before = get_visible_body_text(page)
    live_before = get_live_region_text(page)
    m_before = RE_PROGRESS_FRACTION.search(body_before)
    step_before = int(m_before.group(1)) if m_before else None

    picked_idx = _match_spoken_choice_idx(choices, spoken_before)
    assert picked_idx is not None, (
        f"Could not identify correct choice matching {spoken_before!r} in "
        f"{[choices.nth(i).inner_text() for i in range(choices.count())]!r}"
    )
    clear_speech_log(page)
    choices.nth(picked_idx).click()

    next_btn = page.get_by_role("button", name=RE_NEXT)
    if next_btn.count() > 0 and next_btn.first.is_visible() and next_btn.first.is_enabled():
        next_btn.first.click()

    live_after = get_live_region_text(page)
    body_after = get_visible_body_text(page)
    m_after = RE_PROGRESS_FRACTION.search(body_after)
    step_after = int(m_after.group(1)) if m_after else None
    new_log = get_speech_log(page)
    spoken_changed = bool(new_log and new_log[-1]["text"].lower() != spoken_before.lower())

    assert_gentle_no_shaming(live_after, "listen positive feedback")
    assert (
        (live_after and live_after != live_before)
        or (step_before is not None and step_after is not None and step_after > step_before)
        or spoken_changed
        or body_after != body_before
    ), (
        f"Clicking correct Listen choice produced no positive confirmation or step advance "
        f"(live={live_after!r}, step={step_before}->{step_after}, spoken_changed={spoken_changed})"
    )
    assert_no_reward_bloat(page)


@test("T1-F06-05", 1, ("F6", "F10"), "Incorrect tap obeys gentle retry rule (no wrong, no red buzzer, dims, replays)")
def t1_f06_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)

    choices = _listen_choices(page)
    assert choices.count() >= 3
    spoken = get_speech_log(page)[-1]["text"]
    right_idx = _match_spoken_choice_idx(choices, spoken)
    assert right_idx is not None, f"Could not uniquely match spoken prompt {spoken!r} to a choice"
    wrong_idx = (right_idx + 1) % choices.count()

    target = choices.nth(wrong_idx)
    before = target.evaluate(
        "el => { const st = getComputedStyle(el); return { opacity: parseFloat(st.opacity), disabled: el.disabled, ariaDisabled: el.getAttribute('aria-disabled'), bg: st.backgroundColor, border: st.borderColor, color: st.color, filter: st.filter }; }"
    )
    clear_speech_log(page)
    target.click()

    feedback = get_live_region_text(page) + " " + get_visible_body_text(page)
    assert_gentle_no_shaming(feedback, "gentle retry")

    # Defeat :hover/:focus artifacts so only intentional wrong-answer styling passes.
    page.mouse.move(0, 0)
    target.evaluate("el => { if (typeof el.blur === 'function') el.blur(); }")
    after = target.evaluate(
        "el => { const st = getComputedStyle(el); return { opacity: parseFloat(st.opacity), disabled: el.disabled, ariaDisabled: el.getAttribute('aria-disabled'), bg: st.backgroundColor, border: st.borderColor, color: st.color, filter: st.filter }; }"
    )
    assert not is_harsh_red(after["bg"]), f"Harsh red buzzer background forbidden: {after['bg']}"
    assert not is_harsh_red(after["border"]), f"Harsh red buzzer border forbidden: {after['border']}"
    assert not is_harsh_red(after["color"]), f"Harsh red buzzer text color forbidden: {after['color']}"

    dimmed = (
        after["opacity"] < before["opacity"] - 0.05
        or after["disabled"]
        or after["ariaDisabled"] == "true"
        or after["filter"] != before["filter"]
        or after["bg"] != before["bg"]
        or after["border"] != before["border"]
        or after["color"] != before["color"]
    )
    assert dimmed, f"Expected soft dimming/visual or disabled state change on incorrect choice: before={before}, after={after}"

    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    replay_log = get_speech_log(page)
    assert replay_log, "Expected Spanish audio replay after incorrect tap"


@test("T1-F06-06", 1, ("F6",), "After 2 misses on same card, app softly highlights the correct answer")
def t1_f06_06(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)

    choices = _listen_choices(page)
    assert choices.count() == 3
    spoken = get_speech_log(page)[-1]["text"]
    right_idx = _match_spoken_choice_idx(choices, spoken)
    assert right_idx is not None, f"Could not uniquely match spoken prompt {spoken!r} to a choice"
    right_label_before = choices.nth(right_idx).inner_text().strip()

    initial_style = choices.nth(right_idx).evaluate(
        "el => ({ cls: el.className, border: getComputedStyle(el).borderColor, bg: getComputedStyle(el).backgroundColor, outline: getComputedStyle(el).outline, opacity: getComputedStyle(el).opacity })"
    )

    wrong_indices = [i for i in range(3) if i != right_idx]
    for wi in wrong_indices:
        choices.nth(wi).click()

    # Must still be on the SAME question card, with the correct choice softly highlighted.
    assert choices.count() == 3 and choices.nth(right_idx).inner_text().strip() == right_label_before, (
        "Card advanced away before 2-miss soft highlight could be observed"
    )
    after_right = choices.nth(right_idx).evaluate(
        "el => ({ cls: el.className, border: getComputedStyle(el).borderColor, bg: getComputedStyle(el).backgroundColor, outline: getComputedStyle(el).outline, opacity: getComputedStyle(el).opacity })"
    )
    assert after_right != initial_style, (
        f"Expected soft highlight change on correct choice after 2 misses: before={initial_style}, after={after_right}"
    )


# ---------------------------------------------------------------------------
# F7 — Match Pairs Mode
# ---------------------------------------------------------------------------

@test("T1-F07-01", 1, ("F7",), "Child Match Pairs board has exactly 4 pairs (8 tiles)")
def t1_f07_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/child/c3/match")

    tiles = _match_tiles(page)
    expect(tiles.first).to_be_visible()
    assert tiles.count() == 8, f"Expected 8 tiles (4 pairs) in Child Match Pairs, got {tiles.count()}"


@test("T1-F07-02", 1, ("F7",), "Adult Match Pairs board has exactly 6 pairs (12 tiles)")
def t1_f07_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/match")

    tiles = _match_tiles(page)
    expect(tiles.first).to_be_visible()
    assert tiles.count() == 12, f"Expected 12 tiles (6 pairs) in Adult Match Pairs, got {tiles.count()}"


@test("T1-F07-03", 1, ("F7",), "Matching a correct pair locks both tiles and speaks Spanish")
def t1_f07_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c2/match")

    tiles = _match_tiles(page)
    expect(tiles.first).to_be_visible()
    assert tiles.count() == 8

    # Find a matching pair via aria-label/data-match-id/text overlap or deterministic pairwise probe
    clear_speech_log(page)
    matched = False
    for i in range(tiles.count()):
        t1 = tiles.nth(i)
        if t1.is_disabled():
            continue
        t1.click()
        for j in range(tiles.count()):
            if i == j:
                continue
            t2 = tiles.nth(j)
            if t2.is_disabled():
                continue
            t2.click()
            disabled_cnt = sum(1 for k in range(tiles.count()) if tiles.nth(k).is_disabled())
            if disabled_cnt >= 2:
                matched = True
                break
            if t1.is_enabled():
                t1.click()
        if matched:
            break

    assert matched, "Could not resolve a single matching pair on C2 Match board"
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")


@test("T1-F07-04", 1, ("F7", "F10"), "Clearing all pairs displays quiet completion card with no confetti")
def t1_f07_04(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c2/match")

    tiles = _match_tiles(page)
    expect(tiles.first).to_be_visible()
    for _ in range(12):
        enabled = [i for i in range(tiles.count()) if tiles.nth(i).is_enabled()]
        if len(enabled) < 2:
            break
        first = enabled[0]
        for second in enabled[1:]:
            if tiles.nth(first).is_disabled():
                break
            tiles.nth(first).click()
            tiles.nth(second).click()
            if tiles.nth(first).is_disabled():
                break

    remaining = sum(1 for i in range(tiles.count()) if tiles.nth(i).is_enabled())
    assert remaining == 0, f"Expected all 8 tiles matched, {remaining} still enabled"
    body_low = get_visible_body_text(page).lower()
    assert re.search(
        r"\b(ready|complete|completed|finished|done|all\s+matched|matched|well\s+done|try\s+next|replay|play\s+again|new\s+round)\b",
        body_low,
    ), f"Expected quiet completion card after clearing all Match pairs, got {body_low[:300]!r}"
    assert_no_reward_bloat(page)


@test("T1-F07-05", 1, ("F7", "F15"), "Spanish word tiles carry lang='es' and preserve NFC diacritics")
def t1_f07_05(env: TestEnv) -> None:
    _, page = env.open_page()
    for route in ("#/child/c4/match", "#/adult/a5/match"):
        goto_route(page, env.base_url, route)
        es_texts = extract_lang_es_texts(page)
        assert len(es_texts) >= 4, f"Expected >=4 lang='es' word tiles on {route}, got {es_texts}"
        for txt in es_texts:
            assert is_nfc(txt), f"Tile text not NFC normalized on {route}: {txt!r}"


# ---------------------------------------------------------------------------
# F8 — Build the Phrase Mode
# ---------------------------------------------------------------------------

@test("T1-F08-01", 1, ("F8",), "Flagship A1 Spanish Latte phrase loads with prompt and shuffled Lego blocks")
def t1_f08_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/build")

    body = get_visible_body_text(page)
    assert re.search(r"spanish\s+latte|ice|please", body, re.I), (
        f"Expected flagship A1 latte prompt, got {body[:300]!r}"
    )
    for token in ("Quiero", "latte", "español", "por favor"):
        assert token.lower() in body.lower(), f"Missing phrase block token {token!r} in {body!r}"
    assert extract_lang_es_texts(page), "Expected lang='es' on phrase blocks"


@test("T1-F08-02", 1, ("F8",), "Tapping blocks snaps them left-to-right into sentence tray")
def t1_f08_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/build")

    for block_pat in (r"Quiero", r"un latte español", r"con hielo", r"por favor"):
        btn = page.locator("main button").filter(has_text=re.compile(block_pat, re.I)).first
        expect(btn).to_be_visible()
        btn.click()

    tray = page.locator(
        "[data-tray], [class*='tray' i], [aria-label*='tray' i], [aria-label*='sentence' i], [aria-label*='answer' i]"
    )
    if tray.count() > 0 and tray.first.is_visible():
        tray_text = tray.first.inner_text()
    else:
        tray_text = get_visible_body_text(page)
    q_idx = tray_text.find("Quiero")
    l_idx = tray_text.find("latte español")
    p_idx = tray_text.find("por favor")
    assert 0 <= q_idx < l_idx < p_idx, f"Blocks did not order left-to-right in tray: {tray_text!r}"


@test("T1-F08-03", 1, ("F8", "F13"), "Completing right sentence plays full Spanish phrase with calm confirmation")
def t1_f08_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/build")

    clear_speech_log(page)
    for block_pat in (r"Quiero", r"un latte español", r"con hielo", r"por favor"):
        btn = page.locator("main button").filter(has_text=re.compile(block_pat, re.I)).first
        expect(btn).to_be_visible()
        btn.click()

    check_btn = page.get_by_role("button", name=RE_CHECK_ANSWER)
    if check_btn.count() > 0 and check_btn.first.is_visible() and check_btn.first.is_enabled():
        check_btn.first.click()

    page.wait_for_function("() => (window.__speechLog || []).some(e => /quiero|latte/i.test(e.text))")
    assert_gentle_no_shaming(get_visible_body_text(page), "build completion")
    assert_no_reward_bloat(page)


@test("T1-F08-04", 1, ("F8",), "One-tap undo/remove returns distractor block cleanly to bank")
def t1_f08_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/build")

    quiero = page.locator("main button").filter(has_text=re.compile(r"Quiero", re.I)).first
    distractor = page.locator("main button").filter(has_text=re.compile(r"sin\s+agua", re.I)).first
    expect(quiero).to_be_visible()
    expect(distractor).to_be_visible()

    quiero.click()
    distractor.click()

    undo_btn = page.get_by_role("button", name=RE_UNDO)
    if undo_btn.count() > 0 and undo_btn.first.is_visible():
        undo_btn.first.click()
    else:
        page.locator("main button").filter(has_text=re.compile(r"sin\s+agua", re.I)).first.click()

    # Distractor must remain available and clickable again
    expect(page.locator("main button").filter(has_text=re.compile(r"sin\s+agua", re.I)).first).to_be_enabled()
    assert "Quiero" in get_visible_body_text(page)


@test("T1-F08-05", 1, ("F8", "F2"), "Child Track Build mode works if exposed or falls back gracefully")
def t1_f08_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/child/c4/build")
    expect(page.locator("main")).to_be_visible()
    main_text = page.locator("main").inner_text().strip()
    assert not re.search(r"\b(404|not\s+found|something\s+went\s+wrong|error|undefined|nan)\b", main_text, re.I), (
        f"Child Build route showed an error/404 page inside <main>: {main_text[:250]!r}"
    )
    has_builder = page.locator("main button").filter(has=page.locator("[lang^='es']")).count() >= 2
    main_es = page.locator("main [lang^='es']").count() > 0
    has_valid_fallback = (
        main_es
        or re.search(r"yummy\s+fruit|hello\s*(&|and)\s*feelings|discover|listen|match|units?", main_text, re.I) is not None
    )
    assert has_builder or has_valid_fallback, (
        f"Expected Child phrase builder or valid unit/hub fallback inside <main>, got {main_text[:250]!r}"
    )


# ---------------------------------------------------------------------------
# F9 — Real-Life Mini-Dialogues (6 Scenarios)
# ---------------------------------------------------------------------------

@test("T1-F09-01", 1, ("F9",), "All 6 contract dialogue scenarios load cleanly")
def t1_f09_01(env: TestEnv) -> None:
    _, page = env.open_page()
    seen_titles: set[str] = set()
    for route in ALL_DIALOGUE_ROUTES:
        goto_route(page, env.base_url, route)
        expect(page.locator("main")).to_be_visible()
        es_items = extract_lang_es_texts(page)
        assert es_items, f"Missing lang='es' prompt/choices on {route}"
        heading = page.locator("main h1, main h2").first
        expect(heading).to_be_visible()
        seen_titles.add(heading.inner_text().strip())
        has_scene = page.locator("main svg, main img").count() >= 1
        assert has_scene, f"Missing scene artwork on {route}"
        choices = page.locator("main button").filter(has=page.locator("[lang^='es']")).or_(
            page.locator("main button[lang^='es']")
        )
        assert choices.count() >= 2, f"Expected >=2 Spanish reply choices on {route}, got {choices.count()}"
    assert len(seen_titles) == 6, f"Expected 6 distinct dialogue titles, got {seen_titles}"


@test("T1-F09-02", 1, ("F9", "F3"), "Flagship A1 Order a Spanish Latte plays prompt and advances turns")
def t1_f09_02(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/dialogue")

    # Check partner prompt text outside heading so page title "Order a Spanish Latte" cannot false-pass.
    prompt_text = str(page.evaluate("""
() => {
  const root = document.querySelector("main") || document.body;
  const parts = [];
  for (const el of root.querySelectorAll("p, div, span, blockquote")) {
    if (el.closest("h1, h2, h3, button")) continue;
    if (el.children.length > 0) continue;
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden") continue;
    const t = (el.innerText || "").trim();
    if (t) parts.push(t);
  }
  return parts.join(" ").toLowerCase();
}
"""))
    # Accepts Castilian "¿Qué te pongo hoy?" or neutral "¿Qué te sirvo hoy?"
    assert re.search(r"¿?\s*qu[eé]\s+te\s+(?:pongo|sirvo)|hola", prompt_text, re.I), (
        f"Unexpected A1 barista prompt: {prompt_text[:300]!r}"
    )
    ensure_playback_triggered(page)

    ok_choice = page.locator("main button").filter(has_text=re.compile(r"latte", re.I)).first
    expect(ok_choice).to_be_visible()
    before_body = get_visible_body_text(page)
    clear_speech_log(page)
    ok_choice.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")

    next_btn = page.get_by_role("button", name=RE_NEXT)
    if next_btn.count() > 0 and next_btn.first.is_visible():
        next_btn.first.click()
    after_body = get_visible_body_text(page)
    assert after_body != before_body, "Expected dialogue reply or turn 2 after selecting valid Latte choice"


@test("T1-F09-03", 1, ("F9", "F10"), "Completing all turns in dialogue reaches quiet summary")
def t1_f09_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/dialogue")

    for _ in range(12):
        choices = page.locator("main button").filter(
            has_text=re.compile(r"latte|hielo|caliente|gracias|por favor|tarjeta|efectivo|luego|vale|aquí|llevar", re.I)
        )
        if choices.count() == 0:
            break
        choices.first.click()
        nxt = page.get_by_role("button", name=RE_NEXT)
        if nxt.count() > 0 and nxt.first.is_visible():
            nxt.first.click()

    body_low = get_visible_body_text(page).lower()
    assert re.search(r"\b(ready|finished|complete|done|well\s+done|replay|try\s+again|units?)\b", body_low), (
        f"Expected quiet completion summary after dialogue turns, got {body_low[:300]!r}"
    )
    assert_no_reward_bloat(page)


@test("T1-F09-04", 1, ("F9", "F10"), "Picking off-topic choice shows calm contextual hint without wrong")
def t1_f09_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/dialogue")

    off_topic = page.locator("main button").filter(
        has_text=re.compile(r"baño|mañana", re.I)
    ).first
    expect(off_topic).to_be_visible()
    off_topic.click()

    feedback = get_live_region_text(page) + " " + get_visible_body_text(page)
    assert_gentle_no_shaming(feedback, "dialogue hint")
    assert re.search(r"bathroom|goodbye|listen|drink|order|tomorrow", feedback, re.I), (
        f"Expected calm contextual hint on off-topic choice, got {feedback[:300]!r}"
    )


@test("T1-F09-05", 1, ("F9", "F2"), "Child dialogue displays visual scene and plays Spanish audio")
def t1_f09_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/dialogue")

    assert page.locator("main svg, main img").count() >= 1
    assert extract_lang_es_texts(page)
    ensure_playback_triggered(page)
    first_choice = page.locator("main button").filter(has=page.locator("[lang^='es']")).first
    expect(first_choice).to_be_visible()
    clear_speech_log(page)
    first_choice.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")


# ---------------------------------------------------------------------------
# F10 — Minimal Reward System (Anti-Bloat Contract)
# ---------------------------------------------------------------------------

@test("T1-F10-01", 1, ("F10",), "Landing, Child hub, and Adult hub contain zero gamification HUD/chrome")
def t1_f10_01(env: TestEnv) -> None:
    _, page = env.open_page()
    for route in (ROUTE_LANDING, ROUTE_CHILD, ROUTE_ADULT):
        goto_route(page, env.base_url, route)
        assert_no_reward_bloat(page)


@test("T1-F10-02", 1, ("F10",), "Allowed calm progress UI appears (N of M ready)")
def t1_f10_02(env: TestEnv) -> None:
    _, page = env.open_page()
    for route in (ROUTE_CHILD, ROUTE_ADULT):
        goto_route(page, env.base_url, route)
        body = get_visible_body_text(page)
        assert RE_PROGRESS_FRACTION.search(body), f"Expected quiet 'N of M' progress UI on {route}"
        assert re.search(r"\bready\b", body, re.I), f"Expected calm 'ready' mastery text on {route}"


@test("T1-F10-03", 1, ("F10", "F11"), "localStorage schemas strictly exclude reward-bloat keys")
def t1_f10_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)
    _listen_choices(page).first.click()
    assert_no_reward_bloat(page, check_chrome=False, check_prose=False, check_confetti=False, check_header_badges=False)


@test("T1-F10-04", 1, ("F10", "F7"), "Completing a unit/round shows calm completion card with zero confetti")
def t1_f10_04(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c2/match")

    tiles = _match_tiles(page)
    expect(tiles.first).to_be_visible()
    for _ in range(12):
        enabled = [i for i in range(tiles.count()) if tiles.nth(i).is_enabled()]
        if len(enabled) < 2:
            break
        first = enabled[0]
        for second in enabled[1:]:
            if tiles.nth(first).is_disabled():
                break
            tiles.nth(first).click()
            tiles.nth(second).click()
            if tiles.nth(first).is_disabled():
                break

    remaining = sum(1 for i in range(tiles.count()) if tiles.nth(i).is_enabled())
    assert remaining == 0, f"Expected all 8 tiles matched, {remaining} still enabled"
    body_low = get_visible_body_text(page).lower()
    assert re.search(
        r"\b(ready|complete|completed|finished|done|all\s+matched|matched|well\s+done|try\s+next|replay|play\s+again|new\s+round)\b",
        body_low,
    ), f"Expected quiet completion card after clearing round, got {body_low[:300]!r}"
    assert_no_reward_bloat(page)


@test("T1-F10-05", 1, ("F10", "F13"), "Global Chimes mute toggle silences SFX while Listen taps stay audible")
def t1_f10_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    install_audio_context_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")

    chimes_btn = page.locator("header button, header [role='switch']").filter(has_text=RE_CHIMES).or_(
        page.locator("header button[aria-label*='chime' i], header button[aria-label*='sound' i], header button[aria-label*='mute' i]")
    ).first
    expect(chimes_btn).to_be_visible()
    chimes_btn.click()

    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert isinstance(prefs, dict) and prefs.get("chimes") is False, f"Expected chimes=False, got {prefs!r}"

    page.reload(wait_until="load")
    assert get_storage_json(page, STORAGE_KEYS["prefs"]).get("chimes") is False

    osc_before = int(page.evaluate("() => (window.__audioSpy || {}).oscillators || 0"))
    clear_speech_log(page)
    play_btn = page.get_by_role("button", name=RE_PLAY).first
    expect(play_btn).to_be_visible()
    play_btn.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    next_btn = page.get_by_role("button", name=RE_NEXT)
    if next_btn.count() > 0 and next_btn.first.is_visible() and next_btn.first.is_enabled():
        next_btn.first.click()
    osc_after = int(page.evaluate("() => (window.__audioSpy || {}).oscillators || 0"))
    assert osc_after == osc_before, (
        f"Expected synth chime oscillators silenced when chimes=false (before={osc_before}, after={osc_after})"
    )
