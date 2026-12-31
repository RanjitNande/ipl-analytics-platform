"""Command parsing for collection, offline processing and verification."""

import argparse
import json
import logging
import sqlite3
import sys
import zipfile
from dataclasses import asdict

from bronze import processing
from common.security import AcquisitionError
from data_collection import (
    catalogue, competitions, matches, media_audit, migrate, photo_review,
    profiles, quality, reconcile, stadiums, wikidata,
)
from data_collection.download import Downloader, Policy
from data_collection.manifest import ROOT, load_sources


def collect_matches(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if args.task == "plan":
        sources = load_sources()
        for key in dict.fromkeys(args.source or sources):
            if key not in sources:
                parser.error("Choose a source from the approved catalogue")
            fields = {k: v for k, v in asdict(sources[key]).items() if v is not None}
            print(json.dumps({"mode": "dry-run", **fields}))
    elif args.task == "pilot":
        if args.refresh and not args.execute:
            parser.error("--refresh requires --execute")
        selection = list(catalogue.PILOT) if "pilot" in args.source else args.source
        if not args.execute:
            print("Dry run. No downloads or writes.")
        elif not args.refresh:
            print("Prefer verified local observations. Upstream freshness is not checked on reuse.")
        job = Downloader()
        records = catalogue.collect(job, selection, execute=args.execute, refresh=args.refresh)
        if records.keys() == catalogue.PILOT.keys():
            catalogue.reconcile(job, records)
        elif records:
            print("Partial selection. Run --source pilot --execute for full validation.")
    elif args.task == "history":
        job = Downloader()
        if args.mode and (job.workspace / "data/bronze/manifests/global.sqlite").exists():
            if args.mode == "execute":
                print("Global index present. Checking existing history offline. "
                      "Use collect.py matches years for authorised year downloads.")
            matches.run_years(job, "rebuild" if args.mode == "rebuild" else "verify")
        elif args.mode == "rebuild":
            matches.reconcile(job)
        else:
            matches.run(job, execute=args.mode == "execute", verify=args.mode == "verify")
    elif args.task == "years":
        job = Downloader()
        plans = matches.catalogue(job)
        if args.through is not None and args.through not in {
                int(s.source_id.split("-")[-1]) for s, _ in plans}:
            parser.error("Choose a reviewed remaining year")
        if args.mode is None:
            for source, count in plans:
                print(source.source_url, count, source.max_bytes)
        else:
            matches.run_years(job, args.mode, through=args.through)
    elif args.task == "wikidata":
        logging.basicConfig(level=logging.INFO, format="%(message)s")
        job = Downloader(policy=Policy(interval=3, retries=1, total_timeout=90))
        print(wikidata.run(job, execute=args.execute))


def collect(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if args.group == "matches":
        collect_matches(args, parser)
    elif args.group == "players":
        profiles.run(ROOT, pilot=args.pilot, build=args.build)
    elif args.group == "stadiums":
        check = stadiums.run if args.pilot else stadiums.release
        check(ROOT, build=args.build)
    elif args.task == "expand":
        photo_review.expand(ROOT, build=args.build)
    elif args.task == "review":
        if args.jerseys and args.batch:
            parser.error("The historical queue predates the jersey review")
        if args.after is not None and not args.batch:
            parser.error("--after requires --batch")
        if args.jerseys:
            media_audit.run(ROOT, build=args.build)
        elif args.batch:
            for pid in photo_review.batch(ROOT, args.batch, args.after):
                print(pid)
        else:
            photo_review.run(ROOT, build=args.build)


def process(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    if args.task is None:
        print(json.dumps(processing.run(ROOT, args.verify), sort_keys=True))
    elif args.task == "catalogue":
        if (args.action == "read") != (args.path is not None):
            parser.error("Only read requires a path")
        job = Downloader()
        if args.action == "read":
            sys.stdout.buffer.write(catalogue.read_dataset(job, args.path))
        elif args.action in ("materialize", "verify"):
            count = catalogue.verify_files(job, materialize=args.action == "materialize")
            print(f"Verified {count} physical Bronze files")
        else:
            entries = catalogue.catalogue(job, build=args.action == "build")
            if args.action == "build":
                print(f"Verified {len(entries)} Bronze paths")
            else:
                print(*sorted(entries), sep="\n")
    elif args.task == "paths":
        print(migrate.run(args.action))
    elif args.task == "previews":
        migrate.move_previews(ROOT, args.apply)
    elif args.task == "quality":
        print(quality.run(Downloader()))
    elif args.task == "competitions":
        print(competitions.run(verify=args.verify_report))
    elif args.task == "reconcile":
        print(reconcile.run(verify=args.verify_report))


def verify(group: str) -> None:
    """Replay the private snapshot in dependency order. Stop at the first error."""
    if group in ("data", "all"):
        print(migrate.run("verify"))
        job = Downloader()
        print(f"Verified {catalogue.verify_files(job, materialize=False)} physical Bronze files")
        matches.run_years(job, "verify")
        print(reconcile.run(verify=True))
    if group in ("photos", "all"):
        photo_review.run(ROOT)
        media_audit.run(ROOT)
        stadiums.release(ROOT)
    if group in ("collection", "photos", "all"):
        print(json.dumps(media_audit.audit_collection(ROOT), sort_keys=True))
    if group in ("bronze", "all"):
        print(json.dumps(processing.run(ROOT, True), sort_keys=True))


def collection_options(parser: argparse.ArgumentParser) -> None:
    groups = parser.add_subparsers(dest="group", required=True)
    tasks = groups.add_parser("matches").add_subparsers(dest="task", required=True)
    plan = tasks.add_parser("plan", help="Show the approved sources offline")
    plan.add_argument("--source", action="append", help="Approved source ID. Repeat to select several.")
    pilot = tasks.add_parser("pilot", help="Plan or run the WPL pilot")
    pilot.add_argument("--source", required=True, action="append", choices=["pilot", *catalogue.PILOT])
    mode = pilot.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--execute", action="store_true")
    pilot.add_argument("--refresh", action="store_true")
    for name in ("history", "years"):
        task = tasks.add_parser(name, help="Show the plan unless a mode is specified")
        mode = task.add_mutually_exclusive_group()
        for flag in ("execute", "verify", "rebuild"):
            mode.add_argument("--" + flag, action="store_const", const=flag, dest="mode")
        if name == "years":
            mode.add_argument("--report", action="store_const", const="report", dest="mode")
            task.add_argument("--through", type=int, help="Last year for a partial run")
    tasks.add_parser("wikidata").add_argument("--execute", action="store_true")
    players = groups.add_parser("players").add_mutually_exclusive_group()
    venues = groups.add_parser("stadiums")
    for target in (players, venues):
        target.add_argument("--build", action="store_true")
        target.add_argument("--pilot", action="store_true")
    photos = groups.add_parser("photos").add_subparsers(dest="task", required=True)
    photos.add_parser("expand").add_argument("--build", action="store_true")
    review = photos.add_parser("review")
    queue = review.add_mutually_exclusive_group()
    queue.add_argument("--build", action="store_true")
    queue.add_argument("--batch", choices=("check_category", "resolve_identity", "seek_new_evidence"))
    review.add_argument("--after", help="Last completed ID in the queue")
    review.add_argument("--jerseys", action="store_true")


def processing_options(parser: argparse.ArgumentParser) -> None:
    bronze = parser.add_subparsers(dest="group", required=True).add_parser("bronze")
    bronze.add_argument("--verify", action="store_true", help="Check the release without writing")
    tasks = bronze.add_subparsers(dest="task")
    browse = tasks.add_parser("catalogue")
    browse.add_argument("action", choices=("build", "list", "read", "materialize", "verify"))
    browse.add_argument("path", nargs="?", help="Exact logical path for read")
    tasks.add_parser("paths").add_argument("action", choices=("plan", "apply", "verify", "undo"))
    tasks.add_parser("previews").add_argument("--apply", action="store_true")
    tasks.add_parser("quality")
    for name in ("competitions", "reconcile"):
        tasks.add_parser(name).add_argument("--verify", action="store_true", dest="verify_report")


class Parser(argparse.ArgumentParser):
    """Require complete option names at every depth, especially --execute."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)


def main(command: str, argv: list[str] | None = None) -> int:
    parser = Parser(prog=command + ".py")
    try:
        if command == "collect":
            collection_options(parser)
            args = parser.parse_args(argv)
            collect(args, parser)
        elif command == "process":
            processing_options(parser)
            args = parser.parse_args(argv)
            if args.verify and args.task:
                parser.error("Use bronze --verify alone or put --verify after the report name")
            process(args, parser)
        elif command == "verify":
            parser.add_argument("group", choices=("data", "photos", "collection", "bronze", "all"))
            args = parser.parse_args(argv)
            verify(args.group)
        else:
            parser.error("Unknown command")
    except KeyboardInterrupt:
        print("Interrupted. Verify existing files before retrying.", file=sys.stderr)
        return 130
    except (AcquisitionError, OSError, ValueError, TypeError, LookupError, AttributeError,
            sqlite3.Error, RecursionError, zipfile.BadZipFile) as error:
        # Never expose private paths, provider responses or untrusted exception messages.
        if isinstance(error, AcquisitionError) and getattr(args, "task", None) not in ("wikidata", "previews"):
            print(f"Stopped. {error}", file=sys.stderr)
        else:
            print(f"Stopped ({type(error).__name__}). Check the inputs and permissions.", file=sys.stderr)
        return 1
    return 0
