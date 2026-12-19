#!/usr/bin/env python3
"""Fixed FD05 ablation: add six aCompCor, rejected RF1 ICs, or both."""
import argparse
import fcntl
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess

import numpy as np

import pilot_fd05 as base
from pilot_fd05 import BASE, ROOT, KINDS, require, save, sha256, matrix

SOURCE = BASE / "fd05-pairs-20261218-1946"
ACOMP = [f"a_comp_cor_{i:02}" for i in range(6)]


def read(p):
    return json.loads(p.read_text())


def paths(label):
    require(re.fullmatch(r"fd05-abc-[a-zA-Z0-9_-]{1,56}", label), "bad label")
    target = BASE / label
    require(
        ROOT == Path("/ZPOOL/data/projects/sharedreward-aging")
        and target.resolve() == target
        and SOURCE.resolve() == SOURCE,
        "unexpected location",
    )
    require(
        subprocess.check_output(["bash", "-c", "umask"], text=True).strip() == "0000",
        "check inherited umask",
    )
    return target


def variants(names, raw, old, ds):
    require(ds in ("ds003745", "rf1"), "dataset")
    require(
        old.shape[0] == len(raw)
        and old.shape[1] >= len(names)
        and np.isfinite(old).all()
        and np.allclose(old[:, : len(names)], raw, rtol=0, atol=1e-6),
        "unverified production base",
    )
    x, cols, _, flags = base.simplified(names, raw)
    ac = old[:, [names.index(n) for n in ACOMP]]
    ted = old[:, len(names) :]
    require(ds == "rf1" or not ted.shape[1], "unexpected single-echo columns")
    icnames = [f"rejected_column_{j}" for j in range(ted.shape[1])]
    result = {"A": (np.column_stack([x, ac]), cols + ACOMP)}
    aliases = {"A": "A", "B": "fd05", "C": "A"}
    if icnames:
        result["B"] = np.column_stack([x, ted]), cols + icnames
        result["C"] = np.column_stack([x, ac, ted]), cols + ACOMP + icnames
        aliases.update(B="B", C="C")
    for z, fields in result.values():
        require(
            len(fields) == z.shape[1]
            and np.linalg.matrix_rank(z - z.mean(axis=0)) == len(fields),
            "dependent candidate columns",
        )
    return x, flags.tolist(), aliases, result


def validate_source():
    info = read(SOURCE / "plan.json")
    require(info == base.plan(), "pilot input, tool or roster changed")
    for name in ("technical-comparison", "roi-precision"):
        d = SOURCE / name
        seal = read(d / "complete.json")
        require(
            seal["status"] == "passed"
            and seal["plan"] == sha256(SOURCE / "plan.json")
            and all(sha256(d / n) == h for n, h in seal["reports"].items()),
            "original reports changed",
        )
    return info["runs"]


def ingredients(row):
    src = SOURCE / row["unit"]
    seal = read(src / "prepared.json")
    require(
        seal
        == dict(bold=sha256(src / "bold.nii.gz"), nuisance=sha256(src / "fd05.tsv")),
        "prepared inputs changed",
    )
    names, values = base.build(Path(row["raw"]))
    old = np.loadtxt(row["confounds"], ndmin=2)
    x, flags, aliases, models = variants(names, np.array(values), old, row["dataset"])
    require(
        flags == row["flagged"]
        and np.array_equal(x, np.loadtxt(src / "fd05.tsv", ndmin=2)),
        "flag or base matrix drift",
    )
    return (
        dict(
            unit=row["unit"],
            prepared=seal,
            aliases=aliases,
            columns={a: fields for a, (_, fields) in models.items()},
        ),
        models,
    )


def prepare(root, row, entry, models):
    dest = root / row["unit"]
    dest.mkdir()
    # A read-only input for FILM. No links to old stats, designs or result folders.
    (dest / "bold.nii.gz").symlink_to(SOURCE / row["unit"] / "bold.nii.gz")
    for arm, (z, _) in models.items():
        conf = dest / f"{arm}.tsv"
        np.savetxt(conf, z, fmt="%.17g", delimiter="\t")
        for kind in KINDS:
            ref = base.l1_path(ROOT / "derivatives/fsl", row, kind)
            base.render(dest / f"{kind}-{arm}", ref, conf, kind)
    save(dest / "designs.json", designs(dest, entry))


def designs(dest, entry):
    files = [dest / f"{a}.tsv" for a in entry["columns"]]
    files.extend(
        dest / f"{k}-{a}" / f"design.{s}"
        for a in entry["columns"]
        for k in KINDS
        for s in ("mat", "con", "fsf")
    )
    return {str(p.relative_to(dest)): sha256(p) for p in files}


def check_unit(root, entry, models):
    d = root / entry["unit"]
    bold = d / "bold.nii.gz"
    require(
        d.resolve() == d
        and bold.resolve() == SOURCE / entry["unit"] / "bold.nii.gz"
        and read(d / "designs.json") == designs(d, entry),
        "input or design changed",
    )
    queue = []
    for arm, (z, _) in models.items():
        require(
            np.array_equal(np.loadtxt(d / f"{arm}.tsv", ndmin=2), z), "confound drift"
        )
        for kind in KINDS:
            f = d / f"{kind}-{arm}"
            require(f.resolve() == f, "redirected fit")
            base.audit(f, kind)
            x = matrix(f / "design.mat")
            start = 10 if kind == "act" else 21
            ref = matrix(SOURCE / entry["unit"] / f"{kind}-current" / "design.mat")
            require(
                np.array_equal(x[:, :start], ref[:, :start])
                and np.allclose(x[:, start:], z - z.mean(0), atol=1e-6, rtol=1e-6),
                "task, seed, interaction or nuisance mismatch",
            )
            queue.append((x.shape[1], f))
    return queue


def manifest(entries):
    return dict(
        source=SOURCE.name,
        source_sha256=sha256(SOURCE / "plan.json"),
        script=sha256(Path(__file__)),
        runs=entries,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument(
        "--stage", choices=("plan", "prepare", "fit", "check"), default="plan"
    )
    parser.add_argument("--jobs", type=int, choices=range(1, 17), default=8)
    args = parser.parse_args()
    root = paths(args.label)
    os.environ.pop("DISPLAY", None)
    os.environ["FSLOUTPUTTYPE"] = "NIFTI_GZ"
    with (BASE / ".pilot.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = validate_source()
        with ThreadPoolExecutor(min(args.jobs, 8)) as pool:
            ingredients_by_run = list(pool.map(ingredients, rows))
        entries = [a for a, _ in ingredients_by_run]
        count = sum(len(r["columns"]) * len(KINDS) for r in entries)
        require(len(rows) == 24 and count <= 96, "outside pilot scope")
        print(
            f"24 frozen runs, {count} new fits; {144-count} model slots reuse identical fits.",
            flush=True,
        )
        for ds in ("ds003745", "rf1"):
            for arm in "ABC":
                widths = [
                    len(e["columns"][arm])
                    for e in entries
                    if e["unit"].startswith(ds + "-") and arm in e["columns"]
                ]
                if widths:
                    print(
                        ds,
                        arm,
                        len(widths),
                        "runs, columns",
                        min(widths),
                        max(widths),
                        flush=True,
                    )
        if args.stage == "plan":
            return
        info = manifest(entries)
        if args.stage == "prepare":
            root.mkdir()
            with ThreadPoolExecutor(args.jobs) as pool:
                results = [
                    pool.submit(prepare, root, r, e, m)
                    for r, (e, m) in zip(rows, ingredients_by_run)
                ]
                for result in results:
                    result.result()
            save(root / "plan.json", info)
        require(read(root / "plan.json") == info, "input or code mismatch")
        queue = sorted(
            [pair for e, m in ingredients_by_run for pair in check_unit(root, e, m)],
            reverse=True,
        )
        require(len(set(f for _, f in queue)) == count, "wrong queue")
        print("Verified all designs and primary contrasts", flush=True)
        if args.stage == "prepare":
            return
        if args.stage == "fit":
            with ThreadPoolExecutor(args.jobs) as pool:
                list(pool.map(base.fit, [f for _, f in queue]))
        for _, f in queue:
            require(
                read(f / "verified.json")["files"] == base.fingerprints(f),
                "fit changed",
            )
        print(f"PASS: {count} verified new FILM fits.", flush=True)


if __name__ == "__main__":
    main()
