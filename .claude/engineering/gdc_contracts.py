"""Versioned opt-in capability invocation. No arbitrary commands or source changes."""
import copy
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
import tempfile
import time
from contextlib import contextmanager
import re
from pathlib import Path
import subprocess
import sys

from gdc_lock import LockBusy, exclusive_file_lock
from gcr_routes import load_registry, read_required, resolve
from gcr_index import sections
from workflow_repair import normalize_syntax
from workflow_repair_journal import repair_key, patch_intent

VERSION = 1
MAX_REQUEST = 1_000_000
SKILLS = (".claude/skills", ".agents/skills", ".opencode/skills")
CAPABILITIES = {
    "json.normalize_validate": {
        "parameters": {"document": "JSON text (max 500000 characters)"},
        "input_schema": {"type": "object", "additionalProperties": False, "required": ["document"],
                         "properties": {"document": {"type": "string", "maxLength": 500000}}},
        "output": "Normalized document and ordered validated step receipts",
        "scope": "in-memory registered sequence",
        "fallback": "Stop on failed step; request semantic correction if needed",
    },
    "json.normalize": {
        "parameters": {"document": "JSON text (max 500000 characters)"},
        "input_schema": {"type": "object", "additionalProperties": False, "required": ["document"],
                         "properties": {"document": {"type": "string", "maxLength": 500000}}},
        "output": "Strictly parsed normalized JSON text; syntax only, not workflow acceptance",
        "scope": "in-memory",
        "fallback": "Return to agent for semantic correction; never invent missing values",
    },
    "workflow.repair": {
        "parameters": {"patch_file": "project-relative JSON patch file", "syntax_sha": "draft SHA256; mutually exclusive with patch_file"},
        "input_schema": {"type": "object", "additionalProperties": False,
                         "properties": {"patch_file": {"type": "string", "maxLength": 1024},
                                        "syntax_sha": {"type": "string", "pattern": "^[0-9a-f]{64}$"}},
                         "oneOf": [{"required": ["patch_file"]}, {"required": ["syntax_sha"]}]},
        "output": "Persisted repair receipt bound to exact intent, task, attempt and draft; no phase advancement or approval",
        "scope": "existing locked DISCOVERY repair only",
        "fallback": "Inspect workflow diagnostics; never retry automatically",
    },
    "json.validate": {
        "parameters": {"document": "JSON text (max 500000 characters)"},
        "input_schema": {"type": "object", "additionalProperties": False, "required": ["document"],
                         "properties": {"document": {"type": "string", "maxLength": 500000}}},
        "output": "valid boolean; syntax only, not workflow/schema acceptance",
        "scope": "in-memory",
        "fallback": "repair the supplied JSON; never guess semantic fields",
    },
    "gcr.context": {
        "parameters": {"flow": "registered flow", "query": "nonempty text (max 16000 characters)",
                       "write": "boolean", "domains": "unique registered domains",
                       "skills_root": list(SKILLS), "budget": "integer 0..10000 (optional; default 2500)"},
        "input_schema": {"type": "object", "additionalProperties": False,
                         "required": ["flow", "query", "write", "domains", "skills_root"],
                         "properties": {"flow": {"type": "string"}, "query": {"type": "string", "minLength": 1, "maxLength": 16000},
                                        "write": {"type": "boolean"}, "domains": {"type": "array", "uniqueItems": True, "items": {"type": "string"}},
                                        "skills_root": {"enum": list(SKILLS) + [path + "/" for path in SKILLS]},
                                        "budget": {"type": "integer", "minimum": 0, "maximum": 10000, "default": 2500}}},
        "output": "GCR context with exact full mandatory skills and optional provenance",
        "scope": "project-local GCR retrieval/index and usage state",
        "fallback": "read mandatory skills and canonical references directly if retrieval unavailable",
    },
}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def finite(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("Nonfinite JSON number")
    return value


def invalid_constant(_):
    raise ValueError("Nonfinite JSON constant")


def strict_json(value):
    return json.loads(value, object_pairs_hook=unique, parse_float=finite, parse_constant=invalid_constant)


def describe(root):
    capabilities = copy.deepcopy(CAPABILITIES)
    try:
        routes = load_registry(local_path(root.resolve(), ".claude/engineering/routes.json"))
        props = capabilities["gcr.context"]["input_schema"]["properties"]
        props["flow"]["enum"] = sorted(routes["flows"])
        props["domains"]["items"]["enum"] = sorted(routes["domain_flows"])
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        capabilities["gcr.context"]["registry_status"] = "unavailable"
    return {"schema_version": VERSION, "capabilities": capabilities, "authorization": False,
            "notice": "Explicit local invocation; no host permission or workflow approval is granted."}


def outcome(capability, status, reason, **extra):
    return {"schema_version": VERSION, "capability_id": capability, "status": status,
            "reason": reason, "authorization": False, **extra}


def validate_request(request):
    if not isinstance(request, dict) or set(request) != {"schema_version", "capability_id", "parameters"}:
        raise ValueError("Expected schema_version, capability_id and parameters")
    if type(request["schema_version"]) is not int or request["schema_version"] != VERSION:
        raise ValueError("Unsupported capability contract version")
    if not isinstance(request["capability_id"], str) or not isinstance(request["parameters"], dict):
        raise ValueError("Invalid capability ID or parameters")
    return request["capability_id"], request["parameters"]


def local_path(root, relative):
    path = root / relative
    if not path.resolve().is_relative_to(root) or any(
            candidate.is_symlink() for candidate in (path, *path.parents)
            if candidate != root and candidate.is_relative_to(root)):
        raise ValueError("Capability path escapes project or uses symlinks")
    return path


def validate_optional(root, result, budget):
    """Independently check the returned text against canonical source bytes."""
    total, seen = 0, set()
    for entry in result["optional"]:
        relative = Path(entry["path"])
        if relative.is_absolute() or relative.parts[:3] != (".claude", "engineering", "references") or ".." in relative.parts or relative.suffix != ".md":
            raise ValueError("Invalid optional reference path")
        raw = local_path(root, relative).read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError("Stale optional reference")
        body = entry["body"].encode("utf-8")
        partial_keys = {"section_sha256", "section_start_byte", "section_end_byte"}
        partial = partial_keys.intersection(entry)
        if partial and partial != partial_keys:
            raise ValueError("Incomplete optional passage provenance")
        matched = False
        for heading, text in sections(raw.decode("utf-8")):
            if heading != entry["heading"]:
                continue
            full = text.encode("utf-8")
            digest = hashlib.sha256(full).hexdigest()
            identity = (relative, heading, digest)
            if partial:
                start, end = entry["section_start_byte"], entry["section_end_byte"]
                if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(full):
                    continue
                equal = digest == entry["section_sha256"] and full[start:end] == body
            else:
                equal = full == body
            if equal and identity not in seen:
                seen.add(identity)
                matched = True
                break
        if not matched:
            raise ValueError("Optional text is not a unique canonical section/passage")
        total += len(body)
    if total != result["optional_estimated_tokens"] or total > budget:
        raise ValueError("Optional output budget mismatch")


def gcr_context(root, parameters):
    required_fields = {"flow", "query", "write", "domains", "skills_root"}
    if not required_fields <= set(parameters) or set(parameters) - required_fields - {"budget"}:
        raise ValueError("Invalid GCR parameter fields")
    flow, query, write, domains, skills = (parameters[k] for k in ("flow", "query", "write", "domains", "skills_root"))
    budget = parameters.get("budget", 2500)
    if not isinstance(flow, str) or not isinstance(query, str) or not query.strip() or len(query) > 16000 or "\x00" in query:
        raise ValueError("Invalid flow/query")
    if type(write) is not bool or not isinstance(domains, list) or not all(isinstance(d, str) for d in domains) or len(set(domains)) != len(domains):
        raise ValueError("Invalid write/domains")
    if isinstance(skills, str) and skills.endswith("/"):
        skills = skills[:-1]
    if skills not in SKILLS or type(budget) is not int or not 0 <= budget <= 10000:
        raise ValueError("Invalid skills root or budget")
    registry = load_registry(local_path(root, ".claude/engineering/routes.json"))
    selection = resolve(registry, flow=flow, write=write, domains=domains, query=query)
    expected = read_required(local_path(root, skills), selection)
    engine = local_path(root, ".claude/engineering/gcr.py")
    if not engine.is_file():
        raise OSError("GCR unavailable")
    args = [sys.executable, str(engine), "--root", str(root), "--skills-root", skills,
            "context", "--flow=" + flow, "--query=" + query, "--budget=" + str(budget)]
    if write:
        args.append("--write")
    for domain in domains:
        args.append("--domain=" + domain)
    # No shell, arbitrary command, external collection or QMD opt-in parameter.
    process = subprocess.run(args, cwd=root, capture_output=True, timeout=120, check=False)
    if process.returncode != 0:
        raise OSError("GCR execution failed")
    result = strict_json(process.stdout)
    if not isinstance(result, dict) or result.get("required") != expected:
        raise ValueError("GCR mandatory output does not match canonical skills")
    if not all(isinstance(result.get(k), list) for k in ("optional", "ledger")):
        raise ValueError("Invalid GCR output lists")
    if not all(isinstance(result.get(k), str) for k in ("retrieval_status", "retrieval_source", "index_status")):
        raise ValueError("Invalid GCR output status")
    if type(result.get("optional_estimated_tokens")) is not int or not 0 <= result["optional_estimated_tokens"] <= budget:
        raise ValueError("GCR output exceeds optional budget")
    validate_optional(root, result, budget)
    return result


def workflow_repair_call(root, params):
    if set(params) == {"syntax_sha"}:
        value = params["syntax_sha"]
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise ValueError("Invalid draft SHA")
        options = ["--syntax", value]
        intent = {"draft_sha256": value, "kind": "syntax"}
    elif set(params) == {"patch_file"}:
        value = params["patch_file"]
        if not isinstance(value, str) or not value or len(value) > 1024:
            raise ValueError("Invalid patch path")
        relative = Path(value)
        if relative.is_absolute() or relative.drive or ".." in relative.parts or relative.suffix != ".json":
            raise ValueError("Expected project-relative JSON patch file")
        patch = local_path(root, relative)
        if not patch.is_file() or patch.stat().st_size > MAX_REQUEST:
            raise ValueError("Missing or oversized patch file")
        intent = patch_intent(strict_json(patch.read_bytes()))
        options = ["--patch", str(patch)]
    else:
        raise ValueError("Expected exactly one repair parameter")
    engine = local_path(root, ".claude/engineering/workflow.py")
    key = repair_key(intent)
    process = subprocess.run([sys.executable, str(engine), "--root", str(root), "--idempotent-repair", "--repair-key", key, "repair", *options],
                             cwd=root, capture_output=True, timeout=120, check=False)
    if process.returncode != 0:
        raise ValueError("Workflow controller rejected repair; inspect workflow status")
    result = strict_json(process.stdout)
    if (not isinstance(result, dict) or result.get("phase") != "DISCOVERY"
            or result.get("status") not in ("REPAIRED", "REPAIRED_SYNTAX")
            or not isinstance(result.get("draft_sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", result["draft_sha256"])):
        raise ValueError("Invalid workflow repair receipt; inspect state before retrying")
    draft = local_path(root, ".hms-state/workflow/evaluation.json")
    if hashlib.sha256(draft.read_bytes()).hexdigest() != result["draft_sha256"]:
        raise ValueError("Repair receipt does not match persisted draft; inspect state before retrying")
    state_path = local_path(root, ".claude/engineering/workflow/state.json")
    state = strict_json(state_path.read_bytes())
    record = state["repair_transaction"]
    if (state["phase"] != "DISCOVERY" or state["task"] != result.get("task")
            or record["stage"] != "COMPLETE" or record["key"] != key or result.get("repair_key") != key
            or record["task"] != state["task"] or record["receipt"] != result
            or record["governance_sha256"] != repair_key(state["initial_governance"])
            or result.get("governance_sha256") != record["governance_sha256"]
            or record["before_sha256"] != intent["draft_sha256"] or result.get("before_sha256") != intent["draft_sha256"]
            or type(record["attempts"]) is not int or not 1 <= record["attempts"] <= 3
            or record["attempts"] != result.get("attempt") or record["attempts"] != state["evaluation_repair_attempts"]):
        raise ValueError("Repair receipt does not match durable transaction; inspect state before retrying")
    return result


def contract_digest(capability):
    contract = {"schema": CAPABILITIES[capability]}
    if capability in SEQUENCES:
        contract["program"] = SEQUENCES[capability]
        contract["step_contracts"] = {name: CAPABILITIES[name] for name in ("json.normalize", "json.validate")}
    return canonical_digest(contract)


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def verify_receipt(request, response):
    """Check receipt integrity against the current registered contract; not authorization."""
    try:
        capability, _ = validate_request(request)
        if (response["status"] != "DETERMINISTIC" or response["capability_id"] != capability
                or response["schema_version"] != VERSION or response["authorization"] is not False):
            return False
        receipt = response["receipt"]
        return (receipt["request_sha256"] == canonical_digest(request)
                and receipt["contract_sha256"] == contract_digest(capability)
                and receipt["result_sha256"] == canonical_digest(response["result"]))
    except (ValueError, TypeError, KeyError, RecursionError):
        return False


# Only trusted, registered, read-only steps; callers cannot supply a program.
SEQUENCES = {
    "json.normalize_validate": (
        ("normalize", "json.normalize", None),
        ("validate", "json.validate", "normalize"),
    ),
}


def plan_sequence(program):
    """Compile trusted declarations into an ordered, typed dependency graph."""
    if not isinstance(program, tuple) or not 1 <= len(program) <= 16:
        raise ValueError("Invalid registered sequence length")
    nodes = {}
    for index, entry in enumerate(program):
        if not isinstance(entry, tuple) or len(entry) not in (2, 3, 4, 5):
            raise ValueError("Invalid registered node")
        if len(entry) == 2:
            step, bindings = entry
            node = str(index)
            source = None if bindings is None else str(index - 1)
        else:
            node, step, source = entry[:3]
            if not isinstance(node, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", node):
                raise ValueError("Invalid node ID")
            bindings = None if source is None else {"document": "document"}
        if step not in ("json.normalize", "json.validate"):
            return None, step
        if node in nodes or (source is not None and not isinstance(source, str)):
            raise ValueError("Duplicate node or invalid dependency")
        if bindings is not None and bindings != {"document": "document"}:
            return None, step
        dependencies = entry[3] if len(entry) >= 4 else ()
        if not isinstance(dependencies, tuple) or not all(isinstance(dep, str) for dep in dependencies) or len(set(dependencies)) != len(dependencies):
            raise ValueError("Invalid additional dependencies")
        condition = entry[4] if len(entry) == 5 else None
        if condition is not None and (not isinstance(condition, tuple) or len(condition) != 2 or not isinstance(condition[0], str) or type(condition[1]) is not bool):
            raise ValueError("Invalid boolean condition")
        nodes[node] = (step, source, dependencies, condition)
    for step, source, dependencies, condition in nodes.values():
        if condition is not None and (condition[0] not in nodes or nodes[condition[0]][0] != "json.normalize"):
            return None, step
        if any(dep not in nodes for dep in dependencies):
            return None, step
        if source is not None and (source not in nodes or nodes[source][0] != "json.normalize"):
            return None, step
    ordered = []
    remaining = dict(nodes)
    while remaining:
        ready = [node for node, (_, source, dependencies, condition) in remaining.items()
                 if (source is None or source in ordered) and all(dep in ordered for dep in dependencies)
                 and (condition is None or condition[0] in ordered)]
        if not ready:
            raise ValueError("Cyclic registered sequence")
        for node in ready:
            ordered.append(node)
            del remaining[node]
    return [(node, *nodes[node]) for node in ordered], None


def graph_dependencies(source, dependencies, condition):
    return list(dict.fromkeys(([source] if source is not None else []) + list(dependencies)
                              + ([condition[0]] if condition is not None else [])))


def execute_sequence(root, capability, params, journal=None, deadline=None):
    program, failed = plan_sequence(SEQUENCES[capability])
    if program is None:
        return outcome(capability, "BLOCKED", "Unapproved step or invalid dependency.", failed_step=failed)
    outputs, completed, steps = {}, set(), []
    first_result = None
    remaining = list(program)
    # Only the preflight allowlisted in-memory adapters can enter this pool.
    # A failed wave never starts a subsequent wave. Already running pure siblings may finish.
    with ThreadPoolExecutor(max_workers=4) as pool:
        while remaining:
            if deadline is not None and time.monotonic() >= deadline:
                return outcome(capability, "BLOCKED", "Graph execution time budget exhausted.")
            wave = [entry for entry in remaining if set(graph_dependencies(*entry[2:])).issubset(completed)]
            if not wave:
                return outcome(capability, "BLOCKED", "Graph scheduler made no progress.")
            pending = []
            for node, step, source, dependencies, condition in wave:
                deps = graph_dependencies(source, dependencies, condition)
                evidence = {"node_id": node, "capability_id": step, "dependencies": deps}
                if any(dep not in outputs for dep in deps):
                    pending.append((node, step, evidence, None, None, "Predecessor skipped"))
                    continue
                if condition is not None:
                    changed = outputs[condition[0]].get("changed")
                    if type(changed) is not bool:
                        return outcome(capability, "BLOCKED", "Invalid condition output.", failed_step=step)
                    if changed is not condition[1]:
                        pending.append((node, step, evidence, None, None, "Condition false"))
                        continue
                arguments = params if source is None else {"document": outputs[source]["document"]}
                request = {"schema_version": VERSION, "capability_id": step, "parameters": arguments}
                pending.append((node, step, evidence, request, pool.submit(invoke, root, request), None))
            # Consume in declared order, never in completion order.
            for node, step, evidence, request, future, skipped in pending:
                if skipped is not None:
                    steps.append({**evidence, "status": "SKIPPED", "reason": skipped})
                else:
                    try:
                        response = future.result(timeout=None if deadline is None else max(0, deadline - time.monotonic()))
                    except TimeoutError:
                        for _, _, _, _, other, _ in pending:
                            if other is not None:
                                other.cancel()
                        return outcome(capability, "BLOCKED", "Graph execution time budget exhausted.")
                    if deadline is not None and time.monotonic() >= deadline:
                        for _, _, _, _, other, _ in pending:
                            if other is not None:
                                other.cancel()
                        return outcome(capability, "BLOCKED", "Graph execution time budget exhausted.")
                    if response["status"] != "DETERMINISTIC" or not verify_receipt(request, response):
                        for _, _, _, _, other, _ in pending:
                            if other is not None:
                                other.cancel()
                        status = response["status"] if response["status"] != "DETERMINISTIC" else "BLOCKED"
                        return outcome(capability, status, "Sequence step or receipt failed; sequence stopped.", failed_step=step)
                    if journal is not None:
                        journal(node, request, response)
                    outputs[node] = response["result"]
                    if first_result is None:
                        first_result = outputs[node]
                    steps.append({**evidence, "receipt": response["receipt"]})
                completed.add(node)
            remaining = [entry for entry in remaining if entry[0] not in completed]
    return {**first_result, "steps": steps}


def checkpoint_policy_digest(root):
    policy = local_path(root.resolve(), ".claude/engineering/policy.json")
    if not policy.exists():
        return None
    if not policy.is_file() or policy.stat().st_size > MAX_REQUEST:
        raise ValueError("Invalid checkpoint policy")
    return hashlib.sha256(policy.read_bytes()).hexdigest()


def journal_path(root, request):
    """Content-addressed cache for pure graph executions only."""
    capability, _ = validate_request(request)
    if capability not in SEQUENCES:
        raise ValueError("Only registered pure graphs support replay")
    identity = canonical_digest({"journal_format": 2, "request": request, "contract": contract_digest(capability),
                                 "policy": checkpoint_policy_digest(root)})
    return local_path(root.resolve(), ".hms-state/gdc-journal/" + identity + ".json")


def read_checkpoint(root, request):
    path = journal_path(root, request)
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_size > 4 * MAX_REQUEST:
        raise ValueError("Invalid checkpoint file")
    response = strict_json(path.read_bytes())
    if not verify_receipt(request, response):
        raise ValueError("Checkpoint receipt invalid")
    return response


def write_checkpoint(root, request, response, expected_path=None):
    if not verify_receipt(request, response):
        raise ValueError("Cannot persist unverified response")
    path = journal_path(root, request)
    if expected_path is not None and path != expected_path:
        raise ValueError("Checkpoint policy or contract changed")
    path.parent.mkdir(parents=True, exist_ok=True)
    path = journal_path(root, request)
    if expected_path is not None and path != expected_path:
        raise ValueError("Checkpoint policy or contract changed")
    atomic_checkpoint_write(path, response)


def atomic_checkpoint_write(path, response):
    raw = json.dumps(response, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()
    if len(raw) > 4 * MAX_REQUEST:
        raise ValueError("Checkpoint exceeds size limit")
    fd, temporary = tempfile.mkstemp(prefix=".checkpoint-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


@contextmanager
def checkpoint_lock(root, request):
    """Exclusive local OS lock, automatically released by process termination."""
    path = journal_path(root, request)
    path.parent.mkdir(parents=True, exist_ok=True)
    path = journal_path(root, request)
    lock = local_path(root.resolve(), path.relative_to(root.resolve()).with_suffix(".lock"))
    with exclusive_file_lock(lock):
        yield path


def inspect_checkpoint_lock(root, request):
    """Probe OS ownership without creating, removing or changing lock files."""
    try:
        path = journal_path(root, request)
        lock = local_path(root.resolve(), path.relative_to(root.resolve()).with_suffix(".lock"))
        with exclusive_file_lock(lock, create=False):
            return {"status": "UNLOCKED"}
    except FileNotFoundError:
        return {"status": "UNLOCKED"}
    except LockBusy:
        return {"status": "ACTIVE_OR_UNKNOWN"}
    except (OSError, ValueError, TypeError, KeyError):
        return {"status": "UNKNOWN"}


def node_journal(root, identity):
    """Persist each verified node; existing records are reconciled by recomputation."""
    directory = local_path(root.resolve(), identity.relative_to(root.resolve()).with_suffix(".nodes"))
    directory.mkdir(parents=True, exist_ok=True)
    def record(node, request, response):
        if not verify_receipt(request, response):
            raise ValueError("Unverified node receipt")
        path = local_path(root.resolve(), directory.relative_to(root.resolve()) / (node + ".json"))
        if path.exists():
            if not path.is_file() or path.stat().st_size > 4 * MAX_REQUEST:
                raise ValueError("Invalid node journal")
            prior = strict_json(path.read_bytes())
            if prior != response:
                raise ValueError("Node journal differs from recomputed result")
        else:
            atomic_checkpoint_write(path, response)
    return record


def invoke_checkpointed(root, request):
    """Explicit pure-graph checkpoint API; no mutation replay or authorization."""
    try:
        # Cached bytes are not trusted evidence: recompute pure work and compare.
        with checkpoint_lock(root, request) as identity:
            prior = read_checkpoint(root, request)
            response = invoke(root, request, journal=node_journal(root, identity))
            if response["status"] != "DETERMINISTIC":
                return response
            if journal_path(root, request) != identity:
                return outcome(request["capability_id"], "BLOCKED", "Checkpoint policy or contract changed during execution.")
            if prior is not None and prior != response:
                return outcome(request["capability_id"], "BLOCKED", "Checkpoint differs from recomputed result.")
            if prior is None:
                write_checkpoint(root, request, response, expected_path=identity)
            return response
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return outcome(None, "BLOCKED", "Checkpoint unavailable or invalid; inspect journal.")


def invoke(root, request, *, journal=None, deadline=None):
    capability = None
    try:
        capability, params = validate_request(request)
        # Reject non-JSON values before any adapter can produce side effects.
        request_digest = canonical_digest(request)
        if capability not in CAPABILITIES:
            return outcome(capability, "NOT_SUPPORTED", "No registered adapter; existing gates still apply.")
        if capability in SEQUENCES:
            result = execute_sequence(root, capability, params, journal=journal, deadline=deadline if deadline is not None else time.monotonic() + 30)
            if "status" in result:
                return result
        elif capability == "json.validate":
            if set(params) != {"document"} or not isinstance(params["document"], str) or len(params["document"]) > 500000:
                raise ValueError("Expected bounded JSON document text")
            try:
                strict_json(params["document"])
            except (ValueError, RecursionError):
                return outcome(capability, "BLOCKED", "Invalid JSON syntax, duplicate key or nonfinite number.", result={"valid": False})
            result = {"valid": True}
        elif capability == "json.normalize":
            if set(params) != {"document"} or not isinstance(params["document"], str) or len(params["document"]) > 500000:
                raise ValueError("Expected bounded JSON document text")
            original = params["document"]
            try:
                strict_json(original)
                normalized = original
            except (ValueError, RecursionError):
                normalized = normalize_syntax(original)
                strict_json(normalized)
            result = {"document": normalized, "changed": normalized != original, "valid": True}
        elif capability == "workflow.repair":
            result = workflow_repair_call(root.resolve(), params)
        else:
            result = gcr_context(root.resolve(), params)
        receipt = {"request_sha256": request_digest,
                   "contract_sha256": contract_digest(capability),
                   "result_sha256": canonical_digest(result),
                   "evidence": "Adapter output validation only; not source-write or acceptance approval."}
        return outcome(capability, "DETERMINISTIC", "Deterministic adapter selection and validated output; retrieval content may vary.", result=result, receipt=receipt)
    except (OSError, subprocess.TimeoutExpired):
        return outcome(capability, "UNAVAILABLE", "Adapter unavailable; no automatic retry.",
                       fallback=CAPABILITIES.get(capability, {}).get("fallback"))
    except (ValueError, TypeError, KeyError, RecursionError, RuntimeError):
        return outcome(capability, "BLOCKED", "Request or adapter output failed contract validation.")
