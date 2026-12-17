"""Opt-in, project-local QMD indexing. No global collection is modified."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from gcr_index import corpus_fingerprint

COLLECTION = "gaica-references"
INDEX = "gaica"
PREFIX = Path(".claude/engineering/references")


class QMDProject:
    def __init__(self, root, executable="qmd"):
        self.root = Path(root).resolve(strict=True)
        self.state = self.root / ".hms-state/gcr/qmd"
        self.config = self.state / "config"
        self.cache = self.state / "cache"
        self.references = self.root / PREFIX
        self.executable = executable
        self.last_error = None

    def _checked(self, path):
        if not path.resolve().is_relative_to(self.root) or any(
                p.is_symlink() for p in (path, *path.parents) if p != self.root and p.is_relative_to(self.root)):
            raise ValueError("Unsafe managed QMD path")
        return path

    def _check_tree(self, path):
        self._checked(path)
        if path.exists():
            for child in path.rglob("*"):
                self._checked(child)

    @property
    def enabled(self):
        return self._checked(self.state / "enabled").is_file()

    def _configuration(self):
        # JSON is a YAML subset. No custom model URLs or update shell hooks.
        return json.dumps({"collections": {COLLECTION: {
            "path": str(self.references), "pattern": "**/*.md"
        }}}, sort_keys=True) + "\n"

    def _run(self, *args, timeout):
        self._check_tree(self.config)
        self._check_tree(self.cache)
        self._check_tree(self.references)
        if self._checked(self.config / (INDEX + ".yml")).read_text(encoding="utf-8") != self._configuration():
            raise ValueError("Managed QMD configuration changed")
        env = {key: value for key, value in os.environ.items()
               if key not in {"INDEX_PATH", "PWD"} and not key.startswith("QMD_")}
        env.update(QMD_CONFIG_DIR=str(self.config), XDG_CACHE_HOME=str(self.cache))
        # Named index and neutral working directory prevent selection of a repo's
        # unrelated .qmd configuration; explicit config/cache isolate user data.
        try:
            with tempfile.TemporaryDirectory(prefix="gaica-qmd-") as cwd:
                env["PWD"] = cwd
                return subprocess.run([self.executable, "--index", INDEX, *args],
                                      cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                      capture_output=True, text=True, encoding="utf-8",
                                      timeout=timeout, check=True).stdout
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(f"Managed QMD {args[0]} timed out") from exc
        except subprocess.CalledProcessError as exc:
            detail = (exc.stderr or exc.stdout or "").strip()[-1000:]
            raise ValueError(f"Managed QMD {args[0]} exited {exc.returncode}: {detail}") from exc
        finally:
            # QMD may serialize our JSON-as-YAML into its preferred YAML
            # formatting. Restore only our controlled config before the next
            # invocation; never allow new update hooks or model overrides.
            self._checked(self.config / (INDEX + ".yml")).write_text(
                self._configuration(), encoding="utf-8")

    def reindex(self):
        self.last_error = None
        for path in (self.config, self.cache):
            self._checked(path).mkdir(parents=True, exist_ok=True)
        self._checked(self.state / "enabled").touch()
        ready = self._checked(self.state / "ready")
        ready.unlink(missing_ok=True)
        self._check_tree(self.references)
        self._checked(self.config / (INDEX + ".yml")).write_text(self._configuration(), encoding="utf-8")
        try:
            fingerprint = corpus_fingerprint(self.root)
            self._run("update", timeout=300)
            self._run("embed", timeout=1800)
            if corpus_fingerprint(self.root) != fingerprint:
                self.last_error = "Canonical references changed during QMD indexing"
                return "unavailable"
        except (OSError, TimeoutError, ValueError) as exc:
            self.last_error = str(exc)[:1100]
            return "unavailable"
        ready.write_text(fingerprint, encoding="utf-8")
        return "indexed"

    def __call__(self, query, limit):
        """Vector retrieval only; GCR owns lexical search and rank fusion."""
        return self._retrieve("vsearch", query, limit, timeout=120)

    def direct_query(self, query, limit):
        """Independent full-QMD baseline; may load expansion/reranking models."""
        return self._retrieve("query", query, limit, timeout=600)

    def _retrieve(self, command, query, limit, *, timeout):
        ready = self._checked(self.state / "ready")
        if not ready.is_file() or ready.read_text(encoding="utf-8") != corpus_fingerprint(self.root):
            raise ValueError("Managed QMD requires a successful reindex")
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Invalid limit")
        if not isinstance(query, str) or not query.strip():
            return []
        payload = json.loads(self._run(command, "-c", COLLECTION, "-n", str(limit),
                                       "--json", "--", query, timeout=timeout))
        if not isinstance(payload, list) or any(not isinstance(item, dict) for item in payload):
            raise ValueError("Unexpected QMD response")
        return payload[:limit]
