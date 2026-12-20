"""Evaluation rows at rest: the standard "not applicable" automation block is implied, not repeated in every row.

Every row GAICA rules out (NOT_APPLICABLE or REJECT) carries the identical automation block. The file omits it and
reading puts it back, so validation, the sealed contract and every reader see the full row; a row that carries its own
block, or any undecided/APPLY/EVALUATE/DEFER row, is stored as written.
"""
from workflow_facets import AUTOMATION

RULED_OUT = ("NOT_APPLICABLE", "REJECT")


def compact(rows):
    if not isinstance(rows, list):
        return rows
    return [{k: v for k, v in row.items() if k != "automation"}
            if isinstance(row, dict) and row.get("decision") in RULED_OUT and row.get("automation") == AUTOMATION else row
            for row in rows]


def expand(rows):
    if not isinstance(rows, list):
        return rows
    return [{**row, "automation": dict(AUTOMATION)}
            if isinstance(row, dict) and row.get("decision") in RULED_OUT and "automation" not in row else row
            for row in rows]
