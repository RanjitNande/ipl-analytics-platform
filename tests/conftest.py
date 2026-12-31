"""Reusable synthetic inputs for network, match and release tests."""

import copy
import csv
import hashlib
import http.client
import io
import json
import ssl
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from bronze import processing as p, validation
from bronze.schema import inspect_match
from common import storage
from data_collection import download, quality
from data_collection.catalogue import PILOT, REGISTERS, catalogue, collect, reconcile, verify_files
from data_collection.download import Downloader, Policy
from data_collection.validation import HEADERS
from data_collection.wikimedia import save


KEY = "cricsheet-people"


BODY = b"synthetic\n1\n"


SHA = hashlib.sha256(BODY).hexdigest()


def response(body: bytes = BODY, status: int = 200, mime: str = "text/csv; charset=utf-8",
             headers: str = "", length: str | None = None) -> bytes:
    size = str(len(body)) if length is None else length
    framing = f"Content-Length: {size}\r\n" if size else ""
    return (f"HTTP/1.1 {status} Synthetic\r\nContent-Type: {mime}\r\n"
            f"{framing}{headers}\r\n").encode() + body


class Network:
    def __init__(self) -> None:
        self.queue: list[bytes | BaseException] = []
        self.requests: list[str] = []
        self.waits: list[float] = []
        self.time = 0.0

    def sleep(self, delay: float) -> None:
        self.waits.append(delay)
        self.time += delay

    def connection(self, host: str, *, timeout: float, context: ssl.SSLContext) -> SimpleNamespace:
        assert host == "cricsheet.org"
        assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
        assert timeout == 4
        data = self.queue.pop(0)

        def connect() -> None:
            if isinstance(data, BaseException):
                raise data

        def settimeout(value: float) -> None:
            assert value == 7

        def request(method: str, path: str, headers: dict[str, str]) -> None:
            assert method == "GET" and headers["User-Agent"].startswith("CricIntel/")
            assert headers["Accept-Encoding"] == "identity"
            self.requests.append(path)

        def getresponse() -> http.client.HTTPResponse:
            sock = SimpleNamespace(makefile=lambda mode: io.BytesIO(data))
            result = http.client.HTTPResponse(sock)
            result.begin()
            return result

        return SimpleNamespace(connect=connect, request=request, getresponse=getresponse,
                               sock=SimpleNamespace(settimeout=settimeout), close=lambda: None)


@pytest.fixture
def net(monkeypatch: pytest.MonkeyPatch) -> Network:
    network = Network()
    monkeypatch.setattr(storage, "RESERVE", 0)
    monkeypatch.setattr(storage, "available_memory", lambda: 3 * storage.GIB)
    monkeypatch.setattr(http.client, "HTTPSConnection", network.connection)
    clock = SimpleNamespace(monotonic=lambda: network.time, sleep=network.sleep, time=lambda: 0)
    monkeypatch.setattr(download, "time", clock)
    return network


@pytest.fixture
def worker(tmp_path: Path, net: Network) -> Downloader:
    return Downloader(workspace=tmp_path, policy=Policy(4, 7, retries=2))


def example() -> dict:
    def ball(extra: str | None = None) -> dict:
        delivery = dict(batter="A", non_striker="B", bowler="C", actual_delivery="0.1",
                        runs=dict(batter=0, extras=int(bool(extra)), total=int(bool(extra))))
        if extra:
            delivery["extras"] = {extra: 1}
        return delivery

    return {
        "meta": dict(data_version="1.3.0", created="2025-01-02", revision=1),
        "info": dict(dates=["2025-01-01"], gender="female", match_type="T20",
                     event={"name": "Women's Premier League"}, season="2024/25",
                     balls_per_over=6, overs=20, teams=["One", "Two"], venue="Ground",
                     players={"One": ["A", "B"], "Two": ["C"]},
                     registry={"people": {"A": "00000001", "B": "00000002", "C": "00000003"},
                               "venues": {"Ground": "00000004"}}),
        "innings": [{"team": "One", "overs": [{"over": 0, "deliveries": [
            ball("wides"), ball("noballs"), ball()]}]}],
    }


def csvs(tmp_path: Path) -> dict[str, Path]:
    paths = {}
    for key, header in HEADERS.items():
        path = tmp_path / (key + ".csv")
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            if key in ("people", "venues"):
                for i in ([1, 2, 3] if key == "people" else [4]):
                    writer.writerow([f"{i:08}", "Shared name", str(i)] + [""] * (len(header) - 3))
            else:
                for alias in ("One", "Two"):
                    writer.writerow(["00000001" if key == "names" else "00000004", alias])
        paths[key] = path
    return paths


pilot_example = example


def bodies(paths: dict, revision: int = 1) -> list[bytes]:
    obj = pilot_example()
    obj["meta"]["revision"] = revision
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("123.json", json.dumps(obj))
    return [response(buf.getvalue(), mime="application/zip"),
            *(response(paths[k].read_bytes()) for k in HEADERS)]


MASTERS = {"people": {"00000001", "00000002", "00000003"}, "venues": {"00000004"}}


def game(kind: str = "Test") -> dict:
    doc = example()
    info = doc["info"]
    info.update(match_type=kind, team_type="international", season="2000/2001",
                dates=["2001-12-30", "2001-12-31"], gender="male")
    del info["event"]
    if kind in ("Test", "MDM"):
        del info["overs"]
    if kind in ("ODI", "ODM"):
        info["overs"] = 50
    if kind in ("ODM", "MDM"):
        info["team_type"] = "club"
    return doc


def inspect(doc: dict) -> dict:
    return inspect_match(json.dumps(doc).encode(), "51", MASTERS)


def hundred(gender: str = "female") -> dict:
    doc = game("T20")
    doc["info"].update(gender=gender, team_type="club", balls_per_over=5,
                       event=dict(name="The Hundred"), season=2025)
    return doc


def archive(files: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as package:
        for name, doc in files.items():
            package.writestr(name, json.dumps(doc))
    return response(buf.getvalue(), mime="application/zip")


@pytest.fixture
def prepared(worker: Downloader, net: Network) -> Downloader:
    net.queue.extend(bodies(csvs(worker.workspace)))
    reconcile(worker, collect(worker, PILOT, execute=True))
    catalogue(worker, build=True)
    verify_files(worker, materialize=True)
    net.queue.extend([archive({"51.json": game()}), archive({"51.json": game(), "52.json": game("ODI")}),
                      archive({"53.json": hundred()})])
    return worker


@pytest.fixture
def audit(tmp_path):
    for key, path in csvs(tmp_path).items():
        target = tmp_path / REGISTERS[key]
        target.parent.mkdir(exist_ok=True)
        path.rename(target)
    return quality.Quality(tmp_path)


def add(audit, doc):
    before = copy.deepcopy(doc)
    row = inspect(doc)
    assert row["status"] in {"valid", "valid_with_warnings"}
    row["path"] = "data/bronze/matches/" + quality.classify(doc["info"])[0] + "/example.json"
    audit.add(doc, row, {"pilot"})
    assert doc == before
    return audit.results()


def release_archive(worker, net, source, documents, registers, receipts):
    buffer = io.BytesIO()
    notice = source.encode()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as package:
        package.writestr("README.txt", notice)
        for mid, raw in documents.items():
            package.writestr(mid + ".json", raw)
    net.queue.append(response(buffer.getvalue(), mime="application/zip"))
    record = worker.acquire(source, refresh=True)
    aid = record["acquisition_id"]
    receipts[aid] = p.provenance(record)
    (worker.workspace / record["local_path"]).chmod(0o400)
    summary = dict(source_id=source, sha256=record["sha256"], members=len(documents),
                   registers=registers, notices={"README.txt": p.sha(notice)},
                   expanded=len(notice) + sum(map(len, documents.values())))
    return aid, summary


def approve(root, snapshot, monkeypatch):
    """Pin the synthetic inputs just as a reviewed source release would be pinned."""
    raw = p.encode(snapshot)
    monkeypatch.setattr(p.players, "HISTORY", p.sha(raw))
    monkeypatch.setattr(p, "HISTORY", p.report_path("historical_manifest", p.sha(raw)))
    save(root, p.HISTORY, raw)
    with validation.inventory(root / p.BRONZE, True) as db:
        monkeypatch.setattr(p, "APPROVED", {(p.players.HISTORY, p.VERSION): validation.version_digest(db)})
    people = {pid: dict(player_id=pid, group="roster", roles=role["match_counts"],
                        holds=[], status="unlinked")
              for pid, role in snapshot["readiness"]["people"].items()}
    venue = dict(register=dict(identifier="00000004", matches=2), status="unlinked", views=[])
    for path, module, key, document in (
        (p.PROFILES, p.photos, "PROFILES", dict(history=p.players.HISTORY, profiles=people)),
        (p.PORTRAITS, p.media_audit, "PORTRAITS", dict(images=[], missing=sorted(people))),
        (p.STADIUMS, p.media_audit, "STADIUMS",
         dict(history=p.players.HISTORY, venues={"00000004": venue}, images=[])),
    ):
        payload = p.encode(document)
        (root / path).unlink(missing_ok=True)
        save(root, path, payload)
        monkeypatch.setattr(module, key, p.sha(payload))
    monkeypatch.setattr(p.media_audit, "PREVIEWS", p.sha(p.encode({})))


@pytest.fixture
def release(worker, net, monkeypatch):
    # The test filesystem is smaller than the native disk reserve.
    monkeypatch.setattr(p, "available_memory", storage.available_memory)
    monkeypatch.setattr(validation, "available_memory", storage.available_memory)
    monkeypatch.setattr(p, "BATCH", 1)
    root = worker.workspace
    worker.sources.update(p.matches.sources(worker))
    receipts, registers = {}, {}
    for name, csv in csvs(root).items():
        key = "cricsheet-" + name
        net.queue.append(response(csv.read_bytes()))
        record = worker.acquire(key)
        aid = registers[key] = record["acquisition_id"]
        path = p.BRONZE / p.REGISTERS[name]
        receipts[aid] = dict(p.provenance(record), bronze=str(path))
        obj = root / record["local_path"]
        obj.chmod(0o400)
        (root / name).hardlink_to(obj)
        save(root, path, csv.read_bytes())
    documents = {"51": p.encode(game()), "52": p.encode(game("ODI"))}
    archives = dict(release_archive(worker, net, key, documents, registers, receipts)
                    for key in ("cricsheet-2001", "cricsheet-hnd"))
    games = {}
    (root / p.BRONZE / "manifests").mkdir(mode=0o700)
    with validation.inventory(root / p.BRONZE, False) as db, db:
        for aid, summary in archives.items():
            validation.checkpoint(db, aid, summary, False)
        for mid, raw in documents.items():
            path = f"data/bronze/matches/fixture_{mid}.json"
            save(root, Path(path), raw)
            rules = dict(match="recorded", competition="provisional", official_career="review",
                         warnings=["review"], holds={"overs": [1]})
            games[mid] = dict(level="L1", canonical="cricsheet:" + mid, revision=1, path=path,
                              sha256=p.sha(raw), archives=sorted(archives), venue_id="00000004",
                              format=json.loads(raw)["info"]["match_type"], scope="international",
                              competition="example", edition_or_series="fixture",
                              status="provider_numbered", missing_fields=False, eligibility=rules)
            row = dict(p.inspect_match(raw, mid, MASTERS), path=path)
            for aid in archives:
                validation.record(db, aid, mid + ".json", p.sha(raw), row, True)
    ref = dict(analytics="excluded", path="data/bronze/reference.json",
               source=dict(local_path="data/downloads/reference.json"), sha256=p.sha(b"{}"))
    for path in (ref["path"], ref["source"]["local_path"]):
        save(root, Path(path), b"{}")
    roles = {pid: dict(group="roster", match_counts={"roster": 2}) for pid in MASTERS["people"]}
    snapshot = dict(matches=games, originals=dict(receipts=receipts, canonical=2, memberships=4),
                    levels=dict(L1=2, L4=1), references={"Q1": ref},
                    readiness=dict(totals=dict(deliveries=6), people=roles))
    for name, key in (("quality", "QUALITY"), ("competitions", "COVERAGE"), ("coverage", "PILOT")):
        monkeypatch.setattr(p, key, p.sha(b"{}"))
        save(root, p.report_path(name, p.sha(b"{}"), wikidata=name == "coverage"), b"{}")
    snapshot.update(quality=p.QUALITY, coverage=p.COVERAGE, pilot=p.PILOT)
    approve(root, snapshot, monkeypatch)
    return root, games


def revise(root, worker, net, revision):
    snapshot = json.loads((root / p.HISTORY).read_bytes())
    receipts = snapshot["originals"]["receipts"]
    registers = {r["source_id"]: k for k, r in receipts.items() if "bronze" in r}
    doc = game()
    doc["meta"]["revision"] = revision
    raw = p.encode(doc)
    aid, summary = release_archive(worker, net, "cricsheet-2001", {"51": raw}, registers, receipts)
    path = f"data/bronze/matches/versions/r{revision}_51.json"
    save(root, Path(path), raw)
    with validation.inventory(root / p.BRONZE, False) as db, db:
        validation.checkpoint(db, aid, summary, False)
        row = dict(p.inspect_match(raw, "51", MASTERS), path=path)
        validation.record(db, aid, "51.json", p.sha(raw), row, True)
    snapshot["originals"]["memberships"] += 1
    snapshot["matches"]["51"].update(path=path, archives=[aid], revision=revision, sha256=p.sha(raw))
    return snapshot
