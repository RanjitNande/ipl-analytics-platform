"""Synthetic checks for the offline stadium snapshot. No live data required."""

import pytest

from data_collection import stadiums, wikimedia
from data_collection import venue_coverage as coverage
from data_collection.sources import AcquisitionError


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
    assert stadiums.StadiumClient.cache != wikimedia.Client.cache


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
    assert stadiums.profile(sample, venue, article, [row], page)["longitude"] == 2
    for change in (dict(city="Other"), dict(cricinfo="12"), dict(wikidata="Q2")):
        with pytest.raises(AcquisitionError):
            stadiums.profile(dict(sample, **change), venue, article, [row], page)
    with pytest.raises(AcquisitionError):
        stadiums.profile(sample, venue, article, [dict(row, cat={"value": "Other"})], page)
    with pytest.raises(AcquisitionError):
        stadiums.profile(sample, venue, article, [dict(row, coord={"value": "Point(1 2)"})], page)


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
    result = coverage.profiles(venues, {"Q1": article}, {"Q1": [row]}, [])
    assert result["aaaaaaaa"]["profile"]["country_claims"] == []
    assert "profile" not in result["bbbbbbbb"]
    other = dict(article, pageprops={"wikibase_item": "Q2"})
    result = coverage.profiles(venues, {"Q1": article, "Q2": other}, {"Q1": [row]}, [])
    assert result["aaaaaaaa"]["status"] == "competing identities"
    article["revisions"][0]["slots"]["main"]["content"] += " https://cricinfo.com/content/ground/1"
    assert coverage.ground_id(article, {"42": "aaaaaaaa"}) is None


def test_delhi_hold_even_with_id():
    article, row = ground()
    result = coverage.profiles({"eef26f35": dict(key_cricinfo="42")}, {"Q1": article}, {"Q1": [row]}, [])
    assert "profile" not in result["eef26f35"]


@pytest.mark.parametrize("field,value", [("article", "https://example.org"), ("coord", "Point(181 0)"),
                                         ("id", "43"), ("coord", "Point(2 91)")])
def test_reject_conflicting_location(field, value):
    article, row = ground()
    row[field] = dict(value=value)
    with pytest.raises(AcquisitionError):
        coverage.location(article, [row], "42")


def test_distinct_venue_denominators():
    result = coverage.totals({"1": dict(profile={}, views=[1, 2]), "2": dict(views=[])})
    assert result["with_photos"] == result["without_photos"] == result["multiple"] == 1
    assert result["photographs"] == 2 and result["percentage"] == 50
    assert coverage.totals({})["percentage"] is None


def test_mismatched_licence_suffix():
    page, rev = image_page()
    rev["slots"]["main"]["content"] = "{{own}} {{self|cc-by-sa-4.0-nc}}"
    with pytest.raises(AcquisitionError):
        stadiums.source(page, rev)


def test_exclude_unlinked_and_unreviewed_media():
    page, _ = image_page()
    article, _ = ground()
    profile = dict(images=[], categories=[])
    assert coverage.classify(page, {}) == ("no revision review", {})
    with pytest.raises(AcquisitionError):
        coverage.association(profile, article, page, {4: {"Other.jpg"}})
    assert coverage.association(profile, article, page, {4: {"Oval.jpg"}}) == "article illustration"


def test_wrong_subject_cannot_assign_view():
    decision = dict(venue_id="aaaaaaaa", wikidata="Q1", view="night", caption="Lights")
    row = dict(register=dict(identifier="aaaaaaaa"), profile=dict(wikidata="Q2"))
    with pytest.raises(AcquisitionError):
        coverage.assign({}, decision, row, {}, {}, {}, {})


def test_reject_changed_response(tmp_path, monkeypatch):
    review = dict(responses=[dict(path=str(stadiums.CACHE / "test.json"), hash="a" * 64)])
    monkeypatch.setattr(coverage, "read", lambda *args: b"changed")
    with pytest.raises(AcquisitionError, match="Changed venue response"):
        list(coverage.documents(tmp_path, review))



def test_multiple_matches_and_legacy_wpl_do_not_inflate_coverage():
    match = dict(path="data/bronze/matches/leagues/wpl/2024/example.json",
                 competition="one", format="T20", venue_id="a")
    groups = coverage.breakdown({"1": match, "2": match}, {"a": dict(profile={}, views=[1, 2])})
    assert groups["gender"]["women"]["with_photos"] == 1
    assert groups["competition"]["one"]["photographs"] == 2
    assert groups["decade"]["2020s"]["percentage"] == 100
    with pytest.raises(AcquisitionError):
        coverage.breakdown({"3": dict(match, path="data/bronze/matches/leagues/x/2024/test.json")}, {})


def test_review_pin_beats_a_replaced_receipt(tmp_path, monkeypatch):
    raw = b"unapproved"
    transfer = dict(url="resized", file_size=len(raw), content_type="image/jpeg", sha256=wikimedia.sha(raw))
    item = dict(url="resized", original_image_url="original", mime_type="image/jpeg")
    monkeypatch.setattr(coverage, "read_private", lambda *args: transfer)
    monkeypatch.setattr(coverage, "read", lambda *args: raw)
    with pytest.raises(AcquisitionError, match="Changed reviewed photograph"):
        coverage.verify_file(tmp_path, 1, dict(receipt_hash="test", sha256="old"), item, set())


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
