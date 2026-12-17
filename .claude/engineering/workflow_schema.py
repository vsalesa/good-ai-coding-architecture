"""Validate the controller's own limited, generated draft-schema vocabulary.

This is not a general-purpose JSON Schema engine. Unsupported keywords fail
closed; semantic validation and independently captured receipts remain separate.
"""

_TYPES = {"object": dict, "array": list, "string": str, "integer": int}
_KEYWORDS = {"$schema", "type", "properties", "required", "additionalProperties",
             "enum", "const", "minLength", "minimum", "minItems", "items", "oneOf",
             "allOf", "if", "then", "else"}


def diagnostics(schema, value, path=""):
    if set(schema) - _KEYWORDS:
        raise ValueError("Unsupported controller schema keyword")
    errors = []

    def emit(at, message):
        errors.append({"path": at, "code": "schema_violation", "message": message})

    def child(key):
        return path + "/" + str(key).replace("~", "~0").replace("/", "~1")

    if "type" in schema and type(value) is not _TYPES[schema["type"]]:
        emit(path, "Expected " + schema["type"])
        return errors
    if "enum" in schema and value not in schema["enum"]:
        emit(path, "Value not in contract enumeration")
    if "const" in schema and value != schema["const"]:
        emit(path, "Value differs from contract constant")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                emit(child(name), "Required field missing")
        for name, item in value.items():
            if name in properties:
                errors.extend(diagnostics(properties[name], item, child(name)))
            elif schema.get("additionalProperties") is False:
                emit(child(name), "Unexpected field")
    if isinstance(value, str) and len(value) < schema.get("minLength", 0):
        emit(path, "String shorter than contract minimum")
    if type(value) is int and "minimum" in schema and value < schema["minimum"]:
        emit(path, "Integer below contract minimum")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            emit(path, "Array shorter than contract minimum")
        if "items" in schema:
            for i, item in enumerate(value):
                errors.extend(diagnostics(schema["items"], item, child(i)))
    if "oneOf" in schema and sum(not diagnostics(option, value, path) for option in schema["oneOf"]) != 1:
        emit(path, "Value must match exactly one contract alternative")
    for clause in schema.get("allOf", []):
        errors.extend(diagnostics(clause, value, path))
    if "if" in schema:
        branch = "else" if diagnostics(schema["if"], value, path) else "then"
        if branch in schema:
            errors.extend(diagnostics(schema[branch], value, path))
    return errors


def draft_view(row):
    """Receipt values are controller-owned, never validated as agent claims.

    The semantic evidence validator recomputes them on live files or validates
    sealed historical receipts; strip only that field for draft shape checking.
    """
    if not isinstance(row, dict) or not isinstance(row.get("evidence"), list):
        return row
    return {**row, "evidence": [({k: v for k, v in anchor.items() if k != "receipt"}
                                if isinstance(anchor, dict) else anchor)
                               for anchor in row["evidence"]]}
