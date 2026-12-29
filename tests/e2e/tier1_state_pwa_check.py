"""Tier 1 (happy-path) E2E tests for F11-F16: Persistence, check.html, Audio, Responsive, A11y, PWA."""

from __future__ import annotations

import re

from playwright.sync_api import expect

from tests.e2e.helpers import (
    PNG_MAGIC,
    TestEnv,
    VIEWPORT_DESKTOP,
    VIEWPORT_MOBILE,
    VIEWPORT_TABLET,
    assert_gentle_no_shaming,
    assert_min_touch_targets,
    assert_no_horizontal_overflow,
    clear_speech_log,
    click_check_link,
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
    install_audio_context_spy,
    install_speech_spy,
    reload_offline,
    scan_static_leading_slashes,
    url_for,
    wait_for_sw_ready_and_controlled,
)
from tests.e2e.registry import test
from tests.e2e.selectors import (
    BACKUP_PREFIX,
    CHECK_LINK_CSS,
    KEY_ROUTES,
    PAGE_CHECK,
    RE_CHECK_LINK,
    RE_CHIMES,
    RE_ENGLISH_TOGGLE,
    RE_EXPORT,
    RE_FLAG_WRONG,
    RE_HOLD_GATE,
    RE_MIC_KILL,
    RE_NEXT,
    RE_PLAY,
    RE_RESTORE,
    RE_SLOW,
    RE_SYLLABLES,
    ROUTE_ADULT,
    ROUTE_CHILD,
    ROUTE_LANDING,
    ROUTE_SOUND,
    STORAGE_KEYS,
)


def _export_backup_code(page) -> str:
    export_btn = page.get_by_role("button", name=RE_EXPORT)
    if export_btn.count() > 0 and export_btn.first.is_visible():
        export_btn.first.click()
    textareas = page.locator("textarea, input[type='text']")
    for i in range(textareas.count()):
        val = textareas.nth(i).input_value().strip()
        if val.startswith(BACKUP_PREFIX):
            return val
    # Fallback: check visible code/pre block
    match = re.search(r"LATTE1\.[A-Za-z0-9+/=_-]+", get_visible_body_text(page))
    assert match is not None, "Could not locate exported LATTE1. backup code on check.html"
    return match.group(0)


def _restore_backup_code(page, code: str) -> None:
    field = page.locator("textarea[placeholder*='LATTE' i], input[placeholder*='LATTE' i], textarea").last
    expect(field).to_be_visible()
    field.fill(code)
    btn = page.get_by_role("button", name=RE_RESTORE).first
    expect(btn).to_be_visible()
    btn.click()


def _find_clip_rows(page):
    """Locate clip QA rows on check.html containing a flag control."""
    explicit = page.locator("[data-clip-id]")
    if explicit.count() >= 2:
        return explicit
    return page.locator("tr, li, [role='row']").filter(
        has=page.get_by_role("button", name=RE_FLAG_WRONG)
    )


def _flag_two_clips_and_read_summary(page) -> tuple[str, str]:
    """Flag row 0 and row 1 safely via row-scoped locators, then unflag row 0."""
    rows = _find_clip_rows(page)
    assert rows.count() >= 2, f"Expected >=2 clip QA rows with flag buttons on check.html, got {rows.count()}"
    row0_btn = rows.nth(0).get_by_role("button", name=RE_FLAG_WRONG).first
    row1_btn = rows.nth(1).get_by_role("button", name=RE_FLAG_WRONG).first
    expect(row0_btn).to_be_visible()
    expect(row1_btn).to_be_visible()

    row0_btn.click()
    row1_btn.click()

    def _read_summary() -> str:
        return " ".join([
            el.input_value() if el.evaluate("e => 'value' in e") else el.inner_text()
            for el in page.locator("textarea, pre, code, [data-qa-report]").all()
        ])

    summary = _read_summary()
    assert len(summary.strip()) > 10, "Expected non-empty copyable flagged-clip feedback list"

    row0_btn_after = rows.nth(0).get_by_role("button", name=RE_FLAG_WRONG).first
    row0_btn_after.click()
    summary_after = _read_summary()
    return summary, summary_after


# ---------------------------------------------------------------------------
# F11 — Persistence, Dual Profiles & LATTE1. Backup/Restore
# ---------------------------------------------------------------------------

@test("T1-F11-01", 1, ("F11",), "Child and Adult progress persist independently across full reload")
def t1_f11_01(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)

    child_before = get_storage_json(page, STORAGE_KEYS["child"])
    adult_before = get_storage_json(page, STORAGE_KEYS["adult"])
    assert child_before and child_before.get("cards"), "Expected C1 card persisted in sl1-child"
    assert adult_before and adult_before.get("cards"), "Expected A1 card persisted in sl1-adult"
    assert not (set(child_before["cards"]) & set(adult_before["cards"])), "Profiles must not share cards"

    page.reload(wait_until="load")
    assert get_storage_json(page, STORAGE_KEYS["child"])["cards"] == child_before["cards"]
    assert get_storage_json(page, STORAGE_KEYS["adult"])["cards"] == adult_before["cards"]


@test("T1-F11-02", 1, ("F11",), "Preferences persist across full reload")
def t1_f11_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/discover")

    chimes_btn = page.locator("header button, header [role='switch']").filter(has_text=RE_CHIMES).or_(
        page.locator("header button[aria-label*='chime' i], header button[aria-label*='sound' i], header button[aria-label*='mute' i]")
    ).first
    chimes_btn.click()
    page.get_by_role("button", name=RE_ENGLISH_TOGGLE).first.click()

    goto_route(page, env.base_url, "#/child/c1/discover")
    page.get_by_role("button", name=RE_SYLLABLES).first.click()

    page.reload(wait_until="load")
    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert prefs["chimes"] is False
    assert prefs["showEnglish"]["adult"] is False
    assert prefs["syllables"]["child"] is False


@test("T1-F11-03", 1, ("F11", "F12"), "LATTE1. backup export produces UTF-8 safe base64 code")
def t1_f11_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)

    goto_route(page, env.base_url, PAGE_CHECK)
    code = _export_backup_code(page)
    assert re.fullmatch(r"LATTE1\.[A-Za-z0-9+/=_-]+", code), f"Invalid LATTE1 format: {code!r}"
    assert len(code) > 20
    decoded = decode_latte1(code)
    assert "child" in decoded and "adult" in decoded and "prefs" in decoded, f"Unexpected keys: {decoded.keys()}"


@test("T1-F11-04", 1, ("F11", "F12"), "LATTE1. backup restore round-trips Child, Adult, and prefs")
def t1_f11_04(env: TestEnv) -> None:
    _, page1 = env.open_page()
    install_speech_spy(page1)
    goto_route(page1, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page1)
    goto_route(page1, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page1)
    child_exp = get_storage_json(page1, STORAGE_KEYS["child"])
    adult_exp = get_storage_json(page1, STORAGE_KEYS["adult"])
    goto_route(page1, env.base_url, PAGE_CHECK)
    code = _export_backup_code(page1)

    _, page2 = env.open_page()
    goto_route(page2, env.base_url, PAGE_CHECK)
    _restore_backup_code(page2, code)

    page2.wait_for_function(
        "k => { const r = localStorage.getItem(k); return Boolean(r && Object.keys(JSON.parse(r).cards || {}).length >= 1); }",
        arg=STORAGE_KEYS["child"],
    )
    assert get_storage_json(page2, STORAGE_KEYS["child"])["cards"] == child_exp["cards"]
    assert get_storage_json(page2, STORAGE_KEYS["adult"])["cards"] == adult_exp["cards"]


@test("T1-F11-05", 1, ("F11",), "Cross-tab storage writes preserve both doors and same-key progress without clobbering")
def t1_f11_05(env: TestEnv) -> None:
    ctx = env.new_context()
    install_speech_spy(ctx)
    _, tab1 = env.open_page(context=ctx)
    _, tab2 = env.open_page(context=ctx)

    goto_route(tab1, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(tab1)
    tab1_child_cards = set((get_storage_json(tab1, STORAGE_KEYS["child"]) or {}).get("cards", {}))
    assert tab1_child_cards, "Expected Tab 1 to record at least one C1 card in sl1-child"

    goto_route(tab2, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(tab2)
    clear_speech_log(tab2)
    goto_route(tab2, env.base_url, "#/child/c2/discover")
    ensure_playback_triggered(tab2)

    tab1.reload(wait_until="load")
    merged_child_cards = set((get_storage_json(tab1, STORAGE_KEYS["child"]) or {}).get("cards", {}))
    assert tab1_child_cards.issubset(merged_child_cards), (
        f"Tab 2 write to sl1-child clobbered Tab 1 C1 cards: before={sorted(tab1_child_cards)}, after={sorted(merged_child_cards)}"
    )
    assert len(merged_child_cards) > len(tab1_child_cards), (
        f"Expected Tab 2 C2 card added alongside Tab 1 C1 cards in sl1-child, got {sorted(merged_child_cards)}"
    )
    assert get_storage_json(tab1, STORAGE_KEYS["adult"])["cards"], "Adult progress missing in Tab 1"


@test("T1-F11-06", 1, ("F11", "F12"), "Empty baseline export produces valid LATTE1. code and restores cleanly")
def t1_f11_06(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, PAGE_CHECK)
    code = _export_backup_code(page)
    assert code.startswith(BACKUP_PREFIX)
    decoded = decode_latte1(code)
    assert isinstance(decoded, dict)
    assert decoded["child"].get("cards") == {}, f"Expected empty child cards in baseline export, got {decoded['child']!r}"
    assert decoded["adult"].get("cards") == {}, f"Expected empty adult cards in baseline export, got {decoded['adult']!r}"
    _restore_backup_code(page, code)
    live = get_live_region_text(page)
    assert not re.search(r"\b(error|invalid|undefined)\b", live, re.I), f"Unexpected error on empty restore: {live!r}"
    for key in (STORAGE_KEYS["child"], STORAGE_KEYS["adult"]):
        stored = get_storage_json(page, key)
        if stored is not None:
            assert isinstance(stored, dict), f"Expected dict in {key}, got {type(stored).__name__}"
            assert stored.get("cards") == {}, f"Expected empty cards in {key} after empty restore, got {stored.get('cards')!r}"


# ---------------------------------------------------------------------------
# F12 — Grown-Ups & Audio QA Console (check.html)
# ---------------------------------------------------------------------------

@test("T1-F12-01", 1, ("F12", "F15"), "check.html reachable via keyboard-accessible link from main app")
def t1_f12_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)

    direct = page.locator(f"{CHECK_LINK_CSS}:visible")
    if direct.count() > 0:
        direct.first.focus()
        page.keyboard.press("Enter")
    else:
        fallback = page.get_by_role("link", name=RE_CHECK_LINK).or_(
            page.get_by_role("button", name=RE_CHECK_LINK)
        ).locator("visible=true").first
        fallback.focus()
        page.keyboard.press("Enter")

    expect(page).to_have_url(re.compile(r"check\.html"))
    expect(page.locator("h1, h2").first).to_be_visible()


@test("T1-F12-02", 1, ("F12",), "Press-and-hold (1.2s) gate opens check.html")
def t1_f12_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)

    hold_btn = page.locator(
        "[data-hold], button[aria-label*='hold' i], a[aria-label*='hold' i], "
        "[role='button'][aria-label*='hold' i], [title*='hold' i]"
    ).or_(
        page.locator("header button, header a, header [role='button']").filter(has_text=RE_HOLD_GATE)
    )
    if hold_btn.count() == 0:
        hold_btn = page.locator(CHECK_LINK_CSS).or_(
            page.locator("header button, header a").filter(has_text=RE_CHECK_LINK)
        )
    target = hold_btn.first
    expect(target).to_be_visible()
    box = target.bounding_box()
    assert box is not None
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    try:
        expect(page).to_have_url(re.compile(r"check\.html"), timeout=3500)
    finally:
        page.mouse.up()


@test("T1-F12-03", 1, ("F12", "F11"), "check.html displays independent Child and Adult mastery breakdown")
def t1_f12_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)
    page.get_by_role("button", name=RE_NEXT).first.click()
    ensure_playback_triggered(page)

    goto_route(page, env.base_url, PAGE_CHECK)
    body = get_visible_body_text(page)
    assert re.search(r"child", body, re.I) and re.search(r"adult", body, re.I), (
        f"Expected separate Children and Adult mastery sections: {body[:400]!r}"
    )
    assert "NaN" not in body


@test("T1-F12-04", 1, ("F12", "F13"), "Clip-by-clip QA table exposes Play, Slow, and Audio Source indicator")
def t1_f12_04(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, PAGE_CHECK)

    rows = _find_clip_rows(page)
    assert rows.count() >= 1, "Expected clip-by-clip QA rows on check.html"
    row_text = rows.first.inner_text()
    assert re.search(r"\b(browser|speech|voice|mp3|elevenlabs)\b", row_text, re.I), (
        f"Expected per-clip audio source indicator in row {row_text!r}"
    )
    play_btn = rows.first.get_by_role("button", name=RE_PLAY).first
    slow_btn = rows.first.get_by_role("button", name=RE_SLOW).first
    expect(play_btn).to_be_visible()
    expect(slow_btn).to_be_visible()

    clear_speech_log(page)
    play_btn.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    normal_rate = get_speech_log(page)[-1]["rate"]

    slow_btn.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 2")
    slow_rate = get_speech_log(page)[-1]["rate"]
    assert slow_rate < normal_rate, f"Expected QA slow rate ({slow_rate}) < normal ({normal_rate})"


@test("T1-F12-05", 1, ("F12",), "Sounds wrong flagging collects clips into copyable feedback list")
def t1_f12_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, PAGE_CHECK)

    summary, summary_after = _flag_two_clips_and_read_summary(page)
    assert summary_after != summary, "Expected unflagging 1 clip to update copyable summary"


@test("T1-F12-06", 1, ("F12",), "Copyable AI prompt, Offline PWA status, and mic kill-switch present")
def t1_f12_06(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, PAGE_CHECK)

    body = get_visible_body_text(page)
    assert re.search(r"spanish", body, re.I) and re.search(r"prompt|voice|chat|tutor|ai", body, re.I), (
        "Expected copyable Spanish AI voice-chat prompt on check.html"
    )
    assert re.search(r"offline|pwa|service\s*worker|cached|install", body, re.I), (
        "Expected offline/PWA status indicator on check.html"
    )

    mic_toggle = page.locator("input[type='checkbox'], button[role='switch'], button").filter(
        has_text=RE_MIC_KILL
    ).or_(page.get_by_label(RE_MIC_KILL)).first
    expect(mic_toggle).to_be_visible()
    mic_toggle.click()
    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert isinstance(prefs, dict) and prefs.get("micEnabled") is False, f"Expected micEnabled=False, got {prefs!r}"


# ---------------------------------------------------------------------------
# F13 — Audio Fallback & SFX Resilience (es-ES PRIMARY OVERRIDE)
# ---------------------------------------------------------------------------

@test("T1-F13-01", 1, ("F13",), "Missing audio/manifest.json (404) falls back cleanly to speechSynthesis")
def t1_f13_01(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    install_speech_spy(page, voices=[{"name": "Castilian ES", "lang": "es-ES"}])
    inject_status(ctx, "**/audio/manifest.json", status=404)
    env.tracker.allow_status(404, "audio/manifest.json")
    env.tracker.allow_console("audio/manifest.json", resource_only=True)

    goto_route(page, env.base_url, "#/adult/a1/discover")
    clear_speech_log(page)
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    entry = get_speech_log(page)[-1]
    assert re.match(r"^es(?:-|$)", entry["lang"] or entry["voiceLang"] or "", re.I)


@test("T1-F13-02", 1, ("F13",), "Empty audio/manifest.json falls back cleanly with normal and slow rates")
def t1_f13_02(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    install_speech_spy(page, voices=[{"name": "Castilian ES", "lang": "es-ES"}])
    inject_json(ctx, "**/audio/manifest.json", {"version": 1, "locale": "es-ES", "clips": {}})

    goto_route(page, env.base_url, "#/child/c1/discover")
    clear_speech_log(page)
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    normal = get_speech_log(page)[-1]["rate"]

    page.get_by_role("button", name=RE_SLOW).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 2")
    slow = get_speech_log(page)[-1]["rate"]
    assert normal >= 0.85, f"Expected normal speech rate >= 0.85, got {normal}"
    assert 0.60 <= slow <= 0.82, f"Expected slow speech rate ~0.72, got {slow}"


@test("T1-F13-03", 1, ("F13",), "Spanish voice preference cascade: es-ES -> es-MX -> es-419 -> es-US -> es")
def t1_f13_03(env: TestEnv) -> None:
    cases = [
        (
            "es-ES",
            [
                {"name": "English GB", "lang": "en-GB"},
                {"name": "Mexican ES", "lang": "es-MX"},
                {"name": "LatAm 419", "lang": "es-419"},
                {"name": "US Spanish", "lang": "es-US"},
                {"name": "Spain ES", "lang": "es-ES"},
            ],
        ),
        (
            "es-MX",
            [
                {"name": "English US", "lang": "en-US"},
                {"name": "US Spanish", "lang": "es-US"},
                {"name": "LatAm 419", "lang": "es-419"},
                {"name": "Mexican ES", "lang": "es-MX"},
            ],
        ),
        (
            "es-419",
            [
                {"name": "English US", "lang": "en-US"},
                {"name": "Generic ES", "lang": "es"},
                {"name": "US Spanish", "lang": "es-US"},
                {"name": "LatAm 419", "lang": "es-419"},
            ],
        ),
        (
            "es-US",
            [
                {"name": "English US", "lang": "en-US"},
                {"name": "Generic ES", "lang": "es"},
                {"name": "US Spanish", "lang": "es-US"},
            ],
        ),
        (
            "es",
            [
                {"name": "English US", "lang": "en-US"},
                {"name": "French FR", "lang": "fr-FR"},
                {"name": "Generic ES", "lang": "es"},
            ],
        ),
    ]
    for expected_lang, voice_list in cases:
        ctx, page = env.open_page(service_workers="block")
        install_speech_spy(page, voices=voice_list)
        inject_json(ctx, "**/audio/manifest.json", {"version": 1, "clips": {}})
        goto_route(page, env.base_url, "#/adult/a1/discover")
        clear_speech_log(page)
        page.get_by_role("button", name=RE_PLAY).first.click()
        page.wait_for_function("() => (window.__speechLog || []).length >= 1")
        chosen = get_speech_log(page)[-1]["voiceLang"]
        assert chosen == expected_lang, (
            f"Expected voice priority {expected_lang!r} from {[v['lang'] for v in voice_list]}, got {chosen!r}"
        )
        ctx.close()


@test("T1-F13-04", 1, ("F13",), "Async voiceschanged loading populates es-ES voice before fallback speech")
def t1_f13_04(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    page.clock.install()
    install_speech_spy(
        page,
        delayed_voices=[{"name": "Castilian Async", "lang": "es-ES"}],
        delay_ms=250,
    )
    inject_json(ctx, "**/audio/manifest.json", {"version": 1, "clips": {}})

    goto_route(page, env.base_url, "#/adult/a1/discover")
    page.clock.run_for(350)
    clear_speech_log(page)
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.clock.run_for(100)
    log = get_speech_log(page)
    assert len(log) >= 1, "Expected speech playback after async voiceschanged"
    assert log[-1]["voiceLang"] == "es-ES" or (log[-1]["lang"] or "").startswith("es")


@test("T1-F13-05", 1, ("F13",), "Broken MP3 URL (500) listed in manifest falls back cleanly to speechSynthesis")
def t1_f13_05(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    install_speech_spy(page, voices=[{"name": "Spain ES", "lang": "es-ES"}])
    install_audio_context_spy(page)
    inject_json(
        ctx,
        "**/audio/manifest.json",
        {
            "version": 1,
            "locale": "es-ES",
            "clips": {
                "a1_cafe_con_leche": {
                    "text": "un café con leche",
                    "audioUrl": "audio/bad.mp3",
                },
                "c1_hola": {
                    "text": "¡Hola!",
                    "audioUrl": "audio/bad.mp3",
                },
            },
        },
    )
    inject_status(ctx, "**/audio/bad.mp3", status=500, body="Server error")
    env.tracker.allow_status(500, "audio/bad.mp3")
    env.tracker.allow_console("audio/bad.mp3", resource_only=True)

    goto_route(page, env.base_url, "#/adult/a1/discover")
    clear_speech_log(page)
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")


# ---------------------------------------------------------------------------
# F14 — Responsive Mobile & Desktop Layout
# ---------------------------------------------------------------------------

@test("T1-F14-01", 1, ("F14",), "Desktop 1280x800 zero horizontal overflow across all key routes")
def t1_f14_01(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP)
    for route in KEY_ROUTES:
        goto_route(page, env.base_url, route)
        assert_no_horizontal_overflow(page, label=f"desktop {route}")


@test("T1-F14-02", 1, ("F14",), "Mobile 390x844 zero horizontal overflow across all key routes")
def t1_f14_02(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_MOBILE, has_touch=True, is_mobile=True)
    for route in KEY_ROUTES:
        goto_route(page, env.base_url, route)
        assert_no_horizontal_overflow(page, label=f"mobile {route}")


@test("T1-F14-03", 1, ("F14",), "Tablet 768x1024 renders cleanly with fluid reflow and zero overflow")
def t1_f14_03(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_TABLET)
    for route in (ROUTE_LANDING, ROUTE_CHILD, ROUTE_ADULT, "#/adult/a1/match", "#/adult/a1/dialogue"):
        goto_route(page, env.base_url, route)
        assert_no_horizontal_overflow(page, label=f"tablet {route}")


@test("T1-F14-04", 1, ("F14",), "Mobile touch targets >= 44x44 CSS px on main interactive controls")
def t1_f14_04(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_MOBILE, has_touch=True, is_mobile=True)
    for route in (ROUTE_LANDING, "#/adult/a1/discover", "#/child/c1/listen", "#/adult/a1/build"):
        goto_route(page, env.base_url, route)
        assert_min_touch_targets(page)


@test("T1-F14-05", 1, ("F14",), "Above-the-fold typography stays readable (>= 13px)")
def t1_f14_05(env: TestEnv) -> None:
    for vp_name, vp in (("mobile", VIEWPORT_MOBILE), ("desktop", VIEWPORT_DESKTOP)):
        _, page = env.open_page(viewport=vp)
        for route in (ROUTE_LANDING, ROUTE_CHILD, ROUTE_ADULT):
            goto_route(page, env.base_url, route)
            too_small = page.evaluate("""
() => {
  const bad = [];
  for (const el of document.querySelectorAll("p, span, a, button, h1, h2, h3, label, li")) {
    if (el.closest("svg")) continue;
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) === 0) continue;
    const r = el.getBoundingClientRect();
    if (r.width <= 2 && r.height <= 2) continue;
    const txt = (el.innerText || "").trim();
    if (!txt) continue;
    const fs = parseFloat(st.fontSize);
    if (fs < 12.9) bad.push({ tag: el.tagName.toLowerCase(), fs, txt: txt.slice(0, 30) });
  }
  return bad;
}
""")
            assert not too_small, f"Typography <13px on {vp_name} {route}: {too_small[:5]}"


# ---------------------------------------------------------------------------
# F15 — Accessibility & Keyboard Navigation
# ---------------------------------------------------------------------------

@test("T1-F15-01", 1, ("F15",), "html lang='en' and lang='es' on visible Spanish elements")
def t1_f15_01(env: TestEnv) -> None:
    _, page = env.open_page()
    for route in ("#/child/c1/discover", "#/adult/a1/discover", ROUTE_SOUND, "#/adult/a1/dialogue"):
        goto_route(page, env.base_url, route)
        doc_lang = page.evaluate("() => document.documentElement.lang || ''")
        assert re.match(r"^en(?:-|$)", doc_lang, re.I), f"Expected <html lang='en'>, got {doc_lang!r}"
        es = extract_lang_es_texts(page)
        assert es, f"Expected visible [lang^='es'] elements on {route}"


@test("T1-F15-02", 1, ("F15",), "Every interactive button/link has a non-empty accessible name")
def t1_f15_02(env: TestEnv) -> None:
    _, page = env.open_page()
    for route in (ROUTE_LANDING, ROUTE_CHILD, ROUTE_ADULT, "#/adult/a1/discover", PAGE_CHECK):
        goto_route(page, env.base_url, route)
        unlabeled = page.evaluate("""
() => {
  const bad = [];
  for (const el of document.querySelectorAll("button, a[href]")) {
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden") continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    const labelledBy = (el.getAttribute("aria-labelledby") || "").trim();
    const labelledByText = labelledBy
      ? labelledBy.split(/\\s+/).map(id => (document.getElementById(id)?.textContent || "").trim()).filter(Boolean).join(" ")
      : "";
    const name = (
      (el.innerText || "").trim() ||
      (el.getAttribute("aria-label") || "").trim() ||
      labelledByText ||
      (el.getAttribute("title") || "").trim() ||
      (el.querySelector("svg title")?.textContent || "").trim() ||
      (el.querySelector("img[alt]")?.getAttribute("alt") || "").trim()
    );
    if (!name) bad.push({ tag: el.tagName.toLowerCase(), html: el.outerHTML.slice(0, 80) });
  }
  return bad;
}
""")
        assert not unlabeled, f"Unlabeled interactive controls on {route}: {unlabeled}"


@test("T1-F15-03", 1, ("F15", "F4"), "Discover keyboard shortcuts: ArrowRight, ArrowLeft, Space, S")
def t1_f15_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")

    def _primary_es() -> str:
        return str(page.evaluate("""
() => {
  const root = document.querySelector("main") || document.body;
  const nodes = Array.from(root.querySelectorAll('[lang^="es"]'))
    .filter(el => {
      const st = getComputedStyle(el);
      return st.display !== "none" && st.visibility !== "hidden" && (el.innerText || "").trim().length > 0;
    });
  if (!nodes.length) return "";
  nodes.sort((a, b) => parseFloat(getComputedStyle(b).fontSize) - parseFloat(getComputedStyle(a).fontSize));
  return (nodes[0].innerText || "").trim();
}
"""))

    c1 = _primary_es()
    assert c1, "Expected primary Spanish card text inside <main> on A1 Discover"
    page.evaluate("() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); }")
    page.keyboard.press("ArrowRight")
    page.wait_for_function(
        """prev => {
          const root = document.querySelector("main") || document.body;
          const nodes = Array.from(root.querySelectorAll('[lang^="es"]'))
            .filter(el => {
              const st = getComputedStyle(el);
              return st.display !== "none" && st.visibility !== "hidden" && (el.innerText || "").trim().length > 0;
            });
          if (!nodes.length) return false;
          nodes.sort((a, b) => parseFloat(getComputedStyle(b).fontSize) - parseFloat(getComputedStyle(a).fontSize));
          return (nodes[0].innerText || "").trim() !== prev;
        }""",
        arg=c1,
    )
    c2 = _primary_es()
    assert c2 != c1, f"ArrowRight should advance card ({c1!r} -> {c2!r})"

    page.keyboard.press("ArrowLeft")
    page.wait_for_function(
        """prev => {
          const root = document.querySelector("main") || document.body;
          const nodes = Array.from(root.querySelectorAll('[lang^="es"]'))
            .filter(el => {
              const st = getComputedStyle(el);
              return st.display !== "none" && st.visibility !== "hidden" && (el.innerText || "").trim().length > 0;
            });
          if (!nodes.length) return false;
          nodes.sort((a, b) => parseFloat(getComputedStyle(b).fontSize) - parseFloat(getComputedStyle(a).fontSize));
          return (nodes[0].innerText || "").trim() !== prev;
        }""",
        arg=c2,
    )
    assert _primary_es() == c1, "ArrowLeft should return to card 1"

    clear_speech_log(page)
    page.keyboard.press("Space")
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    normal_rate = get_speech_log(page)[-1]["rate"]

    page.keyboard.press("s")
    page.wait_for_function("() => (window.__speechLog || []).length >= 2")
    slow_rate = get_speech_log(page)[-1]["rate"]
    assert slow_rate < normal_rate, f"Key 'S' should replay slow ({slow_rate} < {normal_rate})"


@test("T1-F15-04", 1, ("F15",), "Visible :focus-visible indicator appears on keyboard Tab navigation")
def t1_f15_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)

    # Snapshot resting outline/boxShadow on all interactive controls before Tabbing
    resting: dict[int, dict[str, str]] = {}
    controls = page.locator("a[href], button, [role='button']")
    for idx in range(controls.count()):
        el = controls.nth(idx)
        resting[idx] = el.evaluate(
            "e => { const st = getComputedStyle(e); return { outline: st.outlineStyle + '|' + st.outlineWidth, shadow: st.boxShadow }; }"
        )

    focused_seen: list[str] = []
    missing_ring: list[str] = []
    for _ in range(8):
        page.keyboard.press("Tab")
        info = page.evaluate("""
() => {
  const el = document.activeElement;
  if (!el || el === document.body) return null;
  const st = getComputedStyle(el);
  const label = (el.innerText || el.getAttribute("aria-label") || el.tagName).trim().slice(0, 30);
  const all = Array.from(document.querySelectorAll("a[href], button, [role='button']"));
  const idx = all.indexOf(el);
  const outlineOk = st.outlineStyle !== "none" && parseFloat(st.outlineWidth) >= 1;
  return { idx, label, outlineOk, outline: st.outlineStyle + '|' + st.outlineWidth, shadow: st.boxShadow };
}
""")
        if info is None:
            continue
        rest = resting.get(info["idx"], {"outline": "", "shadow": ""})
        shadow_changed = info["shadow"] != "none" and info["shadow"] != rest["shadow"]
        outline_ok = info["outlineOk"]
        if info["label"] not in focused_seen:
            focused_seen.append(info["label"])
        if not (outline_ok or shadow_changed):
            missing_ring.append(info["label"])

    assert len(focused_seen) >= 4, f"Expected >=4 Tab-focusable controls on landing, saw {focused_seen}"
    assert not missing_ring, f"Focused controls missing visible :focus-visible ring change: {missing_ring}"


@test("T1-F15-05", 1, ("F15", "F6"), "aria-live='polite' region announces gentle feedback during quizzes")
def t1_f15_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)

    live_el = page.locator("[aria-live='polite']")
    assert live_el.count() >= 1, "Expected aria-live='polite' region in Listen & Tap"
    before = get_live_region_text(page)

    choice = page.locator("main button").filter(
        has_not_text=re.compile(r"^(play|slow|replay|next|back|units?|0\.75)", re.I)
    ).first
    choice.click()
    after = get_live_region_text(page)
    assert after and after != before, f"Expected aria-live text update (before={before!r}, after={after!r})"
    assert_gentle_no_shaming(after, "aria-live feedback")


# ---------------------------------------------------------------------------
# F16 — PWA, Offline SW & Subpath Hosting (/spanish-latte/)
# ---------------------------------------------------------------------------

@test("T1-F16-01", 1, ("F16",), "Valid relative manifest.webmanifest links all required PNG icons")
def t1_f16_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)

    manifest_href = page.locator("link[rel='manifest']").get_attribute("href")
    assert manifest_href and not manifest_href.startswith("/"), (
        f"Manifest link must be relative, got {manifest_href!r}"
    )
    m_url = url_for(env.base_url, manifest_href)
    resp = page.request.get(m_url)
    assert resp.status == 200, f"Expected 200 fetching {m_url}, got {resp.status}"
    manifest = resp.json()

    assert str(manifest.get("start_url", "")).startswith("./"), f"Non-relative start_url: {manifest.get('start_url')!r}"
    assert str(manifest.get("scope", "")).startswith("./"), f"Non-relative scope: {manifest.get('scope')!r}"
    assert "spanish latte" in str(manifest.get("name", "")).lower()

    icons = manifest.get("icons", [])
    sizes = {str(i.get("sizes", "")) for i in icons}
    assert "192x192" in sizes and "512x512" in sizes, f"Missing 192/512 icons: {icons}"
    assert any("maskable" in str(i.get("purpose", "")) for i in icons), f"Missing maskable icon: {icons}"

    for icon in icons:
        src = str(icon.get("src", ""))
        assert src and not src.startswith("/"), f"Icon src must be relative: {src!r}"
        i_resp = page.request.get(url_for(env.base_url, src))
        assert i_resp.status == 200
        raw = i_resp.body()
        assert raw.startswith(PNG_MAGIC), f"Icon {src!r} is not a valid PNG"


@test("T1-F16-02", 1, ("F16",), "Service Worker registers and activates cleanly")
def t1_f16_02(env: TestEnv) -> None:
    _, page = env.open_page(service_workers="allow")
    info = wait_for_sw_ready_and_controlled(page, env.base_url)
    assert info["state"] == "activated", f"SW not activated: {info}"
    assert info["scope"].startswith(env.base_url), f"SW scope {info['scope']!r} mismatch base {env.base_url!r}"


@test("T1-F16-03", 1, ("F16",), "Zero root-relative leaks across routes and check.html under active mount", needs_subpath="/spanish-latte/")
def t1_f16_03(env: TestEnv) -> None:
    _, page = env.open_page()
    for route in (ROUTE_LANDING, ROUTE_CHILD, ROUTE_ADULT, ROUTE_SOUND, "#/adult/a1/discover", PAGE_CHECK):
        goto_route(page, env.base_url, route)
        expect(page.locator("body")).to_be_visible()
    leaks = env.tracker.blocked_leaks()
    assert not leaks, f"Root-relative leaks escaped {env.subpath}: {leaks}"
    static_issues = scan_static_leading_slashes(page, env.base_url)
    assert not static_issues, f"Leading-slash internal asset references found: {static_issues}"


@test("T1-F16-04", 1, ("F16",), "Offline reload serves both index.html and check.html")
def t1_f16_04(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="allow")
    wait_for_sw_ready_and_controlled(page, env.base_url)

    ctx.set_offline(True)
    reload_offline(page)
    expect(page.get_by_text(re.compile(r"spanish\s+latte", re.I)).first).to_be_visible()

    _, fresh_page = env.open_page(context=ctx)
    goto_offline(fresh_page, url_for(env.base_url, "#/adult/a1/discover"))
    assert extract_lang_es_texts(fresh_page)

    goto_offline(fresh_page, url_for(env.base_url, PAGE_CHECK))
    expect(fresh_page.locator("h1, h2").first).to_be_visible()


@test("T1-F16-05", 1, ("F16",), "Apple Touch Icon, favicon, and theme-color use relative valid paths")
def t1_f16_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)

    theme = page.locator("meta[name='theme-color']").get_attribute("content")
    assert theme and re.fullmatch(r"#[0-9a-fA-F]{6}", theme.strip()), f"Invalid theme-color: {theme!r}"

    for sel in ("link[rel='apple-touch-icon']", "link[rel~='icon']"):
        el = page.locator(sel)
        assert el.count() >= 1, f"Missing {sel}"
        href = el.first.get_attribute("href") or ""
        assert href and not href.startswith("/"), f"{sel} must be relative: {href!r}"
        if not href.startswith("data:"):
            r = page.request.get(url_for(env.base_url, href))
            assert r.status == 200 and len(r.body()) > 0, f"Broken {sel} asset: {href!r}"
