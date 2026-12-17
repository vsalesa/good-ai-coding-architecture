"""Context assembly with canonical provenance and conservative token estimates."""
import hashlib
from pathlib import Path
from gcr_index import sections
from gcr_passages import passage


def assemble(root, required, candidates, optional_budget_tokens, *, query=""):
    if type(optional_budget_tokens) is not int or optional_budget_tokens < 0:
        raise ValueError("Invalid optional budget")
    root = Path(root).resolve(strict=True)
    optional, ledger, seen = [], [], set()
    remaining = optional_budget_tokens
    candidates = list(candidates)
    sizes = [len(item["body"].encode("utf-8")) if isinstance(item.get("body"), str) else 0
             for item in candidates]
    pending_bytes = sum(sizes)
    for index, candidate in enumerate(candidates):
        # If every remaining candidate fits, retain it verbatim. Otherwise
        # reserve a fair share for lower-ranked candidates.
        allowance = remaining if pending_bytes <= remaining else remaining // (len(candidates) - index)
        pending_bytes -= sizes[index]
        relative = candidate.get("path", "")
        path = (root / relative).resolve()
        reason = "invalid_reference"
        if path.is_relative_to(root) and path.relative_to(root).parts[:3] == (".claude", "engineering", "references") and path.suffix == ".md" and path.is_file():
            raw = path.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if digest != candidate.get("sha256"):
                reason = "stale_index"
            else:
                heading = candidate.get("heading")
                matches = [body for title, body in sections(raw.decode("utf-8")) if title == heading and body == candidate.get("body")]
                if matches:
                    body = matches[0]
                    key = (relative, heading, hashlib.sha256(body.encode()).hexdigest())
                    estimate = len(body.encode("utf-8"))
                    if key in seen:
                        reason = "duplicate"
                    elif estimate > allowance:
                        excerpt = passage(body, allowance, query)
                        if excerpt is None:
                            reason = "optional_budget"
                        else:
                            start, end, value = excerpt
                            seen.add(key)
                            remaining -= end - start
                            optional.append({"path": relative, "heading": heading, "sha256": digest,
                                             "body": value, "section_sha256": key[2],
                                             "section_start_byte": start, "section_end_byte": end})
                            reason = "included_partial"
                    else:
                        seen.add(key)
                        remaining -= estimate
                        optional.append({"path": relative, "heading": heading, "sha256": digest, "body": body})
                        reason = "included"
        ledger.append({"path": relative, "heading": candidate.get("heading"), "reason": reason})
    return {"required": required, "optional": optional, "ledger": ledger,
            "optional_estimated_tokens": optional_budget_tokens - remaining,
            "estimate_method": "utf8_bytes_conservative_proxy"}
