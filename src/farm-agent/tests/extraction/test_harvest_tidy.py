"""MUSHY-167: a harvest draft carries only refs a farmer could have meant.

Values below are from the real harvest drafts of 2026-05 to 2026-11.
"""
import pytest

from farm_agent.extraction import state_machine as sm
from farm_agent.extraction.harvest_tidy import tidy_harvest
from farm_agent.extraction.preview_builder import build_confirm_prompt


def _harvest(**kw):
    return {"type": "harvest", "harvest_batch_id": "<UNKNOWN>", "source_block_refs": ["<UNKNOWN>"],
            "qty_g": 240.0, "event_timestamp": "2026-10-14T00:16:29Z", **kw}


CONF = {"qty_g": 0.95, "event_timestamp": 0.9, "harvest_batch_id": 0.1, "source_block_refs": 0.1}


@pytest.mark.parametrize("placeholder", ["<UNKNOWN>", "UNKNOWN", "NEEDS_SEQ"])
def test_placeholders_are_dropped(placeholder):
    draft, conf = tidy_harvest(
        _harvest(harvest_batch_id=placeholder, source_block_refs=[placeholder]), CONF)
    assert "harvest_batch_id" not in draft
    assert "source_block_refs" not in draft
    assert conf == {"qty_g": 0.95, "event_timestamp": 0.9}
    assert "notes" not in draft


def test_a_place_is_kept_as_a_note_not_as_a_block():
    draft, _ = tidy_harvest(_harvest(source_block_refs=["OUTDOOR_LOGS"]), CONF)
    assert "source_block_refs" not in draft
    assert draft["notes"] == "source: OUTDOOR_LOGS"


def test_a_place_already_in_the_notes_is_not_repeated():
    draft, _ = tidy_harvest(
        _harvest(source_block_refs=["OUTDOOR_LOGS"], notes="from the outdoor logs"), CONF)
    assert draft["notes"] == "from the outdoor logs"


def test_real_block_and_its_confidence_survive():
    draft, conf = tidy_harvest(_harvest(source_block_refs=["251215_CAS_18", "CAS"]), CONF)
    assert draft["source_block_refs"] == ["251215_CAS_18"]
    assert conf["source_block_refs"] == 0.1


def test_other_types_and_none_pass_through():
    obs = {"type": "observation", "asset_ref": "<UNKNOWN>"}
    assert tidy_harvest(obs, {"asset_ref": 0.1}) == (obs, {"asset_ref": 0.1})
    assert tidy_harvest(None, None) == (None, None)


def test_input_is_not_mutated():
    original = _harvest()
    tidy_harvest(original, CONF)
    assert original == _harvest()


def test_blockless_harvest_goes_straight_to_confirm():
    """It used to ask for a batch id until the turn cap, then expire unsaved."""
    draft, conf = tidy_harvest(_harvest(), CONF)
    assert sm.should_ask_back(draft, conf, 0.7).ask_back is False
    out = build_confirm_prompt(draft=draft, per_field_confidence=conf, threshold=0.7,
                               required_fields=sm.REQUIRED_FIELDS["harvest"])
    assert "UNKNOWN" not in out
    assert "harvest_batch_id" not in out
    assert "No source block" in out
    assert "Reply YES" in out


def test_unsure_block_is_still_asked_about():
    draft, conf = tidy_harvest(_harvest(source_block_refs=["219_KOY_2"]), CONF)
    assert sm.should_ask_back(draft, conf, 0.7).low_conf_fields == ["source_block_refs"]
