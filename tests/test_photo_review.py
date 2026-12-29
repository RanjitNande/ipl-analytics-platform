"""Synthetic review evidence. No acquisition or local data required."""

import json

import pytest

from data_collection import photo_review as review
from data_collection.sources import AcquisitionError


def test_distinct_players_and_unknown_rates():
    result = review.summary({"a", "b"} | {"b"}, {"a", "c"}, {"a"})
    assert result["players"] == 2 and result["profile_percent"] == result["photo_percent"] == 50
    assert review.summary(set(), set(), set())["photo_percent"] is None
    assert review.summary({"a"}, set(), set())["photo_percent"] == 0


def test_associate_side_excludes_opponents_and_disputed_ids():
    raw = json.dumps({"info": {"players": {"India": ["A"], "Nepal": ["B", "C"]},
                               "registry": {"people": {"A": "a", "B": "b", "C": "c"}}}}).encode()
    assert review.associate_players({"India", "Nepal"}, {"a", "b"}, raw) == {"b"}
    with pytest.raises(AcquisitionError):
        review.associate_players({"India", "Kenya"}, {"a", "b"}, raw)


def test_no_assumed_status_for_unlisted_or_composite_teams():
    assert not review.associate_players({"Barbados", "ICC World XI", "Unknown"}, {"a"}, b"")
    assert review.associate_players({"Zambia", "Timor-Leste"}, {"b"}, b"") == {"b"}


@pytest.mark.parametrize("grant,reason", [("GODL-India", "government_terms"),
                                         ("Public domain", "public_domain_label"),
                                         ("CC0", "other_terms")])
def test_missing_grant_links_remain_on_hold(grant, reason):
    page = {"pageid": 1, "imageinfo": [{"extmetadata": {"LicenseShortName": {"value": grant}}}]}
    assert review.rights_reason(page, set()) == reason
    assert review.rights_reason(page, {1}) == "manual_permission"


def test_title_and_page_counts_cannot_be_interchanged():
    rows = {str(i): dict(page_id=i, outcome="rights_hold") for i in range(1338)}
    rows.update({str(i): dict(page_id=None, outcome="unavailable") for i in range(1338, 1354)})
    rows["1"]["page_id"] = 0
    with pytest.raises(AcquisitionError, match="Repeated"):
        review.reconcile(rows, [])
    rows["1"].update(page_id=1, outcome="unavailable")
    with pytest.raises(AcquisitionError, match="mismatch"):
        review.reconcile(rows, [])


def test_backlog_cursor_skips_completed_ids_and_rejects_wrong_queue(tmp_path, monkeypatch):
    ids = [f"{n:08x}" for n in range(27)]
    queue = {pid: dict(action="check_category") for pid in reversed(ids)}
    queue["ffffffff"] = dict(action="resolve_identity")
    monkeypatch.setattr(review, "read_private", lambda *_: dict(players=queue))
    assert review.batch(tmp_path, "check_category", None) == ids[:25]
    assert review.batch(tmp_path, "check_category", ids[24]) == ids[25:]
    assert not review.batch(tmp_path, "check_category", ids[-1])
    with pytest.raises(AcquisitionError):
        review.batch(tmp_path, "check_category", "ffffffff")
