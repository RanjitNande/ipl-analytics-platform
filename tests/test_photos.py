"""Portrait approval, licence checks and media reconciliation."""

import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest

from common.security import AcquisitionError
from data_collection import (
    media_audit as jerseys, photo_review as review, photos, portraits, profiles as players,
    wikimedia as wm,
)
from data_collection.media_audit import check_media, check_people, check_venues


PID = "12345678"
TITLE = "Example Player.png"


def player():
    return dict(player_id=PID, register_name="E Player", group="roster", status="linked",
                wikidata="Q123", matched_by=["P2697"], profile=dict(name=["Example Player"], year=["1980"], photo=[TITLE]))


def page():
    fields = dict(LicenseShortName="CC BY-SA 4.0", Artist="<a>Photographer</a>",
                  LicenseUrl="https://creativecommons.org/licenses/by-sa/4.0/",
                  DateTimeOriginal="2019-08-01", Credit="Own work", Categories="Example Player")
    info = dict(width=90, height=90, timestamp="2020-01-01", sha1="abc", size=99, mime="image/png",
                url="https://upload.wikimedia.org/wikipedia/commons/1/12/Example_Player.png",
                extmetadata={k: dict(value=v) for k, v in fields.items()})
    return dict(pageid=45, ns=6, lastrevid=1, title="File:" + TITLE, imagerepository="local",
                evidence="fixture", imageinfo=[info])


@pytest.mark.parametrize("url", [
    "http://upload.wikimedia.org/wikipedia/commons/a/ab/a.png",
    "https://127.0.0.1/wikipedia/commons/a/ab/a.png",
    "https://upload.wikimedia.org@localhost/wikipedia/commons/a/ab/a.png",
    "https://upload.wikimedia.org/wikipedia/commons/a/ab/%2fetc",
    "https://upload.wikimedia.org/wikipedia/commons/a/ab/a.png#bad",
    "https://upload.wikimedia.org/wikipedia/commons/a/ab/a.png?x",
])
def test_reject_media_url(url):
    with pytest.raises(AcquisitionError):
        wm.endpoint(url, True)


def test_no_name_join_and_conflicts():
    rows = {PID: {"key_cricinfo": "31"}, "official": {"key_cricinfo": "25"}}
    doc = {"results": {"bindings": [{k: {"value": v} for k, v in
           dict(id="31", p="http://www.wikidata.org/entity/Q42", rev="5", name="Example Player").items()}]}}
    items = {}
    people = {PID: {"status": "unlinked", "register_name": "E Player"}, "other": {"status": "unlinked", "name": "Example Player"}}
    players.collect_rows(items, doc, "P2697", ["31"], {"path": "fixture"})
    players.resolve(people, rows, items)
    assert people[PID]["wikidata"] == "Q42" and people["other"]["status"] == "unlinked"
    rows["official"]["key_cricinfo"] = "31"
    people[PID] = {}
    players.resolve(people, rows, items)
    assert people[PID]["status"] == "identity_review" and "wikidata" not in people[PID]


def test_missing_and_shared():
    assert photos.review({PID: dict(player(), profile={})}, {})[0]["status"] == "missing"
    links = photos.review({PID: player(), "other": dict(player(), player_id="other")}, {TITLE: page()})
    assert all(item["status"] == "review" for item in links)


@pytest.mark.parametrize("key,value", [
    ("LicenseUrl", "https://creativecommons.org.evil/licenses/by-sa/4.0/"),
    ("LicenseShortName", "CC BY-NC 4.0"), ("Artist", ""), ("Credit", ""),
    ("Restrictions", "personality"), ("Categories", "Different player"),
    ("DateTimeOriginal", "1997"), ("ImageDescription", "Player with teammates")])
def test_unclear_rights_or_subject(key, value):
    candidate = page()
    candidate["imageinfo"][0]["extmetadata"][key] = {"value": value}
    result = photos.decision(player(), TITLE, candidate, False)
    assert result["status"] in ("restricted", "review")


def test_licence_and_revision():
    first = photos.decision(player(), TITLE, page(), False)
    assert first["status"] == "permitted" and "Photographer" in first["attribution_text"]
    different = dict(page(), lastrevid=2)
    assert wm.sha(wm.encode(first)) != wm.sha(wm.encode(photos.decision(player(), TITLE, different, False)))


def sample(width=90, height=90):
    import subprocess
    return subprocess.check_output(["/usr/bin/python3", "-I", "-B", "-c",
                                    "from PIL import Image; import sys; "
                                    f"Image.new('RGB',({width},{height})).save(sys.stdout.buffer,'PNG')"])


def test_decode_guards():
    item = photos.decision(player(), TITLE, page(), False)
    raw = sample()
    assert photos.decode(raw, item).startswith(b"\xff\xd8")
    for data, meta in [(raw[:-3], item), (raw, dict(item, width_px=200)),
                       (raw, dict(item, mime_type="image/jpeg")), (b"bad", item)]:
        with pytest.raises(ValueError):
            photos.decode(data, meta)


def test_asset_restart_and_duplicate(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir(mode=0o700)
    monkeypatch.setattr(wm, "preflight", lambda *_: 100 * wm.MIB)
    monkeypatch.setattr("common.storage.check_disk", lambda *_: None)
    client = wm.Client(tmp_path, True)
    raw = sample(600, 800)
    reviewed = page()
    reviewed["imageinfo"][0].update(width=600, height=800, thumbwidth=960,
                                    size=len(raw), sha1=hashlib.sha1(raw).hexdigest())
    item = portraits.source(player(), reviewed, {})
    receipt = dict(url=item["url"], content_type="image/png", file_size=len(raw), attempts=1,
                   retrieved="fixture", sha256=wm.sha(raw))
    monkeypatch.setattr(client, "request", lambda *_: (raw, receipt))
    save = portraits.save

    def interrupted(root, path, body, verify):
        if path.suffix == ".json":
            raise InterruptedError
        save(root, path, body, verify)

    monkeypatch.setattr(portraits, "save", interrupted)
    with pytest.raises(InterruptedError):
        portraits.collect(client, player(), reviewed, {}, set())
    monkeypatch.setattr(portraits, "save", save)
    saved = portraits.collect(client, player(), reviewed, {}, set())
    assert "is_primary" not in saved
    with pytest.raises(AcquisitionError, match="duplicated"):
        portraits.collect(client, player(), reviewed, {}, {wm.sha(raw)})
    monkeypatch.setattr(client, "request", lambda *_: pytest.fail("cache miss"))
    assert portraits.collect(client, player(), reviewed, {}, set()) == saved
    path = tmp_path / saved["local_path"]
    path.chmod(0o600)
    path.write_bytes(b"changed")
    path.chmod(0o400)
    with pytest.raises(AcquisitionError):
        portraits.collect(client, player(), reviewed, {}, set())


def test_offline_and_symlinks(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir(mode=0o700)
    monkeypatch.setattr(wm, "preflight", lambda *_: 100 * wm.MIB)
    client = wm.Client(tmp_path, False)
    with pytest.raises(AcquisitionError, match="Offline"):
        client.metadata(players.lookup("P2697", ["1"]), "sample")
    (tmp_path / "data/link").symlink_to(tmp_path)
    with pytest.raises(AcquisitionError):
        wm.read(tmp_path, Path("data/link/file"), 99)


def test_inconsistent_single_link_is_held():
    row = dict(player(), matched_by=["P2697"], profile=dict(name=["Unrelated Person"]))
    players.flag_conflicts({PID: row})
    assert row["status"] == "identity_review" and "profile" not in row


def test_coverage_keeps_unknowns_and_separate_populations():
    entries = {
        PID: dict(player(), photo_status="available", cricket_categories=["female"],
                  profile=dict(gender=["Q6581072"], country=["One", "Two"])),
        "other": dict(group="roster", status="unlinked", photo_status="unresolved", cricket_categories=[]),
        "sub": dict(group="other_participant", status="linked", photo_status="missing"),
    }
    counts = players.coverage(entries, [dict(status="available", size_bytes=100, thumbnail_bytes=10)])
    assert counts["roster"]["percent"] == 50 and counts["all_participants"]["total"] == 3
    assert counts["citizenship"]["Two"]["total"] == counts["citizenship"]["unknown"]["total"] == 1
    assert counts["gender"]["female"]["photographed"] == 1 and counts["bytes"] == 110


def test_bindings_must_be_requested():
    with pytest.raises(AcquisitionError, match="binding"):
        players.collect_rows({}, dict(results=dict(bindings=[dict(id=dict(value="bad"),
                             p=dict(value="http://www.wikidata.org/entity/Q1"))])),
                             "P2697", ["123"], dict(path="fixture"))
    with pytest.raises(AcquisitionError):
        players.lookup("P2697", ['" unsafe'])


def test_cache_rejects_changed_response(tmp_path, monkeypatch):
    (tmp_path / "data").mkdir(mode=0o700)
    monkeypatch.setattr(wm, "preflight", lambda *_: 100 * wm.MIB)
    monkeypatch.setattr("common.storage.check_disk", lambda *_: None)
    client = wm.Client(tmp_path, True)
    url = players.lookup("P2697", ["123"])
    receipt = dict(url=url, sha256=wm.sha(b"{}"), file_size=2, retrieved="fixture")
    monkeypatch.setattr(client, "request", lambda _: (b"{}", receipt))
    client.metadata(url, "sample")
    path, = (tmp_path / wm.CACHE).glob("*.json")
    path.chmod(0o600)
    path.write_bytes(wm.encode(dict(receipt=receipt, body='{"fake":1}')))
    path.chmod(0o400)
    with pytest.raises(AcquisitionError, match="cache"):
        client.metadata(url, "sample")


@pytest.mark.parametrize("width,height", [(599, 800), (600, 799), (1200, 1800)])
def test_small_or_excessive_portraits_are_held(width, height):
    candidate = page()
    candidate["imageinfo"][0].update(width=width, height=height, thumbwidth=width)
    with pytest.raises(AcquisitionError, match="size"):
        portraits.source(player(), candidate, {})


@pytest.mark.parametrize("field,value", [
    ("Restrictions", "personality"), ("Categories", "Unidentified men"),
    ("LicenseUrl", "https://example.org/"), ("Artist", ""), ("DateTimeOriginal", "1997")
])
def test_final_rights_check(field, value):
    candidate = page()
    candidate["imageinfo"][0].update(width=600, height=800, thumbwidth=960)
    candidate["imageinfo"][0]["extmetadata"][field] = {"value": value}
    with pytest.raises(AcquisitionError):
        portraits.source(player(), candidate, {})


def test_jpeg_frame_and_crop_limit():
    import subprocess
    item = dict(mime_type="image/png", width_px=960, height_px=1280, frame=[150, 37])
    jpeg = photos.decode(sample(960, 1280), item)
    assert subprocess.check_output(["/usr/bin/python3", "-I", "-B", "-c",
                                    "from PIL import Image;import sys;print(Image.open(sys.stdin.buffer).size)"],
                                   input=jpeg).strip() == b"(120, 160)"
    with pytest.raises(ValueError):
        photos.decode(sample(960, 1280), dict(item, frame=[190, 50]))


def test_identical_first_name_does_not_clear_single_key_disagreement():
    person = dict(player(), register_name="Example Other")
    players.flag_conflicts({PID: person})
    assert person["status"] == "identity_review"


def test_licence_alone_never_selects_a_photo():
    people = {PID: dict(player(), primary_image="stale")}
    row = photos.decision(player(), TITLE, page(), False)
    result = players.assign(people, [row], [], set())
    assert people[PID]["placeholder"] and "primary_image" not in people[PID]
    assert result[0]["status"] == "review" and not result[0]["is_primary"]


def test_primary_assignment_and_duplicate_guard():
    accepted = dict(player_id=PID, wikidata="Q123", sha256="a" * 64, status="available",
                    page_id=45, width_px=600, height_px=800, license_url="fixture", attribution_text="credit")
    with pytest.raises(AcquisitionError, match="Unverified"):
        players.assign({PID: player()}, [], [accepted], set())
    accepted["visual_review"] = portraits.REVIEW
    with pytest.raises(AcquisitionError, match="Conflicting"):
        players.assign({PID: player()}, [], [accepted, dict(accepted, player_id="other")], set())
    people = {PID: player()}
    assert players.assign(people, [dict(player_id=PID, page_id=45)], [accepted], set()) == [accepted]
    assert people[PID]["primary_image"] == accepted["sha256"]


def test_rejected_and_removed_pages_remain_excluded():
    records = [dict(player_id=PID, page_id=45, status="permitted")]
    assert players.assign({PID: player()}, records, [], {45})[0]["status"] == "excluded"


def test_unresolved_player_cannot_get_a_portrait():
    with pytest.raises(AcquisitionError, match="Unresolved"):
        portraits.source(dict(player(), status="identity_review"), page(), {})


def test_immutable_review_digest(tmp_path, monkeypatch):
    monkeypatch.setattr(portraits, "read", lambda *_: b'{"accepted":true}')
    with pytest.raises(AcquisitionError, match="changed"):
        portraits.pinned(tmp_path, "decisions.json", wm.sha(b'{"accepted":false}'))


def test_rate_limit_and_retry(tmp_path, monkeypatch):
    from email.message import Message
    from types import SimpleNamespace
    (tmp_path / "data").mkdir(mode=0o700)
    monkeypatch.setattr(wm, "preflight", lambda *_: 100 * wm.MIB)
    monkeypatch.setattr(wm, "available_memory", lambda: 4 * wm.GIB)
    monkeypatch.setattr(wm, "check_disk", lambda *_: None)
    calls, waits = [], []
    monkeypatch.setattr(wm.time, "sleep", waits.append)
    monkeypatch.setattr(wm.time, "monotonic", lambda: 10.0)

    class Response:
        def __init__(self):
            self.status = 429 if len(calls) == 1 else 200
            self.headers = Message()
            self.headers["Content-Type"] = "application/json"

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def getheader(self, key):
            return "7"

    def stream(response, source, root, target, receipt, end):
        target.write(b"{}")
        receipt.update(file_size=2, sha256=wm.sha(b"{}"))

    monkeypatch.setattr(wm.http.client, "HTTPSConnection", lambda host, timeout: SimpleNamespace(
        request=lambda *args, **kw: calls.append(host), getresponse=Response, close=lambda: None))
    monkeypatch.setattr(wm, "_stream", stream)
    client = wm.Client(tmp_path, True)
    _, receipt = client.request(players.lookup("P2697", ["123"]))
    assert calls == ["query.wikidata.org"] * 2 and receipt["attempts"] == 2 and waits == [0, 7]


def test_gallery_escapes_provider_text():
    people = {PID: player()}
    asset = dict(player_id=PID, frame=[100, 0], local_path="data/bronze/images/players/example.jpg",
                 thumbnail_path="data/previews/players/example.jpg",
                 width_px=600, height_px=800, license_url="https://creativecommons.org/licenses/by/4.0/",
                 license_name="CC BY 4.0", title="<script>alert(1)</script>", creator="A & B",
                 source_page_url="https://commons.wikimedia.org/?curid=1")
    stats = dict(roster=dict(photographed=1, total=1, linked=1, missing=0, percent=100),
                 gender={}, citizenship={}, category={})
    html = portraits.gallery(people, [asset], stats).decode()
    assert "<script>" not in html and "A &amp; B" in html
    assert 'href="../../bronze/images/players/example.jpg"' in html
    assert 'src="../../previews/players/example.jpg"' in html
    assert "transform:scale" not in html
    with pytest.raises(AcquisitionError, match="Unexpected portrait preview"):
        portraits.gallery(people, [dict(asset, thumbnail_path=asset["local_path"])], stats)
    assert asset["license_url"] in html and asset["source_page_url"] in html


def test_no_team_link_without_roster_evidence(tmp_path, monkeypatch):
    raw = wm.encode(dict(info=dict(registry=dict(people={"E Player": "other"}),
                                   players={"Example": ["E Player"]})))
    monkeypatch.setattr(portraits, "read", lambda *_: raw)
    with pytest.raises(AcquisitionError, match="team membership"):
        portraits.corroborate(tmp_path, dict(player(), holds=[]), {}, ["1", "Example"],
                              {"1": dict(path="data/game.json", sha256=wm.sha(raw))}, [])


def test_no_unreviewed_file_replacement():
    original = sample()
    item = dict(url="fixture", original_image_url="fixture", mime_type="image/png",
                original_size=len(original), original_sha1="0" * 40)
    transfer = dict(url="fixture", file_size=len(original), content_type="image/png", sha256=wm.sha(original))
    with pytest.raises(AcquisitionError, match="revision"):
        portraits.check_bytes(original, item, transfer, set())


def test_legacy_exclusion_uses_transfer_url(monkeypatch):
    old = dict(page_id=42, original_image_url="original", original_sha1="old",
               transfer=dict(url="resized", sha256="digest"))
    records = {"removed.json": {"receipts": []}, "review_exclusions.json": {"removed": [old]},
               "visual_review.json": {"decisions": []}, "article_review.json": {"decisions": []}}
    monkeypatch.setattr(portraits, "pinned", lambda root, name, digest: records[name])
    assert jerseys.exclusions(Path(".")) == ({42, "original", "old", "resized"}, {"digest"})
    assert "url" not in old


def test_jersey_requires_verified_id_category_caption_and_grant():
    person = dict(player(), holds=[], external={"key_cricinfo": "123"}, photo_status="missing")
    person["profile"]["P2697"] = ["123"]
    candidate = page()
    info = candidate["imageinfo"][0]
    info.update(width=600, height=800, thumbwidth=960)
    info["extmetadata"]["ImageDescription"] = {"value": "Example Player in team jersey"}
    revision = dict(revid=1, slots={"main": {"content": "{{own}} {{self|cc-by-sa-4.0}}"}})
    candidate["revisions"] = [revision]

    def check(subject, category="Example Player"):
        return jerseys.confirm(subject, category, candidate, {})

    assert check(person)["player_id"] == PID
    for change in (dict(holds=["disputed"]), dict(photo_status="available"),
                   dict(external={"key_cricinfo": "456"}), dict(group="official_only")):
        with pytest.raises(AcquisitionError):
            check(dict(person, **change))
    with pytest.raises(AcquisitionError):
        check(person, "Different player")
    revision["revid"] = 2
    with pytest.raises(AcquisitionError, match="grant"):
        check(person)
    revision["revid"] = 1
    revision["slots"]["main"]["content"] = "{{own}}"
    with pytest.raises(AcquisitionError, match="grant"):
        check(person)


@pytest.mark.parametrize("field", ["player_id", "url", "original_image_url", "page_id",
                                   "original_sha1", "sha256", "thumbnail_sha256", "dhash"])
def test_repeated_portrait(field):
    def photo(key, code):
        return dict(player_id=key, url="view" + key, original_image_url="file" + key,
                    page_id=int(key), original_sha1="sha1" + key, sha256="sha256" + key,
                    thumbnail_sha256="thumb" + key, dhash=code)

    first, second = photo("1", "0000000000000000"), photo("2", "000000000000003f")
    jerseys.check_duplicates([first, second])
    with pytest.raises(AcquisitionError):
        jerseys.check_duplicates([first, dict(second, **{field: first[field]})])
    with pytest.raises(AcquisitionError, match="Similar"):
        jerseys.check_duplicates([first, dict(second, dhash="000000000000001f")])


def test_difference_hash_checks_bytes_and_ignores_display_frame():
    item = dict(mime_type="image/png", width_px=90, height_px=90)
    raw = sample()
    assert photos.difference_hash(raw, item) == photos.difference_hash(raw, dict(item, frame=[129, 6])) == 0
    with pytest.raises(ValueError):
        photos.difference_hash(raw[:-1], item)


def test_rejected_media_cannot_reappear(tmp_path):
    from data_collection.photo_review import check_media

    (tmp_path / "data").mkdir(mode=0o700)
    check_media(tmp_path, [])
    folder = tmp_path / wm.PHOTOS / "jerseys"
    for directory in (tmp_path / "data" / "bronze", tmp_path / wm.PHOTOS.parent, tmp_path / wm.PHOTOS, folder):
        directory.mkdir(mode=0o700)
    (folder / "unexpected.jpg").write_bytes(b"rejected")
    with pytest.raises(AcquisitionError, match="Unexpected retained media"):
        check_media(tmp_path, [])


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
