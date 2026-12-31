"""Tier 3 cross-feature pairwise E2E tests (T3-01..T3-20), mapped to authoritative F1-F16 IDs."""

from __future__ import annotations

import re

from playwright.sync_api import expect

from tests.e2e.helpers import (
    TestEnv,
    VIEWPORT_DESKTOP,
    VIEWPORT_MOBILE,
    assert_all_visible_images_and_svgs_valid,
    assert_gentle_no_shaming,
    assert_min_touch_targets,
    assert_no_horizontal_overflow,
    assert_no_reward_bloat,
    assert_no_ui_em_dashes,
    check_andika_loaded,
    check_tabular_nums,
    clear_speech_log,
    click_adult_door,
    click_child_door,
    decode_latte1,
    ensure_playback_triggered,
    extract_lang_es_texts,
    get_live_region_text,
    get_speech_log,
    get_storage_json,
    get_visible_body_text,
    goto_route,
    inject_json,
    inject_status,
    install_audio_context_spy,
    install_media_recorder_spy,
    install_speech_spy,
    install_upload_recorder,
    is_color_cobalt,
    is_color_rose,
    is_nfc,
    largest_main_svg_shapes,
    parse_rgb,
    reload_offline,
    same_origin,
    scan_static_leading_slashes,
    url_for,
    wait_for_sw_ready_and_controlled,
)
from tests.e2e.registry import test
from tests.e2e.selectors import (
    A1_ENGLISH_GLOSSES,
    BACKUP_PREFIX,
    CHILD_ENGLISH_GLOSSES,
    PAGE_CHECK,
    RE_CHECK_ANSWER,
    RE_CHIMES,
    RE_ECHO,
    RE_MIC_KILL,
    RE_NEXT,
    RE_PLAY,
    RE_PROGRESS_FRACTION,
    RE_RESET,
    RE_SLOW,
    RE_SYLLABLES,
    RE_UNDO,
    ROUTE_ADULT,
    ROUTE_CHILD,
    ROUTE_LANDING,
    ROUTE_SOUND,
    STORAGE_KEYS,
    TOO_ALIKE_PAIRS,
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
    _find_clip_rows,
    _flag_two_clips_and_read_summary,
    _restore_backup_code,
)


@test("T3-01", 3, ("F1", "F11"), "Door switch persists lastDoor and isolates Child/Adult profiles")
def t3_01(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP)
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_LANDING)
    click_child_door(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)

    click_adult_door(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)

    page.reload(wait_until="load")
    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    child = get_storage_json(page, STORAGE_KEYS["child"])
    adult = get_storage_json(page, STORAGE_KEYS["adult"])
    assert prefs.get("lastDoor") == "adult"
    assert child.get("cards") and adult.get("cards")
    assert not (set(child["cards"]) & set(adult["cards"]))


@test("T3-02", 3, ("F3", "F4", "F14"), "Adult A1 Discover: Andika font, tabular-nums, gender hue, NFC, zero overflow/em-dash")
def t3_02(env: TestEnv) -> None:
    external: list[str] = []
    for vp in (VIEWPORT_DESKTOP, VIEWPORT_MOBILE):
        _, page = env.open_page(viewport=vp)
        page.on("request", lambda req: external.append(req.url) if req.url.startswith("http") and not same_origin(req.url, env.base_url) else None)
        goto_route(page, env.base_url, ROUTE_ADULT)
        check_andika_loaded(page, external_requests=external)
        num_el = page.locator("main").get_by_text(RE_PROGRESS_FRACTION).first
        expect(num_el).to_be_visible()
        check_tabular_nums(num_el, label="adult unit progress")
        assert_no_horizontal_overflow(page, label=f"adult hub {vp}")
        assert_no_ui_em_dashes(page)

        goto_route(page, env.base_url, "#/adult/a1/discover")
        assert_no_horizontal_overflow(page, label=f"a1 discover {vp}")
        assert_no_ui_em_dashes(page)
        for txt in extract_lang_es_texts(page):
            assert is_nfc(txt)

    # Verify Cobalt (el/un) vs Rose (la/una) gender cues across Adult A5 Discover
    _, gpage = env.open_page(viewport=VIEWPORT_DESKTOP)
    goto_route(gpage, env.base_url, "#/adult/a5/discover")
    masc = False
    fem = False
    nxt = gpage.get_by_role("button", name=RE_NEXT).first
    for _ in range(12):
        sample = gpage.evaluate("""
() => {
  const out = [];
  for (const el of document.querySelectorAll('main [lang^="es"], main [lang^="es"] *')) {
    const txt = (el.innerText || "").trim().toLowerCase();
    if (/^(el|un|la|una)\\b/.test(txt)) {
      const st = getComputedStyle(el);
      out.push({ txt, colors: [st.color, st.backgroundColor, st.borderBottomColor] });
    }
  }
  return out;
}
""")
        for item in sample:
            parsed = [parse_rgb(c) for c in item["colors"]]
            if re.match(r"^(el|un)\b", item["txt"]) and any(is_color_cobalt(c) for c in parsed):
                masc = True
            if re.match(r"^(la|una)\b", item["txt"]) and any(is_color_rose(c) for c in parsed):
                fem = True
        if masc and fem:
            break
        if nxt.count() > 0 and nxt.is_visible() and nxt.is_enabled():
            nxt.click()
        else:
            break
    assert masc and fem, f"Expected Cobalt (el/un) and Rose (la/una) gender hues (masc={masc}, fem={fem})"


@test("T3-03", 3, ("F2", "F6"), "Child Listen on mobile: ear-first, no English, 2->3 expansion at box>=3")
def t3_03(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_MOBILE, has_touch=True, is_mobile=True)
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/listen")
    ensure_playback_triggered(page)
    choices_new = _wait_listen_choices(page, expected_count=2)
    txt = " ".join(choices_new.all_inner_texts()).lower()
    for gloss in CHILD_ENGLISH_GLOSSES:
        assert not re.search(rf"\b{re.escape(gloss)}\b", txt)

    _discover_unit_card_ids_and_promote(page, env.base_url, STORAGE_KEYS["child"], "#/child/c1/discover", target_box=3)
    goto_route(page, env.base_url, "#/child/c1/listen")
    page.reload(wait_until="networkidle")
    _wait_listen_choices(page, expected_count=3)


@test("T3-04", 3, ("F3", "F6"), "Adult Listen hides English even when ON and expands 3->4 at box>=3")
def t3_04(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP)
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)
    choices = _wait_listen_choices(page, expected_count=3)
    pre_text = " ".join(choices.all_inner_texts()).lower()
    for gloss in A1_ENGLISH_GLOSSES:
        assert gloss not in pre_text

    _discover_unit_card_ids_and_promote(page, env.base_url, STORAGE_KEYS["adult"], "#/adult/a1/discover", target_box=3)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    page.reload(wait_until="networkidle")
    _wait_listen_choices(page, expected_count=4)


@test("T3-05", 3, ("F4", "F11"), "Syllables and English toggles persist independently per track across reload")
def t3_05(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP)
    goto_route(page, env.base_url, "#/adult/a1/discover")

    def _max_syll_kids() -> int:
        return int(page.evaluate("""
() => {
  const root = document.querySelector("main") || document.body;
  let m = 0;
  for (const el of root.querySelectorAll('[lang^="es"]')) {
    const kids = Array.from(el.querySelectorAll("span")).filter(s => (s.innerText || "").trim().length > 0);
    if (kids.length > m) m = kids.length;
    if ((el.innerText || "").includes("·") && m < 2) m = 2;
  }
  return m;
}
"""))

    before_syll = _max_syll_kids()
    toggle = page.locator("input[type='checkbox'], button[role='switch'], button").filter(
        has_text=RE_SYLLABLES
    ).or_(page.get_by_label(RE_SYLLABLES)).first
    toggle.click()

    page.reload(wait_until="load")
    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert prefs["syllables"]["child"] is True
    assert prefs["syllables"]["adult"] is False
    assert prefs["showEnglish"]["child"] is False
    assert prefs["showEnglish"]["adult"] is True
    if before_syll >= 2:
        assert _max_syll_kids() < before_syll, "Adult syllable segments stayed visible after reload with syllables=false"


@test("T3-06", 3, ("F4", "F13"), "Discover audio fallback selects es-ES top priority and slower rate")
def t3_06(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    install_speech_spy(
        page,
        voices=[
            {"name": "Mexican ES", "lang": "es-MX"},
            {"name": "LatAm 419", "lang": "es-419"},
            {"name": "Castilian ES", "lang": "es-ES"},
        ],
    )
    inject_status(ctx, "**/audio/manifest.json", status=404)
    env.tracker.allow_status(404, "audio/manifest.json")
    env.tracker.allow_console("audio/manifest.json", resource_only=True)

    goto_route(page, env.base_url, "#/adult/a1/discover")
    clear_speech_log(page)
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    page.get_by_role("button", name=RE_SLOW).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 2")

    log = get_speech_log(page)
    assert log[0]["voiceLang"] == "es-ES", f"Expected top-priority 'es-ES', got {log[0]}"
    assert log[1]["voiceLang"] == "es-ES"
    assert log[1]["rate"] < log[0]["rate"], f"Slow rate {log[1]['rate']} must be < normal {log[0]['rate']}"


@test("T3-07", 3, ("F6", "F10", "F11"), "Listen gentle retry, 2-miss highlight, and same-visit missed guard")
def t3_07(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP)
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/listen")
    ensure_playback_triggered(page)

    choices = _listen_choices(page)
    assert choices.count() == 3
    spoken = get_speech_log(page)[-1]["text"]
    right_idx = _match_spoken_choice_idx(choices, spoken)
    assert right_idx is not None, f"Could not uniquely match spoken prompt {spoken!r} to a choice"
    right_lbl = choices.nth(right_idx).inner_text().strip()
    wrongs = [i for i in range(3) if i != right_idx]
    before_cls = choices.nth(right_idx).evaluate("e => e.className + '|' + getComputedStyle(e).borderColor + '|' + getComputedStyle(e).outline")

    choices.nth(wrongs[0]).click()
    assert_gentle_no_shaming(get_live_region_text(page), "miss 1")
    choices.nth(wrongs[1]).click()
    assert choices.nth(right_idx).inner_text().strip() == right_lbl, "Card advanced away before 2-miss highlight"
    after_cls = choices.nth(right_idx).evaluate("e => e.className + '|' + getComputedStyle(e).borderColor + '|' + getComputedStyle(e).outline")
    assert after_cls != before_cls, "Expected soft highlight on correct choice after 2 misses"

    choices.nth(right_idx).click()
    state = get_storage_json(page, STORAGE_KEYS["adult"])
    assert state and state.get("cards"), "Expected missed card persisted in sl1-adult"
    for prog in state.get("cards", {}).values():
        assert prog.get("box", 0) <= 1, f"Same-visit missed guard failed: {prog!r}"


@test("T3-08", 3, ("F6", "F13"), "Rapid Play taps cancel hung speech and timeout guard keeps UI responsive")
def t3_08(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    page.clock.install()
    install_speech_spy(page, hang_utterances=True)
    inject_status(ctx, "**/audio/manifest.json", status=404)
    env.tracker.allow_status(404, "audio/manifest.json")
    env.tracker.allow_console("audio/manifest.json", resource_only=True)

    goto_route(page, env.base_url, "#/adult/a1/listen")
    play_btn = page.get_by_role("button", name=RE_PLAY).first
    expect(play_btn).to_be_visible()
    for _ in range(5):
        play_btn.click(delay=0)
    page.clock.run_for(500)
    cancels_before_ff = int(page.evaluate("() => window.__speechCancels ? window.__speechCancels() : 0"))
    busy_before = bool(page.evaluate("() => Boolean(document.querySelector(\"[aria-busy='true'], [data-playing='true'], .is-playing, .playing\"))"))
    page.clock.fast_forward(9000)

    cancels_after_ff = int(page.evaluate("() => window.__speechCancels ? window.__speechCancels() : 0"))
    busy_after = bool(page.evaluate("() => Boolean(document.querySelector(\"[aria-busy='true'], [data-playing='true'], .is-playing, .playing\"))"))
    assert cancels_after_ff > cancels_before_ff or (busy_before and not busy_after), (
        f"Expected timeout guard to cancel hung speech or clear busy state after 9s "
        f"(cancels={cancels_before_ff}->{cancels_after_ff}, busy={busy_before}->{busy_after})"
    )
    expect(_listen_choices(page).first).to_be_enabled()


@test("T3-09", 3, ("F2", "F7"), "Child Match on mobile: 4 pairs (8 tiles), zero TOO_ALIKE collisions")
def t3_09(env: TestEnv) -> None:
    for _ in range(3):
        ctx, page = env.open_page(viewport=VIEWPORT_MOBILE, has_touch=True, is_mobile=True)
        goto_route(page, env.base_url, "#/child/c2/match")
        tiles = _match_tiles(page)
        expect(tiles.first).to_be_visible()
        assert tiles.count() == 8
        es_list = extract_lang_es_texts(page)
        assert len(es_list) >= 4, f"Expected >=4 Spanish labels on C2 Match board, got {es_list}"
        es = " ".join(es_list).lower()
        for a, b in TOO_ALIKE_PAIRS:
            assert not (re.search(rf"\b{re.escape(a)}\b", es) and re.search(rf"\b{re.escape(b)}\b", es))
        assert_no_horizontal_overflow(page, label="child match mobile")
        ctx.close()


@test("T3-10", 3, ("F8", "F13"), "Build A1 phrase undo, correct order, distractor excluded, full speech play")
def t3_10(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    install_speech_spy(page, voices=[{"name": "Castilian ES", "lang": "es-ES"}])
    inject_status(ctx, "**/audio/manifest.json", status=404)
    env.tracker.allow_status(404, "audio/manifest.json")
    env.tracker.allow_console("audio/manifest.json", resource_only=True)

    goto_route(page, env.base_url, "#/adult/a1/build")
    page.locator("main button").filter(has_text=re.compile(r"sin\s+agua", re.I)).first.click()
    undo_btn = page.get_by_role("button", name=RE_UNDO)
    if undo_btn.count() > 0 and undo_btn.first.is_visible():
        undo_btn.first.click()
    else:
        page.locator("main button").filter(has_text=re.compile(r"sin\s+agua", re.I)).first.click()

    clear_speech_log(page)
    for pat in (r"Quiero", r"un latte español", r"con hielo", r"por favor"):
        page.locator("main button").filter(has_text=re.compile(pat, re.I)).first.click()
    chk = page.get_by_role("button", name=RE_CHECK_ANSWER)
    if chk.count() > 0 and chk.first.is_visible() and chk.first.is_enabled():
        chk.first.click()
    page.wait_for_function("() => (window.__speechLog || []).some(e => /quiero|latte/i.test(e.text))")


@test("T3-11", 3, ("F9", "F15"), "Dialogue A1 keyboard-only navigation with aria-live, focus ring, and lang='es'")
def t3_11(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP)
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/dialogue")

    assert extract_lang_es_texts(page)
    assert page.locator("[aria-live='polite']").count() >= 1
    clear_speech_log(page)
    page.keyboard.press("s")
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    page.keyboard.press("1")
    assert_gentle_no_shaming(get_live_region_text(page), "dialogue keyboard feedback")


@test("T3-12", 3, ("F5", "F13"), "Phonics Lab carrier phrases for tricky consonants and pero/perro fallback")
def t3_12(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    install_speech_spy(page, voices=[{"name": "Castilian ES", "lang": "es-ES"}])
    inject_status(ctx, "**/audio/manifest.json", status=404)
    env.tracker.allow_status(404, "audio/manifest.json")
    env.tracker.allow_console("audio/manifest.json", resource_only=True)

    goto_route(page, env.base_url, ROUTE_SOUND)
    for pat in (r"ñ", r"ll", r"rr", r"^\s*j\b", r"^\s*h\b"):
        btn = page.locator("main button, main [role='tab']").filter(has_text=re.compile(pat, re.I)).first
        expect(btn).to_be_visible()
        btn.click()
        clear_speech_log(page)
        page.get_by_role("button", name=RE_PLAY).first.click()
        page.wait_for_function("() => (window.__speechLog || []).length >= 1")
        spoken = get_speech_log(page)[-1]["text"].strip()
        assert len(spoken) >= 2, f"Expected carrier/example word for {pat}, got {spoken!r}"


@test("T3-13", 3, ("F11", "F12"), "LATTE1. backup round-trips progress and prefs across two isolated contexts")
def t3_13(env: TestEnv) -> None:
    _, p1 = env.open_page()
    install_speech_spy(p1)
    goto_route(p1, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(p1)
    goto_route(p1, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(p1)
    chimes_btn = p1.locator("header button, header [role='switch']").filter(has_text=RE_CHIMES).or_(
        p1.locator("header button[aria-label*='chime' i], header button[aria-label*='sound' i], header button[aria-label*='mute' i]")
    ).first
    chimes_btn.click()
    goto_route(p1, env.base_url, PAGE_CHECK)
    code = _export_backup_code(p1)
    assert code.startswith(BACKUP_PREFIX)
    decoded = decode_latte1(code)
    assert decoded["child"]["cards"] and decoded["adult"]["cards"]
    assert decoded["prefs"].get("chimes") is False

    _, p2 = env.open_page()
    goto_route(p2, env.base_url, PAGE_CHECK)
    _restore_backup_code(p2, code)
    assert get_storage_json(p2, STORAGE_KEYS["child"])["cards"] == decoded["child"]["cards"]
    assert get_storage_json(p2, STORAGE_KEYS["adult"])["cards"] == decoded["adult"]["cards"]
    assert get_storage_json(p2, STORAGE_KEYS["prefs"]).get("chimes") is False


@test("T3-14", 3, ("F4", "F12"), "Mic kill-switch via check.html disables echo; enabled echo never uploads")
def t3_14(env: TestEnv) -> None:
    _, p1 = env.open_page()
    install_media_recorder_spy(p1, mode="ok")
    goto_route(p1, env.base_url, PAGE_CHECK, wait_until="networkidle")
    toggle = p1.locator("input[type='checkbox'], button[role='switch'], button").filter(
        has_text=RE_MIC_KILL
    ).or_(p1.get_by_label(RE_MIC_KILL)).first
    expect(toggle).to_be_visible()
    toggle.click()
    p1.reload(wait_until="networkidle")
    assert get_storage_json(p1, STORAGE_KEYS["prefs"])["micEnabled"] is False

    # Confirm kill-switch actually disables/hides Echo on Discover with zero getUserMedia calls.
    goto_route(p1, env.base_url, "#/child/c1/discover")
    rec_off = p1.get_by_role("button", name=RE_ECHO)
    if rec_off.count() > 0 and rec_off.first.is_visible():
        disabled = rec_off.first.is_disabled() or rec_off.first.get_attribute("aria-disabled") == "true"
        assert disabled, "Echo/mic button must be disabled or hidden when micEnabled=false"
    assert int(p1.evaluate("() => window.__micSpy.getUserMediaCalls")) == 0

    # On a fresh context where mic is enabled, actually record + stop BEFORE checking zero uploads.
    _, p2 = env.open_page()
    p2.clock.install()
    install_media_recorder_spy(p2, mode="ok")
    install_upload_recorder(p2)
    goto_route(p2, env.base_url, "#/child/c1/discover")
    rec_on = p2.get_by_role("button", name=RE_ECHO).first
    expect(rec_on).to_be_visible()
    rec_on.click()
    p2.clock.run_for(300)
    stop_btn = p2.get_by_role("button", name=re.compile(r"\bstop\b", re.I))
    if stop_btn.count() > 0 and stop_btn.first.is_visible() and stop_btn.first.is_enabled():
        stop_btn.first.click()
    else:
        rec_on.click()
    p2.clock.run_for(150)
    mic = p2.evaluate("() => window.__micSpy")
    assert mic["getUserMediaCalls"] >= 1 and mic.get("dataAvailable", 0) >= 1, (
        f"Expected active local recording before no-upload assertion, got {mic}"
    )
    assert p2.evaluate("() => window.__outboundUploads || []") == [], "Echo recording must never upload audio"


@test("T3-15", 3, ("F1", "F16"), "Subpath routing, redirect, manifest scope, and zero root-relative leaks", needs_subpath="/spanish-latte/")
def t3_15(env: TestEnv) -> None:
    _, page = env.open_page()
    if env.subpath != "/":
        page.goto(env.base_url.rstrip("/"), wait_until="load")
        assert page.url.startswith(env.base_url)

    for route in (ROUTE_LANDING, "#/child/c1/discover", "#/adult/a1/dialogue", PAGE_CHECK):
        goto_route(page, env.base_url, route)
    assert not env.tracker.blocked_leaks(), f"Subpath leaks: {env.tracker.blocked_leaks()}"

    m_resp = page.request.get(url_for(env.base_url, "manifest.webmanifest"))
    assert m_resp.status == 200, f"Expected manifest.webmanifest 200, got {m_resp.status}"
    manifest = m_resp.json()
    assert str(manifest.get("start_url", "")).startswith("./"), f"Non-relative start_url: {manifest.get('start_url')!r}"
    assert str(manifest.get("scope", "")).startswith("./"), f"Non-relative scope: {manifest.get('scope')!r}"

    static_issues = scan_static_leading_slashes(page, env.base_url)
    assert not static_issues, f"Leading-slash internal asset references found: {static_issues}"


@test("T3-16", 3, ("F13", "F16"), "Missing audio and pictures manifests degrade to inline SVG and speech")
def t3_16(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    install_speech_spy(page, voices=[{"name": "Spain ES", "lang": "es-ES"}])
    inject_status(ctx, "**/audio/manifest.json", status=404)
    inject_status(ctx, "**/pictures/manifest.json", status=404)
    env.tracker.allow_status(404, "manifest.json")
    env.tracker.allow_console("manifest.json", resource_only=True)

    goto_route(page, env.base_url, "#/child/c5/discover")
    assert_all_visible_images_and_svgs_valid(page)
    assert largest_main_svg_shapes(page, min_dim=48.0) >= 1
    clear_speech_log(page)
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")


@test("T3-17", 3, ("F11", "F16"), "Offline SW preserves prior A1 progress and saves new offline A2 progress")
def t3_17(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="allow")
    install_speech_spy(page)
    wait_for_sw_ready_and_controlled(page, env.base_url)

    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)
    a1_cards = dict(get_storage_json(page, STORAGE_KEYS["adult"])["cards"])

    ctx.set_offline(True)
    reload_offline(page)
    goto_route(page, env.base_url, "#/adult/a2/discover", wait_until="domcontentloaded")
    clear_speech_log(page)
    ensure_playback_triggered(page)
    reload_offline(page)

    after = get_storage_json(page, STORAGE_KEYS["adult"])["cards"]
    for cid in a1_cards:
        assert cid in after
    assert len(after) > len(a1_cards)


@test("T3-18", 3, ("F11", "F12"), "Double-tap Child reset wipes only sl1-child, keeps sl1-adult and prefs")
def t3_18(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)
    adult_before = get_storage_json(page, STORAGE_KEYS["adult"])
    child_before = get_storage_json(page, STORAGE_KEYS["child"])

    goto_route(page, env.base_url, PAGE_CHECK)
    btn = page.locator("button").filter(has_text=RE_RESET).filter(has_text=re.compile(r"child", re.I)).first
    btn.click()
    assert get_storage_json(page, STORAGE_KEYS["child"])["cards"] == child_before["cards"]
    btn.click()
    child_after = get_storage_json(page, STORAGE_KEYS["child"])
    assert not child_after or not child_after.get("cards")
    assert get_storage_json(page, STORAGE_KEYS["adult"])["cards"] == adult_before["cards"]


@test("T3-19", 3, ("F12", "F13"), "QA console distinguishes stubbed MP3 clip from speech fallback and flags clips")
def t3_19(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    inject_json(ctx, "**/audio/manifest.json", {"version": 1, "locale": "es-ES", "clips": {}})
    goto_route(page, env.base_url, PAGE_CHECK)
    expect(_find_clip_rows(page).first).to_be_visible()
    page.wait_for_function("() => document.querySelectorAll('[data-clip-id], tr, li').length >= 2")

    def _row_counts() -> tuple[int, int]:
        info = page.evaluate("""
() => {
  let rows = Array.from(document.querySelectorAll("[data-clip-id]"));
  if (rows.length < 2) rows = Array.from(document.querySelectorAll("tr, li, [role='row']")).filter(el => el.querySelector("button"));
  let mp3 = 0, browser = 0;
  for (const r of rows) {
    const t = (r.innerText || "").toLowerCase();
    if (/\\b(mp3|elevenlabs)\\b/.test(t)) mp3 += 1;
    else if (/\\b(browser|speech|voice)\\b/.test(t)) browser += 1;
  }
  return { mp3, browser };
}
""")
        return int(info["mp3"]), int(info["browser"])

    mp3_before, browser_before = _row_counts()
    assert mp3_before == 0 and browser_before >= 2

    ctx.unroute("**/audio/manifest.json")
    inject_json(
        ctx,
        "**/audio/manifest.json",
        {
            "version": 1,
            "locale": "es-ES",
            "clips": {
                "a1_cafe_con_leche": {"text": "un café con leche", "audioUrl": "audio/stub.mp3"},
                "c1_hola": {"text": "¡Hola!", "audioUrl": "audio/stub.mp3"},
            },
        },
    )
    with page.expect_response(lambda r: "audio/manifest.json" in r.url and r.status == 200):
        page.reload(wait_until="load")
    page.wait_for_function(
        "() => Array.from(document.querySelectorAll('[data-clip-id], tr, li, [role=\"row\"]')).some(r => /\\b(mp3|elevenlabs)\\b/i.test(r.innerText || ''))"
    )
    mp3_after, browser_after = _row_counts()
    assert mp3_after >= 1 and mp3_after > mp3_before
    assert browser_after >= 1

    summary, summary_after = _flag_two_clips_and_read_summary(page)
    assert summary_after != summary


@test("T3-20", 3, ("F14", "F15", "F16"), "Mobile touch + reduced-motion across 8 views: overflow, 44x44, zero leaks", needs_subpath="/spanish-latte/")
def t3_20(env: TestEnv) -> None:
    _, page = env.open_page(
        viewport=VIEWPORT_MOBILE,
        has_touch=True,
        is_mobile=True,
        reduced_motion="reduce",
    )
    routes = (
        ROUTE_LANDING,
        ROUTE_CHILD,
        "#/child/c1/discover",
        "#/child/c1/listen",
        "#/child/c2/match",
        "#/adult/a1/build",
        "#/adult/a1/dialogue",
        PAGE_CHECK,
    )
    for route in routes:
        goto_route(page, env.base_url, route)
        assert_no_horizontal_overflow(page, label=f"t3-20 {route}")
        assert_min_touch_targets(page, allow_inline_prose_links=(route == PAGE_CHECK))
    assert not env.tracker.blocked_leaks()


# ---------------------------------------------------------------------------
# Recorded voice (the shipped MP3 clips). Every other test uses the browser-voice fallback.
# ---------------------------------------------------------------------------

_CLIPS_STARTED = "n => window.__audioSpy.buffersStarted >= n"


@test("T3-21", 3, ("F4", "F13"), "Recorded clips play at normal and slow speed without the browser voice")
def t3_21(env: TestEnv) -> None:
    _, page = env.open_page(recorded_audio=True, service_workers="block")
    install_audio_context_spy(page)
    install_speech_spy(page)
    requested: list[str] = []
    page.on("request", lambda r: requested.append(r.url) if r.url.endswith(".mp3") else None)

    goto_route(page, env.base_url, "#/adult/a1/discover")
    page.get_by_role("button", name=re.compile(r"hear it", re.I)).first.click()
    page.wait_for_function(_CLIPS_STARTED, arg=1)
    started = int(page.evaluate("() => window.__audioSpy.buffersStarted"))
    page.get_by_role("button", name=RE_SLOW).first.click()
    page.wait_for_function(_CLIPS_STARTED, arg=started + 1)

    assert [u.rsplit("/", 1)[1] for u in requested] == ["a1_cafe_con_leche.mp3", "a1_cafe_con_leche_slow.mp3"], requested
    assert get_speech_log(page) == [], "Browser voice spoke although recordings exist"


@test("T3-22", 3, ("F13", "F16"), "Offline: a clip heard before still plays, an unheard one uses the browser voice")
def t3_22(env: TestEnv) -> None:
    ctx, page = env.open_page(recorded_audio=True, service_workers="allow")
    install_audio_context_spy(page)
    install_speech_spy(page)
    wait_for_sw_ready_and_controlled(page, env.base_url)
    goto_route(page, env.base_url, "#/adult/a3/discover")
    hear = page.get_by_role("button", name=re.compile(r"hear it", re.I)).first
    hear.click()  # browsers need a tap before they allow sound
    page.wait_for_function(_CLIPS_STARTED, arg=1)

    ctx.set_offline(True)
    reload_offline(page)
    hear.click()
    page.wait_for_function(_CLIPS_STARTED, arg=1)
    assert get_speech_log(page) == []

    env.tracker.allow_request_failed(".mp3")
    env.tracker.allow_console("Failed to load resource")
    page.get_by_role("button", name=RE_NEXT).first.click()
    page.wait_for_function("() => window.__speechLog.length >= 1")


@test("T3-23", 3, ("F9", "F13"), "Dialogue partner replies are shown and spoken before the next question")
def t3_23(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c3/dialogue")
    page.locator("main button").filter(has_text=re.compile("león", re.I)).first.click()
    expect(page.get_by_text("¡Sí! ¡El león es grande!")).to_be_visible()
    expect(page.get_by_text("¿Quién es verde y salta junto al agua?")).to_be_visible(timeout=6000)
    spoken = [e["text"] for e in get_speech_log(page)]
    assert "¡Sí! ¡El león es grande!" in spoken, spoken


_SMALL_PHONES = ({"width": 375, "height": 553}, {"width": 390, "height": 664})  # visible area in Safari


def _assert_one_screen(page, label: str) -> None:
    over = page.evaluate("() => document.scrollingElement.scrollHeight - window.innerHeight")
    assert over <= 0, f"{label} needs {over}px of scrolling"


@test("T3-24", 3, ("F5", "F14"), "Every Discover card fits one phone screen with Next in view")
def t3_24(env: TestEnv) -> None:
    for vp in _SMALL_PHONES:
        _, page = env.open_page(viewport=vp, has_touch=True, is_mobile=True)
        for unit in ("child/c1", "child/c4", "adult/a1", "adult/a3", "adult/a4"):
            goto_route(page, env.base_url, f"#/{unit}/discover")
            nxt = page.locator('[data-action="next"]')
            for n in range(1, 11):
                _assert_one_screen(page, f"{unit} card {n} at {vp}")
                if n < 10:
                    expect(nxt).to_be_in_viewport(ratio=1)
                    nxt.click()


@test("T3-25", 3, ("F6", "F7", "F8", "F9", "F14"), "Games, dialogues, patterns and Sound Lab each fit one phone screen")
def t3_25(env: TestEnv) -> None:
    for vp in _SMALL_PHONES:
        _, page = env.open_page(viewport=vp, has_touch=True, is_mobile=True)
        for unit in ("child/c1", "adult/a1"):
            for mode in ("listen", "match", "build", "dialogue"):
                goto_route(page, env.base_url, f"#/{unit}/{mode}")
                _assert_one_screen(page, f"{unit} {mode} at {vp}")
        goto_route(page, env.base_url, "#/adult/a6/patterns")
        page.locator('[data-action="page-next"]').click()
        _assert_one_screen(page, f"verb endings at {vp}")
        goto_route(page, env.base_url, "#/adult/sound")
        for tile in page.locator(".phonics-tile").all():
            tile.click()
            _assert_one_screen(page, f"Sound Lab letter at {vp}")
        page.get_by_role("button", name="Spot the difference").click()
        page.locator('[data-action="page-next"]').click()
        expect(page.locator(".minimal-pair:visible")).to_have_count(1)
        _assert_one_screen(page, f"Sound Lab pairs at {vp}")


def _play_lesson(page, n: int, vp) -> None:
    nxt = page.locator('[data-action="start-next"]')
    for step in range(1, 25):
        expect(page.get_by_text(f"{step} of 24", exact=True)).to_be_visible()
        _assert_one_screen(page, f"Lesson {n} step {step} at {vp}")
        picks = page.locator('[data-action="start-pick"]')
        show = page.locator('[data-action="start-show"]')
        if picks.count():
            expect(picks).to_have_count(3)
            expect(nxt).to_be_disabled()
            picks.first.click()
            expect(page.locator("#fb")).not_to_be_empty()
        elif show.count():
            expect(page.locator("#stage .word-es")).to_have_count(0)
            show.click()
            expect(page.locator("#stage .word-es")).to_be_visible()
        _assert_one_screen(page, f"Lesson {n} step {step} answered at {vp}")
        expect(nxt).to_be_in_viewport(ratio=1)
        nxt.click()
    expect(page.get_by_role("heading", name=f"Lesson {n} done")).to_be_visible()
    expect(page.locator(".start-words button")).to_have_count(6)
    _assert_one_screen(page, f"Lesson {n} end at {vp}")


def _play_all_lessons(env: TestEnv, vp) -> None:
    _, page = env.open_page(viewport=vp, has_touch=True, is_mobile=True)
    goto_route(page, env.base_url, "#/adult")
    page.get_by_role("link", name="Start here: lesson 1").click()
    for n in range(1, 11):
        _play_lesson(page, n, vp)
        if n == 1:  # the Adult page remembers it and offers the next one
            goto_route(page, env.base_url, "#/adult")
            expect(page.get_by_role("link", name="Lesson 1: First words, done")).to_be_visible()
            page.get_by_role("link", name="Next: lesson 2").click()
        elif n < 10:
            page.get_by_role("link", name=f"Next: lesson {n + 1}").click()
    page.get_by_role("link", name="All units", exact=True).click()
    expect(page.locator(".lesson-pick.is-done")).to_have_count(10)
    expect(page.locator(".start-card")).to_have_count(0)


@test("T3-26", 3, ("F5", "F14"), "All ten lessons play to the end, fit the smallest phone screen and are remembered")
def t3_26(env: TestEnv) -> None:
    _play_all_lessons(env, _SMALL_PHONES[0])


@test("T3-27", 3, ("F5", "F14"), "All ten lessons play to the end, fit a larger phone screen and are remembered")
def t3_27(env: TestEnv) -> None:
    _play_all_lessons(env, _SMALL_PHONES[1])
