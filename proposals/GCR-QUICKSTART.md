# GCR development quickstart

Status: experimental branch, not an installed or validated release.

From the GAICA repository root, with Python 3.9+ and SQLite FTS5:

```bash
python3 .claude/engineering/gcr.py reindex
python3 .claude/engineering/gcr.py context --flow audit --query "architecture audit"
```

The default database is `.hms-state/gcr/index.sqlite`, generated automatically by the installer. For Codex/Gemini/Copilot/Cursor use `--skills-root .agents/skills` before the subcommand; for OpenCode use `--skills-root .opencode/skills`; generic custom profiles must pass their configured path.

The context command emits JSON containing full required skills, bounded optional references, provenance and retrieval status. The caller must supply the actual controller-selected flow and write applicability. GCR does not grant authorization.

For an independently configured QMD collection containing canonical engineering references, add `--qmd-collection COLLECTION` to context. QMD CLI compatibility is not yet verified. Until sufficiency is calibrated, enabling QMD consults it on every nonempty retrieval request. FTS5 remains the fallback.

The reindex command currently rebuilds FTS5 only. Installation is wired for FTS5; verification, coordinated QMD indexing, exact lookup priority, controller integration, real token measurements and benchmark validation remain pending.

Run the development tests with:

```bash
python3 -m unittest discover -s tests -p 'test_gcr*.py'
```

These commands have not yet been verified in CI. Do not treat this guide as release documentation.
