"""Archive limits and historical cricket schemas."""

import copy
import hashlib
import json
import stat
import struct
import zipfile
import zlib
from dataclasses import replace
from pathlib import Path

import pytest

from bronze import processing as p
from bronze.schema import delivery_id, inspect_match, select
from common import storage
from common.security import AcquisitionError
from conftest import MASTERS, Network, archive, csvs, game, hundred, inspect
from data_collection import matches as history
from data_collection.catalogue import verify_files
from data_collection.download import Downloader, ZipLimits, extract_zip, validate_zip
from data_collection.matches import match_location, run
from data_collection.validation import registers


RAW = b'{"unknown":[{"nested":[1,null]}]}\n'


def build(path: Path, *names: str | zipfile.ZipInfo, compress: int = 0) -> Path:
    with zipfile.ZipFile(path, "w", compression=compress) as archive:
        for name in names:
            archive.writestr(name, RAW)
    return path


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # The test filesystem can be a small tmpfs.
    monkeypatch.setattr(storage, "RESERVE", 0)
    monkeypatch.setattr(storage, "available_memory", lambda: 3 * storage.GIB)
    return tmp_path


def test_preserves_bytes_and_existing_files(workspace: Path) -> None:
    path = build(workspace / "sample", "README.txt", "sub/a.json", compress=8)
    assert validate_zip(path)["sub/a.json"] == hashlib.sha256(RAW).hexdigest()
    target = extract_zip(path, "run", workspace=workspace)
    assert (target / "sub/a.json").read_bytes() == RAW
    with pytest.raises(AcquisitionError, match="exists"):
        extract_zip(path, "run", workspace=workspace)
    assert (target / "README.txt").read_bytes() == RAW


@pytest.mark.parametrize("name", [
    "../a.json", "d/../../a.json", "/abs.json", "C:/file.json", r"a\b.json",
    "d//a.json", "./a.json", "d/./a.json", "run.sh", "extra.zip", "unknown.txt",
])
def test_unsafe_names(workspace: Path, name: str) -> None:
    path = build(workspace / "sample", "ok.json", name)
    with pytest.raises(AcquisitionError):
        extract_zip(path, "run", workspace=workspace)
    assert not list((workspace / "data/downloads/extracted").iterdir())


@pytest.mark.parametrize("names", [
    ("one.json", "ONE.json"), ("a.json", "a.json/b.json"), ("a.json/b.json", "a.json")
])
def test_duplicates_and_conflicts(tmp_path: Path, names: tuple[str, str]) -> None:
    with pytest.raises(AcquisitionError, match="conflicting"):
        validate_zip(build(tmp_path / "sample", *names))


@pytest.mark.parametrize("mode", [stat.S_IFLNK, stat.S_IFIFO, stat.S_IFCHR])
def test_special_entries(tmp_path: Path, mode: int) -> None:
    item = zipfile.ZipInfo("special.json")
    item.external_attr = mode << 16
    with pytest.raises(AcquisitionError, match="entry"):
        validate_zip(build(tmp_path / "sample", item))


@pytest.mark.parametrize("limits", [
    ZipLimits(members=1), ZipLimits(directory_bytes=8),
    ZipLimits(member_bytes=10), ZipLimits(total_bytes=len(RAW)),
])
def test_size_limits(tmp_path: Path, limits: ZipLimits) -> None:
    with pytest.raises(AcquisitionError, match="limit"):
        validate_zip(build(tmp_path / "sample", "a.json", "b.json"), limits)


def test_ratio(tmp_path: Path) -> None:
    path = tmp_path / "sample"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("padded.json", b" " * 10000)
    with pytest.raises(AcquisitionError, match="expansion"):
        validate_zip(path, ZipLimits(ratio=5))


def test_corruption_during_extraction_cleans_stage(workspace: Path) -> None:
    path = build(workspace / "sample", "first.json", "second.json")
    payload = bytearray(path.read_bytes())
    payload[payload.rindex(RAW)] ^= 1
    path.write_bytes(payload)
    with pytest.raises(AcquisitionError, match="Corrupt"):
        extract_zip(path, "run", workspace=workspace)
    assert not list((workspace / "data/downloads/extracted").iterdir())
    path.write_bytes(payload[:-22])
    with pytest.raises(AcquisitionError):
        validate_zip(path)


def test_destination_and_parent_symlink(workspace: Path) -> None:
    path = build(workspace / "sample", "first.json")
    with pytest.raises(AcquisitionError, match="destination"):
        extract_zip(path, "../outside", workspace=workspace)
    (workspace / "data").symlink_to(workspace)
    with pytest.raises(AcquisitionError, match="directory"):
        extract_zip(path, "run", workspace=workspace)
    assert not (workspace / "downloads").exists()


def test_underreported_size_with_matching_prefix_crc(tmp_path: Path) -> None:
    path = build(tmp_path / "sample", "file.json", compress=8)
    payload = bytearray(path.read_bytes())
    index = payload.index(b"PK\x01\x02")
    struct.pack_into("<I", payload, index + 16, zlib.crc32(RAW[:2]))
    struct.pack_into("<I", payload, index + 24, 2)
    path.write_bytes(payload)
    with pytest.raises(AcquisitionError):
        validate_zip(path)


@pytest.mark.parametrize("change", ["truncated", "trailing", "local_crc", "method"])
def test_stream_integrity(tmp_path: Path, change: str) -> None:
    path = build(tmp_path / "sample", "a.json", compress=8)
    data = bytearray(path.read_bytes())
    start = 30 + len("a.json")
    end = data.index(b"PK\x01\x02")
    if change in ("truncated", "trailing"):
        payload = data[start:end]
        if change == "truncated":
            encoder = zlib.compressobj(wbits=-15)
            payload = encoder.compress(RAW) + encoder.flush(zlib.Z_SYNC_FLUSH)
            payload += encoder.flush()[:-1]
            decoder = zlib.decompressobj(-15)
            decoded = decoder.decompress(payload, len(RAW) + 1)
            assert decoded == RAW and not decoder.eof
            assert zlib.crc32(decoded) == struct.unpack_from("<I", data, 14)[0]
        else:
            payload += b"x"
        data[start:end] = payload
        end = start + len(payload)
        struct.pack_into("<I", data, 18, len(payload))
        struct.pack_into("<I", data, end + 20, len(payload))
        struct.pack_into("<I", data, len(data) - 6, end)
    elif change == "local_crc":
        data[14] ^= 1
    else:
        data[8] = 0
    path.write_bytes(data)
    reason = {"truncated": "Truncated DEFLATE", "trailing": "Trailing compressed"}
    with pytest.raises(AcquisitionError, match=reason.get(change, "Inconsistent")):
        validate_zip(path)


def test_descriptor_and_large_stream(workspace: Path) -> None:
    import io

    class Pipe(io.BytesIO):
        def seekable(self) -> bool:
            return False

        def seek(self, *args: int) -> int:
            raise io.UnsupportedOperation

    buf = Pipe()
    data = bytes(range(256)) * 600
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("stored.json", data)
        archive.writestr("compressed.json", data, compress_type=8)
    path = workspace / "stream"
    path.write_bytes(buf.getvalue())
    target = extract_zip(path, "ok", workspace=workspace, limits=ZipLimits(ratio=500))
    assert (target / "stored.json").read_bytes() == data
    assert (target / "compressed.json").read_bytes() == data
    corrupt = bytearray(buf.getvalue())
    corrupt[corrupt.index(b"PK\x07\x08") + 4] ^= 1
    path.write_bytes(corrupt)
    with pytest.raises(AcquisitionError, match="descriptor"):
        validate_zip(path, ZipLimits(ratio=500))


def test_overlapping_entries(tmp_path: Path) -> None:
    path = build(tmp_path / "sample", "a.json", "b.json")
    data = bytearray(path.read_bytes())
    index = data.index(b"PK\x01\x02")
    for offset in (18, 22, index + 20, index + 24):
        struct.pack_into("<I", data, offset, len(RAW) + 1)
    path.write_bytes(data)
    with pytest.raises(AcquisitionError, match="Overlapping"):
        validate_zip(path)


@pytest.mark.parametrize("name,body", [
    ("LICENSE.txt", b"synthetic notice"), ("sub/LICENSE.txt", b"text"),
    ("LICENSE.txt", b"\x00binary"), ("LICENSE.txt", b"x" * 65537),
    ("LICENSE.txt", b"\xff"), ("LICENSE.exe", b"text"),
])
def test_bounded_root_license(tmp_path: Path, name: str, body: bytes) -> None:
    path = tmp_path / "test"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("123.json", RAW)
        archive.writestr(name, body)
    if body == b"synthetic notice":
        assert validate_zip(path)[name] == hashlib.sha256(body).hexdigest()
    else:
        with pytest.raises(AcquisitionError):
            validate_zip(path)


@pytest.mark.parametrize("kind,category", [
    ("Test", "international/test"), ("MDM", "domestic/multi_day"),
    ("ODI", "international/odi"), ("ODM", "domestic/one_day"),
    ("T20", "international/t20"), ("IT20", "international/t20i"),
])
def test_format_paths(kind: str, category: str) -> None:
    doc = game(kind)
    row = inspect(doc)
    assert row["status"] == "valid" and row["season"] == "2000/2001"
    assert str(match_location(row)) == category + "/men/2001/one_vs_two_2001-12-30_51.json"
    assert row["metrics"]["deliveries"] == 3 and row["metrics"]["legal"] == 1
    assert row["scheduled_overs"] == doc["info"].get("overs")


@pytest.mark.parametrize("balls", [5, 6, 8])
def test_variable_sets_and_miscounts(balls: int) -> None:
    doc = hundred() if balls == 5 else game()
    doc["info"]["balls_per_over"] = balls
    inn = doc["innings"][0]
    over = inn["overs"][0]
    for i in range(2, balls + 1):
        over["deliveries"].append(dict(over["deliveries"][-1], actual_delivery=f"0.{i}"))
    inn["overs"].append(dict(over=1, deliveries=[dict(over["deliveries"][-1], actual_delivery="1.1")]))
    row = inspect(doc)
    assert row["status"] == "valid" and row["metrics"]["legal"] == balls + 1
    if balls == 5:
        assert str(match_location(row)).startswith("leagues/the_hundred/women/")
        assert match_location(row) != match_location(inspect(hundred("male")))
    over["deliveries"].pop()
    assert "over_length" in inspect(doc)["warnings"]
    inn["miscounted_overs"] = {"0": {"balls": balls - 1}}
    assert inspect(doc)["warnings"] == ["recorded_miscount"]


def test_multi_innings_declaration_forfeiture_and_penalties() -> None:
    doc = game("MDM")
    first = doc["innings"][0]
    first.update(declared=True, penalty_runs=dict(pre=5, post=5))
    doc["innings"].extend([dict(team="Two", forfeited=True), copy.deepcopy(first),
                           dict(team="Two", overs=[], target=dict(runs=200))])
    row = inspect(doc)
    assert row["warnings"] == ["empty_innings"]
    counts = row["metrics"]
    assert (counts["innings"], counts["declared"], counts["forfeited"]) == (4, 2, 1)
    assert counts["runs"] == 4 and counts["innings_penalties"] == 20


def test_rain_targets_super_overs_replacements_and_unknowns() -> None:
    doc = game("IT20")
    first = doc["innings"][0]
    ball = first["overs"][0]["deliveries"][-1]
    ball.update(review={"batter": "A", "by": "One", "decision": "upheld"}, unknown=[{"untouched": True}],
                replacements={"match": [{"in": "D", "out": "A"}]},
                wickets=[dict(kind="caught", player_out="B", fielders=[{"name": "C"}])])
    doc["info"].update(outcome=dict(method="D/L", winner="One"), supersubs={"One": "A"})
    first.update(target=dict(overs=9.2, runs=94), powerplays=[{"type": "mandatory", "from": 0.1, "to": 3}])
    doc["innings"].extend([dict(first, super_over=True) for _ in range(4)])
    row = inspect(doc)
    assert row["warnings"] == ["adjusted_result", "missing_person_id"]
    assert row["metrics"]["super_over"] == 4 and row["metrics"]["targets"] == 5
    assert row["metrics"]["replacements"] == row["metrics"]["wickets"] == 5
    assert len({delivery_id("51", 1, 0, 0, i) for i in range(3)}) == 3
    assert delivery_id("51", 2, 1, 0, 1) == "cricsheet:51:2:1:0:1"


def test_missing_enrichment_and_no_result() -> None:
    doc = game("ODI")
    doc["innings"] = []
    doc["info"].update(outcome=dict(result="no result"), registry={})
    row = inspect(doc)
    assert row["status"] == "valid_with_warnings" and row["metrics"]["deliveries"] == 0
    assert "venue_unresolved" in row["warnings"]


@pytest.mark.parametrize("change,status", [
    ("schema", "unsupported"), ("format", "unsupported"), ("revision", "quarantined"),
    ("runs", "structurally_invalid"), ("id", "structurally_invalid"),
])
def test_held_versions(change: str, status: str) -> None:
    doc = game()
    if change == "schema":
        doc["meta"]["data_version"] = "9.0.0"
    elif change == "format":
        doc["info"]["match_type"] = "T10"
    elif change == "revision":
        del doc["meta"]["revision"]
    elif change == "runs":
        doc["innings"][0]["overs"][0]["deliveries"][0]["runs"]["total"] = 8
    else:
        doc["info"]["registry"]["people"]["A"] = "bad"
    row = inspect(doc)
    assert row["status"] == status and select({"digest": row})["canonical"] is None


def test_register_columns_and_identity_conflicts(tmp_path: Path) -> None:
    paths = csvs(tmp_path)
    path = paths["people"]
    path.write_text("unique_name,new_key,identifier,name\nFirst,x,00000001,Shared\n")
    masters, summary = registers(paths)
    assert summary["people"]["columns"][1] == "new_key" and masters["people"] == {"00000001"}
    path.write_text(path.read_text() + "First,y,00000002,Other\n")
    with pytest.raises(AcquisitionError, match="Conflicting"):
        registers(paths)
    for header in ("identifier,name", "identifier,name,unique_name,name"):
        path.write_text(header + "\n")
        with pytest.raises(AcquisitionError, match="header"):
            registers(paths)


def test_canonical_selection_independent_of_order() -> None:
    a = inspect(game())
    b = dict(a, revision=3, schema="1.2.0")
    assert select({"a": a, "b": b}) == select({"b": b, "a": a}) == dict(status="valid", canonical="b")
    for revision in (1, None):
        result = select({"a": a, "c": dict(b, revision=revision)})
        assert result == dict(status="conflicting_revision", canonical=None)


def test_membership_revisions_and_restart(prepared: Downloader, net: Network) -> None:
    job = prepared
    assert run(job) is None and len(net.requests) == 5
    path = run(job, execute=True)
    assert net.requests[5:] == ["/downloads/2001_json.zip", "/downloads/2003_json.zip",
                                "/downloads/hnd_json.zip"]
    first = path.read_bytes()
    rows = json.loads(first)["matches"]
    assert len(rows) == 4 and len(rows["51"]["versions"]) == 1
    version, = rows["51"]["versions"].values()
    assert len(version["members"]) == 2
    assert run(job, verify=True) == run(job, execute=True) == path and len(net.requests) == 8
    revised = game()
    revised["meta"].update(revision=2, data_version="1.2.0")
    for stage in ("higher", "lower", "conflict"):
        if stage == "conflict":
            revised["info"]["season"] = "2002"
        net.queue.append(archive({"51.json": game() if stage == "lower" else revised}))
        job.acquire("cricsheet-2001", refresh=True)
        current = json.loads(run(job, execute=True).read_bytes())["matches"]["51"]
        if stage == "conflict":
            assert current["canonical"] is None and current["status"] == "conflicting_revision"
        else:
            assert current["versions"][current["canonical"]]["revision"] == 2
    assert path.read_bytes() == first
    assert len({v["path"] for v in current["versions"].values()}) == 3
    assert verify_files(job) == 5


def test_rebuild_and_collision(prepared: Downloader, monkeypatch: pytest.MonkeyPatch) -> None:
    job = prepared
    published = history._publish
    with monkeypatch.context() as patch:
        def interrupted(path, *args):
            if path.name.startswith("history_"):
                raise KeyboardInterrupt
            published(path, *args)
        patch.setattr(history, "_publish", interrupted)
        with pytest.raises(KeyboardInterrupt):
            run(job, execute=True)
    assert not list(job.workspace.glob("data/bronze/manifests/history_*"))
    report = run(job, execute=True)
    target = job.workspace / "data/bronze/matches" / match_location(inspect(game()))
    raw = target.read_bytes()
    target.chmod(0o600)
    target.write_bytes(b"x" * len(raw))
    target.chmod(0o400)
    with pytest.raises(AcquisitionError, match="checksum"):
        run(job, verify=True)
    target.rename(job.workspace / "damaged")
    run(job, execute=True)
    assert target.read_bytes() == raw
    report.chmod(0o600)
    with pytest.raises(AcquisitionError):
        run(job, verify=True)


def test_storage_and_traversal(prepared: Downloader, monkeypatch: pytest.MonkeyPatch) -> None:
    job = prepared
    with storage.worker_lock(job.workspace), pytest.raises(AcquisitionError, match="busy"):
        run(job, execute=True)
    with monkeypatch.context() as patch:
        patch.setattr(storage, "BUDGET", 1000)
        with pytest.raises(AcquisitionError, match="budget"):
            run(job, execute=True)
    with pytest.raises(AcquisitionError):
        match_location(dict(inspect(game("MDM")), event="../../outside"))
    (job.workspace / "data/bronze/matches/international").symlink_to(job.workspace)
    with pytest.raises(AcquisitionError, match="Unsafe"):
        run(job, execute=True)


def test_invalid_archive_stops_group(prepared: Downloader, net: Network) -> None:
    net.queue[0] = archive({"../1.json": game()})
    with pytest.raises(AcquisitionError, match="Unsafe ZIP"):
        run(prepared, execute=True)
    assert len(net.requests) == 6
    assert not list(prepared.workspace.glob("data/bronze/manifests/history_*"))


@pytest.mark.parametrize("count", ["5", "6", "7"])
def test_text_miscount_including_final_over(count: str) -> None:
    doc = game()
    inn = doc["innings"][0]
    inn["miscounted_overs"] = {"0": {"balls": count}}
    balls = inn["overs"][0]["deliveries"]
    balls.extend(dict(balls[-1], actual_delivery=f"0.{i}") for i in range(2, int(count) + 1))
    row = inspect(doc)
    assert row["warnings"] == ["recorded_miscount", "text_miscount"]
    assert row["metrics"]["legal"] == int(count)
    assert inn["miscounted_overs"]["0"]["balls"] == count
    balls.pop()
    assert "over_length" in inspect(doc)["warnings"]
    inn["miscounted_overs"]["0"]["balls"] = "5.0"
    assert inspect(doc)["status"] == "structurally_invalid"


def test_event_keys_for_repeated_labels() -> None:
    from bronze.schema import delivery_ids
    row = inspect(game())
    assert list(delivery_ids(row)) == [f"cricsheet:51:1:0:0:{i}" for i in range(3)]


def test_extra_history_file_is_preserved_and_reported(prepared: Downloader) -> None:
    run(prepared, execute=True)
    extra = prepared.workspace / "data/bronze/matches/international/other.json"
    extra.write_bytes(b"unrelated")
    with pytest.raises(AcquisitionError, match="Unlisted"):
        run(prepared, verify=True)
    assert extra.read_bytes() == b"unrelated"


def test_archive_limit_cannot_be_raised(worker: Downloader, net: Network) -> None:
    worker.limits = replace(worker.limits, total_bytes=3 * storage.GIB)
    with pytest.raises(AcquisitionError, match="limits"):
        run(worker, execute=True)
    assert not net.requests


def test_unsafe_team_preserved_in_archive(prepared: Downloader, net: Network) -> None:
    doc = game()
    info = doc["info"]
    info["teams"][0] = "../One"
    info["players"]["../One"] = info["players"].pop("One")
    doc["innings"][0]["team"] = "../One"
    net.queue[0] = archive({"54.json": doc})
    report = json.loads(run(prepared, execute=True).read_bytes())
    match = report["matches"]["54"]
    row, = match["versions"].values()
    assert row["status"] == "quarantined" and row["path"] is None and row["members"]
    assert match["canonical"] is None


def test_role_and_schedule_warnings() -> None:
    doc = hundred()
    doc["info"]["balls_per_over"] = 6
    ball = doc["innings"][0]["overs"][0]["deliveries"][0]
    ball["bowler"] = "A"
    assert inspect(doc)["warnings"] == ["roster_role", "unusual_hundred_schedule"]
    ball["non_striker"] = ball["batter"]
    assert inspect(doc)["status"] == "structurally_invalid"


def test_malformed_or_oversized_json_retained() -> None:
    for raw in (b'{"meta":{},"meta":{}}', b'{"a":NaN}', b'[]', b'\xff'):
        assert inspect_match(raw, "51", MASTERS)["status"] == "structurally_invalid"
    assert inspect_match(b" " * (2 * 1024**2 + 1), "51", MASTERS)["status"] == "quarantined"


@pytest.mark.parametrize("path,value", [
    ("missing", False), ("missing", "unknown"), ("missing", {"powerplays": 123}),
    ("missing", [{"powerplays": {"1": [False]}}]), ("officials", 5),
    ("officials", {"umpires": "A"}), ("player_of_match", [None]),
    ("event", {"name": "Example", "group": True}), ("toss", {"winner": 2}),
    ("outcome", {"by": {"runs": -1}}), ("match_type_number", True),
])
def test_invalid_optional_fields(path, value):
    doc = game()
    doc["info"][path] = value
    assert p.inspect_match(p.encode(doc), "51", MASTERS)["status"] == "structurally_invalid"


@pytest.mark.parametrize("field,value", [
    ("review", {"umpires_call": 1}), ("replacements", {"role": [{"in": "A", "reason": 7}]}),
    ("wickets", [{"kind": "caught", "player_out": "A",
                  "fielders": [{"name": "C", "substitute": 1}]}]),
])
def test_invalid_nested_delivery(field, value):
    doc = game()
    doc["innings"][0]["overs"][0]["deliveries"][0][field] = value
    assert p.inspect_match(p.encode(doc), "51", MASTERS)["status"] == "structurally_invalid"


@pytest.mark.parametrize("group", [2, "Group B"])
def test_historical_variations(group):
    doc = game()
    doc["info"].update(event=dict(group=group), officials={"umpires": ["C"]},
                       missing=["reviews", {"powerplays": {"1": ["fielding"]}}])
    doc["innings"].append(dict(team="Two", forfeited=True))
    doc["innings"][0]["overs"][0]["deliveries"][0]["future_field"] = {"keep": True}
    row = p.inspect_match(p.encode(doc), "51", MASTERS)
    assert row["status"] == "valid_with_warnings" and "source_gaps" in row["warnings"]


@pytest.mark.parametrize("field,value", [
    ("outcome", {"winner": "Third", "by": {"runs": 5}}),
    ("outcome", {"winner": "One", "by": {"runs": 2, "wickets": 3}}),
    ("outcome", {"winner": "One", "by": {"wickets": 11}}),
    ("outcome", {"winner": "Two", "by": {"runs": 0}}),
    ("outcome", {"winner": "Two", "by": {"runs": 1, "innings": 1}}),
    ("outcome", {"result": "draw", "winner": "One"}),
    ("outcome", {"result": "draw", "eliminator": "Two"}),
    ("outcome", {"result": "tie", "eliminator": "One", "bowl_out": "Two"}),
    ("outcome", {"result": "unknown"}),
    ("toss", {"winner": "One", "decision": "nonsense"}),
    ("toss", {"winner": "Third", "decision": "field"}),
    ("review", {}),
    ("review", {"by": "One", "batter": "A"}),
    ("review", {"by": "Third", "decision": "upheld", "batter": "A"}),
    ("review", {"by": "Two", "decision": "unknown", "batter": "A"}),
    ("replacements", {"role": [{"in": "A"}]}),
    ("replacements", {"match": [{"in": "A", "out": "A"}]}),
    ("replacements", {"match": [{"in": "A", "out": "B", "team": "Third"}]}),
])
def test_inconsistent_decisions(field, value):
    doc = game("ODI")
    target = doc["info"] if field in {"outcome", "toss"} else doc["innings"][0]["overs"][0]["deliveries"][0]
    target[field] = value
    row = p.inspect_match(p.encode(doc), "51", MASTERS)
    assert row["status"] == "structurally_invalid" and "metrics" not in row


@pytest.mark.parametrize("outcome", [
    {"winner": "One", "by": {"innings": 1, "runs": 2}},
    {"winner": "One", "method": "Awarded"},
    {"result": "tie", "bowl_out": "Two"},
    {"result": "tie", "eliminator": "One"},
])
def test_provider_decisions_keep_recorded_variations(outcome):
    doc = game()
    doc["info"].update(outcome=outcome, toss={"winner": "Two", "decision": "bat"})
    doc["innings"][0]["overs"][0]["deliveries"][0]["review"] = {
        "by": "One", "batter": "A", "decision": "technical failure"}
    row = p.inspect_match(p.encode(doc), "51", MASTERS)
    assert row["status"] in p.READABLE and row["metrics"]["reviews"] == 1
