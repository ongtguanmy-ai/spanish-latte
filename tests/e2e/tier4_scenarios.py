"""Tier 4 real-world end-to-end journey scenarios (T4-01..T4-10), mapped to authoritative F1-F16 IDs."""

from __future__ import annotations

import re

from playwright.sync_api import expect

from tests.e2e.helpers import (
    TINY_PNG_BYTES,
    TestEnv,
    VIEWPORT_DESKTOP,
    VIEWPORT_MOBILE,
    assert_all_visible_images_and_svgs_valid,
    assert_gentle_no_shaming,
    assert_no_horizontal_overflow,
    assert_no_reward_bloat,
    clear_speech_log,
    click_adult_door,
    click_check_link,
    click_child_door,
    decode_latte1,
    ensure_playback_triggered,
    extract_lang_es_texts,
    get_live_region_text,
    get_speech_log,
    get_storage_json,
    get_visible_body_text,
    goto_offline,
    goto_route,
    inject_bytes,
    inject_json,
    inject_status,
    install_speech_spy,
    largest_main_svg_shapes,
    reload_offline,
    set_storage_json,
    strip_syllable_dots,
    url_for,
    wait_for_sw_ready_and_controlled,
)
from tests.e2e.registry import test
from tests.e2e.selectors import (
    A1_ENGLISH_GLOSSES,
    BACKUP_PREFIX,
    PAGE_CHECK,
    RE_CHECK_ANSWER,
    RE_CHIMES,
    RE_ENGLISH_TOGGLE,
    RE_HOLD_GATE,
    RE_NEXT,
    RE_PLAY,
    RE_SLOW,
    ROUTE_ADULT,
    ROUTE_CHILD,
    ROUTE_LANDING,
    ROUTE_SOUND,
    SPANISH_NUMBERS_1_10,
    STORAGE_KEYS,
    UNIT_TITLE_PATTERNS,
)
from tests.e2e.tier1_modes_audio import (
    _discover_unit_card_ids_and_promote,
    _listen_choices,
    _match_spoken_choice_idx,
    _match_tiles,
    _wait_listen_choices,
)
from tests.e2e.tier1_state_pwa_check import (
    _export_backup_code,
    _flag_two_clips_and_read_summary,
    _restore_backup_code,
)


@test("T4-01", 4, ("F1", "F2", "F4", "F6", "F9", "F10", "F16"), "Parent and Child first evening visit")
def t4_01(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_MOBILE, has_touch=True, is_mobile=True)
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_LANDING)
    assert_no_reward_bloat(page)

    click_child_door(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    page.get_by_role("button", name=RE_NEXT).first.click()
    clear_speech_log(page)
    ensure_playback_triggered(page)

    goto_route(page, env.base_url, "#/child/c1/listen")
    ensure_playback_triggered(page)
    choices = _listen_choices(page)
    assert choices.count() == 2
    choices.first.click()
    assert_gentle_no_shaming(get_live_region_text(page), "child evening visit listen")

    goto_route(page, env.base_url, "#/child/c1/dialogue")
    assert extract_lang_es_texts(page)
    page.locator("main button").filter(has=page.locator("[lang^='es']")).first.click()

    child = get_storage_json(page, STORAGE_KEYS["child"])
    adult = get_storage_json(page, STORAGE_KEYS["adult"])
    assert child and child.get("cards")
    assert adult is None or not adult.get("cards")
    assert_no_reward_bloat(page)
    assert not env.tracker.blocked_leaks()


@test("T4-02", 4, ("F3", "F4", "F6", "F8", "F9", "F11"), "Busy Adult morning coffee prep (A1 flagship)")
def t4_02(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP)
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_LANDING)
    click_adult_door(page)

    goto_route(page, env.base_url, "#/adult/a1/discover")
    eng_toggle = page.get_by_role("button", name=RE_ENGLISH_TOGGLE).first
    eng_toggle.click()
    eng_toggle.click()
    page.get_by_role("button", name=RE_SLOW).first.click()

    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)
    choices_txt = " ".join(_listen_choices(page).all_inner_texts()).lower()
    for gloss in A1_ENGLISH_GLOSSES:
        assert gloss not in choices_txt

    goto_route(page, env.base_url, "#/adult/a1/build")
    for pat in (r"Quiero", r"un latte español", r"con hielo", r"por favor"):
        page.locator("main button").filter(has_text=re.compile(pat, re.I)).first.click()
    chk = page.get_by_role("button", name=RE_CHECK_ANSWER)
    if chk.count() > 0 and chk.first.is_visible() and chk.first.is_enabled():
        chk.first.click()

    goto_route(page, env.base_url, "#/adult/a1/dialogue")
    ok_choice = page.locator("main button").filter(has_text=re.compile(r"latte", re.I)).first
    expect(ok_choice).to_be_visible()
    ok_choice.click()

    page.reload(wait_until="load")
    assert get_storage_json(page, STORAGE_KEYS["prefs"])["lastDoor"] == "adult"
    assert get_storage_json(page, STORAGE_KEYS["adult"])["cards"]


@test("T4-03", 4, ("F6", "F10", "F11"), "Multi-visit spaced-repetition mastery progression and choice expansion")
def t4_03(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP)
    install_speech_spy(page)

    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    heard_state = get_storage_json(page, STORAGE_KEYS["child"])
    assert heard_state and heard_state.get("cards")
    assert all(prog.get("box", 0) == 0 for prog in heard_state["cards"].values()), (
        f"Discover alone should keep cards in 'heard' (box 0): {heard_state['cards']!r}"
    )

    goto_route(page, env.base_url, "#/child/c1/listen")
    ensure_playback_triggered(page)
    choices_new = _wait_listen_choices(page, expected_count=2)
    spoken = get_speech_log(page)[-1]["text"]
    match_idx = _match_spoken_choice_idx(choices_new, spoken)
    target_choice = choices_new.nth(match_idx) if match_idx is not None else choices_new.first
    target_choice.click()
    answered_state = get_storage_json(page, STORAGE_KEYS["child"])
    assert answered_state and answered_state.get("cards")
    assert answered_state["cards"] != heard_state["cards"], (
        f"Expected Listen answer to update card progress from Discover baseline: {answered_state['cards']!r}"
    )

    # Seed ALL real C1 cards (collected via Discover) to box 3 to verify choice expansion 2 -> 3 deterministically.
    _discover_unit_card_ids_and_promote(page, env.base_url, STORAGE_KEYS["child"], "#/child/c1/discover", target_box=3)
    goto_route(page, env.base_url, "#/child/c1/listen")
    page.reload(wait_until="networkidle")
    _wait_listen_choices(page, expected_count=3)
    assert_no_reward_bloat(page)


@test("T4-04", 4, ("F1", "F2", "F3", "F4", "F11"), "Shared device Child <-> Adult without profile bleed")
def t4_04(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP)
    install_speech_spy(page)

    goto_route(page, env.base_url, "#/child/c2/discover")
    ensure_playback_triggered(page)
    child_cards = set(get_storage_json(page, STORAGE_KEYS["child"])["cards"])

    click_adult_door(page)
    goto_route(page, env.base_url, "#/adult/a6/discover")
    ensure_playback_triggered(page)
    adult_cards = set(get_storage_json(page, STORAGE_KEYS["adult"])["cards"])

    chimes_btn = page.locator("header button, header [role='switch']").filter(has_text=RE_CHIMES).or_(
        page.locator("header button[aria-label*='chime' i], header button[aria-label*='sound' i], header button[aria-label*='mute' i]")
    ).first
    chimes_btn.click()

    page.reload(wait_until="load")
    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert prefs["lastDoor"] == "adult"
    assert prefs["chimes"] is False
    assert prefs["syllables"]["child"] is True
    assert prefs["showEnglish"]["child"] is False
    assert not (child_cards & adult_cards)


@test("T4-05", 4, ("F11", "F12", "F15"), "Backup and migrate Child/Adult state to fresh device via LATTE1.")
def t4_05(env: TestEnv) -> None:
    _, p1 = env.open_page()
    install_speech_spy(p1)
    goto_route(p1, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(p1)
    goto_route(p1, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(p1)
    goto_route(p1, env.base_url, ROUTE_LANDING)
    click_check_link(p1)
    expect(p1).to_have_url(re.compile(r"check\.html"))
    code = _export_backup_code(p1)
    assert code.startswith(BACKUP_PREFIX)
    decoded = decode_latte1(code)

    _, p2 = env.open_page()
    goto_route(p2, env.base_url, PAGE_CHECK)
    _restore_backup_code(p2, code)
    assert get_storage_json(p2, STORAGE_KEYS["child"])["cards"] == decoded["child"]["cards"]
    assert get_storage_json(p2, STORAGE_KEYS["adult"])["cards"] == decoded["adult"]["cards"]


@test("T4-06", 4, ("F3", "F6", "F9", "F11", "F12", "F16"), "Commuter offline flight session across A3, dialogue, and check.html")
def t4_06(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="allow")
    install_speech_spy(page)
    wait_for_sw_ready_and_controlled(page, env.base_url)

    goto_route(page, env.base_url, "#/adult/a3/discover")
    ensure_playback_triggered(page)
    ctx.set_offline(True)
    reload_offline(page)

    goto_route(page, env.base_url, "#/adult/a3/listen", wait_until="domcontentloaded")
    _listen_choices(page).first.click()
    goto_route(page, env.base_url, "#/adult/a3/dialogue", wait_until="domcontentloaded")
    assert extract_lang_es_texts(page)
    goto_offline(page, url_for(env.base_url, PAGE_CHECK))
    expect(page.locator("h1, h2").first).to_be_visible()

    ctx.set_offline(False)
    page.reload(wait_until="load")
    assert get_storage_json(page, STORAGE_KEYS["adult"])["cards"]


@test("T4-07", 4, ("F11", "F12", "F13"), "Grown-up hold-gate QA console and corrupt-storage recovery")
def t4_07(env: TestEnv) -> None:
    _, page1 = env.open_page()
    goto_route(page1, env.base_url, ROUTE_LANDING)
    hold = page1.locator(
        "[data-hold], button[aria-label*='hold' i], a[aria-label*='hold' i], "
        "[role='button'][aria-label*='hold' i], [title*='hold' i]"
    ).or_(
        page1.locator("header button, header a, header [role='button']").filter(has_text=RE_HOLD_GATE)
    )
    if hold.count() == 0:
        hold = page1.locator("a[href*='check.html']").first
    else:
        hold = hold.first
    box = hold.bounding_box()
    assert box is not None
    page1.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page1.mouse.down()
    try:
        expect(page1).to_have_url(re.compile(r"check\.html"), timeout=3500)
    finally:
        page1.mouse.up()
    summary, summary_after = _flag_two_clips_and_read_summary(page1)
    assert summary_after != summary, "Expected unflagging clip on check.html to update copyable feedback list"

    _, page2 = env.open_page()
    goto_route(page2, env.base_url, ROUTE_LANDING)
    set_storage_json(page2, STORAGE_KEYS["adult"], {"v": 1, "track": "adult", "visit": 1, "cards": {"a1_cafe_con_leche": {"box": 1}}, "unitsCompleted": [], "updatedAt": 1})
    page2.evaluate("k => localStorage.setItem(k, '{corrupt')", STORAGE_KEYS["child"])
    goto_route(page2, env.base_url, ROUTE_LANDING)
    expect(page2.locator("main")).to_be_visible()
    assert "a1_cafe_con_leche" in get_storage_json(page2, STORAGE_KEYS["adult"])["cards"]


@test("T4-08", 4, ("F2", "F5", "F13", "F16"), "Child numbers stay inline SVG even with raster manifest entries; Phonics Lab works")
def t4_08(env: TestEnv) -> None:
    ctx, page = env.open_page(viewport=VIEWPORT_MOBILE, has_touch=True, is_mobile=True, service_workers="block")
    install_speech_spy(page, voices=[{"name": "Castilian ES", "lang": "es-ES"}])
    fake_items = {f"count_{n}": {"imageUrl": f"pictures/fake_{n}.png"} for n in range(1, 11)}
    inject_json(ctx, "**/pictures/manifest.json", {"version": 1, "items": fake_items})
    inject_bytes(ctx, "**/pictures/fake_*.png", TINY_PNG_BYTES, "image/png")

    goto_route(page, env.base_url, "#/child/c5/discover")
    next_btn = page.get_by_role("button", name=RE_NEXT).first
    seen_words: set[str] = set()
    shape_counts: dict[str, int] = {}
    for _ in range(18):
        es = strip_syllable_dots(" ".join(extract_lang_es_texts(page)).lower())
        for nw in SPANISH_NUMBERS_1_10:
            if re.search(rf"\b{nw}\b", es):
                assert page.locator("main img[src*='pictures/fake_']").count() == 0, (
                    f"Number card {nw!r} MUST stay inline SVG, never replaced by pictures/ raster!"
                )
                shapes = largest_main_svg_shapes(page, min_dim=48.0)
                assert shapes >= 1, (
                    f"Number card {nw!r} rendered empty illustration SVG"
                )
                shape_counts[nw] = max(shape_counts.get(nw, 0), shapes)
                seen_words.add(nw)
        if len(seen_words) == 10:
            break
        if next_btn.count() > 0 and next_btn.is_enabled():
            next_btn.click()
        else:
            break
    missing = set(SPANISH_NUMBERS_1_10) - seen_words
    assert not missing, f"Expected all 10 distinct number cards inspected; missing={sorted(missing)}"
    expected_counts = {nw: idx for idx, nw in enumerate(SPANISH_NUMBERS_1_10, 1)}
    offsets = {shape_counts[nw] - expected_counts[nw] for nw in SPANISH_NUMBERS_1_10}
    assert len(offsets) == 1 and 0 <= next(iter(offsets)) <= 5, (
        f"Expected exact countable inline SVG progression across uno..diez (1..10, optional constant frame offset 0..5), "
        f"got {shape_counts!r}"
    )

    goto_route(page, env.base_url, ROUTE_SOUND)
    rr_btn = page.locator("main button, main [role='tab']").filter(has_text=re.compile(r"\brr\b|perro", re.I)).first
    expect(rr_btn).to_be_visible()
    rr_btn.click()
    body = get_visible_body_text(page).lower()
    assert "pero" in body and "perro" in body


@test("T4-09", 4, ("F4", "F12", "F13", "F16"), "Partial media upgrade: valid 1x1 PNG renders, broken PNG/MP3 fall back cleanly")
def t4_09(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    install_speech_spy(page, voices=[{"name": "Spain ES", "lang": "es-ES"}])
    inject_json(
        ctx,
        "**/pictures/manifest.json",
        {
            "version": 1,
            "items": {
                "cafe_con_leche": {"imageUrl": "pictures/valid_1x1.png"},
                "hola": {"imageUrl": "pictures/broken_404.png"},
            },
        },
    )
    inject_bytes(ctx, "**/pictures/valid_1x1.png", TINY_PNG_BYTES, "image/png")
    inject_status(ctx, "**/pictures/broken_404.png", status=404)
    inject_json(
        ctx,
        "**/audio/manifest.json",
        {
            "version": 1,
            "locale": "es-ES",
            "clips": {"a1_cafe_con_leche": {"text": "un café con leche", "audioUrl": "audio/missing.mp3"}},
        },
    )
    inject_status(ctx, "**/audio/missing.mp3", status=404)
    env.tracker.allow_status(404, "broken_404.png")
    env.tracker.allow_status(404, "missing.mp3")
    env.tracker.allow_console("broken_404.png", resource_only=True)
    env.tracker.allow_console("missing.mp3", resource_only=True)

    # Step through A1 Discover until cafe_con_leche appears: verify valid 1x1 PNG renders & broken MP3 falls back to speech.
    goto_route(page, env.base_url, "#/adult/a1/discover")
    next_a1 = page.get_by_role("button", name=RE_NEXT).first
    saw_valid_png = False
    for _ in range(12):
        es_a1 = strip_syllable_dots(" ".join(extract_lang_es_texts(page)).lower())
        if "café con leche" in es_a1 or "cafe con leche" in es_a1:
            img = page.locator("main img[src*='valid_1x1.png']").first
            expect(img).to_be_visible()
            dims = img.evaluate("el => ({ complete: el.complete, w: el.naturalWidth, h: el.naturalHeight })")
            assert dims["complete"] and dims["w"] == 1 and dims["h"] == 1, (
                f"Expected valid_1x1.png rendered at 1x1, got {dims}"
            )
            assert_all_visible_images_and_svgs_valid(page)
            clear_speech_log(page)
            page.get_by_role("button", name=RE_PLAY).first.click()
            page.wait_for_function("() => (window.__speechLog || []).length >= 1")
            saw_valid_png = True
            break
        if next_a1.count() > 0 and next_a1.is_visible() and next_a1.is_enabled():
            next_a1.click()
        else:
            break
    assert saw_valid_png, "Never encountered A1 'café con leche' card to verify valid_1x1.png upgrade & missing MP3 fallback"

    # Step through C1 Discover until hola appears: verify broken_404.png fell back to inline SVG with zero broken img.
    goto_route(page, env.base_url, "#/child/c1/discover")
    next_c1 = page.get_by_role("button", name=RE_NEXT).first
    saw_hola_fallback = False
    for _ in range(12):
        es_c1 = strip_syllable_dots(" ".join(extract_lang_es_texts(page)).lower())
        if re.search(r"\bhola\b", es_c1):
            assert_all_visible_images_and_svgs_valid(page)
            assert largest_main_svg_shapes(page, min_dim=48.0) >= 1, (
                "Expected inline SVG fallback for 'hola' when pictures/broken_404.png returned 404"
            )
            saw_hola_fallback = True
            break
        if next_c1.count() > 0 and next_c1.is_visible() and next_c1.is_enabled():
            next_c1.click()
        else:
            break
    assert saw_hola_fallback, "Never encountered C1 'hola' card to verify broken PNG -> inline SVG fallback"

    goto_route(page, env.base_url, PAGE_CHECK)
    expect(page.locator("h1, h2").first).to_be_visible()


@test("T4-10", 4, ("F3", "F7", "F10", "F12", "F15"), "Adult direct jump to A5 Match and A6 Pattern Unlock under reduced motion")
def t4_10(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP, reduced_motion="reduce")
    goto_route(page, env.base_url, ROUTE_ADULT)
    expect(page.get_by_text(UNIT_TITLE_PATTERNS["a5"]).first).to_be_visible()

    goto_route(page, env.base_url, "#/adult/a5/match")
    tiles = _match_tiles(page)
    expect(tiles.first).to_be_visible()
    assert tiles.count() == 12

    goto_route(page, env.base_url, "#/adult/a6/discover")
    body_chunks = [get_visible_body_text(page)]
    nxt = page.get_by_role("button", name=RE_NEXT).first
    for _ in range(10):
        if nxt.count() > 0 and nxt.is_enabled():
            nxt.click()
            body_chunks.append(get_visible_body_text(page))
        else:
            break
    all_a6 = "\n".join(body_chunks).lower()
    assert any(p in all_a6 for p in ("-ción", "-dad", "-mente", "-al"))
    assert any(v in all_a6 for v in ("quiero", "tengo", "voy a", "puedo"))

    goto_route(page, env.base_url, PAGE_CHECK)
    assert_no_reward_bloat(page)
    assert_no_horizontal_overflow(page, label="t4-10 check.html")
