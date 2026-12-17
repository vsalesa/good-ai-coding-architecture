"""Find verbatim, bounded Markdown passages without cutting fenced blocks."""
import re

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^\s*#{1,6}\s+")


def fence_after(line, fence):
    marker = FENCE.match(line)
    if not marker:
        return fence
    symbol = marker.group(1)
    if fence is None:
        return symbol
    if symbol[0] == fence[0] and len(symbol) >= len(fence) and not line[marker.end():].strip():
        return None
    return fence


def blocks(body):
    """Yield byte offsets and complete non-heading blocks."""
    offset = start = 0
    lines = []
    fence = None
    for line in body.splitlines(keepends=True):
        fence = fence_after(line, fence)
        if not line.strip() and fence is None:
            if lines:
                value = "".join(lines)
                if any(not HEADING.match(part) for part in lines):
                    yield start, offset, value
                lines = []
        else:
            if not lines:
                start = offset
            lines.append(line)
        offset += len(line.encode("utf-8"))
    if lines and fence is None and any(not HEADING.match(part) for part in lines):
        yield start, offset, "".join(lines)


def passage(body, budget, query=""):
    """Return a complete fitting block, prioritizing distinct query terms."""
    terms = set(re.findall(r"[^\W_]+", query.casefold()))
    candidates = [(start, end, value) for start, end, value in blocks(body)
                  if end - start <= budget]
    if not candidates:
        return None
    def score(item):
        words = set(re.findall(r"[^\W_]+", item[2].casefold()))
        return len(terms & words), -item[0]
    return max(candidates, key=score)
