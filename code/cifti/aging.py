#!/usr/bin/env python3
"""Pooled full-trial pilot using the explicitly configured shared library."""
import argparse
import json
import sys
import shlex
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
bootstrap = argparse.ArgumentParser(add_help=False)
bootstrap.add_argument("--config", type=Path, default=Path(__file__).with_name("example.json"))
bootstrap_cfg = bootstrap.parse_known_args()[0].config
shared = Path(json.loads(bootstrap_cfg.read_text())["rf1_root"])
if "--help" in sys.argv or "-h" in sys.argv:
    shared = ROOT.parent / "rf1-sra-sharedreward"
if shared.resolve() != ROOT.parent / "rf1-sra-sharedreward":
    sys.exit("Check rf1_root in config; must be the verified sibling clone")
sys.path[:0] = [str(shared / "code/cifti"), str(ROOT / "code")]
from pilot import arguments, status
from guards import (
    RF,
    BASE,
    project,
    check,
    location,
    lock,
    transaction,
    verified,
    signature,
    digest,
    rows,
    write,
    run,
    environment,
    fresh_parent,
)
from cohort import KEEP, PIN, resolve, counts
from inventory import inventory, full, parity, plan, participants, paths, preflight, preprocess
from inspect_runs import inspect, unit
from stages import process


def main():
    a, cfg = arguments(True)
    meta = [project(p, n) for p, n in [(RF, "rf1-sra-sharedreward"), (ROOT, "sharedreward-aging")]]
    base = location(ROOT, cfg)
    stage = a.stage
    offline = a.offline
    code = [m["code"] for m in meta]
    if stage in ("status", "validate"):
        status(base, stage == "validate")
        if stage == "validate":
            for inv in (base / "inventory", base / "offline"):
                if not inv.exists():
                    continue
                for p, h in PIN.items():
                    check(digest(p) == h, "altered manifest")
                for name, h in json.loads((inv / "reference-fingerprints.json").read_text()).items():
                    p = Path(name)
                    now = digest(p) if isinstance(h, str) else [p.stat().st_size, p.stat().st_mtime_ns]
                    check(now == h, "reference changed: " + name)
                print("reference check:", inv)
        return
    if stage == "wb-hole":
        from diagnostics import wb_hole

        if not a.pilot:
            return print("Preview: synthetic WB test only")
        with lock(base):
            return transaction(base / "wb-hole", signature(meta[0]["code"]), wb_hole, a.resume)
    if stage in ("fixture", "synthetic-l3", "palm"):
        if not a.pilot:
            return print("Preview, synthetic only:", stage)
        from fixture import fixture
        from smoke import smoke

        parity()
        with lock(base):
            return transaction(
                base / stage,
                signature([stage, code, full()]),
                lambda d: fixture(d, full()) if stage == "fixture" else smoke(d, stage == "palm"),
                a.resume,
            )
    check(a.manifest is not None, "pass --manifest logs/records/exclusion-ledger/retained-L1.tsv")
    selected = resolve(a.manifest, cfg["seed"])
    check(cfg["seed"] == 20261217, "bounded selection frozen")
    print(counts(selected))
    check(
        not a.pilot
        or (offline and stage == "inventory")
        or (not offline and ROOT == BASE / "sharedreward-aging"),
        "live Linux2 only",
    )
    inv = base / ("offline" if offline else "inventory")
    key = signature(
        [
            code,
            offline,
            cfg["seed"],
            cfg["image"],
            cfg["templateflow"],
            cfg["fs_license"],
            list(PIN.values()),
            full(),
        ]
    )
    if stage == "inventory":
        parity()
        if not a.pilot:
            return print("Inventory preview, no files written:", inv)
        with lock(base):
            return transaction(inv, key, lambda d: inventory(d, a.manifest, cfg, offline), a.resume)
    if stage == "preprocess" and not a.pilot:
        for i, s in enumerate(participants(selected), 1):
            if not a.participant_index or a.participant_index == i:
                print(
                    "PROPOSED; no checks or submission:",
                    shlex.join(plan(s, cfg, base / "preprocessing" / s)),
                )
        return
    if not a.pilot:
        return print("Preview:", stage, a.dataset, a.variant, "no submission")
    check(not offline, "offline is for inventory and fixtures only")
    verified(inv, key)
    db = rows(inv / "inventory.tsv")
    for r in db:
        for col in ("run", "n", "retained", "task_ready"):
            r[col] = int(r[col])
    check(
        [(unit(r), r["selection"]) for r in db] == [(unit(r), r["selection"]) for r in selected],
        "selection changed",
    )
    with lock(base):
        if stage == "preprocess":
            check(a.participant_index, "specify exactly one participant index")
            who = participants(db)
            s = who[a.participant_index - 1]
            checked = base / "preprocessing-checks"
            if a.participant_index == 2:
                verified(checked / who[0])
                check(a.first_registration_reviewed, "first registration/coverage review required")
            env = json.loads((inv / "environment.json").read_text())
            sources = preflight(s, db, cfg, env)
            work = base / "preprocessing" / s
            pkey = signature([sources, key, plan(s, cfg, work)])
            if (checked / s).exists():
                check(a.resume, "existing validation; use --resume")
                verified(checked / s, pkey)
                for p, h in json.loads((checked / s / "outputs.json").read_text()).items():
                    check(digest(p) == h, "changed preprocessing artifact")
                print("verified; skipped", s)
                return
            check(a.resources_reviewed, "inspect inventory, resources and quota before launch")
            check(
                not work.exists() and not work.is_symlink(),
                "prior attempt: inspect before using a new version",
            )
            fresh_parent(work)

            def launch(d):
                preprocess(s, db, cfg, env, work, a.resources_reviewed)
                scans = sorted((work / "prep").glob("sub-*/func/*_space-fsLR_den-91k_bold.dtseries.nii"))
                check(len(scans) == 2, "two series required")
                scans.extend(
                    [
                        p
                        for p in work.rglob("*")
                        if p.is_file()
                        and not p.is_symlink()
                        and (
                            p.name.endswith((".surf.gii", ".html", "_timeseries.tsv"))
                            or p.parent == work
                        )
                    ]
                )
                write(d / "outputs.json", {str(x): digest(x) for x in scans})

            return transaction(checked / s, pkey, launch)
        data = [r for r in db if r["selection"] and a.dataset in ("both", r["dataset"])]
        check(stage != "mean" or a.dataset == "both", "pooled demonstration only")
        for r in data:
            if r["dataset"] == "ds003745":
                w = base / "preprocessing" / r["subject"]
                if w.exists():
                    cert = base / "preprocessing-checks" / r["subject"]
                    verified(cert)
                    for p, h in json.loads((cert / "outputs.json").read_text()).items():
                        check(digest(p) == h, "changed series")
                    r.update(inspect(r, *paths(r, w / "prep", w / "fs"), "", False))
            if r["dataset"] == "ds003745" and r["subject"] == "144":
                check(
                    digest(r["source_events"])
                    == [
                        "995f6a8987c15c4dc6a85265e7b74b2c462e81e51f712868e0cdc79631495d2d",
                        "058d75fd5afb31cf742b537a79f02247b5e118619bf5ea84726ae934fa233833",
                    ][r["run"] - 1],
                    "event repair",
                )

        def ev(r):
            root = ROOT / "derivatives/fsl/EVfiles" / r["dataset"] / ("sub-" + r["subject"])
            if r["session"]:
                root = root / ("ses-" + r["session"])
            return root / "sharedreward" / ("run-" + str(r["run"]))

        process(stage, base, data, cfg, full(), ev, a.variant, a.resume, signature(code), False)


if __name__ == "__main__":
    main()
