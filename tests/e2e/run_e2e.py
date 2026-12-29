"""Zero-pytest CLI runner for Spanish Latte opaque-box Playwright E2E tests (Tiers 1-4)."""

from __future__ import annotations

import argparse
import contextlib
import fnmatch
import json
import os
import sys
import time
import traceback
import urllib.parse
from pathlib import Path
from typing import Any

# Allow dual invocation: `python3 tests/e2e/run_e2e.py` and `python3 -m tests.e2e.run_e2e`
if __package__ in (None, ""):
    _script_dir = str(Path(__file__).resolve().parent)
    _repo_root = str(Path(__file__).resolve().parents[2])
    sys.path[:] = [p for p in sys.path if p != _script_dir]
    if _repo_root not in sys.path:
        sys.path.insert(0, _repo_root)

from playwright.sync_api import (
    Error as PlaywrightError,
    TimeoutError as PlaywrightTimeoutError,
    expect,
    sync_playwright,
)

from tests.e2e.helpers import TestEnv
from tests.e2e.registry import (
    FEATURE_NAMES,
    TestCase,
    TestSkipError,
    all_tests,
    normalize_feature,
)
from tests.e2e.server import StaticAppServer, normalize_subpath

# Register all test modules using absolute package paths (prevents double registration)
import tests.e2e.tier1_core_tracks  # noqa: F401,E402
import tests.e2e.tier1_modes_audio  # noqa: F401,E402
import tests.e2e.tier1_state_pwa_check  # noqa: F401,E402
import tests.e2e.tier2_core_tracks  # noqa: F401,E402
import tests.e2e.tier2_modes_audio  # noqa: F401,E402
import tests.e2e.tier2_state_pwa_check  # noqa: F401,E402
import tests.e2e.tier3_pairwise  # noqa: F401,E402
import tests.e2e.tier4_scenarios  # noqa: F401,E402

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[2]


def _parse_positive_int(raw: str) -> int:
    try:
        val = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"Expected positive integer, got {raw!r}") from exc
    if val <= 0:
        raise argparse.ArgumentTypeError(f"Expected positive integer > 0, got {val}")
    return val


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_e2e.py",
        description="Spanish Latte opaque-box Playwright E2E runner (Tiers 1-4).",
    )
    parser.add_argument(
        "--tier",
        choices=("all", "1", "2", "3", "4"),
        default="all",
        help="Run a single tier (1..4) or all tiers (default: all).",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="External HTTP(S) base URL (incompatible with --root).",
    )
    parser.add_argument(
        "--subpath",
        default=None,
        help="Mount subpath such as / or /spanish-latte/ (default: / or --base-url path).",
    )
    parser.add_argument(
        "--list",
        "--dry-run",
        dest="dry_run",
        action="store_true",
        help="List matched tests and counts without launching browser or writing --json-out.",
    )
    parser.add_argument(
        "--feature",
        action="append",
        default=[],
        help="Filter by feature ID F1..F16 (repeatable or comma-separated).",
    )
    parser.add_argument(
        "--test",
        dest="test_pattern",
        default=None,
        help="Filter by test_id or title (substring or fnmatch glob if *, ?, [ present).",
    )
    parser.add_argument(
        "--root",
        default=None,
        help="Webroot override for ephemeral server (incompatible with --base-url).",
    )
    parser.add_argument(
        "--fail-fast",
        action="store_true",
        help="Stop after first FAIL/ERROR/SKIP and mark remaining matched tests NOT_RUN.",
    )
    parser.add_argument(
        "--timeout",
        type=_parse_positive_int,
        default=10000,
        help="Playwright assertion & action timeout in ms (default: 10000).",
    )
    parser.add_argument(
        "--json-out",
        default=None,
        help="Atomically write structured JSON report to this path (skipped on --dry-run).",
    )
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Run Chromium headed instead of headless.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print test start lines, server access logs, and full tracebacks on error.",
    )
    return parser


def _parse_features(raw_list: list[str]) -> set[str]:
    selected: set[str] = set()
    for item in raw_list:
        chunks = item.split(",")
        if not chunks or any(not chunk.strip() for chunk in chunks):
            raise ValueError(
                f"--feature value {item!r} contains an empty feature ID (expected F1..F16)"
            )
        for chunk in chunks:
            selected.add(normalize_feature(chunk.strip()))
    return selected


def _resolve_url_and_subpath(
    base_url: str | None,
    raw_subpath: str | None,
) -> tuple[str | None, str]:
    if base_url is None:
        return None, normalize_subpath(raw_subpath if raw_subpath is not None else "/")

    raw_url = base_url.strip()
    parsed = urllib.parse.urlsplit(raw_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or not parsed.hostname:
        raise ValueError(f"--base-url must be a valid http(s) URL, got {base_url!r}")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"--base-url has an invalid port: {base_url!r}") from exc
    if port is not None and not (1 <= port <= 65535):
        raise ValueError(f"--base-url port out of range: {port}")
    if parsed.query or parsed.fragment or "?" in raw_url or "#" in raw_url:
        raise ValueError(
            f"--base-url must not include query string or fragment, got {base_url!r}"
        )
    origin = f"{parsed.scheme}://{parsed.netloc}"

    if raw_subpath is None:
        existing_path = parsed.path or "/"
        subpath = normalize_subpath(existing_path)
    else:
        subpath = normalize_subpath(raw_subpath)

    return f"{origin}{subpath}", subpath


def _matches_pattern(tc: TestCase, pattern: str) -> bool:
    pat = pattern.strip().lower()
    tid = tc.test_id.lower()
    title = tc.title.lower()
    if any(ch in pat for ch in ("*", "?", "[")):
        return fnmatch.fnmatch(tid, pat) or fnmatch.fnmatch(title, pat)
    return pat in tid or pat in title


def filter_tests(
    cases: list[TestCase],
    *,
    tier: str,
    features: set[str],
    pattern: str | None,
) -> list[TestCase]:
    out: list[TestCase] = []
    for tc in cases:
        if tier != "all" and tc.tier != int(tier):
            continue
        if features and not (features & set(tc.features)):
            continue
        if pattern and not _matches_pattern(tc, pattern):
            continue
        out.append(tc)
    return out


def _print_list(cases: list[TestCase], subpath: str) -> None:
    tier_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    feat_counts = {f"F{i}": 0 for i in range(1, 17)}
    for tc in cases:
        tier_counts[tc.tier] += 1
        for f in tc.features:
            feat_counts[f] += 1
        feats = ",".join(tc.features)
        print(f"{tc.test_id}\tT{tc.tier}\t[{feats}]\t{tc.title}")

    print("")
    print("TIER COUNTS:")
    for t in (1, 2, 3, 4):
        print(f"  Tier {t}: {tier_counts[t]}")
    print("FEATURE COUNTS (membership; T3/T4 span multiple features):")
    for i in range(1, 17):
        fid = f"F{i}"
        print(f"  {fid} ({FEATURE_NAMES[fid]}): {feat_counts[fid]}")
    print(f"TOTAL MATCHED: {len(cases)} | subpath={subpath}")


def _write_json_atomic(path_str: str, payload: dict[str, Any]) -> None:
    out_path = Path(path_str).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(f".{out_path.name}.{os.getpid()}.tmp")
    data = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    try:
        tmp_path.write_text(data, encoding="utf-8")
        os.replace(tmp_path, out_path)
    finally:
        if tmp_path.exists():
            with contextlib.suppress(OSError):
                tmp_path.unlink()


def _run_single(
    tc: TestCase,
    *,
    browser: Any,
    base_url: str,
    subpath: str,
    timeout_ms: int,
    server: StaticAppServer | None,
    webroot: Path | None,
    verbose: bool,
) -> dict[str, Any]:
    if verbose:
        print(f"[RUN ] {tc.test_id} (tier={tc.tier}, features={','.join(tc.features)}) -- {tc.title}")

    t0 = time.monotonic()
    status = "PASS"
    error_type: str | None = None
    error_msg: str | None = None
    tb_text: str | None = None
    console_issues: list[str] = []
    notes: list[str] = []

    use_temp_subpath = False
    try:
        req_subpath = normalize_subpath(tc.needs_subpath) if tc.needs_subpath is not None else None
        use_temp_subpath = (
            req_subpath is not None
            and req_subpath != "/"
            and subpath != req_subpath
            and server is not None
            and webroot is not None
        )
        server_cm = (
            StaticAppServer(webroot, subpath=req_subpath, verbose=verbose)
            if use_temp_subpath and req_subpath is not None and webroot is not None
            else contextlib.nullcontext(server)
        )
        with server_cm as active_server:
            active_base = active_server.url if use_temp_subpath and active_server is not None else base_url
            active_subpath = active_server.subpath if use_temp_subpath and active_server is not None else subpath
            env = TestEnv(
                browser=browser,
                base_url=active_base,
                subpath=active_subpath,
                timeout_ms=timeout_ms,
                server=active_server,
                webroot=webroot,
            )
            if req_subpath is not None and req_subpath != "/" and active_subpath != req_subpath:
                env.note(
                    f"External --base-url mounted at {active_subpath!r}; test prefers subpath {req_subpath!r}"
                )
            try:
                tc.fn(env)
                # Check runtime/network/subpath leaks only when test body succeeded so primary error isn't masked.
                env.tracker.assert_clean()
            except KeyboardInterrupt:
                raise
            except TestSkipError as exc:
                status = "SKIP"
                error_type = type(exc).__name__
                error_msg = str(exc)
                console_issues = env.tracker.format_issues()
            except (AssertionError, PlaywrightTimeoutError) as exc:
                status = "FAIL"
                error_type = type(exc).__name__
                error_msg = str(exc)
                console_issues = env.tracker.format_issues()
                if verbose:
                    tb_text = traceback.format_exc()
            except PlaywrightError as exc:
                status = "ERROR"
                error_type = type(exc).__name__
                error_msg = str(exc)
                console_issues = env.tracker.format_issues()
                tb_text = traceback.format_exc()
            except Exception as exc:
                status = "ERROR"
                error_type = type(exc).__name__
                error_msg = str(exc)
                console_issues = env.tracker.format_issues()
                tb_text = traceback.format_exc()
            finally:
                notes = env.notes
                env.close_all()
    except KeyboardInterrupt:
        raise
    except Exception as exc:
        status = "ERROR"
        error_type = type(exc).__name__
        error_msg = str(exc)
        tb_text = traceback.format_exc()

    duration_ms = int(round((time.monotonic() - t0) * 1000))
    feats = ",".join(tc.features)
    print(f"[{status:<4}] {tc.test_id} (tier={tc.tier}, features={feats}) {duration_ms}ms -- {tc.title}")
    if status != "PASS" and error_msg:
        print(f"       {error_type}: {error_msg}")
    if console_issues and (status != "PASS" or verbose):
        for issue in console_issues:
            print(f"       [tracker] {issue}")
    if tb_text and (verbose or status == "ERROR"):
        for line in tb_text.rstrip().splitlines():
            print(f"       {line}")

    rec: dict[str, Any] = {
        "test_id": tc.test_id,
        "tier": tc.tier,
        "features": list(tc.features),
        "title": tc.title,
        "status": status,
        "duration_ms": duration_ms,
        "error_type": error_type,
        "error": error_msg,
        "tracker_issues": console_issues,
        "notes": notes,
    }
    if tb_text:
        rec["traceback"] = tb_text
    return rec


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 2
        return code

    if args.root is not None and args.base_url is not None:
        print("CLI error: --root and --base-url cannot be used together.", file=sys.stderr)
        return 2

    try:
        selected_features = _parse_features(args.feature)
        resolved_base_url, subpath = _resolve_url_and_subpath(args.base_url, args.subpath)
    except ValueError as exc:
        print(f"CLI error: {exc}", file=sys.stderr)
        return 2

    if args.root is not None:
        webroot = Path(args.root).expanduser().resolve()
        if not webroot.exists() or not webroot.is_dir():
            print(f"CLI error: --root does not exist or is not a directory: {args.root}", file=sys.stderr)
            return 2
    else:
        webroot = DEFAULT_REPO_ROOT

    if args.test_pattern is not None and not args.test_pattern.strip():
        print("CLI error: --test pattern must not be empty or whitespace-only.", file=sys.stderr)
        return 2

    matched = filter_tests(
        all_tests(),
        tier=args.tier,
        features=selected_features,
        pattern=args.test_pattern,
    )
    if not matched:
        print("No E2E tests matched the given filters.", file=sys.stderr)
        return 2

    if args.json_out is not None:
        if not args.json_out.strip():
            print("CLI error: --json-out must not be empty.", file=sys.stderr)
            return 2
        out_path = Path(args.json_out).expanduser().resolve()
        if out_path.exists() and out_path.is_dir():
            print(f"CLI error: --json-out points to an existing directory: {args.json_out}", file=sys.stderr)
            return 2
        for anc in out_path.parents:
            if anc.exists() and not anc.is_dir():
                print(f"CLI error: --json-out parent path is not a directory: {anc}", file=sys.stderr)
                return 2

    if args.dry_run:
        _print_list(matched, subpath)
        return 0

    expect.set_options(timeout=args.timeout)
    run_start = time.monotonic()
    results: list[dict[str, Any]] = []
    server: StaticAppServer | None = None
    halted = False

    try:
        cm = (
            StaticAppServer(webroot, subpath=subpath, verbose=args.verbose)
            if resolved_base_url is None
            else contextlib.nullcontext(None)
        )
        with cm as started_server:
            server = started_server
            effective_base_url = server.url if server is not None else str(resolved_base_url)

            # Do NOT pass --autoplay-policy=no-user-gesture-required globally.
            launch_args = [
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ]
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=not args.headed, args=launch_args)
                try:
                    for tc in matched:
                        if halted:
                            results.append({
                                "test_id": tc.test_id,
                                "tier": tc.tier,
                                "features": list(tc.features),
                                "title": tc.title,
                                "status": "NOT_RUN",
                                "duration_ms": 0,
                                "error_type": None,
                                "error": "Skipped due to --fail-fast",
                                "tracker_issues": [],
                                "notes": [],
                            })
                            continue

                        rec = _run_single(
                            tc,
                            browser=browser,
                            base_url=effective_base_url,
                            subpath=subpath,
                            timeout_ms=args.timeout,
                            server=server,
                            webroot=webroot if resolved_base_url is None else None,
                            verbose=args.verbose,
                        )
                        results.append(rec)
                        if args.fail_fast and rec["status"] != "PASS":
                            halted = True
                finally:
                    with contextlib.suppress(Exception):
                        browser.close()
    except KeyboardInterrupt:
        print("\nInterrupted (SIGINT). Cleaned up browser and server.", file=sys.stderr)
        return 130

    total_duration_s = round(time.monotonic() - run_start, 3)
    tier_summary: dict[str, dict[str, int]] = {}
    for t in (1, 2, 3, 4):
        subset = [r for r in results if r["tier"] == t]
        if not subset:
            continue
        tier_summary[str(t)] = {
            "total": len(subset),
            "passed": sum(1 for r in subset if r["status"] == "PASS"),
            "failed": sum(1 for r in subset if r["status"] == "FAIL"),
            "errors": sum(1 for r in subset if r["status"] == "ERROR"),
            "skipped": sum(1 for r in subset if r["status"] == "SKIP"),
            "not_run": sum(1 for r in subset if r["status"] == "NOT_RUN"),
        }

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    errors = sum(1 for r in results if r["status"] == "ERROR")
    skipped = sum(1 for r in results if r["status"] == "SKIP")
    not_run = sum(1 for r in results if r["status"] == "NOT_RUN")

    print("\nTIER SUMMARY:")
    for t_key, stats in tier_summary.items():
        print(
            f"  Tier {t_key}: {stats['passed']}/{stats['total']} passed "
            f"({stats['failed']} failed, {stats['errors']} errors, "
            f"{stats['skipped']} skipped, {stats['not_run']} not_run)"
        )
    print(
        f"TOTAL: {passed}/{len(matched)} passed | failed={failed} | errors={errors} | "
        f"skipped={skipped} | not_run={not_run} | duration={total_duration_s:.2f}s | "
        f"subpath={subpath}"
    )

    if args.json_out:
        report = {
            "subpath": subpath,
            "base_url": resolved_base_url or "ephemeral",
            "matched": len(matched),
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "skipped": skipped,
            "not_run": not_run,
            "duration_s": total_duration_s,
            "tier_summary": tier_summary,
            "results": results,
        }
        _write_json_atomic(args.json_out, report)

    if len(matched) >= 1 and passed == len(matched) and failed == 0 and errors == 0 and skipped == 0 and not_run == 0:
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
