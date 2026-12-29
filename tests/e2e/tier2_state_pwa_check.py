"""Tier 2 (boundary & corner-case) E2E tests for F11-F16."""

from __future__ import annotations

import base64
import re

from playwright.sync_api import expect

from tests.e2e.helpers import (
    TestEnv,
    VIEWPORT_DESKTOP,
    VIEWPORT_LANDSCAPE,
    VIEWPORT_MOBILE,
    VIEWPORT_NARROW,
    assert_all_visible_images_and_svgs_valid,
    assert_no_horizontal_overflow,
    assert_wcag_contrast,
    clear_speech_log,
    encode_latte1,
    ensure_playback_triggered,
    extract_lang_es_texts,
    get_speech_log,
    get_storage_json,
    get_visible_body_text,
    goto_offline,
    goto_route,
    inject_corrupt_body,
    inject_json,
    inject_status,
    install_audio_context_spy,
    install_media_recorder_spy,
    install_missing_speech,
    install_speech_spy,
    install_throwing_storage,
    reload_offline,
    scan_static_leading_slashes,
    set_storage_json,
    url_for,
    wait_for_sw_ready_and_controlled,
)
from tests.e2e.registry import test
from tests.e2e.selectors import (
    CHECK_LINK_CSS,
    PAGE_CHECK,
    RE_BACK_APP,
    RE_CHECK_LINK,
    RE_ECHO,
    RE_HOLD_GATE,
    RE_NEXT,
    RE_PLAY,
    RE_RESET,
    RE_RESTORE,
    ROUTE_ADULT,
    ROUTE_CHILD,
    ROUTE_LANDING,
    STORAGE_KEYS,
)
from tests.e2e.tier1_state_pwa_check import _export_backup_code, _find_clip_rows, _restore_backup_code


# ---------------------------------------------------------------------------
# F11 — Persistence & LATTE1. boundary cases
# ---------------------------------------------------------------------------

@test("T2-F11-01", 2, ("F11",), "Corrupt JSON in sl1-child, sl1-adult, and sl1-prefs recovers silently")
def t2_f11_01(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)
    page.evaluate(
        """([kc, ka, kp]) => {
          localStorage.setItem(kc, '{broken');
          localStorage.setItem(ka, 'null');
          localStorage.setItem(kp, '42');
        }""",
        [STORAGE_KEYS["child"], STORAGE_KEYS["adult"], STORAGE_KEYS["prefs"]],
    )
    for route in (ROUTE_LANDING, ROUTE_CHILD, ROUTE_ADULT, PAGE_CHECK):
        goto_route(page, env.base_url, route)
        expect(page.locator("body")).to_be_visible()
        assert len(get_visible_body_text(page).strip()) > 10


@test("T2-F11-02", 2, ("F11",), "Poisoned storage fields (NaN, negative visit, box 999, unknown IDs) sanitized")
def t2_f11_02(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)
    page.evaluate(
        """k => localStorage.setItem(k, JSON.stringify({
          v: 99, track: 'child', visit: -5,
          cards: { FAKE_ID: { box: 999 }, c1_hola: { box: 'abc', wins: null } },
          unitsCompleted: ['bogus', 123]
        }))""",
        STORAGE_KEYS["child"],
    )
    for route in (ROUTE_CHILD, PAGE_CHECK):
        goto_route(page, env.base_url, route)
        body = get_visible_body_text(page)
        assert "NaN" not in body and "999" not in body and "bogus" not in body


@test("T2-F11-03", 2, ("F11",), "In-memory fallback works when localStorage throws SecurityError")
def t2_f11_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_throwing_storage(page)
    install_speech_spy(page)
    goto_route(page, env.base_url, ROUTE_LANDING)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    page.get_by_role("button", name=RE_NEXT).first.click()
    goto_route(page, env.base_url, ROUTE_ADULT)
    expect(page.locator("main")).to_be_visible()


@test("T2-F11-04", 2, ("F11", "F12"), "Invalid LATTE1. restore codes rejected without wiping existing progress")
def t2_f11_04(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    before = get_storage_json(page, STORAGE_KEYS["child"])

    goto_route(page, env.base_url, PAGE_CHECK)
    baseline_lines = {ln.strip() for ln in get_visible_body_text(page).splitlines() if ln.strip()}
    _alert_js = """
() => Array.from(document.querySelectorAll('[role="alert"], [aria-live="polite"], [aria-live="assertive"], [role="status"]'))
  .map(el => (el.textContent || "").trim())
  .filter(Boolean)
"""
    baseline_alerts = set(page.evaluate(_alert_js))
    reject_re = re.compile(
        r"\b(?:invalid|corrupt|couldn'?t|unable|error|not\s+valid|malformed|try\s+again|bad\s+code|unrecogni[sz]ed|can'?t\s+read|wrong\s+format)\b",
        re.I,
    )
    negated_err_re = re.compile(r"\b(?:no|zero|0|without)\s+errors?\b", re.I)
    bad_codes = [
        "",
        "PANDA1.abc",
        "LATTE1.!!!notbase64",
        "LATTE1." + base64.b64encode(b"{bad").decode("ascii"),
    ]
    field = page.locator("textarea[placeholder*='LATTE' i], input[placeholder*='LATTE' i], textarea").last
    btn = page.get_by_role("button", name=RE_RESTORE).first
    expect(field).to_be_visible()
    expect(btn).to_be_visible()
    for code in bad_codes:
        field.fill(code)
        if code == "" and btn.is_disabled():
            # Validly disabled Restore button on empty input.
            assert btn.is_disabled()
        else:
            expect(btn).to_be_enabled()
            btn.click()
            new_alerts = [a for a in page.evaluate(_alert_js) if a not in baseline_alerts]
            new_lines = [
                ln.strip()
                for ln in get_visible_body_text(page).splitlines()
                if ln.strip() and ln.strip() not in baseline_lines
            ]
            notice = " | ".join(new_alerts) + "\n" + "\n".join(new_lines)
            scrubbed_notice = negated_err_re.sub("", notice)
            assert reject_re.search(scrubbed_notice), (
                f"Expected newly displayed plain-English rejection notice for {code!r}, got {notice.strip()[:250]!r}"
            )
        after = get_storage_json(page, STORAGE_KEYS["child"])
        assert after["cards"] == before["cards"], f"Invalid code {code!r} wiped/altered sl1-child!"


@test("T2-F11-05", 2, ("F11", "F12"), "Truncated valid LATTE1. code and wrong schema payload rejected safely")
def t2_f11_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)
    before = get_storage_json(page, STORAGE_KEYS["adult"])

    goto_route(page, env.base_url, PAGE_CHECK)
    _alert_js = """
() => Array.from(document.querySelectorAll('[role="alert"], [aria-live="polite"], [aria-live="assertive"], [role="status"]'))
  .map(el => (el.textContent || "").trim())
  .filter(Boolean)
"""
    reject_re = re.compile(
        r"\b(?:invalid|corrupt|couldn'?t|unable|error|not\s+valid|malformed|try\s+again|bad\s+code|unrecogni[sz]ed|can'?t\s+read|wrong\s+format)\b",
        re.I,
    )
    negated_err_re = re.compile(r"\b(?:no|zero|0|without)\s+errors?\b", re.I)
    good = _export_backup_code(page)
    baseline_lines = {ln.strip() for ln in get_visible_body_text(page).splitlines() if ln.strip()}
    baseline_alerts = set(page.evaluate(_alert_js))
    truncated = good[:-10]
    wrong_schema = "LATTE1." + base64.b64encode(b'{"foo":"bar"}').decode("ascii")

    for bad in (truncated, wrong_schema):
        _restore_backup_code(page, bad)
        new_alerts = [a for a in page.evaluate(_alert_js) if a not in baseline_alerts]
        new_lines = [
            ln.strip()
            for ln in get_visible_body_text(page).splitlines()
            if ln.strip() and ln.strip() not in baseline_lines
        ]
        notice = " | ".join(new_alerts) + "\n" + "\n".join(new_lines)
        scrubbed_notice = negated_err_re.sub("", notice)
        assert reject_re.search(scrubbed_notice), (
            f"Expected newly displayed plain-English error notice for rejected payload {bad[:24]!r}, got {notice.strip()[:250]!r}"
        )
        after = get_storage_json(page, STORAGE_KEYS["adult"])
        assert after["cards"] == before["cards"], f"Rejected payload {bad[:24]!r} altered sl1-adult"


@test("T2-F11-06", 2, ("F11", "F12"), "XSS payload inside LATTE1. backup code cannot execute script")
def t2_f11_06(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, PAGE_CHECK)
    evil = encode_latte1(
        child={"v": 1, "track": "child", "visit": 0, "cards": {"<img src=x onerror='window.__xss=1'>": {"box": 1}}, "unitsCompleted": [], "updatedAt": 0},
        adult={"v": 1, "track": "adult", "visit": 0, "cards": {}, "unitsCompleted": [], "updatedAt": 0},
        prefs={"v": 1, "lastDoor": "<script>window.__xss=2</script>", "chimes": True},
    )
    _restore_backup_code(page, evil)
    goto_route(page, env.base_url, ROUTE_CHILD)
    goto_route(page, env.base_url, ROUTE_ADULT)
    assert page.evaluate("() => window.__xss") is None, "XSS payload executed from LATTE1. import!"


# ---------------------------------------------------------------------------
# F12 — check.html boundary cases
# ---------------------------------------------------------------------------

@test("T2-F12-01", 2, ("F12",), "Releasing hold-1.2s gate after 400ms does NOT open check.html")
def t2_f12_01(env: TestEnv) -> None:
    _, page = env.open_page()
    page.clock.install()
    goto_route(page, env.base_url, ROUTE_LANDING)

    hold_btn = page.locator(
        "[data-hold], button[aria-label*='hold' i], a[aria-label*='hold' i], "
        "[role='button'][aria-label*='hold' i], [title*='hold' i]"
    ).or_(
        page.locator("header button, header a, header [role='button']").filter(has_text=RE_HOLD_GATE)
    )
    assert hold_btn.count() >= 1, (
        "Expected explicit hold-1.2s gate control (data-hold / hold label) distinct from plain click link"
    )
    target = hold_btn.first
    box = target.bounding_box()
    assert box is not None
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.clock.run_for(400)
    page.mouse.up()
    page.clock.run_for(1500)
    assert "check.html" not in page.url, f"Short 400ms press prematurely opened {page.url!r}"


@test("T2-F12-02", 2, ("F12", "F11"), "Double-tap Children Reset requires 2 taps and leaves Adult intact")
def t2_f12_02(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)
    adult_before = get_storage_json(page, STORAGE_KEYS["adult"])
    child_before = get_storage_json(page, STORAGE_KEYS["child"])

    goto_route(page, env.base_url, PAGE_CHECK)
    child_reset = page.locator("button").filter(has_text=RE_RESET).filter(has_text=re.compile(r"child", re.I)).first
    expect(child_reset).to_be_visible()

    child_reset.click()
    assert get_storage_json(page, STORAGE_KEYS["child"])["cards"] == child_before["cards"], (
        "Single tap MUST NOT wipe sl1-child"
    )

    child_reset.click()
    child_after = get_storage_json(page, STORAGE_KEYS["child"])
    assert not child_after or not child_after.get("cards"), "Second tap should reset sl1-child"
    assert get_storage_json(page, STORAGE_KEYS["adult"])["cards"] == adult_before["cards"], (
        "Resetting Child must leave Adult intact"
    )


@test("T2-F12-03", 2, ("F12", "F11"), "Double-tap Adult Reset wipes ONLY Adult door")
def t2_f12_03(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    ensure_playback_triggered(page)
    goto_route(page, env.base_url, "#/adult/a1/discover")
    ensure_playback_triggered(page)
    child_before = get_storage_json(page, STORAGE_KEYS["child"])

    goto_route(page, env.base_url, PAGE_CHECK)
    adult_reset = page.locator("button").filter(has_text=RE_RESET).filter(has_text=re.compile(r"adult", re.I)).first
    expect(adult_reset).to_be_visible()
    adult_reset.click()
    adult_reset.click()

    adult_after = get_storage_json(page, STORAGE_KEYS["adult"])
    assert not adult_after or not adult_after.get("cards"), "Adult reset should wipe sl1-adult"
    assert get_storage_json(page, STORAGE_KEYS["child"])["cards"] == child_before["cards"]


@test("T2-F12-04", 2, ("F12", "F16"), "check.html cold URL navigation and back link stay inside subpath")
def t2_f12_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, PAGE_CHECK)
    expect(page.locator("h1, h2").first).to_be_visible()

    back = page.locator("a[href*='index.html'], a[href='./'], a[href^='#']:not(.skip-link)").or_(
        page.get_by_role("link", name=RE_BACK_APP)
    ).first
    expect(back).to_be_visible()
    back.click()
    assert page.url.startswith(env.base_url), f"Back link escaped subpath {env.base_url}: {page.url}"
    assert not env.tracker.blocked_leaks(), f"Subpath leaks on check.html: {env.tracker.blocked_leaks()}"


@test("T2-F12-05", 2, ("F12",), "Backup and AI prompt fields allow text selection (not user-select: none)")
def t2_f12_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, PAGE_CHECK)

    blocked = page.evaluate("""
() => {
  const bad = [];
  for (const el of document.querySelectorAll("textarea, pre, code, input[type='text'], input:not([type])")) {
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden") continue;
    const us = (st.userSelect || "").toLowerCase();
    const wus = (st.webkitUserSelect || "").toLowerCase();
    if (us === "none" || wus === "none") {
      bad.push(el.tagName + ":" + (el.value || el.innerText || "").slice(0, 30));
    }
  }
  return bad;
}
""")
    assert not blocked, f"Copyable fields blocked by user-select: none: {blocked}"


@test("T2-F12-06", 2, ("F12", "F13"), "QA audio source badge switches to mp3 when clip listed in manifest")
def t2_f12_06(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    inject_json(ctx, "**/audio/manifest.json", {"version": 1, "locale": "es-ES", "clips": {}})
    goto_route(page, env.base_url, PAGE_CHECK)
    rows_before = _find_clip_rows(page)
    expect(rows_before.first).to_be_visible()
    page.wait_for_function("() => document.querySelectorAll('[data-clip-id], tr, li').length >= 2")

    def _count_badges(pg) -> tuple[int, int, list[str]]:
        info = pg.evaluate("""
() => {
  let rows = Array.from(document.querySelectorAll("[data-clip-id]"));
  if (rows.length < 2) {
    rows = Array.from(document.querySelectorAll("tr, li, [role='row']")).filter(
      el => el.querySelector("button")
    );
  }
  let mp3 = 0;
  let browser = 0;
  const ids = [];
  for (const r of rows) {
    const id = r.getAttribute("data-clip-id") || "";
    if (id) ids.push(id);
    const txt = (r.innerText || "").toLowerCase();
    if (/\\b(mp3|elevenlabs)\\b/.test(txt)) mp3 += 1;
    else if (/\\b(browser|speech|voice)\\b/.test(txt)) browser += 1;
  }
  return { mp3, browser, ids };
}
""")
        return int(info["mp3"]), int(info["browser"]), list(info["ids"])

    mp3_before, browser_before, live_ids = _count_badges(page)
    assert browser_before >= 2, f"Expected >=2 browser-voice clip rows with empty manifest, got {browser_before}"
    assert mp3_before == 0, f"Expected 0 mp3-badged rows with empty manifest, got {mp3_before}"

    mocked_clips = {
        "a1_cafe_con_leche": {"text": "un café con leche", "audioUrl": "audio/mock.mp3"},
        "c1_hola": {"text": "¡Hola!", "audioUrl": "audio/mock.mp3"},
    }
    if live_ids:
        mocked_clips[live_ids[0]] = {"text": "hola", "audioUrl": "audio/mock.mp3"}

    ctx.unroute("**/audio/manifest.json")
    inject_json(ctx, "**/audio/manifest.json", {"version": 1, "locale": "es-ES", "clips": mocked_clips})
    with page.expect_response(lambda r: "audio/manifest.json" in r.url and r.status == 200):
        page.reload(wait_until="load")
    page.wait_for_function(
        """() => {
          const rows = document.querySelectorAll("[data-clip-id], tr, li, [role='row']");
          return Array.from(rows).some(r => /\\b(mp3|elevenlabs)\\b/i.test(r.innerText || ""));
        }"""
    )

    mp3_after, browser_after, _ = _count_badges(page)
    assert mp3_after >= 1 and mp3_after > mp3_before, (
        f"Expected per-row mp3/elevenlabs badge delta > 0 after mocking manifest (before={mp3_before}, after={mp3_after})"
    )
    assert browser_after >= 1, (
        f"Expected unlisted clip rows to stay browser/speech voice (after={browser_after})"
    )


# ---------------------------------------------------------------------------
# F13 — Audio Fallback & SFX boundary cases
# ---------------------------------------------------------------------------

@test("T2-F13-01", 2, ("F13",), "Completely absent window.speechSynthesis never deadlocks or crashes")
def t2_f13_01(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    install_missing_speech(page)
    inject_json(ctx, "**/audio/manifest.json", {"version": 1, "clips": {}})

    goto_route(page, env.base_url, "#/child/c1/discover")
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.get_by_role("button", name=RE_NEXT).first.click()
    goto_route(page, env.base_url, "#/child/c1/listen")
    expect(page.locator("main button").first).to_be_visible()


@test("T2-F13-02", 2, ("F13",), "Hung speechSynthesis utterance releases cleanly via timeout guard")
def t2_f13_02(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    page.clock.install()
    install_speech_spy(page, hang_utterances=True)
    inject_json(ctx, "**/audio/manifest.json", {"version": 1, "clips": {}})

    goto_route(page, env.base_url, "#/adult/a1/discover")
    play_btn = page.get_by_role("button", name=RE_PLAY).first
    play_btn.click()
    page.clock.run_for(50)
    log_before = get_speech_log(page)
    assert len(log_before) >= 1, "Expected hung speech utterance to be issued"
    busy_before = page.evaluate("""
() => {
  return Boolean(document.querySelector("[aria-busy='true'], [data-playing='true'], .is-playing, .playing"));
}
""")
    page.clock.fast_forward(9000)

    cancels = int(page.evaluate("() => window.__speechCancels ? window.__speechCancels() : 0"))
    log_after = get_speech_log(page)
    busy_after = page.evaluate("""
() => {
  return Boolean(document.querySelector("[aria-busy='true'], [data-playing='true'], .is-playing, .playing"));
}
""")
    cleared_busy = busy_before and not busy_after
    canceled_hung = cancels >= 1 or bool(log_after and log_after[0].get("canceled"))
    assert canceled_hung or cleared_busy, (
        f"Hung speech was never cancelled or cleared by timeout guard after 9000ms "
        f"(cancels={cancels}, busy_before={busy_before}, busy_after={busy_after})"
    )
    expect(page.get_by_role("button", name=RE_NEXT).first).to_be_enabled()
    page.get_by_role("button", name=RE_NEXT).first.click()


@test("T2-F13-03", 2, ("F13",), "Invalid JSON in audio/manifest.json handled gracefully")
def t2_f13_03(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    install_speech_spy(page, voices=[{"name": "Spain ES", "lang": "es-ES"}])
    inject_corrupt_body(ctx, "**/audio/manifest.json", "{not-json")

    goto_route(page, env.base_url, "#/adult/a1/discover")
    clear_speech_log(page)
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")


@test("T2-F13-04", 2, ("F13",), "AudioContext.resume throwing NotAllowedError never breaks taps")
def t2_f13_04(env: TestEnv) -> None:
    _, page = env.open_page()
    install_audio_context_spy(page, reject_resume=True)
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/listen")
    play_btn = page.get_by_role("button", name=RE_PLAY).first
    expect(play_btn).to_be_visible()
    play_btn.click()
    page.wait_for_function(
        "() => Boolean((window.__audioSpy && window.__audioSpy.errors && window.__audioSpy.errors.includes('NotAllowedError')) || (window.__speechLog || []).length >= 1)"
    )
    errors = page.evaluate("() => (window.__audioSpy && window.__audioSpy.errors) || []")
    assert "NotAllowedError" in errors, f"Expected AudioContext.resume() NotAllowedError to be exercised, got {errors}"
    expect(page.locator("main")).to_be_visible()


@test("T2-F13-05", 2, ("F13", "F4"), "visibilitychange (hidden->visible) stops active recording and recovers")
def t2_f13_05(env: TestEnv) -> None:
    _, page = env.open_page()
    install_media_recorder_spy(page, mode="ok")
    install_speech_spy(page)
    goto_route(page, env.base_url, "#/child/c1/discover")

    rec_btn = page.get_by_role("button", name=RE_ECHO).first
    expect(rec_btn).to_be_visible()
    rec_btn.click()

    page.evaluate("""
() => {
  Object.defineProperty(document, 'hidden', { value: true, configurable: true });
  document.dispatchEvent(new Event('visibilitychange'));
  Object.defineProperty(document, 'hidden', { value: false, configurable: true });
  document.dispatchEvent(new Event('visibilitychange'));
}
""")
    mic = page.evaluate("() => window.__micSpy")
    assert mic["stopped"] >= 1, f"Expected MediaRecorder.stop() on hidden visibilitychange: {mic}"
    clear_speech_log(page)
    page.get_by_role("button", name=RE_PLAY).first.click()
    page.wait_for_function("() => (window.__speechLog || []).length >= 1")


# ---------------------------------------------------------------------------
# F14 — Responsive Layout boundary cases
# ---------------------------------------------------------------------------

@test("T2-F14-01", 2, ("F14",), "Landscape mobile 844x390 reflows without horizontal overflow")
def t2_f14_01(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_LANDSCAPE, has_touch=True, is_mobile=True)
    for route in (ROUTE_LANDING, "#/adult/a1/discover", "#/child/c1/listen"):
        goto_route(page, env.base_url, route)
        assert_no_horizontal_overflow(page, label=f"landscape {route}")


@test("T2-F14-02", 2, ("F14",), "Narrow phone 320x568 has zero overflow or overlapping header buttons")
def t2_f14_02(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_NARROW, has_touch=True, is_mobile=True)
    for route in (ROUTE_LANDING, ROUTE_CHILD, ROUTE_ADULT, "#/adult/a1/discover", "#/adult/a1/build"):
        goto_route(page, env.base_url, route)
        assert_no_horizontal_overflow(page, label=f"narrow {route}")
        overlaps = page.evaluate("""
() => {
  const btns = Array.from(document.querySelectorAll("header button, header a"))
    .filter(el => {
      const st = getComputedStyle(el);
      if (st.display === "none" || st.visibility === "hidden") return false;
      const r = el.getBoundingClientRect();
      return r.width > 2 && r.height > 2;
    })
    .map(el => ({ r: el.getBoundingClientRect(), t: (el.innerText || el.getAttribute("aria-label") || "").trim() }));
  const hits = [];
  for (let i = 0; i < btns.length; i++) {
    for (let j = i + 1; j < btns.length; j++) {
      const a = btns[i].r, b = btns[j].r;
      const ix = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
      const iy = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
      if (ix * iy > 4) hits.push([btns[i].t, btns[j].t]);
    }
  }
  return hits;
}
""")
        assert not overlaps, f"Header buttons overlap on 320x568 {route}: {overlaps}"


@test("T2-F14-03", 2, ("F14",), "Viewport meta uses width=device-width and never locks zoom")
def t2_f14_03(env: TestEnv) -> None:
    _, page = env.open_page()
    for route in (ROUTE_LANDING, PAGE_CHECK):
        goto_route(page, env.base_url, route)
        content = page.locator("meta[name='viewport']").get_attribute("content") or ""
        assert "width=device-width" in content, f"Missing width=device-width on {route}: {content!r}"
        assert "user-scalable=no" not in content.lower(), f"Zoom disabled on {route}: {content!r}"
        assert "maximum-scale=1" not in content.lower(), f"Zoom locked on {route}: {content!r}"


@test("T2-F14-04", 2, ("F14",), "Dynamic viewport resize mid-game keeps state and layout intact")
def t2_f14_04(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_DESKTOP)
    goto_route(page, env.base_url, "#/adult/a1/match")
    first_tile = page.locator("main button[data-tile], main button[data-match-id], main button").first
    tile_label = first_tile.inner_text().strip()
    first_tile.click()
    state_before = first_tile.evaluate("el => ({ cls: el.className, pressed: el.getAttribute('aria-pressed'), disabled: el.disabled })")

    page.set_viewport_size(VIEWPORT_MOBILE)
    assert_no_horizontal_overflow(page, label="resized mobile match")
    state_mobile = first_tile.evaluate("el => ({ cls: el.className, pressed: el.getAttribute('aria-pressed'), disabled: el.disabled })")
    assert state_mobile == state_before and first_tile.inner_text().strip() == tile_label, (
        f"Match tile selection state lost on mobile resize: before={state_before}, after={state_mobile}"
    )

    page.set_viewport_size(VIEWPORT_DESKTOP)
    assert_no_horizontal_overflow(page, label="resized desktop match")
    state_after = first_tile.evaluate("el => ({ cls: el.className, pressed: el.getAttribute('aria-pressed'), disabled: el.disabled })")
    assert state_after == state_before, f"Match tile selection state lost on desktop resize: {state_before} vs {state_after}"


@test("T2-F14-05", 2, ("F14",), "Long Spanish phrases wrap cleanly on 390x844 without clipping")
def t2_f14_05(env: TestEnv) -> None:
    _, page = env.open_page(viewport=VIEWPORT_MOBILE, has_touch=True, is_mobile=True)
    for route in ("#/adult/a3/discover", "#/adult/a5/discover", "#/adult/a1/build"):
        goto_route(page, env.base_url, route)
        assert_no_horizontal_overflow(page, label=f"long-phrase {route}")
        clipped = page.evaluate("""
() => {
  const bad = [];
  for (const el of document.querySelectorAll("main button, main [lang^='es']")) {
    const st = getComputedStyle(el);
    if (st.display === "none" || st.visibility === "hidden") continue;
    if (st.overflowX === "hidden" && el.scrollWidth > el.clientWidth + 2) {
      bad.push((el.innerText || "").slice(0, 40));
    }
  }
  return bad;
}
""")
        assert not clipped, f"Clipped Spanish text on {route}: {clipped}"


# ---------------------------------------------------------------------------
# F15 — Accessibility boundary cases
# ---------------------------------------------------------------------------

@test("T2-F15-01", 2, ("F15",), "prefers-reduced-motion: reduce collapses transitions and animations")
def t2_f15_01(env: TestEnv) -> None:
    _, page = env.open_page(reduced_motion="reduce")
    for route in (ROUTE_LANDING, ROUTE_CHILD, "#/adult/a1/discover", "#/adult/a1/listen"):
        goto_route(page, env.base_url, route)
        long_anim = page.evaluate("""
() => {
  const bad = [];
  for (const el of document.querySelectorAll("button, a, section, article, main > *")) {
    const st = getComputedStyle(el);
    const td = parseFloat(st.transitionDuration || "0");
    const ad = parseFloat(st.animationDuration || "0");
    if (td > 0.05 || (ad > 0.05 && st.animationName !== "none")) {
      bad.push({ tag: el.tagName.toLowerCase(), td, ad, name: st.animationName });
    }
  }
  return bad;
}
""")
        assert not long_anim, f"Animations not reduced under prefers-reduced-motion on {route}: {long_anim[:5]}"


@test("T2-F15-02", 2, ("F15", "F12"), "Keyboard shortcuts ignored while typing inside check.html inputs")
def t2_f15_02(env: TestEnv) -> None:
    _, page = env.open_page()
    install_speech_spy(page)
    goto_route(page, env.base_url, PAGE_CHECK)
    field = page.locator("textarea, input[type='text']").last
    expect(field).to_be_visible()
    clear_speech_log(page)
    field.click()
    field.type("s1 ")
    page.keyboard.press("ArrowLeft")
    assert "s1 " in field.input_value()
    assert len(get_speech_log(page)) == 0, "Shortcuts must not fire while typing in input"


@test("T2-F15-03", 2, ("F15",), "Landmark semantics (<main> and single visible <h1>) on key views")
def t2_f15_03(env: TestEnv) -> None:
    _, page = env.open_page()
    for route in (ROUTE_LANDING, ROUTE_ADULT, PAGE_CHECK):
        goto_route(page, env.base_url, route)
        assert page.locator("main").count() >= 1, f"Missing <main> landmark on {route}"
        visible_h1 = page.evaluate("""
() => Array.from(document.querySelectorAll("h1")).filter(el => {
  const st = getComputedStyle(el);
  return st.display !== "none" && st.visibility !== "hidden" && el.getBoundingClientRect().height > 0;
}).length
""")
        assert visible_h1 == 1, f"Expected exactly 1 visible <h1> on {route}, got {visible_h1}"


@test("T2-F15-04", 2, ("F15",), "WCAG AA contrast (>= 4.5:1) on primary espresso-on-crema text")
def t2_f15_04(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)
    assert_wcag_contrast(page.locator("h1").first, min_ratio=4.5, label="landing h1")
    para = page.locator("main p").first
    if para.count() > 0 and para.is_visible():
        assert_wcag_contrast(para, min_ratio=4.5, label="landing body text")


@test("T2-F15-05", 2, ("F15", "F12"), "Keyboard-only flow reaches check.html and returns cleanly")
def t2_f15_05(env: TestEnv) -> None:
    _, page = env.open_page()
    goto_route(page, env.base_url, ROUTE_LANDING)

    direct = page.locator(CHECK_LINK_CSS)
    if direct.count() > 0:
        direct.first.focus()
    else:
        page.get_by_role("link", name=RE_CHECK_LINK).first.focus()
    page.keyboard.press("Enter")
    expect(page).to_have_url(re.compile(r"check\.html"))

    back = page.locator("a[href*='index.html'], a[href='./']").or_(
        page.get_by_role("link", name=RE_BACK_APP)
    ).first
    back.focus()
    page.keyboard.press("Enter")
    expect(page).to_have_url(re.compile(r"(index\.html|/#?/?$|/spanish-latte/?$)"))


# ---------------------------------------------------------------------------
# F16 — PWA, Offline SW & Subpath boundary cases
# ---------------------------------------------------------------------------

@test("T2-F16-01", 2, ("F16",), "Zero leading-slash internal asset paths in HTML, CSS, JS, SW, and manifests")
def t2_f16_01(env: TestEnv) -> None:
    _, page = env.open_page()
    issues = scan_static_leading_slashes(page, env.base_url)
    assert not issues, f"Leading-slash internal asset paths detected: {issues}"


@test("T2-F16-02", 2, ("F16",), "Subpath without trailing slash redirects cleanly to trailing slash", needs_subpath="/spanish-latte/")
def t2_f16_02(env: TestEnv) -> None:
    _, page = env.open_page(service_workers="allow")
    if env.subpath == "/":
        info = wait_for_sw_ready_and_controlled(page, env.base_url)
        assert info["scope"].startswith(env.base_url), f"SW scope {info['scope']!r} mismatch {env.base_url!r}"
        return

    no_slash = env.base_url.rstrip("/")
    page.goto(no_slash, wait_until="load")
    assert page.url.startswith(env.base_url), f"Expected redirect {no_slash} -> {env.base_url}, got {page.url}"
    assert not env.tracker.blocked_leaks(), f"Leaks after redirect: {env.tracker.blocked_leaks()}"


@test("T2-F16-03", 2, ("F16", "F9"), "Offline direct navigation to deep hash route #/adult/a1/dialogue works")
def t2_f16_03(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="allow")
    wait_for_sw_ready_and_controlled(page, env.base_url)

    ctx.set_offline(True)
    _, cold_page = env.open_page(context=ctx)
    goto_offline(cold_page, url_for(env.base_url, "#/adult/a1/dialogue"))
    assert re.search(r"latte|caf[eé]|barista", get_visible_body_text(cold_page), re.I)


@test("T2-F16-04", 2, ("F16", "F11"), "Reloading offline preserves newly practiced progress saved offline")
def t2_f16_04(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="allow")
    install_speech_spy(page)
    wait_for_sw_ready_and_controlled(page, env.base_url)

    ctx.set_offline(True)
    goto_route(page, env.base_url, "#/child/c1/discover", wait_until="domcontentloaded")
    ensure_playback_triggered(page)
    page.get_by_role("button", name=RE_NEXT).first.click()
    clear_speech_log(page)
    ensure_playback_triggered(page)

    saved = get_storage_json(page, STORAGE_KEYS["child"])
    assert saved and len(saved.get("cards", {})) >= 2

    reload_offline(page)
    after = get_storage_json(page, STORAGE_KEYS["child"])
    assert after["cards"] == saved["cards"]


@test("T2-F16-05", 2, ("F16",), "Missing pictures/manifest.json (404) falls back to inline SVGs cleanly")
def t2_f16_05(env: TestEnv) -> None:
    ctx, page = env.open_page(service_workers="block")
    inject_status(ctx, "**/pictures/manifest.json", status=404)
    env.tracker.allow_status(404, "pictures/manifest.json")
    env.tracker.allow_console("pictures/manifest.json", resource_only=True)

    goto_route(page, env.base_url, ROUTE_CHILD)
    assert_all_visible_images_and_svgs_valid(page)
    goto_route(page, env.base_url, "#/child/c1/discover")
    assert_all_visible_images_and_svgs_valid(page)
