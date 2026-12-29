"""Isolated article, rights, replay and retry checks with synthetic evidence."""

from types import SimpleNamespace

import pytest

from data_collection import discovery, expansion, portraits, wikimedia as wm
from data_collection.sources import AcquisitionError

PID = "012abcde"
NAME = "Example Player"
TITLE = "Example jersey.jpg"


def subject():
    return dict(player_id=PID, register_name=NAME, unique_name=NAME, matched_by=["P2697"],
                wikidata="Q123", status="linked", group="roster", photo_status="missing",
                profile=dict(name=[NAME], revision=["1"], P2697=["12345"], year=["1980"]),
                external=dict(key_cricinfo="12345"))


def file_page():
    fields = dict(LicenseShortName="CC0", Artist="Creator", Credit="Own work",
                  LicenseUrl="https://creativecommons.org/publicdomain/zero/1.0/",
                  DateTimeOriginal="2023-03-01", ImageDescription=NAME)
    info = dict(width=600, height=800, thumbwidth=960, size=4567, mime="image/jpeg",
                url="https://upload.wikimedia.org/wikipedia/commons/a/ab/Example_jersey.jpg",
                timestamp="2023-03-01", sha1="a" * 40,
                extmetadata={key: dict(value=value) for key, value in fields.items()})
    return dict(ns=6, title="File:" + TITLE, pageid=5, lastrevid=8, imagerepository="local",
                evidence={"path": "fixture"}, imageinfo=[info])


def response(doc):
    return SimpleNamespace(metadata=lambda *_args, **_kwargs: (doc, {}))


def test_revision_and_ownership():
    row = dict(p=dict(value="http://www.wikidata.org/entity/Q123"), rev=dict(value="2"),
               title=dict(value=NAME))
    client = response(dict(results=dict(bindings=[row])))
    assert not discovery.sitelinks(client, {PID: subject()})[0]
    row["rev"]["value"] = "1"
    assert discovery.sitelinks(client, {PID: subject()})[0] == {NAME: PID}
    with pytest.raises(AcquisitionError, match="Duplicate"):
        discovery.sitelinks(client, {PID: subject(), "another": subject()})
    row["p"]["value"] = "Q999"
    with pytest.raises(AcquisitionError, match="Unexpected"):
        discovery.sitelinks(client, {PID: subject()})


def test_article_requires_round_trip_and_safe_files():
    article = dict(title=NAME, ns=0, pageprops=dict(wikibase_item="Q999"),
                   images=[dict(ns=6, title="File:" + t) for t in
                           [TITLE, TITLE, "bad|pipe.jpg", "../path.jpg", "vector.svg"]])
    client = response(dict(query=dict(pages=[article])))
    assert not discovery.article_files(client, {PID: subject()}, {NAME: PID})[0]
    article["pageprops"]["wikibase_item"] = "Q123"
    assert discovery.article_files(client, {PID: subject()}, {NAME: PID})[0] == {PID: {TITLE}}


def test_category_matches_are_only_leads():
    title = NAME + ".jpg"
    assert discovery.regional_leads({PID: subject(), "two": subject()}, {title})[title] == {PID, "two"}
    review = dict(rights_holds=[], visual_rejections=[])
    page = file_page()
    for owners, regional, expected in [
            ({PID, "two"}, False, "shared_subject"), ({PID}, True, "identity_hold"),
            ({PID}, False, "unconfirmed_portrait_or_kit")]:
        assert expansion.outcome(page, owners, {PID: subject()}, regional, review) == expected
    review["visual_rejections"].append(5)
    assert expansion.outcome(page, {PID}, {}, False, review) == "visual_rejection"
    assert expansion.outcome({"missing": True}, {PID}, {}, False, review) == "unavailable"


def test_restriction_and_resolution_are_separate():
    page = file_page()
    review = dict(rights_holds=[], visual_rejections=[])
    page["imageinfo"][0]["height"] = 799
    assert expansion.outcome(page, {PID}, {PID: subject()}, False, review) == "low_resolution"
    page["imageinfo"][0]["extmetadata"]["LicenseUrl"]["value"] = "https://example.org/"
    assert expansion.outcome(page, {PID}, {PID: subject()}, False, review) == "rights_hold"


def test_busy_does_not_become_empty_search(monkeypatch):
    waits = []
    calls = []

    def query(url, name, **kwargs):
        calls.append(url)
        if len(calls) <= 2:
            raise wm.Busy("busy")
        return dict(query=dict(search=[dict(ns=6, title="File:" + TITLE)])), dict(path="fixture")

    monkeypatch.setattr(discovery.time, "sleep", waits.append)
    client = SimpleNamespace(metadata=query)
    terms = discovery.RETRY[:2]
    names, refs, pending = discovery.retry_searches(client, terms)
    assert names == {TITLE} and len(refs) == 1 and pending == [terms[0]]
    assert waits == [6] and len(calls) == 3 and calls[0] == calls[1] != calls[2]
    with pytest.raises(AcquisitionError):
        discovery.retry_searches(client, ("unapproved",))


def test_no_live_replay_and_no_changed_snapshot(tmp_path, monkeypatch):
    with pytest.raises(AcquisitionError, match="Offline"):
        expansion.catalogue(SimpleNamespace(online=True), {}, {})
    monkeypatch.setattr(discovery, "read", lambda *_: b"{}")
    with pytest.raises(AcquisitionError, match="Changed"):
        discovery.original(tmp_path, "data/example.json", "0" * 64)


def test_busy_or_unexpected_continuation_never_cached(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir(mode=0o700)
    monkeypatch.setattr(wm, "preflight", lambda *_: 64 * wm.MIB)
    client = wm.Client(tmp_path, True)
    url = discovery.COMMONS + "action=query"
    for body, error in [({"error": {"code": "cirrussearch-too-busy-error"}}, wm.Busy),
                        ({"continue": {}}, AcquisitionError)]:
        monkeypatch.setattr(client, "request", lambda _: (wm.encode(body), {}))
        with pytest.raises(error):
            client.metadata(url, "fixture")
    assert not list((tmp_path / "data").rglob("*.json"))


def test_infobox_must_bind_identifier_and_file():
    box = "{{Infobox cricketer\n| image = " + TITLE + "\n| source = https://www.espncricinfo.com/ci/content/player/12345.html\n}}"
    caption = dict(ns=0, title=NAME, revisions=[dict(slots=dict(main=dict(content=box)))])
    assert expansion.infobox(subject(), TITLE, caption)
    assert not expansion.infobox(subject(), "other.jpg", caption)
    assert not expansion.infobox(dict(subject(), external={"key_cricinfo": "1234"}), TITLE, caption)
    assert not expansion.infobox(subject(), TITLE, dict(caption, title="Another person"))


def test_exact_rights_and_subject_required():
    person, page = subject(), file_page()
    source = portraits.source(person, page, page["evidence"])
    revision = dict(revid=8, slots=dict(main=dict(content="{{own}} {{self|cc-zero}}")))
    args = (person, page, {PID}, {NAME: PID}, dict(source=source), {5: revision}, {})
    assert expansion.confirm(*args) == source
    revision["revid"] = 7
    with pytest.raises(AcquisitionError, match="permission"):
        expansion.confirm(*args)
    revision["revid"] = 8
    revision["slots"]["main"]["content"] = "{{own}}"
    with pytest.raises(AcquisitionError, match="permission"):
        expansion.confirm(*args)
    with pytest.raises(AcquisitionError, match="owner"):
        expansion.confirm(person, page, {"another"}, *args[3:])
    with pytest.raises(AcquisitionError, match="subject"):
        expansion.confirm(person, page, {PID}, {NAME: "another"}, *args[4:])


@pytest.mark.parametrize("host", ["en.wikipedia.org.evil.example", "example.org", "en.wikipedia.org:443"])
def test_english_api_requires_exact_host(host):
    with pytest.raises(AcquisitionError):
        wm.endpoint("https://" + host + "/w/api.php?action=query", False)
