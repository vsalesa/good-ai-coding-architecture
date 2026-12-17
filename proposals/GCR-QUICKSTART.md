# GCR development quickstart

Status: experimental branch, not an installed or validated release.

From the GAICA repository root, with Python 3.9+ and SQLite FTS5:

```bash
python3 .claude/engineering/gcr.py --database .gaica/gcr.sqlite reindex
python3 .claude/engineering/gcr.py --database .gaica/gcr.sqlite context --flow audit --query "architecture audit"
```

The context command emits JSON containing full required skills, bounded optional references, provenance and retrieval status. The caller must supply the actual controller-selected flow and write applicability. GCR does not grant authorization.

For an independently configured QMD collection containing canonical engineering references, add `--qmd-collection COLLECTION` to context. QMD CLI compatibility is not yet verified. Until sufficiency is calibrated, enabling QMD consults it on every nonempty retrieval request. FTS5 remains the fallback.

The reindex command currently rebuilds FTS5 only. Automatic installation, coordinated QMD indexing, exact lookup priority, controller integration, real token measurements and benchmark validation remain pending.

Run the development tests with:

```bash
python3 -m unittest discover -s tests -p 'test_gcr*.py'
```

These commands have not yet been verified in CI. Do not treat this guide as release documentation.
