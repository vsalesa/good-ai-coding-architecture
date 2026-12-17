# Browser / end-to-end tests

Actual browser tests reside here; unit and integration tests remain in the
parent `tests/` directory. No `__init__.py` is intentional: ordinary unittest
discovery must not require Playwright or browser binaries.

Install the pinned runner using the version in the GAICA CI workflow:

```bash
python -m pip install playwright==1.62.0
python -m playwright install --with-deps chromium webkit
```

From the repository root:

```bash
python tests/browser/test_mobile_atlas.py
python tests/browser/test_gde_browser.py
python tests/browser/test_gex_browser.py
```

The existing `tools/test_*browser.py` and `tools/test_mobile_atlas.py` commands
are compatibility launchers. CI and Pages continue running exactly the same
browser checks, with the same environment variables and screenshot artifacts.
