"""Tier 2 (boundary & corner-case) E2E tests for F6-F10."""

from __future__ import annotations

import re

from playwright.sync_api import expect

from tests.e2e.helpers import (
    TestEnv,
    assert_gentle_no_shaming,
    assert_min_touch_targets,
    assert_no_horizontal_overflow,
    assert_no_reward_bloat,
    clear_speech_log,
    ensure_playback_triggered,
    extract_lang_es_texts,
    get_all_storage_keys,
    get_live_region_text,
    get_speech_log,
    get_storage_json,
    get_visible_body_text,
    goto_route,
    install_date_offset,
    install_speech_spy,
    is_harsh_red,
    is_nfc,
    strip_syllable_dots,
    VIEWPORT_MOBILE,
)
from tests.e2e.registry import test
from tests.e2e.selectors import (
    A1_ENGLISH_GLOSSES,
    RE_CHECK_ANSWER,
    RE_NEXT,
    RE_PLAY,
    RE_REPLAY_ROUND,
    RE_UNDO,
    ROUTE_ADULT,
    ROUTE_CHILD,
    ROUTE_LANDING,
    STORAGE_KEYS,
    TOO_ALIKE_PAIRS,
)
from tests.e2e.tier1_modes_audio import _listen_choices, _match_spoken_choice_idx, _match_tiles


# ---------------------------------------------------------------------------
# F6 — Listen & Tap boundary cases
# ---------------------------------------------------------------------------

@test("T2-F06-01", 2, ("F6", "F2"), "TOO_ALIKE guard: rojo/rosa never co-appear on C2 Listen choices")
def t2_f06_01(env: TestEnv) -> None:
    for _ in range(5):
        ctx, page = env.open_page()
        install_speech_spy(page)
        goto_route(page, env.base_url, "#/child/c2/listen")
        ensure_playback_triggered(page)
        choices = _listen_choices(page)
        expect(choices.first).to_be_visible()
        assert choices.count() >= 2, f"Expected >=2 choices on C2 Listen, got {choices.count()}"
        combined = " ".join(
            (choices.nth(i).get_attribute("aria-label") or "") + " " + choices.nth(i).inner_text()
            for i in range(choices.count())
        ).lower()
        assert not (re.search(r"\brojo\b", combined) and re.search(r"\brosa\b", combined)), (
            f"TOO_ALIKE collision rojo/rosa in C2 Listen choices: {combined!r}"
        )
        ctx.close()


@test("T2-F06-02", 2, ("F6",), "No duplicate choice cards within the same Listen & Tap question")
def t2_f06_02(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    for route in ("#/child/c3/listen", "#/adult/a2/listen"):
        goto_route(page, env.base_url, route)
        ensure_playback_triggered(page)
        choices = _listen_choices(page)
        expect(choices.first).to_be_visible()
        cnt = choices.count()
        assert cnt >= 2, f"Expected >=2 Listen choices on {route}, got {cnt}"
        keys: list[str] = []
        for i in range(cnt):
            el = choices.nth(i)
            key = (
                el.get_attribute("data-card-id")
                or el.get_attribute("aria-label")
                or el.inner_text().strip()
            )
            if key:
                keys.append(key.lower())
        assert len(keys) == cnt, (
            f"Expected every Listen choice on {route} to expose data-card-id/aria-label/text ({len(keys)}/{cnt})"
        )
        assert len(keys) == len(set(keys)), f"Duplicate choices on {route}: {keys}"


@test("T2-F06-03", 2, ("F6", "F11"), "Miss-then-hit same-visit guard keeps card from leaping to box >= 2")
def t2_f06_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)

    choices = _listen_choices(page)
    expect(choices.first).to_be_visible()
    assert choices.count() >= 3
    spoken = get_speech_log(page)[-1]["text"]
    right_idx = _match_spoken_choice_idx(choices, spoken)
    assert right_idx is not None, f"Could not uniquely match spoken prompt {spoken!r} to a choice"
    wrong_idx = (right_idx + 1) % choices.count()
    choices.nth(wrong_idx).click()
    choices.nth(right_idx).click()

    state = get_storage_json(page, STORAGE_KEYS["adult"])
    assert isinstance(state, dict) and state.get("cards"), "Expected card progress written to sl1-adult"
    for cid, prog in state["cards"].items():
        box = prog.get("box", 0)
        assert box <= 1, f"Same-visit miss-then-hit guard violated for {cid}: box={box} ({prog!r})"


@test("T2-F06-04", 2, ("F6", "F15"), "Keys 1-4 select choices and S replays slow safely out-of-range")
def t2_f06_04(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/listen")
    ensure_playback_triggered(page)

    page.keyboard.press("4")  # Out of range for 2-choice Child Listen
    expect(page.locator("main")).to_be_visible()

    clear_speech_log(page)
    page.keyboard.press("s")
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    rate = get_speech_log(page)[-1]["rate"]
    assert 0.60 <= rate <= 0.85, f"Expected slow speech on 'S', got rate={rate}"

    page.keyboard.press("1")
    expect(page.locator("main")).to_be_visible()


@test("T2-F06-05", 2, ("F6",), "Rapid double-click on choice does not skip multiple questions")
def t2_f06_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)

    main_txt_before = page.locator("main").inner_text()
    m_before = re.search(r"(\d+)\s*(?:of|/)\s*(\d+)", main_txt_before)
    assert m_before is not None, f"Expected step fraction (N of M) in Listen <main>: {main_txt_before[:250]!r}"
    step_before = int(m_before.group(1))

    target = _listen_choices(page).first
    target.dblclick(delay=0)

    main_txt_after = page.locator("main").inner_text()
    m_after = re.search(r"(\d+)\s*(?:of|/)\s*(\d+)", main_txt_after)
    assert m_after is not None, f"Step fraction disappeared after double-click: {main_txt_after[:250]!r}"
    step_after = int(m_after.group(1))
    assert step_after - step_before <= 1, (
        f"Rapid double-click skipped questions: {step_before} -> {step_after}"
    )


@test("T2-F06-06", 2, ("F6", "F3"), "English leak audit across Listen & Tap with showEnglish.adult=true")
def t2_f06_06(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    if isinstance(prefs, dict) and isinstance(prefs.get("showEnglish"), dict):
        assert prefs["showEnglish"].get("adult") is True, f"Expected default showEnglish.adult=true, got {prefs}"

    goto_route(page, env.base_url, "#/adult/a1/listen")
    for q in range(2):
        ensure_playback_triggered(page)
        choices = _listen_choices(page)
        expect(choices.first).to_be_visible()
        text = " ".join(choices.all_inner_texts()).lower()
        for gloss in A1_ENGLISH_GLOSSES:
            assert gloss not in text, f"English gloss {gloss!r} leaked in Adult Listen Q{q+1} choice: {text!r}"
        if q == 0:
            right_idx = _match_spoken_choice_idx(choices, get_speech_log(page)[-1]["text"])
            if right_idx is not None:
                choices.nth(right_idx).click()
            nxt = page.get_by_role("button", name=RE_NEXT)
            if nxt.count() > 0 and nxt.first.is_visible() and nxt.first.is_enabled():
                nxt.first.click()


# ---------------------------------------------------------------------------
# F7 — Match Pairs boundary cases
# ---------------------------------------------------------------------------

@test("T2-F07-01", 2, ("F7", "F10"), "Non-matching pair deselects gently without wrong text or red buzzer")
def t2_f07_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/match")

    tiles = _match_tiles(page)
    expect(tiles.first).to_be_visible()
    tiles.nth(0).click()
    for idx in range(1, tiles.count()):
        tiles.nth(idx).click()
        if tiles.nth(0).is_enabled():
            break

    feedback = get_live_region_text(page) + " " + get_visible_body_text(page)
    assert_gentle_no_shaming(feedback, "match mismatch")
    styles = tiles.nth(0).evaluate(
        "el => { const st = getComputedStyle(el); return { bg: st.backgroundColor, border: st.borderColor, color: st.color }; }"
    )
    assert not is_harsh_red(styles["bg"]), f"Harsh red buzzer background forbidden on Match mismatch: {styles['bg']}"
    assert not is_harsh_red(styles["border"]), f"Harsh red buzzer border forbidden on Match mismatch: {styles['border']}"
    assert not is_harsh_red(styles["color"]), f"Harsh red buzzer text color forbidden on Match mismatch: {styles['color']}"


@test("T2-F07-02", 2, ("F7",), "Tapping same Match tile twice never self-matches")
def t2_f07_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/child/c2/match")

    tiles = _match_tiles(page)
    expect(tiles.first).to_be_visible()
    tiles.nth(0).click()
    tiles.nth(0).click()

    enabled_cnt = sum(1 for i in range(tiles.count()) if tiles.nth(i).is_enabled())
    assert enabled_cnt == 8, f"Tile self-matched or disappeared; enabled={enabled_cnt}/8"


@test("T2-F07-03", 2, ("F7",), "Rapid tapping 3 tiles never permanently sticks board")
def t2_f07_03(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/child/c2/match")

    tiles = _match_tiles(page)
    expect(tiles.first).to_be_visible()
    tiles.nth(0).click(delay=0)
    tiles.nth(1).click(delay=0)
    tiles.nth(2).click(delay=0)
    expect(page.locator("main")).to_be_visible()
    enabled_cnt = sum(1 for i in range(tiles.count()) if tiles.nth(i).is_enabled())
    assert enabled_cnt >= 6, f"Unexpected mass lockout after rapid taps: {enabled_cnt}"


@test("T2-F07-04", 2, ("F7", "F2"), "TOO_ALIKE guard on Match board (rojo/rosa not co-present in C2)")
def t2_f07_04(env: TestEnv) -> None:
    for _ in range(5):
        ctx, page = env.open_page()
        goto_route(page, env.base_url, "#/child/c2/match")
        tiles = _match_tiles(page)
        expect(tiles.first).to_be_visible()
        assert tiles.count() == 8, f"Expected 8 tiles on C2 Match board, got {tiles.count()}"
        es_list = extract_lang_es_texts(page)
        assert len(es_list) >= 4, f"Expected >=4 Spanish labels on C2 Match board, got {es_list}"
        es_words = " ".join(es_list).lower()
        for a, b in TOO_ALIKE_PAIRS:
            assert not (re.search(rf"\b{re.escape(a)}\b", es_words) and re.search(rf"\b{re.escape(b)}\b", es_words)), (
                f"TOO_ALIKE collision ({a}, {b}) on C2 Match board: {es_words!r}"
            )
        ctx.close()


@test("T2-F07-05", 2, ("F7", "F1"), "Switching tracks mid-board resets Match tile count cleanly to 12")
def t2_f07_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/child/c3/match")
    _match_tiles(page).first.click()

    goto_route(page, env.base_url, "#/adult/a1/match")
    tiles = _match_tiles(page)
    expect(tiles.first).to_be_visible()
    assert tiles.count() == 12, f"Expected 12 fresh Adult tiles after switch, got {tiles.count()}"


# ---------------------------------------------------------------------------
# F8 — Build the Phrase boundary cases
# ---------------------------------------------------------------------------

@test("T2-F08-01", 2, ("F8", "F10"), "Submitting distractor or wrong order gives gentle retry")
def t2_f08_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/build")

    distractor = page.locator("main button").filter(has_text=re.compile(r"sin\s+agua", re.I)).first
    expect(distractor).to_be_visible()
    distractor.click()

    check_btn = page.get_by_role("button", name=RE_CHECK_ANSWER)
    if check_btn.count() > 0 and check_btn.first.is_visible() and check_btn.first.is_enabled():
        check_btn.first.click()

    feedback = get_live_region_text(page) + " " + get_visible_body_text(page)
    assert_gentle_no_shaming(feedback, "build distractor check")


@test("T2-F08-02", 2, ("F8",), "Clicking Check on empty tray does not crash or falsely pass")
def t2_f08_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/build")

    check_btn = page.get_by_role("button", name=RE_CHECK_ANSWER)
    if check_btn.count() > 0 and check_btn.first.is_visible() and check_btn.first.is_enabled():
        check_btn.first.click()
    body = get_visible_body_text(page)
    assert not re.search(r"\b(unit\s+ready|completed|well\s+done)\b", body, re.I), (
        "Empty tray must never falsely complete phrase builder"
    )


@test("T2-F08-03", 2, ("F8",), "Repeated undo back to empty tray restores initial bank without duplicates")
def t2_f08_03(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/build")

    bank_tokens = ("Quiero", "un latte español", "con hielo")
    for tok in bank_tokens:
        page.locator("main button").filter(has_text=re.compile(tok, re.I)).first.click()

    undo_btn = page.get_by_role("button", name=RE_UNDO)
    for tok in reversed(bank_tokens):
        if undo_btn.count() > 0 and undo_btn.first.is_visible() and undo_btn.first.is_enabled():
            undo_btn.first.click()
        else:
            page.locator("main button").filter(has_text=re.compile(tok, re.I)).first.click()

    for tok in bank_tokens:
        matches = page.locator("main button").filter(has_text=re.compile(tok, re.I)).count()
        assert matches == 1, f"Expected exactly 1 block for {tok!r} after undo, saw {matches}"


@test("T2-F08-04", 2, ("F8",), "Multi-word block preserves NFC Spanish diacritics (español)")
def t2_f08_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/build")

    block = page.locator("main button").filter(has_text=re.compile(r"latte español", re.I)).first
    expect(block).to_be_visible()
    block.click()
    for txt in extract_lang_es_texts(page):
        assert is_nfc(txt), f"Non-NFC text in Build tray: {txt!r}"
    assert "\u00f1" in get_visible_body_text(page)


@test("T2-F08-05", 2, ("F8", "F14"), "Build block bank wraps cleanly on 390x844 with >= 44x44 targets")
def t2_f08_05(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_MOBILE, has_touch=True, is_mobile=True)
    goto_route(page, env.base_url, "#/adult/a1/build")
    assert_no_horizontal_overflow(page, label="mobile A1 build")
    assert_min_touch_targets(page)


# ---------------------------------------------------------------------------
# F9 — Real-Life Mini-Dialogues boundary cases
# ---------------------------------------------------------------------------

@test("T2-F09-01", 2, ("F9", "F15"), "Keyboard keys 1-4 select dialogue responses safely")
def t2_f09_01(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/dialogue")

    body_before = get_visible_body_text(page)
    live_before = get_live_region_text(page)
    clear_speech_log(page)

    page.keyboard.press("4")  # Out of range when 3 choices exist
    expect(page.locator("main")).to_be_visible()
    assert get_visible_body_text(page) == body_before, "Out-of-range key '4' should not alter 3-choice dialogue"

    page.keyboard.press("1")
    expect(page.locator("main")).to_be_visible()
    body_after = get_visible_body_text(page)
    live_after = get_live_region_text(page)
    speech_after = get_speech_log(page)
    assert (
        body_after != body_before
        or live_after != live_before
        or len(speech_after) >= 1
    ), "Pressing key '1' produced zero dialogue reaction (reply, hint, live update, or speech)"


@test("T2-F09-02", 2, ("F9", "F13"), "Replay partner prompt button works after gentle retry")
def t2_f09_02(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a2/dialogue")
    ensure_playback_triggered(page)
    prompt_text = get_speech_log(page)[0]["text"].lower()

    choices = page.locator("main button").filter(has=page.locator("[lang^='es']"))
    expect(choices.first).to_be_visible()
    choices.last.click()

    clear_speech_log(page)
    play_btn = page.get_by_role("button", name=RE_PLAY).first
    expect(play_btn).to_be_visible()
    play_btn.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    replayed = get_speech_log(page)[-1]["text"].lower()
    assert replayed == prompt_text or any(tok in replayed for tok in prompt_text.split() if len(tok) >= 4)


@test("T2-F09-03", 2, ("F9",), "Switching hash mid-dialogue resets turn cleanly to turn 1")
def t2_f09_03(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/dialogue")
    a1_choice = page.locator("main button").filter(has_text=re.compile(r"latte", re.I)).first
    a1_choice.click()
    nxt = page.get_by_role("button", name=RE_NEXT)
    if nxt.count() > 0 and nxt.first.is_visible():
        nxt.first.click()

    goto_route(page, env.base_url, "#/adult/a2/dialogue")
    body = get_visible_body_text(page)
    assert not re.search(r"barista|caliente o con hielo", body, re.I), (
        f"Leftover A1 dialogue leaked into A2: {body[:300]!r}"
    )


@test("T2-F09-04", 2, ("F9",), "Replay button on dialogue completion restarts scenario at turn 1")
def t2_f09_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/child/c1/dialogue")
    t1_texts = extract_lang_es_texts(page)
    ready = page.get_by_role("button", name=RE_REPLAY_ROUND).or_(
        page.locator("main button:enabled").filter(has=page.locator("[lang^='es']"))
    )
    advanced = False
    replayed = False

    for _ in range(12):
        # The partner answers aloud between turns, so wait for the next set of choices.
        expect(ready.first).to_be_visible(timeout=10000)
        replay = page.get_by_role("button", name=RE_REPLAY_ROUND)
        if replay.count() > 0 and replay.first.is_visible():
            replay.first.click()
            replayed = True
            break
        nxt = page.get_by_role("button", name=RE_NEXT)
        if nxt.count() > 0 and nxt.first.is_visible() and nxt.first.is_enabled():
            nxt.first.click()
            advanced = True
            continue
        choices = page.locator("main button:enabled").filter(has=page.locator("[lang^='es']"))
        if choices.count() > 0:
            choices.first.click()
            if extract_lang_es_texts(page) != t1_texts:
                advanced = True
        else:
            break

    assert advanced, "Dialogue never advanced beyond turn 1 before checking Replay"
    assert replayed, "Replay button never appeared or was never clicked at dialogue completion"
    assert sorted(extract_lang_es_texts(page)) == sorted(t1_texts), "Replay did not return dialogue to turn 1 prompt"
    choices_after = page.locator("main button").filter(has=page.locator("[lang^='es']"))
    assert choices_after.count() >= 2, f"Replay did not restore turn 1 reply choices (got {choices_after.count()})"


@test("T2-F09-05", 2, ("F9",), "Rapid double-clicking right dialogue response does not skip turns")
def t2_f09_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/dialogue")
    ok = page.locator("main button").filter(has_text=re.compile(r"latte", re.I)).first
    expect(ok).to_be_visible()
    ok.dblclick(delay=0)
    body = get_visible_body_text(page).lower()
    assert "unit ready" not in body and "scenario complete" not in body
    m = re.search(r"turn\s*(\d+)\s*(?:of|/)\s*(\d+)", body)
    if m:
        assert int(m.group(1)) <= 2, f"Double-click skipped past turn 2: {m.group(0)}"


# ---------------------------------------------------------------------------
# F10 — Minimal Reward System boundary cases
# ---------------------------------------------------------------------------

@test("T2-F10-01", 2, ("F10", "F6"), "Zero hearts, lives, or lockout after 10 consecutive misses")
def t2_f10_01(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)

    choices = _listen_choices(page)
    expect(choices.first).to_be_visible()
    assert choices.count() >= 3
    spoken = get_speech_log(page)[-1]["text"]
    right_idx = _match_spoken_choice_idx(choices, spoken)
    assert right_idx is not None, f"Could not uniquely match spoken prompt {spoken!r} to a choice"
    wrong_idx = (right_idx + 1) % choices.count()

    for _ in range(10):
        btn = choices.nth(wrong_idx)
        if btn.is_enabled():
            btn.click()
            bg = btn.evaluate("el => getComputedStyle(el).backgroundColor")
            assert not is_harsh_red(bg), f"Harsh red buzzer forbidden after repeated misses: {bg}"

    assert_no_reward_bloat(page)
    expect(choices.first).to_be_visible()


@test("T2-F10-02", 2, ("F10", "F11"), "Advancing Date clock across 3-5 days shows zero streak or guilt")
def t2_f10_02(env: TestEnv) -> None:
    _, page = env.open_page()
    install_date_offset(page, offset_ms=0)
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)
    baseline_now = int(page.evaluate("() => Date.now()"))

    day_ms = 24 * 60 * 60 * 1000
    for days in (1, 2, 5):
        target_offset = days * day_ms
        page.evaluate("ms => { window.__setDateOffsetMs(ms); }", target_offset)
        page.reload(wait_until="load")
        shifted_now = int(page.evaluate("() => Date.now()"))
        assert shifted_now - baseline_now >= target_offset - 60000, (
            f"Fake clock did not persist across reload for +{days}d: delta={shifted_now - baseline_now}ms"
        )
        assert_no_reward_bloat(page)
        goto_route(page, env.base_url, ROUTE_ADULT)
        assert_no_reward_bloat(page)


@test("T2-F10-03", 2, ("F10", "F2"), "Legitimate C6 word 'la estrella' (star) passes anti-bloat audit")
def t2_f10_03(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/child/c6/discover")
    next_btn = page.get_by_role("button", name=RE_NEXT).first
    saw_estrella = False
    for _ in range(12):
        if "estrella" in strip_syllable_dots(get_visible_body_text(page).lower()):
            saw_estrella = True
            assert_no_reward_bloat(page)
            break
        if next_btn.count() > 0 and next_btn.is_enabled():
            next_btn.click()
        else:
            break
    assert saw_estrella, "Expected to encounter 'estrella' vocabulary card inside C6 Discover"


@test("T2-F10-04", 2, ("F10", "F3"), "Legitimate time words (Buenos días, hoy, mañana) do not trip streak check")
def t2_f10_04(env: TestEnv) -> None:
    _, page = env.open_page()
    found_words: set[str] = set()
    for route in ("#/child/c1/discover", "#/adult/a2/discover", "#/adult/a4/discover"):
        goto_route(page, env.base_url, route)
        next_btn = page.get_by_role("button", name=RE_NEXT).first
        for _ in range(10):
            txt = strip_syllable_dots(get_visible_body_text(page).lower())
            for term in ("buenos días", "hoy", "mañana"):
                if term in txt:
                    found_words.add(term)
            assert_no_reward_bloat(page)
            if next_btn.count() > 0 and next_btn.is_visible() and next_btn.is_enabled():
                next_btn.click()
            else:
                break
    assert found_words, "Expected to encounter at least one of 'Buenos días', 'hoy', or 'mañana' while scanning"


@test("T2-F10-05", 2, ("F10", "F11"), "localStorage contains only documented app keys (no tracking keys)")
def t2_f10_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    for route in (ROUTE_LANDING, ROUTE_CHILD, ROUTE_ADULT, "#/child/c1/discover", "#/adult/a1/discover", "check.html"):
        goto_route(page, env.base_url, route)
    allowed = set(STORAGE_KEYS.values())
    extra = [k for k in get_all_storage_keys(page) if k not in allowed]
    assert not extra, f"Unexpected undocumented localStorage keys: {extra}"
