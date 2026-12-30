# Spanish Latte: browser test suite

**203** Python Playwright tests in 4 tiers (84 / 84 / 25 / 10) run against the finished app at phone and desktop size, online and offline.

## Results

| Address | Result |
|---|---|
| `/` | 203 of 203 passed |
| `/spanish-latte/` (as on GitHub Pages) | 203 of 203 passed |

## Running it

Needs Python Playwright and Chromium (`pip install playwright`, then `playwright install chromium`).

```bash
python3 tests/e2e/run_e2e.py
python3 tests/e2e/run_e2e.py --subpath /spanish-latte/
python3 tests/e2e/run_e2e.py --tier 3
python3 tests/e2e/run_e2e.py --test "T1-F12-*" --verbose
python3 tests/e2e/run_e2e.py --list
```

## Good to know

- The app plays recorded clips first and the browser voice only as a fallback. Most tests are served an empty clip list, so they check the fallback through `window.__speechLog`.
- To test the real recordings, open the page with `env.open_page(recorded_audio=True)`. See `T3-21` and `T3-22`.
- `goto_route` waits for the `data-route` stamp that both pages set once they have finished drawing.
- Downloads cancelled by a page change (`ERR_ABORTED`) are ignored. Missing files still fail a test.
