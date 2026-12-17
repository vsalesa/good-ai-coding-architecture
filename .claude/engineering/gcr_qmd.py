"""Optional QMD CLI transport. Output is untrusted until canonical resolution."""
import json
import subprocess


class QMDAdapter:
    def __init__(self, *, executable="qmd", collection, timeout=30):
        if not collection or collection.startswith("-"):
            raise ValueError("Explicit QMD collection required")
        if timeout <= 0:
            raise ValueError("Positive timeout required")
        self.executable = executable
        self.collection = collection
        self.timeout = timeout

    def __call__(self, query, limit):
        if not isinstance(query, str) or not query.strip():
            return []
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Invalid limit")
        try:
            result = subprocess.run(
                [self.executable, "vsearch", "-c", self.collection, "-n", str(limit),
                 "--json", "--", query],
                capture_output=True, text=True, encoding="utf-8",
                timeout=self.timeout, check=True,
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError("QMD timed out") from exc
        except subprocess.CalledProcessError as exc:
            raise ValueError("QMD vector search failed") from exc
        payload = json.loads(result.stdout)
        if not isinstance(payload, list) or any(not isinstance(item, dict) for item in payload):
            raise ValueError("Unexpected QMD response")
        return payload[:limit]
