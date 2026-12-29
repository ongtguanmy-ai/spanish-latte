"""Tier 2 (boundary & corner-case) E2E tests for F1-F5."""

from __future__ import annotations

import re

from playwright.sync_api import expect

from tests.e2e.helpers import (
    TestEnv,
    assert_all_visible_images_and_svgs_valid,
    assert_no_ui_em_dashes,
    check_andika_loaded,
    clear_speech_log,
    click_adult_door,
    click_child_door,
    ensure_playback_triggered,
    extract_lang_es_texts,
    get_speech_log,
    get_storage_json,
    get_visible_body_text,
    goto_route,
    install_media_recorder_spy,
    install_speech_spy,
    is_nfc,
    same_origin,
    set_storage_json,
)
from tests.e2e.registry import test
from tests.e2e.selectors import (
    ADULT_UNITS,
    RE_BRAND,
    RE_CHIMES,
    RE_ECHO,
    RE_MODE_DIALOGUE,
    RE_NEXT,
    RE_PLAY,
    RE_PREV,
    RE_PROGRESS_FRACTION,
    ROUTE_ADULT,
    ROUTE_CHILD,
    ROUTE_LANDING,
    ROUTE_SOUND,
    STORAGE_KEYS,
    UNIT_TITLE_PATTERNS,
)


# ---------------------------------------------------------------------------
# F1 — Dual-Door Landing boundary cases
# ---------------------------------------------------------------------------

@test("T2-F01-01", 2, ("F1",), "Unknown or malformed hash routes recover safely to valid workspace")
def t2_f01_01(env: TestEnv) -> None:
    _, page = env.open_page()
    for bad_route in ("#/nonexistent/zzz/999", "#/child/c99/invalidmode"):
        goto_route(page, env.base_url, bad_route)
        expect(page.locator("main")).to_be_visible()
        body = get_visible_body_text(page).strip()
        assert len(body) > 20, f"Malformed route {bad_route!r} rendered empty UI"
        assert "undefined" not in body and "NaN" not in body
    click_child_door(page)
    page.wait_for_function("() => location.hash.startsWith('#/child')")
    expect(page.get_by_text(UNIT_TITLE_PATTERNS["c1"]).first).to_be_visible()


@test("T2-F01-02", 2, ("F1", "F15"), "Copy hygiene: en-GB, zero UI em-dashes, zero external network requests")
def t2_f01_02(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    external_reqs: list[str] = []

    def block_external(route):
        url = route.request.url
        if url.startswith("http") and not same_origin(url, env.base_url):
            external_reqs.append(url)
            route.abort("blockedbyclient")
        else:
            route.continue_()

    ctx.route("**/*", block_external)
    for route in (ROUTE_LANDING, ROUTE_CHILD, ROUTE_SOUND, "check.html"):
        goto_route(page, env.base_url, route)
        lang = page.evaluate("() => document.documentElement.lang || ''")
        assert re.match(r"^en(?:-|$)", lang, re.I), f"Expected <html lang='en'> on {route}, got {lang!r}"
        assert_no_ui_em_dashes(page)
    assert not external_reqs, f"Unexpected external CDN/font requests: {external_reqs}"


@test("T2-F01-03", 2, ("F1",), "Self-hosted Andika webfont loads locally without external Google Fonts")
def t2_f01_03(env: TestEnv) -> None:
    _, page = env.open_page()
    external: list[str] = []
    font_resps: list[tuple[str, int]] = []

    def on_req(req):
        if req.url.startswith("http") and not same_origin(req.url, env.base_url):
            external.append(req.url)

    def on_resp(resp):
        if ".woff2" in resp.url:
            font_resps.append((resp.url, resp.status))

    page.on("request", on_req)
    page.on("response", on_resp)
    goto_route(page, env.base_url, ROUTE_LANDING)
    check_andika_loaded(page, external_requests=external)
    assert any(st == 200 and "fonts/" in u for u, st in font_resps), (
        f"Expected local fonts/*.woff2 HTTP 200, saw {font_resps}"
    )


@test("T2-F01-04", 2, ("F1",), "Browser Back/Forward navigates cleanly between landing and doors")
def t2_f01_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)
    click_child_door(page)
    page.wait_for_function("() => location.hash.startsWith('#/child')")

    header_adult = page.locator("header button, header a:not([href*='check.html'])").filter(
        has_text=re.compile(r"^\s*adult", re.I)
    ).first
    header_adult.click()
    page.wait_for_function("() => location.hash.startsWith('#/adult')")

    page.go_back()
    page.wait_for_function("() => location.hash.startsWith('#/child')")
    expect(page.get_by_text(UNIT_TITLE_PATTERNS["c1"]).first).to_be_visible()

    page.go_back()
    page.wait_for_function("() => location.hash === '' || location.hash === '#/' || location.hash === '#'")

    page.go_forward()
    page.wait_for_function("() => location.hash.startsWith('#/child')")


@test("T2-F01-05", 2, ("F1", "F11"), "Brand home click returns cleanly without losing chimes preference")
def t2_f01_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_ADULT)

    chimes_btn = page.locator("header button, header [role='switch']").filter(has_text=RE_CHIMES).or_(
        page.locator("header button[aria-label*='chime' i], header button[aria-label*='sound' i], header button[aria-label*='mute' i]")
    ).first
    chimes_btn.click()
    assert get_storage_json(page, STORAGE_KEYS["prefs"])["chimes"] is False

    brand_link = page.locator("header a, header button").filter(has_text=RE_BRAND).first
    expect(brand_link).to_be_visible()
    brand_link.click()
    page.reload(wait_until="load")
    assert get_storage_json(page, STORAGE_KEYS["prefs"])["chimes"] is False


# ---------------------------------------------------------------------------
# F2 — Children Track boundary cases
# ---------------------------------------------------------------------------

@test("T2-F02-01", 2, ("F2", "F6"), "Zero-reading friendliness in Children Listen & Tap")
def t2_f02_01(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c3/listen")

    choices = page.locator("main button[data-choice], main button:has(svg), main button:has(img)")
    expect(choices.first).to_be_visible()
    assert choices.count() >= 2, f"Expected >=2 visual choice cards on C3 Listen, got {choices.count()}"
    assert_all_visible_images_and_svgs_valid(page)
    ensure_playback_triggered(page)


@test("T2-F02-02", 2, ("F2",), "Diacritics and inverted punctuation intact as UTF-8 NFC across C1-C6")
def t2_f02_02(env: TestEnv) -> None:
    _, page = env.open_page()
    found_special = {"¡": False, "ñ": False, "accent": False}
    for uid in ("c1", "c3", "c4", "c5", "c6"):
        goto_route(page, env.base_url, f"#/child/{uid}/discover")
        next_btn = page.get_by_role("button", name=RE_NEXT).first
        for _ in range(12):
            for txt in extract_lang_es_texts(page):
                assert is_nfc(txt), f"Non-NFC Spanish string in {uid}: {txt!r}"
                if "¡" in txt:
                    found_special["¡"] = True
                if "ñ" in txt.lower():
                    found_special["ñ"] = True
                if any(ch in txt.lower() for ch in "áéíóúü"):
                    found_special["accent"] = True
            if next_btn.count() > 0 and next_btn.is_enabled():
                next_btn.click()
            else:
                break
    assert all(found_special.values()), f"Missing expected Spanish orthography marks in C1-C6: {found_special}"


@test("T2-F02-03", 2, ("F2",), "Every child unit cover and sample card has valid artwork")
def t2_f02_03(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_CHILD)
    assert_all_visible_images_and_svgs_valid(page)
    for uid in ("c1", "c2", "c3", "c4", "c5", "c6"):
        goto_route(page, env.base_url, f"#/child/{uid}/discover")
        assert_all_visible_images_and_svgs_valid(page)


@test("T2-F02-04", 2, ("F2", "F9"), "Units C1, C3, C4 expose dialogue; C2 dialogue route fails gracefully")
def t2_f02_04(env: TestEnv) -> None:
    _, page = env.open_page()
    for uid in ("c1", "c3", "c4"):
        goto_route(page, env.base_url, f"#/child/{uid}/dialogue")
        expect(page.locator("main")).to_be_visible()
        assert extract_lang_es_texts(page), f"Expected dialogue Spanish text on {uid}"

    goto_route(page, env.base_url, "#/child/c2/dialogue")
    expect(page.locator("main")).to_be_visible()
    assert len(get_visible_body_text(page).strip()) > 10, "C2 missing-dialogue route rendered blank page"
    assert not re.search(r"\b(undefined|TypeError|ReferenceError)\b", get_visible_body_text(page))


@test("T2-F02-05", 2, ("F2", "F11"), "Children profile changes never bleed into Adult profile")
def t2_f02_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    child_cards = get_storage_json(page, STORAGE_KEYS["child"]).get("cards", {})
    assert child_cards

    goto_route(page, env.base_url, ROUTE_ADULT)
    adult = get_storage_json(page, STORAGE_KEYS["adult"])
    assert adult is None or not adult.get("cards"), f"Child activity bled into sl1-adult: {adult!r}"
    for uid in ADULT_UNITS:
        card = page.locator(
            f"[data-unit='{uid}'], main a[href*='/{uid}'], main button, main article, main section"
        ).filter(has_text=UNIT_TITLE_PATTERNS[uid]).first
        expect(card).to_be_visible()
        card_txt = card.inner_text()
        m = RE_PROGRESS_FRACTION.search(card_txt)
        assert m is not None, f"Adult unit {uid} missing progress fraction in {card_txt!r}"
        assert int(m.group(1)) == 0, f"Adult unit {uid} unexpectedly shows progress: {card_txt!r}"


# ---------------------------------------------------------------------------
# F3 — Adult Track boundary cases (es-ES Castilian default)
# ---------------------------------------------------------------------------

@test("T2-F03-01", 2, ("F3",), "Adult uses Spain Spanish (es-ES) default with clean optional footnotes")
def t2_f03_01(env: TestEnv) -> None:
    _, page = env.open_page()
    samples: list[str] = []
    for uid in ("a1", "a2", "a4", "a5"):
        goto_route(page, env.base_url, f"#/adult/{uid}/discover")
        assert_no_ui_em_dashes(page)
        next_btn = page.get_by_role("button", name=RE_NEXT).first
        for _ in range(10):
            samples.extend(extract_lang_es_texts(page))
            if next_btn.count() > 0 and next_btn.is_enabled():
                next_btn.click()
            else:
                break
    for dlg_route in ("#/adult/a1/dialogue", "#/child/c4/dialogue"):
        goto_route(page, env.base_url, dlg_route)
        samples.extend(extract_lang_es_texts(page))

    raw_joined = " ".join(samples)
    joined = raw_joined.lower()
    # Zero broken encodings
    for bad in ("Ã©", "Ã±", "Ã¡", "Ã³", "Ãº", "Ã­"):
        assert bad not in raw_joined, f"Mojibake detected in Adult Spanish text: {bad!r}"

    # Require genuinely Peninsular Spain Spanish markers (NOT pan-Hispanic 'café' or 'autobús'!).
    es_es_markers = (
        "zumo", "coche", "móvil", "ordenador", "vale", "qué te pongo",
        "vosotros", "vosotras", "patata", "billete", "bici", "gafas", "chaqueta",
    )
    found_es_es = [term for term in es_es_markers if re.search(rf"\b{re.escape(term)}\b", joined)]
    assert found_es_es, (
        f"Expected genuine Peninsular Spain Spanish (es-ES) vocabulary (e.g. zumo, coche, móvil, ordenador, vale, qué te pongo, vosotros); "
        f"saw sample={joined[:400]!r}"
    )

    # Primary taught Spanish text must not default to LatAm-only terms (optional notes live in English prose footnotes).
    latam_defaults = [term for term in ("jugo", "carro", "celular", "computadora") if re.search(rf"\b{term}\b", joined)]
    assert not latam_defaults, (
        f"LatAm-only default vocabulary {latam_defaults} found in primary lang='es' text; expected Peninsular es-ES defaults"
    )


@test("T2-F03-02", 2, ("F3", "F4", "F6"), "Adult Discover shows English by default while Listen hides it")
def t2_f03_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/discover")
    disc_text = get_visible_body_text(page).lower()
    assert re.search(r"coffee|latte|milk|ice|hot|bill|sugar|cinnamon|water|espresso|tea", disc_text), (
        f"Expected English gloss visible by default on Adult Discover: {disc_text[:300]!r}"
    )

    goto_route(page, env.base_url, "#/adult/a1/listen")
    choices = page.locator("main button").filter(
        has_not_text=re.compile(r"^(play|slow|replay|next|back|units?|0\.75)", re.I)
    )
    expect(choices.first).to_be_visible()
    choice_text = " ".join(choices.all_inner_texts()).lower()
    for gloss in ("coffee with milk", "condensed milk", "without sugar", "with ice", "the bill"):
        assert gloss not in choice_text, f"English gloss {gloss!r} leaked onto Adult Listen choice"


@test("T2-F03-03", 2, ("F3", "F9"), "Deep-link #/adult/a1/dialogue renders flagship Cafe scenario on cold load")
def t2_f03_03(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/dialogue")
    assert "#/adult/a1/dialogue" in page.url
    assert re.search(r"latte|caf[eé]|barista", get_visible_body_text(page), re.I)
    assert extract_lang_es_texts(page)


@test("T2-F03-04", 2, ("F3",), "Adult Spanish preserves inverted ¿/¡ and accents as NFC across A1-A6")
def t2_f03_04(env: TestEnv) -> None:
    _, page = env.open_page()
    saw_inv_q = False
    for uid in ADULT_UNITS:
        goto_route(page, env.base_url, f"#/adult/{uid}/discover")
        next_btn = page.get_by_role("button", name=RE_NEXT).first
        for _ in range(10):
            for txt in extract_lang_es_texts(page):
                assert is_nfc(txt), f"Non-NFC string in {uid}: {txt!r}"
                if "¿" in txt:
                    assert "?" in txt, f"Unpaired inverted '¿' in {txt!r}"
                    saw_inv_q = True
                for bad in ("Ã©", "Ã±", "Ã¡", "Ã³", "Ãº"):
                    assert bad not in txt, f"Mojibake in {txt!r}"
            if next_btn.count() > 0 and next_btn.is_enabled():
                next_btn.click()
            else:
                break
    assert saw_inv_q, "Expected at least one inverted question mark ¿...? across A1-A6"


@test("T2-F03-05", 2, ("F3",), "Adult cards share cohesive visual artwork (not text-only boxes)")
def t2_f03_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/discover")
    next_btn = page.get_by_role("button", name=RE_NEXT).first
    for i in range(5):
        assert page.locator("main svg, main img").count() >= 1, f"Card {i+1} in A1 lacks illustration"
        assert_all_visible_images_and_svgs_valid(page)
        if i < 4 and next_btn.count() > 0 and next_btn.is_enabled():
            next_btn.click()


# ---------------------------------------------------------------------------
# F4 — Discover Mode boundary cases
# ---------------------------------------------------------------------------

@test("T2-F04-01", 2, ("F4",), "Boundary navigation at first and last card never renders undefined")
def t2_f04_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, "#/adult/a1/discover")

    prev_btn = page.get_by_role("button", name=RE_PREV).first
    if prev_btn.count() > 0 and prev_btn.is_enabled():
        prev_btn.click()
    assert "undefined" not in get_visible_body_text(page)
    assert "NaN" not in get_visible_body_text(page)

    next_btn = page.get_by_role("button", name=RE_NEXT).first
    for _ in range(11):
        if next_btn.count() > 0 and next_btn.is_visible() and next_btn.is_enabled():
            next_btn.click()
        else:
            break
    body = get_visible_body_text(page)
    assert "undefined" not in body and "NaN" not in body and len(body.strip()) > 10


@test("T2-F04-02", 2, ("F4", "F11"), "Hearing a ready card (box >= 4) never downgrades its mastery")
def t2_f04_02(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)

    state = get_storage_json(page, STORAGE_KEYS["adult"])
    card_id = next(iter(state["cards"]))
    state["cards"][card_id]["box"] = 4
    set_storage_json(page, STORAGE_KEYS["adult"], state)

    page.reload(wait_until="load")
    clear_speech_log(page)
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")

    after = get_storage_json(page, STORAGE_KEYS["adult"])
    assert after["cards"][card_id]["box"] >= 4, (
        f"Re-hearing card downgraded box: {after['cards'][card_id]!r}"
    )


@test("T2-F04-03", 2, ("F4", "F13"), "Rapid tapping Play 8 times cancels stale speech cleanly")
def t2_f04_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")

    play_btn = page.get_by_role("button", name=RE_PLAY).first
    expect(play_btn).to_be_visible()
    clear_speech_log(page)
    for _ in range(8):
        play_btn.click(delay=0)

    cancels = int(page.evaluate("() => window.__speechCancels ? window.__speechCancels() : 0"))
    assert cancels >= 1, f"Expected stale speech cancel() calls on rapid taps, got {cancels}"
    expect(page.get_by_role("button", name=RE_NEXT).first).to_be_enabled()


@test("T2-F04-04", 2, ("F4",), "Mic permission refusal (NotAllowedError) shows calm message")
def t2_f04_04(env: TestEnv) -> None:
    _, page = env.open_page()
    install_media_recorder_spy(page, mode="deny")
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")

    rec_btn = page.get_by_role("button", name=RE_ECHO).first
    expect(rec_btn).to_be_visible()
    rec_btn.click()
    page.wait_for_function("() => (window.__micSpy || {}).getUserMediaCalls >= 1")

    body = get_visible_body_text(page)
    assert "NotAllowedError" not in body and "stack" not in body.lower()
    assert re.search(r"mic|microphone|allow|permission|denied|blocked|settings|unavailable|can'?t", body, re.I), (
        f"Expected calm permission-denial message after mic refusal, got {body[:300]!r}"
    )
    page.get_by_role("button", name=RE_NEXT).first.click()
    ensure_playback_triggered(page)


@test("T2-F04-05", 2, ("F4",), "Missing MediaRecorder/mediaDevices hides or gracefully disables Echo")
def t2_f04_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_media_recorder_spy(page, mode="missing")
    goto_route(page, env.base_url, "#/child/c1/discover")
    expect(page.locator("main")).to_be_visible()
    rec = page.get_by_role("button", name=RE_ECHO)
    if rec.count() > 0 and rec.first.is_visible() and rec.first.is_enabled():
        rec.first.click()
        body = get_visible_body_text(page)
        assert re.search(r"mic|microphone|unsupported|unavailable|not\s+available|can'?t|browser", body, re.I), (
            f"Expected Echo hidden/disabled or calm unavailable notice when MediaRecorder missing, got {body[:300]!r}"
        )


@test("T2-F04-06", 2, ("F4", "F11"), "Mic kill-switch (micEnabled: false) disables recording")
def t2_f04_06(env: TestEnv) -> None:
    _, page = env.open_page()
    install_media_recorder_spy(page, mode="ok")
    goto_route(page, env.base_url, ROUTE_LANDING)
    set_storage_json(
        page,
        STORAGE_KEYS["prefs"],
        {"v": 1, "lastDoor": "child", "chimes": True, "syllables": {"child": True, "adult": True}, "showEnglish": {"child": False, "adult": True}, "micEnabled": False},
    )
    goto_route(page, env.base_url, "#/child/c1/discover")
    rec = page.get_by_role("button", name=RE_ECHO)
    if rec.count() > 0 and rec.first.is_visible():
        disabled = rec.first.is_disabled() or rec.first.get_attribute("aria-disabled") == "true"
        assert disabled, "Mic echo button must be disabled/hidden when micEnabled=false"
    calls = int(page.evaluate("() => window.__micSpy.getUserMediaCalls"))
    assert calls == 0, f"getUserMedia must never be called when micEnabled=false (got {calls})"


# ---------------------------------------------------------------------------
# F5 — Shared Phonics & Tricky Sounds Lab boundary cases (Castilian distinción)
# ---------------------------------------------------------------------------

@test("T2-F05-01", 2, ("F5", "F13"), "Silent h card plays real example words, never empty TTS")
def t2_f05_01(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_SOUND)

    h_btn = page.locator("main button, main [role='tab']").filter(has_text=re.compile(r"^\s*h\b|silent\s+h|hola|helado", re.I)).first
    expect(h_btn).to_be_visible()
    h_btn.click()

    body = get_visible_body_text(page).lower()
    assert "silent" in body, f"Expected explanation that 'h' is silent, got {body[:300]!r}"

    clear_speech_log(page)
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")
    spoken = get_speech_log(page)[-1]["text"].strip()
    assert len(spoken) >= 2 and spoken.lower() != "h", f"Silent h must use example word, got {spoken!r}"


def _active_phonics_panel_text(page) -> str:
    """Extract visible text from the active phonics detail panel, excluding the card selector grid."""
    return str(page.evaluate("""
() => {
  const candidates = document.querySelectorAll(
    "main [role='tabpanel'], main [data-phonics-detail], main [class*='detail' i], main [class*='panel' i], main article"
  );
  for (const el of candidates) {
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden") continue;
    // Skip outer layout wrappers that enclose the tablist/selector bar.
    if (el.querySelector("[role='tablist'], [data-phonics-list], [data-phonics-grid]")) continue;
    return (el.innerText || "").toLowerCase();
  }
  const root = document.querySelector("main") || document.body;
  const parts = [];
  for (const el of root.querySelectorAll("p, h2, h3, div, span, li")) {
    if (el.closest("[role='tablist'], [data-phonics-list], [data-phonics-grid], nav")) continue;
    if (el.tagName === "BUTTON" || el.closest("button[data-card-id], [role='tab']")) continue;
    if (el.children.length > 0) continue;
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden" || Number(st.opacity) === 0) continue;
    const t = (el.innerText || "").trim();
    if (t) parts.push(t);
  }
  return parts.join(" ").toLowerCase();
}
"""))


def _scrub_negated_th(text: str) -> str:
    """Remove negated claims like 'not the Castilian th' or 'unlike the Castilian th' before checking distinción."""
    return re.sub(
        r"\b(?:not|no|never|without|unlike|avoid|skip|drop|rather\s+than|instead\s+of)\s+"
        r"(?:(?:the|a|an|like|as|pronounced|castilian|spain|soft|english)\s+){0,5}"
        r"(?:th|theta|θ|distinci\w*)\b",
        "",
        text,
        flags=re.I,
    )


def _scrub_negated_seseo(text: str) -> str:
    """Remove negated references like 'not seseo' or 'never use seseo' before checking for primary seseo."""
    return re.sub(
        r"\b(?:not|no|never|without|unlike|avoid|skip|drop|rather\s+than|instead\s+of)\s+"
        r"(?:(?:the|a|an|using|use|called|teach(?:ing)?)\s+){0,4}"
        r"seseo\b",
        "",
        text,
        flags=re.I,
    )


@test("T2-F05-02", 2, ("F5",), "Castilian distinción (z/ce/ci as soft th) and yeísmo (ll as y)")
def t2_f05_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_SOUND)

    distincion_re = re.compile(r"\bth\b|theta|θ|distinci|think|lisped", re.I)
    yeismo_re = re.compile(
        r"(?:like|as)\s+(?:an?\s+|the\s+|english\s+)?['\"“”]?y['\"“”]?(?:\b|\s|$)|"
        r"\by['\"“”]?\s+sound\b|\bsounds?\s+like\s+['\"“”]?y|\byes\b|\byellow\b|yeísmo",
        re.I,
    )
    latam_note_re = re.compile(
        r"\b(?:in\s+)?(?:latin\s+america|latam|mexico|colombia|argentina|peru|chile|"
        r"caribbean|central\s+america|south\s+america|most\s+of\s+latin\s+america)\b[^.!;\n)]*",
        re.I,
    )
    negated_same_as_s_re = re.compile(
        r"\b(?:not|never|rather\s+than|instead\s+of|unlike)\s+(?:the\s+|a\s+)?same\s+as\s+['\"“”]?s\b",
        re.I,
    )

    # Check z card teaches Castilian distinción (soft th / /θ/), scoped to active panel and negation-scrubbed.
    z_btn = page.locator("main button, main [role='tab']").filter(has_text=re.compile(r"^\s*z\b|zumo|zapato", re.I)).first
    expect(z_btn).to_be_visible()
    z_btn.click()
    z_panel = _active_phonics_panel_text(page)
    z_clean = _scrub_negated_th(z_panel)
    assert distincion_re.search(z_clean), (
        f"Spain Spanish override requires Castilian distinción ('th') in z card panel: {z_panel[:400]!r}"
    )
    z_no_latam = _scrub_negated_seseo(latam_note_re.sub("", z_clean))
    assert not re.search(r"\bseseo\b", z_no_latam, re.I), (
        f"z card must not teach seseo as primary Castilian sound: {z_panel[:400]!r}"
    )

    # Check c (ce/ci) card independently teaches Castilian distinción (NOT satisfied by z card!).
    c_btn = page.locator("main button, main [role='tab']").filter(has_text=re.compile(r"^\s*c\b|ce/ci|cielo|cerveza", re.I)).first
    expect(c_btn).to_be_visible()
    c_btn.click()
    c_panel = _active_phonics_panel_text(page)
    c_clean = _scrub_negated_th(c_panel)
    assert distincion_re.search(c_clean), (
        f"Spain Spanish override requires Castilian distinción ('th') in ce/ci card panel: {c_panel[:400]!r}"
    )
    c_no_latam_note = _scrub_negated_seseo(latam_note_re.sub("", c_clean))
    assert not re.search(r"\bseseo\b", c_no_latam_note, re.I), (
        f"ce/ci card must not teach seseo as primary Castilian sound: {c_panel[:400]!r}"
    )
    c_no_neg_same_s = negated_same_as_s_re.sub("", c_no_latam_note)
    assert not re.search(r"\bsame\s+as\s+['\"“”]?s\b", c_no_neg_same_s), (
        f"ce/ci card must not teach seseo ('same as s') as primary Castilian sound: {c_panel[:400]!r}"
    )

    # Check ll card teaches yeísmo (English y sound, NOT matching Spanish conjunction 'y' = "and"!).
    ll_btn = page.locator("main button, main [role='tab']").filter(has_text=re.compile(r"^\s*ll\b|lluvia|calle", re.I)).first
    expect(ll_btn).to_be_visible()
    ll_btn.click()
    ll_panel = _active_phonics_panel_text(page)
    assert yeismo_re.search(ll_panel), (
        f"Expected yeísmo (English 'y' sound) explanation inside ll card panel: {ll_panel[:400]!r}"
    )


@test("T2-F05-03", 2, ("F5",), "g/gü card preserves NFC diaeresis ü in pingüino")
def t2_f05_03(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_SOUND)

    g_btn = page.locator("main button, main [role='tab']").filter(has_text=re.compile(r"gü|g/gü|pingüino|^\s*g\b", re.I)).first
    expect(g_btn).to_be_visible()
    g_btn.click()

    es_texts = extract_lang_es_texts(page)
    combined = " ".join(es_texts)
    assert "pingüino" in combined.lower(), f"Expected 'pingüino' with U+00FC in g/gü card, saw {es_texts}"
    for txt in es_texts:
        assert is_nfc(txt), f"Decomposed diacritic found in {txt!r}"


@test("T2-F05-04", 2, ("F5",), "Rapidly switching between phonics cards causes no errors or stale UI")
def t2_f05_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_SOUND)

    buttons = page.locator("main [role='tab'], main button[data-card-id]")
    if buttons.count() < 5:
        buttons = page.locator("main button").filter(has_not_text=RE_PLAY)
    count = min(buttons.count(), 14)
    assert count >= 10, f"Expected phonics selector buttons, saw {count}"
    last_label = ""
    for i in range(count):
        last_label = (buttons.nth(i).inner_text() or "").strip().lower()
        buttons.nth(i).click(delay=0)
    expect(page.locator("main")).to_be_visible()
    panel_txt = _active_phonics_panel_text(page)
    last_tok = last_label.split()[0] if last_label else ""
    if last_tok:
        assert last_tok in panel_txt or buttons.nth(count - 1).get_attribute("aria-selected") == "true" or buttons.nth(count - 1).get_attribute("aria-pressed") == "true", (
            f"Active phonics card did not match last clicked button {last_label!r}: panel={panel_txt[:200]!r}"
        )


@test("T2-F05-05", 2, ("F5", "F11"), "Playing phonics via #/sound never corrupts C1-C6 or A1-A6 unit totals")
def t2_f05_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_SOUND)

    btns = page.locator("main button[data-card-id], main [role='tab']")
    if btns.count() < 5:
        btns = page.locator("main button").filter(has_not_text=RE_PLAY)
    for i in range(min(5, btns.count())):
        btns.nth(i).click()
        play = page.get_by_role("button", name=RE_PLAY)
        if play.count() > 0 and play.first.is_visible():
            play.first.click()

    for route in (ROUTE_CHILD, ROUTE_ADULT):
        goto_route(page, env.base_url, route)
        body = get_visible_body_text(page)
        assert "NaN" not in body
        for m in RE_PROGRESS_FRACTION.finditer(body):
            num, den = int(m.group(1)), int(m.group(2))
            assert 0 <= num <= den, f"Corrupted progress fraction {num}/{den} on {route}"
