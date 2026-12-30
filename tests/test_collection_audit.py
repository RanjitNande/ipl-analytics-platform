"""Small synthetic examples of mistakes at the boundaries between releases."""

from collections import Counter

import pytest

from data_collection.collection_audit import check_media, check_people, check_venues
from data_collection.sources import AcquisitionError


def test_players_and_placeholders_are_disjoint():
    roles = {"a": dict(group="roster", match_counts={"roster": 1}),
             "b": dict(group="roster", match_counts={"roster": 2}),
             "c": dict(group="official_only", match_counts={"official": 5})}
    people = {pid: dict(player_id=pid, group="roster", roles=roles[pid]["match_counts"],
                        status="linked", wikidata="Q" + pid) for pid in ("a", "b")}
    image = dict(player_id="a", wikidata="Qa", is_primary=True)
    release = dict(images=[image], missing=["b"])
    check_people(people, roles, release)
    with pytest.raises(AcquisitionError, match="placeholder"):
        check_people(people, roles, dict(release, missing=["a", "b"]))
    with pytest.raises(AcquisitionError, match="owner"):
        check_people(people, roles, dict(release, images=[dict(image, player_id="c")]))
    people["b"]["wikidata"] = "Qa"
    with pytest.raises(AcquisitionError, match="identity"):
        check_people(people, roles, release)


def test_multiple_views_count_once_and_register_only_venues_stay_separate():
    grounds = {"a": dict(register=dict(identifier="a", matches=2), status="linked",
                         profile=dict(wikidata="Q1"), views=[5, 6]),
               "b": dict(register=dict(identifier="b", matches=0), status="unlinked", views=[])}
    views = [dict(venue_id="a", page_id=i, wikidata="Q1", is_primary=i == 5) for i in (5, 6)]
    counts = check_venues(grounds, views, Counter(a=2))
    assert counts["all"]["percentage"] == 50 and counts["match_venues"]["percentage"] == 100
    assert counts["all"]["photographs"] == 2 and counts["all"]["with_photos"] == 1
    with pytest.raises(AcquisitionError, match="Unregistered"):
        check_venues(grounds, views, Counter(a=2, c=1))
    views[1]["is_primary"] = True
    with pytest.raises(AcquisitionError, match="primary"):
        check_venues(grounds, views, Counter(a=2))


@pytest.mark.parametrize("field", ["url", "original_image_url", "page_id", "sha256", "original_sha1"])
def test_player_and_venue_cannot_share_source(tmp_path, field):
    def item(n):
        return dict(url=n, original_image_url=n, page_id=n, sha256=n, original_sha1=n, local_path=n)

    with pytest.raises(AcquisitionError, match="Repeated photo"):
        check_media(tmp_path, [item(1)], [dict(item(2), **{field: 1})])


def test_unlisted_stadium_photo_fails(tmp_path):
    folder = tmp_path / "data/bronze/images/stadiums"
    folder.mkdir(parents=True)
    (folder / "extra.jpg").write_bytes(b"fixture")
    with pytest.raises(AcquisitionError, match="Unexpected stadium"):
        check_media(tmp_path, [], [])


@pytest.mark.parametrize("layer", ["silver", "gold"])
def test_data_layers_reject_images(tmp_path, layer):
    folder = tmp_path / "data" / layer / "nested"
    folder.mkdir(parents=True)
    (folder / "portrait.JPEG").write_bytes(b"fixture")
    with pytest.raises(AcquisitionError, match="image in a data layer"):
        check_media(tmp_path, [], [])
