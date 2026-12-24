"""extraction/harvest_tidy.py -- drop the refs a harvest does not have (MUSHY-167).

The tool schema makes the model fill harvest_batch_id and source_block_refs, so
for a harvest with no block (outdoor logs, greenhouse) it invents a value:
"<UNKNOWN>", "NEEDS_SEQ", "OUTDOOR_LOGS", "CAS". The agent then asked the farmer
about it until the turn cap, or failed the commit after their YES.

Fixed here, not in the schema: the schema is pinned to the Node fixture by
tests/test_schema_parity.py.

ASCII-only. No em-dashes.
"""
from __future__ import annotations

import re

_PLACEHOLDER_RE = re.compile(r"unknown|needs_seq|no_parent|^\W*$|^n/?a$|^none$", re.IGNORECASE)


def _words(s: str) -> str:
    return re.sub(r"[\W_]+", " ", s).strip().lower()


def tidy_harvest(draft: dict | None, conf: dict | None) -> tuple[dict | None, dict | None]:
    """Return (draft, per_field_confidence) with invented refs removed.

    A ref with no digit cannot be a block name. If it still says something
    ("OUTDOOR_LOGS") it moves to the notes; a placeholder is dropped. Inputs are
    not mutated. Drafts of any other type pass through unchanged.
    """
    if not isinstance(draft, dict) or draft.get("type") != "harvest":
        return draft, conf
    draft = dict(draft)
    conf = dict(conf or {})

    refs = [r for r in draft.pop("source_block_refs", None) or [] if not _PLACEHOLDER_RE.search(r)]
    blocks = [r for r in refs if re.search(r"\d", r)]
    if blocks:
        draft["source_block_refs"] = blocks
    else:
        conf.pop("source_block_refs", None)
    for place in refs:
        notes = draft.get("notes") or ""
        if place not in blocks and _words(place) not in _words(notes):
            draft["notes"] = (notes + "\n" if notes else "") + "source: " + place

    # Farmers here do not use batch ids, so one is never worth a question.
    conf.pop("harvest_batch_id", None)
    if _PLACEHOLDER_RE.search(draft.get("harvest_batch_id") or ""):
        draft.pop("harvest_batch_id", None)
    return draft, conf
