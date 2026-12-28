"""Small synthetic coverage cases. No provider requests or real archives."""

import hashlib
import json

import pytest

from data_collection import competitions as c
from data_collection.sources import AcquisitionError


def game(name="The Ashes", number=1, **changes):
    info = dict(event={"name": name, "match_number": number}, dates=["2023-07-01"],
                teams=["England", "Australia"], gender="male", team_type="international",
                match_type="Test", match_type_number=123, season="2023", outcome={"result": "draw"})
    info.update(changes)
    return c.fixture(info, 100)


@pytest.mark.parametrize("label,expected", [
    ("World T20", "Men's T20 World Cup"), ("Women's World T20", "Women's T20 World Cup"),
    ("ICC World Cup", "Men's ODI World Cup"), ("ICC World Cup Qualifiers", "Men's ODI World Cup Qualifier"),
    ("East Asia Cup", "East Asia Cup"), ("Marsh Sheffield Shield", "Sheffield Shield")])
def test_aliases(label, expected):
    assert c.family("1", game(label)) == expected


def test_exact_trophy_scope():
    row = game("Australia in India Test Series", teams=["India", "Australia"], season="2016/17")
    assert c.family("1062573", row) == "Border-Gavaskar Trophy"
    assert c.family("7", row) == "Australia in India Test Series"
    with pytest.raises(AcquisitionError):
        c.family("1062573", game())


def test_no_event():
    row = game(event={})
    assert c.family("1", row) != c.family("2", row)


@pytest.mark.parametrize("kind,status", [("IT20", "non_official"), ("T20", "provider_numbered"),
                                         ("ODM", "unknown")])
def test_classification(kind, status):
    assert game(match_type=kind)["status"] == status


def test_warm_up():
    assert game("Cup Warm-up", match_type="ODI")["status"] == "warm_up"


def test_no_result_not_cancellation():
    row = game(outcome={"result": "no result"})
    summary = c.summarize({"1": row}, ["1"])
    assert summary["observed_play"] == summary["no_result"] == 1
    assert summary["cancelled"] is summary["played"] is summary["abandoned"] is None
    assert summary["scheduled"] is summary["percentage"] is None
    assert summary["level_counts"] == dict(L1=1, L2=0, L3=0, L4=0)


def test_duplicate():
    with pytest.raises(AcquisitionError):
        c.summarize({"1": game()}, ["1", "1"])


@pytest.mark.parametrize("size", [True, None, 0, 1, -1])
def test_invalid_denominator(size):
    with pytest.raises(AcquisitionError):
        c.coverage(c.summarize({"1": game(), "2": game()}, ["1", "2"]), size, "test")


def test_non_official_denominator():
    with pytest.raises(AcquisitionError):
        c.coverage(c.summarize({"1": game(match_type="IT20")}, ["1"]), 2, "test")


def test_slots():
    games = [game(), game(number=3, teams=["India", "England"])]
    with pytest.raises(AcquisitionError):
        c.league_slots(games, 3)
    games.extend(game(event={"stage": s}) for s in ["Semi Final", "Semi Final", "Final"])
    assert c.league_slots(games, 3) == [2]
    with pytest.raises(AcquisitionError):
        c.league_slots(games + [game(number=2)], 3)


def test_reviewed_series():
    rows = {str(i): game(number=i) for i in range(1, 6)}
    s = c.summarize(rows, list(rows))
    c.review_series("The Ashes", "2023", s, rows)
    assert s["played"] == s["scheduled"] == 5 and s["percentage"] == 100
    rows["5"] = game(number=4)
    with pytest.raises(AcquisitionError):
        c.review_series("The Ashes", "2023", s, rows)


def test_changed_evidence(tmp_path):
    p = tmp_path / "test.json"
    p.write_bytes(b"{}")
    p.chmod(0o400)
    digest = hashlib.sha256(b"{}").hexdigest()
    assert c.read_private(tmp_path, p.name, digest, 10) == {}
    with pytest.raises(AcquisitionError):
        c.read_private(tmp_path, p.name, "0"*64, 10)


def test_forfeit_has_no_inferred_overs():
    assert c.delivery_count([{"forfeited": True}, {"overs": [{"deliveries": [{}]}]}]) == 1
    with pytest.raises(KeyError):
        c.delivery_count([{}])


def test_cycle():
    assert c.edition_period("ICC Intercontinental Cup", game(dates=["2012-09-01"])) == "2011-13"
    assert c.edition_period("The Ashes", game(season="2013/14")) == "2013/14"
    assert c.edition_period("Men's T20 World Cup", game(season="2013/14", dates=["2014-04-06"])) == "2014"


def test_incomplete_series():
    rows = {mid: game(number=number, season="2005")
            for mid, number in zip(sorted(c.TOUR_IDS["The Ashes", "2005"]), (1, 2, 4, 5))}
    s = c.summarize(rows, list(rows))
    c.review_series("The Ashes", "2005", s, rows)
    assert s["played"] == 5 and s["scheduled"] is None and s["observed_play"] == 4
    assert s["missing_slots"] == [3] and s["percentage"] == 80


def test_provisional_group_and_references(monkeypatch):
    monkeypatch.setattr(c, "SERIES", {})
    monkeypatch.setattr(c, "YEARS", {"Men's ODI World Cup": [1987], "Women's ODI World Cup": [1988]})
    rows = {"1": game("Example"), "2": game("Example", number=2)}
    label = "2023 / male / international / Test"
    pilot = dict(cricsheet=dict(by_event_season={"Example": {label: 2}},
                                two_side_labels={"Example": {label: ["Australia", "England"]}}),
                 entities={"ref": dict(gender="women", edition="1988", kind="matches", identity_hold=False,
                                       level="L4", outcome="verified_additional"),
                           "lead": dict(gender="men", edition="1987", kind="matches", level="unaccepted"),
                           "context": dict(kind="tournaments", identity_hold=True)})
    result = c.build(rows, pilot)
    assert result == c.build(dict(reversed(list(rows.items()))), pilot)
    assert result["same_day_review"] == [["1", "2"]]
    by_year = {e["period"]: e for e in result["editions"].values()}
    assert by_year["2023"]["identity"] == "provisional"
    assert by_year["1988"]["references"] == ["ref"] and not by_year["1988"]["matches"]
    assert by_year["1987"]["ambiguous"] == ["lead"] and by_year["1987"]["acquired"] == 0
    assert by_year["1987"]["scheduled"] == 27 and by_year["1987"]["percentage"] is None
    pilot["cricsheet"]["two_side_labels"] = {}
    with pytest.raises(AcquisitionError, match="Legacy"):
        c.build(rows, pilot)


def test_offline_replay(tmp_path, monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace

    monkeypatch.setattr("data_collection.storage.shutil.disk_usage", lambda path: SimpleNamespace(free=50 * c.GIB))
    monkeypatch.setattr("data_collection.storage.available_memory", lambda: 3 * c.GIB)

    (tmp_path / "data").mkdir(mode=0o700)
    monkeypatch.setattr(c, "read_private", lambda *args: {"restrictions": {}})
    monkeypatch.setattr(c, "inventory", lambda *args: nullcontext())
    monkeypatch.setattr(c, "fixtures", lambda *args: ({}, {}))
    monkeypatch.setattr(c, "build", lambda *args: {"synthetic": True})
    with pytest.raises(FileNotFoundError):
        c.run(tmp_path, verify=True)
    path = c.run(tmp_path)
    before = path.stat()
    assert json.loads(path.read_bytes())["synthetic"]
    assert path == c.run(tmp_path) == c.run(tmp_path, verify=True)
    assert path.stat().st_ino == before.st_ino and path.stat().st_mtime_ns == before.st_mtime_ns
    path.chmod(0o600)
    path.write_bytes(b"changed")
    path.chmod(0o400)
    with pytest.raises(AcquisitionError):
        c.run(tmp_path)
    assert path.read_bytes() == b"changed"


def test_tour_scope_is_date_specific():
    label = "Australia Women tour of England"
    row = game(label, gender="female", season="2019", dates=["2019-07-02"])
    assert c.family("7", row) == "Women's Ashes"
    assert c.family("7", dict(row, dates=["2019-08-01"])) == label


def test_ignore_link(tmp_path):
    raw = tmp_path / "raw"
    raw.write_bytes(b"{}")
    raw.chmod(0o400)
    (tmp_path / "link").symlink_to(raw)
    with pytest.raises(AcquisitionError):
        c.read_private(tmp_path, "link", hashlib.sha256(b"{}").hexdigest(), 4)


def test_reference_only_schedule():
    s = c.summarize({}, [])
    c.benchmark("Women's U19 T20 World Cup", "2025", s, {})
    assert s["scheduled"] == 41 and s["acquired"] == 0
    assert s["played"] is s["percentage"] is s["missing_slots"] is None


def test_incompatible_odi_scope():
    rows = {"1": game()}
    with pytest.raises(AcquisitionError, match="World Cup scope"):
        c.benchmark("Men's ODI World Cup", "2023", c.summarize(rows, ["1"]), rows)
