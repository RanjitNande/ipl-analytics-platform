"""Stadium identity, approved views and Commons discovery."""

from types import SimpleNamespace

import pytest

from common.security import AcquisitionError
from data_collection import (
    photo_review, photos, portraits, stadiums,
    wikimedia as wm,
)


def image_page():
    metadata = dict(Artist="Test author", Credit="Own work", LicenseShortName="CC BY-SA 4.0",
                    LicenseUrl="https://creativecommons.org/licenses/by-sa/4.0/",
                    Categories="Test Oval")
    info = dict(extmetadata={k: {"value": v} for k, v in metadata.items()},
                width=1200, height=800, thumbwidth=1280, size=9000, mime="image/jpeg",
                sha1="a" * 40, timestamp="2024-04-01",
                url="https://upload.wikimedia.org/wikipedia/commons/a/ab/Oval.jpg")
    page = dict(pageid=32, ns=6, title="File:Oval.jpg", imagerepository="local",
                lastrevid=42, imageinfo=[info], evidence={})
    rev = dict(revid=42, slots=dict(main=dict(content="{{own}} {{self|cc-by-sa-4.0}}")))
    return page, rev


def test_no_cross_use_of_player_cache():
    assert stadiums.StadiumClient.cache != wm.Client.cache


@pytest.mark.parametrize("field", ["Restrictions", "LicenseUrl", "NonFree", "Attribution"])
def test_uncleared_rights_stop_retrieval(field):
    page, rev = image_page()
    assert stadiums.source(page, rev)["creator"] == "Test author"
    page["imageinfo"][0]["extmetadata"][field] = dict(value="true")
    with pytest.raises(AcquisitionError):
        stadiums.source(page, rev)


def test_revision_or_ownership_change():
    page, rev = image_page()
    with pytest.raises(AcquisitionError):
        stadiums.source(page, dict(rev, revid=43))
    rev["slots"]["main"]["content"] = "{{cc-by-sa-4.0}}"
    with pytest.raises(AcquisitionError):
        stadiums.source(page, rev)


def test_article_requires_correct_ground_and_coordinates():
    sample = dict(venue_id="aaaaaaaa", cricinfo="123", wikidata="Q1", city="Test City")
    venue = dict(identifier="aaaaaaaa", key_cricinfo="123", cities=["Test City"])
    rev = dict(revid=1, slots=dict(main=dict(content="https://www.espncricinfo.com/ci/content/ground/123.html")))
    article = dict(revisions=[rev], pageprops={"wikibase_item": "Q1"}, title="Test Oval",
                   coordinates=[dict(lat=1, lon=2)])
    row = {k: {"value": v} for k, v in dict(
        ground="http://www.wikidata.org/entity/Q1", coord="Point(2 1)", countryLabel="Test",
        rev="2", article="https://en.wikipedia.org/wiki/Test_Oval", cat="Test Oval").items()}
    page, _ = image_page()
    assert stadiums.pilot_venue(sample, venue, article, [row], page)["longitude"] == 2
    for change in (dict(city="Other"), dict(cricinfo="12"), dict(wikidata="Q2")):
        with pytest.raises(AcquisitionError):
            stadiums.pilot_venue(dict(sample, **change), venue, article, [row], page)
    with pytest.raises(AcquisitionError):
        stadiums.pilot_venue(sample, venue, article, [dict(row, cat={"value": "Other"})], page)
    with pytest.raises(AcquisitionError):
        stadiums.pilot_venue(sample, venue, article, [dict(row, coord={"value": "Point(1 2)"})], page)


@pytest.mark.parametrize("original,actual,accepted", [(False, 637, True), (True, 637, False), (False, 636, False)])
def test_rounding_is_bounded_and_only_for_resized_media(monkeypatch, original, actual, accepted):
    def decode(raw, item):
        if item["height_px"] != actual:
            raise ValueError("wrong height")

    monkeypatch.setattr(stadiums.photos, "decode", decode)
    item = dict(width_px=960, height_px=638, url="full" if original else "small", original_image_url="full")
    if accepted:
        stadiums.validate(b"fixture", item)
        assert item["height_px"] == actual and item["reported_height"] == 638
    else:
        with pytest.raises(ValueError):
            stadiums.validate(b"fixture", item)


def ground():
    article = dict(pageid=4, title="Test Oval", pageprops={"wikibase_item": "Q1"},
                   revisions=[dict(revid=2, slots=dict(main=dict(
                       content="Cricket https://cricinfo.com/content/ground/42.html")))])
    row = {k: {"value": v} for k, v in dict(
        coord="Point(2 1)", rev="3", article="https://en.wikipedia.org/wiki/Test_Oval").items()}
    return article, row


def test_no_name_only_or_competing_assignment():
    article, row = ground()
    venues = {"aaaaaaaa": dict(key_cricinfo="42"), "bbbbbbbb": dict(key_cricinfo="1")}
    result = stadiums.venue_profiles(venues, {"Q1": article}, {"Q1": [row]}, [])
    assert result["aaaaaaaa"]["profile"]["country_claims"] == []
    assert "profile" not in result["bbbbbbbb"]
    other = dict(article, pageprops={"wikibase_item": "Q2"})
    result = stadiums.venue_profiles(venues, {"Q1": article, "Q2": other}, {"Q1": [row]}, [])
    assert result["aaaaaaaa"]["status"] == "competing identities"
    article["revisions"][0]["slots"]["main"]["content"] += " https://cricinfo.com/content/ground/1"
    assert stadiums.ground_id(article, {"42": "aaaaaaaa"}) is None


def test_delhi_hold_even_with_id():
    article, row = ground()
    result = stadiums.venue_profiles({"eef26f35": dict(key_cricinfo="42")}, {"Q1": article}, {"Q1": [row]}, [])
    assert "profile" not in result["eef26f35"]


@pytest.mark.parametrize("field,value", [("article", "https://example.org"), ("coord", "Point(181 0)"),
                                         ("id", "43"), ("coord", "Point(2 91)")])
def test_reject_conflicting_location(field, value):
    article, row = ground()
    row[field] = dict(value=value)
    with pytest.raises(AcquisitionError):
        stadiums.location(article, [row], "42")


def test_distinct_venue_denominators():
    result = stadiums.totals({"1": dict(profile={}, views=[1, 2]), "2": dict(views=[])})
    assert result["with_photos"] == result["without_photos"] == result["multiple"] == 1
    assert result["photographs"] == 2 and result["percentage"] == 50
    assert stadiums.totals({})["percentage"] is None


def test_mismatched_licence_suffix():
    page, rev = image_page()
    rev["slots"]["main"]["content"] = "{{own}} {{self|cc-by-sa-4.0-nc}}"
    with pytest.raises(AcquisitionError):
        stadiums.source(page, rev)


def test_exclude_unlinked_and_unreviewed_media():
    page, _ = image_page()
    article, _ = ground()
    profile = dict(images=[], categories=[])
    assert stadiums.classify(page, {}) == ("no revision review", {})
    with pytest.raises(AcquisitionError):
        stadiums.association(profile, article, page, {4: {"Other.jpg"}})
    assert stadiums.association(profile, article, page, {4: {"Oval.jpg"}}) == "article illustration"


def test_wrong_subject_cannot_assign_view():
    decision = dict(venue_id="aaaaaaaa", wikidata="Q1", view="night", caption="Lights")
    row = dict(register=dict(identifier="aaaaaaaa"), profile=dict(wikidata="Q2"))
    with pytest.raises(AcquisitionError):
        stadiums.assign({}, decision, row, {}, {}, {}, {})


def test_reject_changed_response(tmp_path, monkeypatch):
    review = dict(responses=[dict(path=str(stadiums.CACHE / "test.json"), hash="a" * 64)])
    monkeypatch.setattr(stadiums, "read", lambda *args: b"changed")
    with pytest.raises(AcquisitionError, match="Changed venue response"):
        list(stadiums.documents(tmp_path, review))


def test_multiple_matches_and_legacy_wpl_do_not_inflate_coverage():
    match = dict(path="data/bronze/matches/leagues/wpl/2024/example.json",
                 competition="one", format="T20", venue_id="a")
    groups = stadiums.breakdown({"1": match, "2": match}, {"a": dict(profile={}, views=[1, 2])})
    assert groups["gender"]["women"]["with_photos"] == 1
    assert groups["competition"]["one"]["photographs"] == 2
    assert groups["decade"]["2020s"]["percentage"] == 100
    with pytest.raises(AcquisitionError):
        stadiums.breakdown({"3": dict(match, path="data/bronze/matches/leagues/x/2024/test.json")}, {})


def test_review_pin_beats_a_replaced_receipt(tmp_path, monkeypatch):
    raw = b"unapproved"
    transfer = dict(url="resized", file_size=len(raw), content_type="image/jpeg", sha256=wm.sha(raw))
    item = dict(url="resized", original_image_url="original", mime_type="image/jpeg")
    monkeypatch.setattr(stadiums, "read_private", lambda *args: transfer)
    monkeypatch.setattr(stadiums, "read", lambda *args: raw)
    with pytest.raises(AcquisitionError, match="Changed reviewed photograph"):
        stadiums.verify_file(tmp_path, 1, dict(receipt_hash="test", sha256="old"), item, set())


def test_gallery_escapes_source_text_and_loads_locally():
    item = dict(local_path="data/bronze/images/stadiums/test/view.jpg", display="<script>",
                source_page_url="https://commons.wikimedia.org/?curid=123", view="ground",
                caption='test "caption"', country=None, city=None, width_px=1000, height_px=600,
                creator="Tester", title="Test", license_url="https://creativecommons.org/licenses/by/4.0/",
                license_name="CC BY 4.0", venue_id="a", register={"matches": 0}, latitude=1, longitude=2,
                wikidata="Q123", article="https://en.wikipedia.org/wiki/Test", cricinfo="123")
    html = stadiums.gallery([item], expanded=True).decode()
    assert "<script>" not in html and "&lt;script&gt;" in html and "None" not in html
    assert '<img src="../../bronze/images/stadiums/test/view.jpg" loading="lazy"' in html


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
    assert not photos.sitelinks(client, {PID: subject()})[0]
    row["rev"]["value"] = "1"
    assert photos.sitelinks(client, {PID: subject()})[0] == {NAME: PID}
    with pytest.raises(AcquisitionError, match="Duplicate"):
        photos.sitelinks(client, {PID: subject(), "another": subject()})
    row["p"]["value"] = "Q999"
    with pytest.raises(AcquisitionError, match="Unexpected"):
        photos.sitelinks(client, {PID: subject()})


def test_article_requires_round_trip_and_safe_files():
    article = dict(title=NAME, ns=0, pageprops=dict(wikibase_item="Q999"),
                   images=[dict(ns=6, title="File:" + t) for t in
                           [TITLE, TITLE, "bad|pipe.jpg", "../path.jpg", "vector.svg"]])
    client = response(dict(query=dict(pages=[article])))
    assert not photos.article_files(client, {PID: subject()}, {NAME: PID})[0]
    article["pageprops"]["wikibase_item"] = "Q123"
    assert photos.article_files(client, {PID: subject()}, {NAME: PID})[0] == {PID: {TITLE}}


def test_category_matches_are_only_leads():
    title = NAME + ".jpg"
    assert photos.regional_leads({PID: subject(), "two": subject()}, {title})[title] == {PID, "two"}
    review = dict(rights_holds=[], visual_rejections=[])
    page = file_page()
    for owners, regional, expected in [
            ({PID, "two"}, False, "shared_subject"), ({PID}, True, "identity_hold"),
            ({PID}, False, "unconfirmed_portrait_or_kit")]:
        assert photo_review.outcome(page, owners, {PID: subject()}, regional, review) == expected
    review["visual_rejections"].append(5)
    assert photo_review.outcome(page, {PID}, {}, False, review) == "visual_rejection"
    assert photo_review.outcome({"missing": True}, {PID}, {}, False, review) == "unavailable"


def test_restriction_and_resolution_are_separate():
    page = file_page()
    review = dict(rights_holds=[], visual_rejections=[])
    page["imageinfo"][0]["height"] = 799
    assert photo_review.outcome(page, {PID}, {PID: subject()}, False, review) == "low_resolution"
    page["imageinfo"][0]["extmetadata"]["LicenseUrl"]["value"] = "https://example.org/"
    assert photo_review.outcome(page, {PID}, {PID: subject()}, False, review) == "rights_hold"


def test_busy_does_not_become_empty_search(monkeypatch):
    waits = []
    calls = []

    def query(url, name, **kwargs):
        calls.append(url)
        if len(calls) <= 2:
            raise wm.Busy("busy")
        return dict(query=dict(search=[dict(ns=6, title="File:" + TITLE)])), dict(path="fixture")

    monkeypatch.setattr(photos.time, "sleep", waits.append)
    client = SimpleNamespace(metadata=query)
    terms = photos.RETRY[:2]
    names, refs, pending = photos.retry_searches(client, terms)
    assert names == {TITLE} and len(refs) == 1 and pending == [terms[0]]
    assert waits == [6] and len(calls) == 3 and calls[0] == calls[1] != calls[2]
    with pytest.raises(AcquisitionError):
        photos.retry_searches(client, ("unapproved",))


def test_no_live_replay_and_no_changed_snapshot(tmp_path, monkeypatch):
    with pytest.raises(AcquisitionError, match="Offline"):
        photo_review.catalogue(SimpleNamespace(online=True), {}, {})
    monkeypatch.setattr(photos, "read", lambda *_: b"{}")
    with pytest.raises(AcquisitionError, match="Changed"):
        photos.original(tmp_path, "data/example.json", "0" * 64)


def test_busy_or_unexpected_continuation_never_cached(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir(mode=0o700)
    monkeypatch.setattr(wm, "preflight", lambda *_: 64 * wm.MIB)
    client = wm.Client(tmp_path, True)
    url = photos.COMMONS + "action=query"
    for body, error in [({"error": {"code": "cirrussearch-too-busy-error"}}, wm.Busy),
                        ({"continue": {}}, AcquisitionError)]:
        monkeypatch.setattr(client, "request", lambda _: (wm.encode(body), {}))
        with pytest.raises(error):
            client.metadata(url, "fixture")
    assert not list((tmp_path / "data").rglob("*.json"))


def test_infobox_must_bind_identifier_and_file():
    box = "{{Infobox cricketer\n| image = " + TITLE + "\n| source = https://www.espncricinfo.com/ci/content/player/12345.html\n}}"
    caption = dict(ns=0, title=NAME, revisions=[dict(slots=dict(main=dict(content=box)))])
    assert photo_review.infobox(subject(), TITLE, caption)
    assert not photo_review.infobox(subject(), "other.jpg", caption)
    assert not photo_review.infobox(dict(subject(), external={"key_cricinfo": "1234"}), TITLE, caption)
    assert not photo_review.infobox(subject(), TITLE, dict(caption, title="Another person"))


def test_exact_rights_and_subject_required():
    person, page = subject(), file_page()
    source = portraits.source(person, page, page["evidence"])
    revision = dict(revid=8, slots=dict(main=dict(content="{{own}} {{self|cc-zero}}")))
    args = (person, page, {PID}, {NAME: PID}, dict(source=source), {5: revision}, {})
    assert photo_review.confirm(*args) == source
    revision["revid"] = 7
    with pytest.raises(AcquisitionError, match="permission"):
        photo_review.confirm(*args)
    revision["revid"] = 8
    revision["slots"]["main"]["content"] = "{{own}}"
    with pytest.raises(AcquisitionError, match="permission"):
        photo_review.confirm(*args)
    with pytest.raises(AcquisitionError, match="owner"):
        photo_review.confirm(person, page, {"another"}, *args[3:])
    with pytest.raises(AcquisitionError, match="subject"):
        photo_review.confirm(person, page, {PID}, {NAME: "another"}, *args[4:])


@pytest.mark.parametrize("host", ["en.wikipedia.org.evil.example", "example.org", "en.wikipedia.org:443"])
def test_english_api_requires_exact_host(host):
    with pytest.raises(AcquisitionError):
        wm.endpoint("https://" + host + "/w/api.php?action=query", False)
