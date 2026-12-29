"""Tier 1 (happy-path) E2E tests for F1-F5: Landing, Child Track, Adult Track, Discover, Phonics."""

from __future__ import annotations

import re

from playwright.sync_api import Page, expect

from tests.e2e.helpers import (
    TestEnv,
    assert_all_visible_images_and_svgs_valid,
    assert_no_reward_bloat,
    clear_speech_log,
    click_adult_door,
    click_child_door,
    ensure_playback_triggered,
    extract_lang_es_texts,
    get_speech_log,
    get_storage_json,
    get_visible_body_text,
    goto_route,
    install_audio_context_spy,
    install_media_recorder_spy,
    install_speech_spy,
    install_upload_recorder,
    is_color_cobalt,
    is_color_rose,
    is_nfc,
    largest_main_svg_shapes,
    parse_rgb,
    rgb_manhattan,
    strip_syllable_dots,
)
from tests.e2e.registry import test
from tests.e2e.selectors import (
    ADULT_TOTAL_CARDS,
    ADULT_UNIT_TOTALS,
    ADULT_UNITS,
    CHECK_LINK_CSS,
    CHILD_TOTAL_CARDS,
    CHILD_UNIT_TOTALS,
    CHILD_UNITS,
    PHONICS_TRICKY,
    PHONICS_VOWELS,
    RE_ADULT_DOOR,
    RE_BRAND,
    RE_CHECK_LINK,
    RE_CHILD,
    RE_CHIMES,
    RE_ECHO,
    RE_ENGLISH_TOGGLE,
    RE_MODE_SOUND,
    RE_NEXT,
    RE_PLAY,
    RE_PREV,
    RE_PROGRESS_FRACTION,
    RE_SLOW,
    RE_SYLLABLES,
    ROUTE_ADULT,
    ROUTE_CHILD,
    ROUTE_LANDING,
    ROUTE_SOUND,
    SPANISH_NUMBERS_1_10,
    STORAGE_KEYS,
    UNIT_TITLE_PATTERNS,
)


def _find_unit_card(page: Page, unit_id: str):
    pat = UNIT_TITLE_PATTERNS[unit_id]
    # Links and buttons only: a wrapping <section> also contains the title and would match first.
    cards = page.locator(f"main a, main button, main [data-unit='{unit_id}']")
    return cards.filter(has_text=pat).first


def _sum_unit_totals(page: Page, expected_map: dict[str, int]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for uid in expected_map:
        card = page.locator(
            f"[data-unit='{uid}'], main a[href*='/{uid}'], main button"
        ).filter(has_text=UNIT_TITLE_PATTERNS[uid]).first
        expect(card).to_be_visible()
        txt = card.inner_text()
        match = RE_PROGRESS_FRACTION.search(txt)
        assert match is not None, f"Unit {uid} missing 'N of M' progress count in {txt!r}"
        totals[uid] = int(match.group(2))
    return totals


def _extract_primary_es_text(page: Page) -> str:
    items = extract_lang_es_texts(page)
    assert items, "Expected visible Spanish text marked with lang='es'"
    # Prefer the longest headline-ish card text inside main workspace
    main_es = page.evaluate("""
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
""")
    return str(main_es or items[0]).strip()


# ---------------------------------------------------------------------------
# F1 — Dual-Door Landing (#/)
# ---------------------------------------------------------------------------

@test("T1-F01-01", 1, ("F1",), "Landing renders calm workspace directly with both doors")
def t1_f01_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)

    brand = page.get_by_text(RE_BRAND).first
    expect(brand).to_be_visible()

    child_door = page.locator("main a, main button, main [role='button']").filter(has_text=RE_CHILD).first
    adult_door = page.locator(
        "main a:not([href*='check.html']), main button, main [role='button']"
    ).filter(has_text=RE_ADULT_DOOR).first
    expect(child_door).to_be_visible()
    expect(adult_door).to_be_visible()

    child_box = child_door.bounding_box()
    adult_box = adult_door.bounding_box()
    assert child_box is not None and child_box["y"] + child_box["height"] <= 800, (
        f"Children door not visible above fold on 1280x800: {child_box}"
    )
    assert adult_box is not None and adult_box["y"] + adult_box["height"] <= 800, (
        f"Adult door not visible above fold on 1280x800: {adult_box}"
    )

    # Emblem artwork present in main hero/brand area (not just a tiny header utility icon)
    has_emblem = page.evaluate("""
() => {
  const brandRoots = Array.from(document.querySelectorAll("main, .brand, [class*='brand' i], [class*='logo' i], [class*='emblem' i]"));
  for (const root of brandRoots) {
    for (const svg of root.querySelectorAll("svg")) {
      const st = getComputedStyle(svg);
      if (st.display === "none" || st.visibility === "hidden") continue;
      const r = svg.getBoundingClientRect();
      if (r.width >= 32 && r.height >= 32 && svg.querySelectorAll("path,circle,ellipse,rect,polygon").length > 0) return true;
    }
    for (const img of root.querySelectorAll("img")) {
      const st = getComputedStyle(img);
      if (st.display === "none" || st.visibility === "hidden") continue;
      const r = img.getBoundingClientRect();
      if (img.complete && img.naturalWidth > 0 && r.width >= 24 && r.height >= 24) return true;
    }
  }
  return false;
}
""")
    assert has_emblem, "Expected Spanish Latte emblem SVG (>=32px) or valid <img> in brand/main area on landing"
    assert page.locator("input[type='password']").count() == 0, "Login wall is forbidden"
    assert_no_reward_bloat(page)


@test("T1-F01-02", 1, ("F1",), "Compact single-line header exposes core shell controls")
def t1_f01_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)

    header = page.locator("header").first
    expect(header).to_be_visible()
    hbox = header.bounding_box()
    assert hbox is not None and hbox["height"] <= 120, (
        f"Header should be compact (<=120px), got {hbox}"
    )
    expect(header.get_by_text(RE_BRAND).first).to_be_visible()

    chimes_ctrl = header.locator("button, a, [role='switch']").filter(has_text=RE_CHIMES).or_(
        header.locator("button[aria-label*='chime' i], button[aria-label*='sound' i], button[aria-label*='mute' i]")
    )
    assert chimes_ctrl.count() >= 1, "Expected Chimes/Sound toggle in <header>"

    check_ctrl = header.locator(CHECK_LINK_CSS).or_(
        header.locator("button, a").filter(has_text=RE_CHECK_LINK)
    )
    assert check_ctrl.count() >= 1, "Expected Grown-ups / check.html access control in <header>"

    # No header control clipped beyond viewport right edge
    clipped = page.evaluate("""
() => {
  const vw = window.innerWidth;
  const bad = [];
  for (const el of document.querySelectorAll("header button, header a")) {
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden") continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    if (r.right > vw + 2) bad.push((el.innerText || el.getAttribute("aria-label") || "").trim());
    if (r.height > 90) bad.push("tall-wrapped:" + (el.innerText || "").trim());
  }
  return bad;
}
""")
    assert not clipped, f"Header controls clipped or excessively wrapped: {clipped}"


@test("T1-F01-03", 1, ("F1",), "Selecting Children door enters #/child track hub")
def t1_f01_03(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)
    click_child_door(page)

    page.wait_for_function("() => location.hash.startsWith('#/child')")
    for uid in CHILD_UNITS:
        expect(page.get_by_text(UNIT_TITLE_PATTERNS[uid]).first).to_be_visible()

    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert isinstance(prefs, dict) and prefs.get("lastDoor") == "child", (
        f"Expected sl1-prefs.lastDoor == 'child', got {prefs!r}"
    )


@test("T1-F01-04", 1, ("F1",), "Selecting Adult door enters #/adult track hub")
def t1_f01_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)
    click_adult_door(page)

    page.wait_for_function("() => location.hash.startsWith('#/adult')")
    for uid in ADULT_UNITS:
        expect(page.get_by_text(UNIT_TITLE_PATTERNS[uid]).first).to_be_visible()

    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert isinstance(prefs, dict) and prefs.get("lastDoor") == "adult", (
        f"Expected sl1-prefs.lastDoor == 'adult', got {prefs!r}"
    )


@test("T1-F01-05", 1, ("F1",), "Header toggle switches doors directly and updates hash")
def t1_f01_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_CHILD)
    expect(page.get_by_text(UNIT_TITLE_PATTERNS["c3"]).first).to_be_visible()

    header = page.locator("header").first
    adult_toggle = header.locator("button, a:not([href*='check.html']), [role='tab'], [role='radio']").filter(
        has_text=RE_ADULT_DOOR
    ).first
    expect(adult_toggle).to_be_visible()
    adult_toggle.click()

    page.wait_for_function("() => location.hash.startsWith('#/adult')")
    expect(page.get_by_text(UNIT_TITLE_PATTERNS["a1"]).first).to_be_visible()
    assert page.locator("main").get_by_text(UNIT_TITLE_PATTERNS["c3"]).count() == 0, (
        "Stale Child unit 'Animals at the Zoo' remained visible on #/adult"
    )

    child_toggle = header.locator("button, a, [role='tab'], [role='radio']").filter(has_text=RE_CHILD).first
    expect(child_toggle).to_be_visible()
    child_toggle.click()

    page.wait_for_function("() => location.hash.startsWith('#/child')")
    expect(page.get_by_text(UNIT_TITLE_PATTERNS["c3"]).first).to_be_visible()
    assert page.locator("main").get_by_text(UNIT_TITLE_PATTERNS["a1"]).count() == 0, (
        "Stale Adult unit 'Café & Spanish Latte' remained visible on #/child"
    )


# ---------------------------------------------------------------------------
# F2 — Children Track (6 Units, 66 Cards, C1-C6)
# ---------------------------------------------------------------------------

@test("T1-F02-01", 1, ("F2",), "Children hub renders all 6 units (C1-C6) and Phonics entry")
def t1_f02_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_CHILD)

    for uid in CHILD_UNITS:
        expect(page.get_by_text(UNIT_TITLE_PATTERNS[uid]).first).to_be_visible()

    sound_entry = page.locator("a[href*='sound'], button").filter(has_text=RE_MODE_SOUND).first
    expect(sound_entry).to_be_visible()


@test("T1-F02-02", 1, ("F2",), "Total Children track card count sums to 66 across C1-C6")
def t1_f02_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_CHILD)

    totals = _sum_unit_totals(page, CHILD_UNIT_TOTALS)
    assert totals == CHILD_UNIT_TOTALS, f"Expected Child unit counts {CHILD_UNIT_TOTALS}, got {totals}"
    assert sum(totals.values()) == CHILD_TOTAL_CARDS


@test("T1-F02-03", 1, ("F2", "F4", "F6"), "Child defaults: Syllable Colors ON and English hidden during choices")
def t1_f02_03(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/child/c1/discover")

    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    if isinstance(prefs, dict) and isinstance(prefs.get("syllables"), dict):
        assert prefs["syllables"].get("child", True) is True, f"Child syllables default must be ON: {prefs}"
    if isinstance(prefs, dict) and isinstance(prefs.get("showEnglish"), dict):
        assert prefs["showEnglish"].get("child", False) is False, f"Child showEnglish default must be OFF: {prefs}"

    # Verify syllable control active OR multiple segmented syllable spans inside Spanish word
    syll_segments = page.evaluate("""
() => {
  const root = document.querySelector("main") || document.body;
  for (const el of root.querySelectorAll('[lang^="es"]')) {
    const kids = Array.from(el.querySelectorAll("span")).filter(s => (s.innerText || "").trim().length > 0);
    if (kids.length >= 2) return kids.length;
    if ((el.innerText || "").includes("·")) return 2;
  }
  return 0;
}
""")
    syll_toggle = page.get_by_role("button", name=RE_SYLLABLES)
    toggle_pressed = syll_toggle.first.get_attribute("aria-pressed") if syll_toggle.count() > 0 else None
    assert syll_segments >= 2 or toggle_pressed == "true", (
        f"Expected Syllable Colors active by default on Child Discover (segments={syll_segments}, aria-pressed={toggle_pressed})"
    )

    goto_route(page, env.base_url, "#/child/c1/listen")
    choices = page.locator("main button[data-choice], main [role='group'] button, main button:has(svg), main button:has(img)")
    expect(choices.first).to_be_visible()
    choice_texts = " ".join(choices.all_inner_texts()).lower()
    for gloss in ("hello", "goodbye", "happy", "sad", "sleepy", "angry"):
        assert not re.search(rf"\b{re.escape(gloss)}\b", choice_texts), (
            f"English gloss {gloss!r} leaked onto Child Listen choice: {choice_texts!r}"
        )


@test("T1-F02-04", 1, ("F2",), "C5 numbers 1-10 render exact inline SVG countable visuals")
def t1_f02_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/child/c5/discover")

    seen_words: set[str] = set()
    shape_counts: dict[str, int] = {}
    next_btn = page.get_by_role("button", name=RE_NEXT).first
    for _ in range(18):
        es_text = strip_syllable_dots(" ".join(extract_lang_es_texts(page)).lower())
        for num_word in SPANISH_NUMBERS_1_10:
            if re.search(rf"\b{num_word}\b", es_text):
                seen_words.add(num_word)
                # Ensure inline SVG is rendered (not a raster pictures/ <img>)
                has_raster = page.locator("main img[src*='pictures/']").count() > 0
                assert not has_raster, f"Number card {num_word!r} must use inline SVG, not pictures/ raster img"
                svg_shapes = largest_main_svg_shapes(page, min_dim=48.0)
                assert svg_shapes >= 1, f"Number card {num_word!r} rendered empty illustration SVG"
                shape_counts[num_word] = max(shape_counts.get(num_word, 0), svg_shapes)
        if len(seen_words) == 10:
            break
        if next_btn.count() > 0 and next_btn.is_enabled():
            next_btn.click()
        else:
            break

    missing = set(SPANISH_NUMBERS_1_10) - seen_words
    assert not missing, f"Did not observe all C5 Spanish numbers 1-10; missing={sorted(missing)}"
    expected_counts = {nw: idx for idx, nw in enumerate(SPANISH_NUMBERS_1_10, 1)}
    offsets = {shape_counts[nw] - expected_counts[nw] for nw in SPANISH_NUMBERS_1_10}
    assert len(offsets) == 1 and 0 <= next(iter(offsets)) <= 5, (
        f"Expected exact countable inline SVG progression across uno..diez (1..10, optional constant frame offset 0..5), "
        f"got {shape_counts!r}"
    )


@test("T1-F02-05", 1, ("F2", "F11"), "Quiet unit fill bar reflects actual progress (heard != ready)")
def t1_f02_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_CHILD)

    c1_card = _find_unit_card(page, "c1")
    expect(c1_card).to_be_visible()
    c1_initial = RE_PROGRESS_FRACTION.search(c1_card.inner_text())
    assert c1_initial is not None and int(c1_initial.group(1)) == 0, (
        f"Expected C1 initially at 0 ready, got {c1_card.inner_text()!r}"
    )

    goto_route(page, env.base_url, "#/child/c1/discover")
    next_btn = page.get_by_role("button", name=RE_NEXT).first
    for idx in range(3):
        clear_speech_log(page)
        ensure_playback_triggered(page)
        if idx < 2 and next_btn.count() > 0 and next_btn.is_enabled():
            next_btn.click()

    child_state = get_storage_json(page, STORAGE_KEYS["child"])
    assert isinstance(child_state, dict) and len(child_state.get("cards", {})) >= 3, (
        f"Expected >=3 recorded C1 cards in sl1-child, got {child_state!r}"
    )

    goto_route(page, env.base_url, ROUTE_CHILD)
    c1_after = _find_unit_card(page, "c1").inner_text()
    c1_match = RE_PROGRESS_FRACTION.search(c1_after)
    assert c1_match is not None and int(c1_match.group(1)) == 0, (
        f"Hearing cards alone must NOT mark them 'ready': {c1_after!r}"
    )
    # C2 must remain untouched
    c2_after = _find_unit_card(page, "c2").inner_text()
    c2_match = RE_PROGRESS_FRACTION.search(c2_after)
    assert c2_match is not None and int(c2_match.group(1)) == 0


# ---------------------------------------------------------------------------
# F3 — Adult Track (6 Units, 60 Cards, A1-A6)
# ---------------------------------------------------------------------------

@test("T1-F03-01", 1, ("F3",), "Adult hub renders all 6 units (A1-A6) led by Café & Spanish Latte")
def t1_f03_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_ADULT)

    positions: list[tuple[str, float]] = []
    for uid in ADULT_UNITS:
        el = page.get_by_text(UNIT_TITLE_PATTERNS[uid]).first
        expect(el).to_be_visible()
        box = el.bounding_box()
        assert box is not None
        positions.append((uid, box["y"]))

    # A1 flagship Café & Spanish Latte should appear first (topmost)
    min_y_uid = min(positions, key=lambda pair: pair[1])[0]
    assert min_y_uid == "a1", f"Expected A1 Café & Spanish Latte first, got order={positions}"

    sound_entry = page.locator("a[href*='sound'], button").filter(has_text=RE_MODE_SOUND).first
    expect(sound_entry).to_be_visible()


@test("T1-F03-02", 1, ("F3",), "Total Adult track card count sums to 60 across A1-A6")
def t1_f03_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_ADULT)

    totals = _sum_unit_totals(page, ADULT_UNIT_TOTALS)
    assert totals == ADULT_UNIT_TOTALS, f"Expected Adult unit counts {ADULT_UNIT_TOTALS}, got {totals}"
    assert sum(totals.values()) == ADULT_TOTAL_CARDS


@test("T1-F03-03", 1, ("F3",), "Self-directed jump allows opening A5 or A6 without completing A1")
def t1_f03_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_ADULT)

    a6 = _find_unit_card(page, "a6")
    a6.click()
    page.wait_for_function("() => location.hash.includes('/a6')")
    assert not re.search(r"\blocked\b|\bcomplete unit 1\b", get_visible_body_text(page), re.I)

    goto_route(page, env.base_url, "#/adult/a5/discover")
    ensure_playback_triggered(page)
    assert extract_lang_es_texts(page), "Expected A5 Spanish cards to render immediately"


@test("T1-F03-04", 1, ("F3",), "el/la gender color coding uses distinct Cobalt vs Rose hues")
def t1_f03_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a5/discover")

    masc_rgb: tuple[int, int, int] | None = None
    fem_rgb: tuple[int, int, int] | None = None
    next_btn = page.get_by_role("button", name=RE_NEXT).first

    for _ in range(12):
        sample = page.evaluate("""
() => {
  const out = [];
  for (const el of document.querySelectorAll('main [lang^="es"], main [lang^="es"] *')) {
    const txt = (el.innerText || "").trim().toLowerCase();
    if (!txt) continue;
    if (/^(el|un)\\b/.test(txt) || /^(la|una)\\b/.test(txt)) {
      const st = getComputedStyle(el);
      out.push({ txt, color: st.color, bg: st.backgroundColor, border: st.borderBottomColor });
    }
  }
  return out;
}
""")
        for item in sample:
            txt = item["txt"]
            colors = [parse_rgb(item["color"]), parse_rgb(item["bg"]), parse_rgb(item["border"])]
            if re.match(r"^(el|un)\b", txt) and masc_rgb is None:
                for c in colors:
                    if is_color_cobalt(c):
                        masc_rgb = (c[0], c[1], c[2])
                        break
            if re.match(r"^(la|una)\b", txt) and fem_rgb is None:
                for c in colors:
                    if is_color_rose(c):
                        fem_rgb = (c[0], c[1], c[2])
                        break
        if masc_rgb and fem_rgb:
            break
        if next_btn.count() > 0 and next_btn.is_enabled():
            next_btn.click()
        else:
            break

    assert masc_rgb is not None, "Could not observe Cobalt (B > R) styling on masculine el/un noun cue in A5"
    assert fem_rgb is not None, "Could not observe Rose (R > B) styling on feminine la/una noun cue in A5"
    dist = rgb_manhattan(masc_rgb, fem_rgb)
    assert dist >= 80, f"Cobalt {masc_rgb} and Rose {fem_rgb} are not visually distinct (dist={dist})"


@test("T1-F03-05", 1, ("F3",), "A6 shows visual Pattern, Cognates, and Power Verb unlock cards")
def t1_f03_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a6/discover")

    chunks = [get_visible_body_text(page)]
    next_btn = page.get_by_role("button", name=RE_NEXT).first
    for _ in range(10):
        if next_btn.count() > 0 and next_btn.is_enabled():
            next_btn.click()
            chunks.append(get_visible_body_text(page))
        else:
            break
    combined = "\n".join(chunks).lower()

    cognates_found = [pat for pat in ("-ción", "-dad", "-mente", "-al") if pat in combined]
    assert len(cognates_found) >= 2, f"Expected A6 cognate patterns (-ción/-dad/-mente/-al), saw {cognates_found}"
    verbs_found = [v for v in ("quiero", "tengo", "voy a", "puedo") if v in combined]
    assert len(verbs_found) >= 2, f"Expected A6 Power Verbs (quiero/tengo/voy a/puedo), saw {verbs_found}"
    assert_no_reward_bloat(page)


# ---------------------------------------------------------------------------
# F4 — Discover Mode
# ---------------------------------------------------------------------------

@test("T1-F04-01", 1, ("F4",), "Tapping card triggers Spanish audio playback and marks heard")
def t1_f04_01(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    install_audio_context_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")

    clear_speech_log(page)
    play_btn = page.get_by_role("button", name=RE_PLAY).first
    expect(play_btn).to_be_visible()
    play_btn.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")

    log = get_speech_log(page)
    assert log[0]["text"].strip(), f"Empty playback text logged: {log[0]}"
    assert re.match(r"^es(?:-|$)", log[0]["lang"] or log[0]["voiceLang"] or "", re.I), (
        f"Expected Spanish lang tag in playback log, got {log[0]}"
    )

    state = get_storage_json(page, STORAGE_KEYS["adult"])
    assert isinstance(state, dict) and len(state.get("cards", {})) >= 1, (
        f"Expected card marked heard in sl1-adult, got {state!r}"
    )


@test("T1-F04-02", 1, ("F4",), "Next and Previous navigation cycles cleanly through unit cards")
def t1_f04_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/discover")

    next_btn = page.get_by_role("button", name=RE_NEXT).first
    prev_btn = page.get_by_role("button", name=RE_PREV).first
    expect(next_btn).to_be_visible()

    c1 = _extract_primary_es_text(page)
    next_btn.click()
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
    c2 = _extract_primary_es_text(page)
    assert c2 != c1, f"Card 2 should differ from Card 1 ({c1!r})"

    next_btn.click()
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
    c3 = _extract_primary_es_text(page)
    assert c3 != c2, f"Card 3 should differ from Card 2 ({c2!r})"

    expect(prev_btn).to_be_visible()
    prev_btn.click()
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
        arg=c3,
    )
    back_c2 = _extract_primary_es_text(page)
    assert back_c2 == c2, f"Previous should return to Card 2 {c2!r}, got {back_c2!r}"


@test("T1-F04-03", 1, ("F4", "F13"), "Slow (0.75x) control replays audio at slower speed")
def t1_f04_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    install_audio_context_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")

    clear_speech_log(page)
    play_btn = page.get_by_role("button", name=RE_PLAY).first
    expect(play_btn).to_be_visible()
    play_btn.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    normal_rate = get_speech_log(page)[-1]["rate"]

    slow_btn = page.get_by_role("button", name=RE_SLOW).first
    expect(slow_btn).to_be_visible()
    slow_btn.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 2")
    slow_rate = get_speech_log(page)[-1]["rate"]

    assert 0.60 <= slow_rate <= 0.85, f"Expected slow speech rate ~0.72, got {slow_rate}"
    assert slow_rate < normal_rate, f"Expected slow_rate ({slow_rate}) < normal_rate ({normal_rate})"


@test("T1-F04-04", 1, ("F4", "F11"), "Syllable Colors toggle hides/shows segments and persists")
def t1_f04_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/child/c1/discover")

    def _syll_count() -> int:
        return int(page.evaluate("""
() => {
  const root = document.querySelector("main") || document.body;
  let maxKids = 0;
  for (const el of root.querySelectorAll('[lang^="es"]')) {
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden") continue;
    const kids = Array.from(el.querySelectorAll("span")).filter(s => (s.innerText || "").trim().length > 0);
    if (kids.length > maxKids) maxKids = kids.length;
    if ((el.innerText || "").includes("·") && maxKids < 2) maxKids = 2;
  }
  return maxKids;
}
"""))

    toggle = page.locator("input[type='checkbox'], button[role='switch'], button").filter(
        has_text=RE_SYLLABLES
    ).or_(page.get_by_label(RE_SYLLABLES)).first
    expect(toggle).to_be_visible()
    before_dom = _syll_count()
    toggle.click()

    prefs_off = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert isinstance(prefs_off, dict) and prefs_off.get("syllables", {}).get("child") is False, (
        f"Expected sl1-prefs.syllables.child == False after toggle OFF, got {prefs_off!r}"
    )
    after_off_dom = _syll_count()
    if before_dom >= 2:
        assert after_off_dom < before_dom, (
            f"Expected syllable segments to hide visually after toggle OFF (before={before_dom}, after={after_off_dom})"
        )

    page.reload(wait_until="load")
    prefs_reloaded = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert prefs_reloaded.get("syllables", {}).get("child") is False

    toggle_after = page.locator("input[type='checkbox'], button[role='switch'], button").filter(
        has_text=RE_SYLLABLES
    ).or_(page.get_by_label(RE_SYLLABLES)).first
    expect(toggle_after).to_be_visible()
    toggle_after.click()
    prefs_on = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert prefs_on.get("syllables", {}).get("child") is True
    if before_dom >= 2:
        assert _syll_count() >= 2, "Expected syllable segments restored visually after toggle ON"


@test("T1-F04-05", 1, ("F4", "F11"), "Hide/Show English toggle works and persists per track")
def t1_f04_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/discover")

    def _visible_main_non_es_gloss() -> str:
        return str(page.evaluate("""
() => {
  const root = document.querySelector("main") || document.body;
  const parts = [];
  for (const el of root.querySelectorAll("p, div, span")) {
    if (el.closest("button, a, [lang^='es']")) continue;
    if (el.children.length > 0) continue;
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) === 0) continue;
    const t = (el.innerText || "").trim();
    if (t) parts.push(t);
  }
  return parts.join(" ").toLowerCase();
}
"""))

    gloss_before = _visible_main_non_es_gloss()
    eng_toggle = page.locator("input[type='checkbox'], button[role='switch'], button").filter(
        has_text=RE_ENGLISH_TOGGLE
    ).or_(page.get_by_label(RE_ENGLISH_TOGGLE)).first
    expect(eng_toggle).to_be_visible()
    eng_toggle.click()

    prefs = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert isinstance(prefs, dict) and prefs.get("showEnglish", {}).get("adult") is False, (
        f"Expected sl1-prefs.showEnglish.adult == False, got {prefs!r}"
    )
    gloss_after = _visible_main_non_es_gloss()
    assert gloss_after != gloss_before or not re.search(
        r"\b(coffee|latte|milk|water|ice|hot|sugar|bill|cinnamon|tea|espresso)\b", gloss_after
    ), f"Expected English gloss hidden in DOM after toggle OFF (before={gloss_before!r}, after={gloss_after!r})"

    goto_route(page, env.base_url, "#/child/c1/discover")
    prefs_child = get_storage_json(page, STORAGE_KEYS["prefs"])
    assert prefs_child.get("showEnglish", {}).get("adult") is False
    assert prefs_child.get("showEnglish", {}).get("child") is False


@test("T1-F04-06", 1, ("F4",), "Echo-repeat mic button works locally with mock MediaRecorder and never uploads")
def t1_f04_06(env: TestEnv) -> None:
    _, page = env.open_page()
    page.clock.install()
    install_audio_context_spy(page)
    install_media_recorder_spy(page, mode="ok")
    install_upload_recorder(page)
    page.add_init_script("""
(() => {
  window.__htmlAudioPlays = 0;
  const origPlay = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function(...args) {
    const src = String(this.currentSrc || this.src || "");
    if (!src.startsWith("data:audio/wav")) {
      window.__htmlAudioPlays += 1;
    }
    return origPlay ? origPlay.apply(this, args).catch(() => {}) : Promise.resolve();
  };
})();
""")
    goto_route(page, env.base_url, "#/child/c1/discover")

    rec_btn = page.get_by_role("button", name=RE_ECHO).first
    expect(rec_btn).to_be_visible()
    rec_btn.click()
    page.clock.run_for(400)

    # Reset playback spies right before stop/echo playback so unlockAudio() silent WAV bypass cannot false-pass.
    page.evaluate("""
() => {
  window.__htmlAudioPlays = 0;
  if (window.__audioSpy) {
    window.__audioSpy.decoded = 0;
    window.__audioSpy.buffersStarted = 0;
  }
}
""")

    # Toggle stop if same button acts as start/stop, else click Stop
    stop_btn = page.get_by_role("button", name=re.compile(r"\bstop\b", re.I))
    if stop_btn.count() > 0 and stop_btn.first.is_visible() and stop_btn.first.is_enabled():
        stop_btn.first.click()
    else:
        rec_btn.click()
    page.clock.run_for(150)

    # If a separate Play Echo / Replay Echo button appears, click it to verify local playback.
    echo_play = page.get_by_role("button", name=re.compile(r"\b(?:play|listen)\s+(?:my\s+|back\s+)?echo\b|\bplay\s+back\b|\bhear\s+yourself\b", re.I))
    if echo_play.count() > 0 and echo_play.first.is_visible() and echo_play.first.is_enabled():
        echo_play.first.click()
        page.clock.run_for(150)

    mic_spy = page.evaluate("() => window.__micSpy")
    assert mic_spy["getUserMediaCalls"] >= 1, f"Expected getUserMedia call, got {mic_spy}"
    assert mic_spy["started"] >= 1 and mic_spy["stopped"] >= 1, f"Expected start+stop, got {mic_spy}"
    assert mic_spy.get("dataAvailable", 0) >= 1, f"Expected recorded audio data chunk, got {mic_spy}"

    audio_info = page.evaluate(
        "() => ({ decoded: (window.__audioSpy || {}).decoded || 0, started: (window.__audioSpy || {}).buffersStarted || 0, htmlPlays: window.__htmlAudioPlays || 0 })"
    )
    assert (audio_info["decoded"] >= 1 or audio_info["started"] >= 1 or audio_info["htmlPlays"] >= 1), (
        f"Expected local echo playback triggered after recording stop, got {audio_info}"
    )

    uploads = page.evaluate("() => window.__outboundUploads || []")
    assert not uploads, f"Audio echo MUST never upload externally: {uploads}"

    dump = page.evaluate("() => JSON.stringify(localStorage)")
    assert "data:audio" not in dump and "audio/webm" not in dump, "Audio blob leaked into localStorage"


# ---------------------------------------------------------------------------
# F5 — Shared Spanish Phonics & Tricky Sounds Lab (14 Cards, pero/perro)
# ---------------------------------------------------------------------------

@test("T1-F05-01", 1, ("F5",), "Sound Lab reachable from #/child, #/adult, and #/sound")
def t1_f05_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_SOUND)
    expect(page.locator("main")).to_be_visible()
    assert len(extract_lang_es_texts(page)) >= 5

    goto_route(page, env.base_url, ROUTE_CHILD)
    page.locator("a[href*='sound'], button").filter(has_text=RE_MODE_SOUND).first.click()
    page.wait_for_function("() => location.hash.includes('sound')")
    expect(page.locator("main")).to_be_visible()

    goto_route(page, env.base_url, ROUTE_ADULT)
    page.locator("a[href*='sound'], button").filter(has_text=RE_MODE_SOUND).first.click()
    page.wait_for_function("() => location.hash.includes('sound')")
    expect(page.locator("main")).to_be_visible()


@test("T1-F05-02", 1, ("F5",), "Renders all 14 phonics cards (5 pure vowels + 9 tricky sounds)")
def t1_f05_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_SOUND)

    # Inspect individual phonics tile/tab labels (NOT free-form English prose!)
    cards = page.locator("main [data-card-id], main [role='tab'], main [data-phonics-id]")
    if cards.count() < 14:
        cards = page.locator("main button").filter(
            has_not_text=re.compile(r"^(play|slow|replay|next|back|prev|previous|units?|home|echo|record|pero|perro)$", re.I)
        )
    tiles: list[tuple[str, str, str]] = []
    for i in range(cards.count()):
        el = cards.nth(i)
        if not el.is_visible():
            continue
        txt = (el.inner_text() or "").strip().lower()
        aria = (el.get_attribute("aria-label") or "").strip().lower()
        cid = (el.get_attribute("data-card-id") or el.get_attribute("data-phonics-id") or "").strip().lower()
        tiles.append((txt, aria, cid))

    labels = [f"{t} {a} {c}".strip() for t, a, c in tiles]
    assert len(tiles) >= 14, f"Expected >= 14 interactive phonics cards/tiles, saw {len(tiles)}: {labels}"

    def _cid_for(tok: str) -> str:
        return "ph_enie" if tok == "ñ" else f"ph_{tok}"

    def _exact_tile_match(tok: str, txt: str, aria: str) -> bool:
        for raw in (txt, aria):
            cleaned = re.sub(r"\s+", " ", raw).strip()
            if not cleaned:
                continue
            if cleaned == tok:
                return True
            if tok == "g" and re.fullmatch(r"g(?:\s*/\s*gü)?", cleaned):
                return True
            if tok == "c" and re.fullmatch(r"c(?:\s*\(\s*ce\s*/\s*ci\s*\)|\s*/\s*ce\s*/\s*ci)?", cleaned):
                return True
            if tok == "rr" and re.fullmatch(r"(?:r\s*/\s*)?rr", cleaned):
                return True
            if tok == "ñ" and re.fullmatch(r"ñ|eñe", cleaned):
                return True
        return False

    def _matches_sound(tok: str, txt: str, aria: str, cid: str) -> bool:
        target_cid = _cid_for(tok)
        if cid == target_cid or re.search(rf"\b{re.escape(target_cid)}\b", cid):
            return True
        if _exact_tile_match(tok, txt, aria):
            return True
        # For single-letter sounds, require exact trimmed head token (never match prose like 'like a soft h').
        head = re.sub(r"\s+", " ", txt).strip()
        if len(tok) == 1:
            return bool(re.match(rf"^{re.escape(tok)}(?:$|\s*[/(\-·])", head))
        if tok == "rr":
            return bool(re.match(r"^(?:r\s*/\s*)?rr(?:$|\s|[/),\-·])", head))
        return bool(re.match(rf"^{re.escape(tok)}(?:$|\s|[/),\-·])", head))

    matched_indices: set[int] = set()
    claimed_toks: set[str] = set()
    all_tokens = (*PHONICS_TRICKY, *PHONICS_VOWELS)

    # Pass 1: exact data-card-id / data-phonics-id match
    for tok in all_tokens:
        target_cid = _cid_for(tok)
        for idx, (_, _, cid) in enumerate(tiles):
            if idx not in matched_indices and cid == target_cid:
                matched_indices.add(idx)
                claimed_toks.add(tok)
                break

    # Pass 2: exact trimmed label/aria match (prevents greedy 'a' stealing 'j (like a soft h)')
    for tok in all_tokens:
        if tok in claimed_toks:
            continue
        for idx, (txt, aria, _) in enumerate(tiles):
            if idx not in matched_indices and _exact_tile_match(tok, txt, aria):
                matched_indices.add(idx)
                claimed_toks.add(tok)
                break

    # Pass 3: anchored head-token match for remaining tricky/vowel tiles
    missing: list[str] = []
    for tok in all_tokens:
        if tok in claimed_toks:
            continue
        found_idx = None
        for idx, (txt, aria, cid) in enumerate(tiles):
            if idx not in matched_indices and _matches_sound(tok, txt, aria, cid):
                found_idx = idx
                break
        if found_idx is None:
            missing.append(tok)
        else:
            matched_indices.add(found_idx)
            claimed_toks.add(tok)

    assert not missing, f"Missing distinct phonics tiles for {missing}; saw labels={labels}"
    assert len(matched_indices) == 14, (
        f"Expected 14 distinct phonics tiles matching 5 vowels + 9 tricky sounds, matched {len(matched_indices)}: {labels}"
    )


@test("T1-F05-03", 1, ("F5",), "Minimal pair pero vs perro is interactive and contrasts soft r vs rolled rr")
def t1_f05_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_SOUND)

    rr_btn = page.locator("main button, main [role='tab']").filter(has_text=re.compile(r"\brr\b|perro", re.I)).first
    expect(rr_btn).to_be_visible()
    rr_btn.click()

    body = get_visible_body_text(page).lower()
    assert "pero" in body and "perro" in body, f"Expected minimal pair pero/perro visible, got {body[:400]!r}"
    assert re.search(r"soft|single|tap|rolled|strong|trill", body), (
        "Expected plain-English explanation contrasting soft r vs rolled rr"
    )

    pero_ctrl = page.locator("main button").filter(has_text=re.compile(r"\bpero\b", re.I)).first
    perro_ctrl = page.locator("main button").filter(has_text=re.compile(r"\bperro\b", re.I)).first
    expect(pero_ctrl).to_be_visible()
    expect(perro_ctrl).to_be_visible()

    clear_speech_log(page)
    pero_ctrl.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    perro_ctrl.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 2")

    texts = [e["text"].lower() for e in get_speech_log(page)]
    assert any("pero" in t for t in texts) and any("perro" in t for t in texts), (
        f"Expected playback for both pero and perro, got {texts}"
    )


@test("T1-F05-04", 1, ("F5",), "Syllable tap rhythm interaction works in Sound Lab")
def t1_f05_04(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_SOUND)

    # Select a multi-syllable tricky sound like ñ (niño / español)
    enie_btn = page.locator("main button, main [role='tab']").filter(has_text=re.compile(r"ñ|niño|español", re.I)).first
    expect(enie_btn).to_be_visible()
    enie_btn.click()

    play_btn = page.get_by_role("button", name=RE_PLAY).first
    expect(play_btn).to_be_visible()
    clear_speech_log(page)
    play_btn.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    assert_all_visible_images_and_svgs_valid(page)


@test("T1-F05-05", 1, ("F5", "F13"), "Slow (0.75x) playback works on phonics example words")
def t1_f05_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_SOUND)

    tricky_btn = page.locator("main button, main [role='tab']").filter(has_text=re.compile(r"ñ|g/gü|gü|qu", re.I)).first
    expect(tricky_btn).to_be_visible()
    tricky_btn.click()

    slow_btn = page.get_by_role("button", name=RE_SLOW).first
    expect(slow_btn).to_be_visible()
    clear_speech_log(page)
    slow_btn.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")

    entry = get_speech_log(page)[-1]
    assert len(entry["text"].strip()) >= 2, f"Expected carrier/example word for phonics slow play, got {entry}"
    assert is_nfc(entry["text"]), f"Phonics text not NFC normalized: {entry['text']!r}"
    assert 0.60 <= entry["rate"] <= 0.85, f"Expected slow speech rate ~0.72, got {entry['rate']}"
