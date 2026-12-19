#!/usr/bin/env python3
"""Paired, technical comparisons only. Reads the fixed FD05 pilot and A/B/C fits."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import nibabel as nib
from nibabel.processing import resample_from_to
import numpy as np

import ablate_fd05 as abc
from ablate_fd05 import base, SOURCE, KINDS, ROOT, read, require, sha256
from compare_fd05 import (
    PRIMARY,
    vector,
    img,
    corr,
    paired_metrics,
    residual_motion,
    tab,
)
from roi_fd05 import ROI_FILES


def arms(ds):
    return (
        ("current", "fd05", "A")
        if ds == "ds003745"
        else ("current", "fd05", "A", "B", "C")
    )


def comparisons(ds):
    active = arms(ds)
    # numerator / denominator; also test isolated additions conditional on the other group.
    pairs = [(name, "current") for name in active[1:]] + [
        (name, "fd05") for name in active[2:]
    ]
    if ds == "rf1":
        pairs.extend([("C", "A"), ("C", "B")])
    return pairs


def load_checks(root):
    source = abc.validate_source()
    entries = read(root / "plan.json")["runs"]
    require(
        len(entries) == 24 and read(root / "plan.json") == abc.manifest(entries),
        "plan mismatch",
    )
    for r, e in zip(source, entries):
        expected, m = abc.ingredients(r)
        require(e == expected, "unexpected columns or inputs")
        abc.check_unit(root, e, m)
    return list(zip(source, entries))


def fit_info(root, r, e, kind):
    stats = {}
    counts = {"current": r["cols"], "fd05": len(r["new_cols"])}
    counts.update({k: len(v) for k, v in e["columns"].items()})
    for arm in arms(r["dataset"]):
        a = e["aliases"].get(arm, arm)
        fit = (SOURCE if a in base.ARMS else root) / r["unit"] / f"{kind}-{a}"
        require(
            fit.resolve() == fit
            and read(fit / "verified.json")["files"] == base.fingerprints(fit),
            "changed fit",
        )
        stats[arm] = fit / "stats"
        counts[arm] = counts[a]
    return stats, counts


def run_info(root, item, kind):
    row, e = item
    ds = row["dataset"]
    stats, counts = fit_info(root, row, e, kind)
    mask = base.l1_path(ROOT / "derivatives/fsl", row, kind) / "mask.nii.gz"
    require(sha256(mask) == row["mask_sha256"], "run mask drift")
    ref = nib.load(mask)
    brain = ref.get_fdata() > 0
    roi = {
        region: resample_from_to(
            nib.load(ROOT / "masks" / file), (ref.shape, ref.affine), order=0
        ).get_fdata()
        > 0
        for region, file in ROI_FILES.items()
        if kind == "act" or region != "VS"
    }
    names, v = base.build(Path(row["raw"]))
    fd = np.asarray(v)[:, names.index("framewise_displacement")]
    sigma = {a: vector(d, "sigmasquareds", ref) for a, d in stats.items()}
    keep = brain & (sigma["current"] > 0)
    m = {}
    for a, d in stats.items():
        require(
            keep.any() and np.array_equal(keep, brain & (sigma[a] > 0)),
            "variance support mismatch",
        )
        res = img(d / "res4d.nii.gz", ref).get_fdata(
            dtype=np.float32, caching="unchanged"
        )[keep]
        m[a] = residual_motion(res, fd, row["flagged"])
        del res
        m[a]["df"] = float((d / "dof").read_text())
        require(m[a]["df"] > 0, "bad df")
    units = {}
    for a, b in comparisons(ds):
        info = dict(
            dataset=ds,
            stratum=row["stratum"],
            run=int(row["run"]),
            kind=kind,
            arm=a,
            reference=b,
        )
        units[a, b] = dict(
            **info,
            columns=counts[a],
            df=m[a]["df"],
            df_delta=m[a]["df"] - m[b]["df"],
            sigma2_ratio=float(np.median(sigma[a][keep] / sigma[b][keep])),
            dvars_ratio=m[a]["dvars_median"] / m[b]["dvars_median"],
            rho=m[a]["fd_dvars_rho"],
            rho_delta=m[a]["fd_dvars_rho"] - m[b]["fd_dvars_rho"],
        )
    return ref, stats, keep, roi, units


def med(x):
    value = float(np.median(list(x)))
    require(np.isfinite(value), "invalid summary")
    return value


def compare_person(root, two, kind):
    first, second = two[0][0], two[1][0]
    require(
        [int(first["run"]), int(second["run"])] == [1, 2]
        and base.key(first)[:3] == base.key(second)[:3],
        "bad pair",
    )
    pair = [run_info(root, item, kind) for item in two]
    ds = first["dataset"]
    contrasts = []
    repeats = []
    for i in PRIMARY:
        maps = []
        good = []
        for ref, stats, reg, rois, units in pair:
            co = {a: vector(d, f"cope{i}", ref) for a, d in stats.items()}
            va = {a: vector(d, f"varcope{i}", ref) for a, d in stats.items()}
            support = reg & (va["current"] > 0)
            require(
                support.any()
                and all(np.array_equal(support, reg & (x > 0)) for x in va.values()),
                "contrast support mismatch",
            )
            maps.append(co)
            good.append(support)
            for (a, b), info in units.items():
                w = paired_metrics(
                    co[b][support], co[a][support], va[b][support], va[a][support]
                )
                line = {
                    k: info[k]
                    for k in ("dataset", "stratum", "run", "kind", "arm", "reference")
                }
                line.update(
                    cope=i,
                    nvox=int(support.sum()),
                    **{k: w[k] for k in ("se_ratio", "spatial_r", "abs_shift_se")},
                )
                for region in ROI_FILES:
                    if region in rois:
                        s = support & rois[region]
                        require(s.any(), "empty ROI")
                        line[region] = float(np.median(np.sqrt(va[a][s] / va[b][s])))
                    else:
                        line[region] = ""
                contrasts.append(line)
        both = good[0] & good[1]
        require(
            np.allclose(pair[0][0].affine, pair[1][0].affine, rtol=0, atol=1e-4),
            "mismatched grids",
        )
        rval = {a: corr(maps[0][a][both], maps[1][a][both]) for a in arms(ds)}
        for a, b in comparisons(ds):
            repeats.append(
                dict(
                    dataset=ds,
                    stratum=first["stratum"],
                    kind=kind,
                    arm=a,
                    reference=b,
                    cope=i,
                    nvox=int(both.sum()),
                    arm_r=rval[a],
                    ref_r=rval[b],
                )
            )
    runs = []
    for *_, units in pair:
        for (a, b), info in units.items():
            rows = [
                x
                for x in contrasts
                if x["run"] == info["run"] and x["arm"] == a and x["reference"] == b
            ]
            require(
                len(rows) == 22 and {x["cope"] for x in rows} == set(PRIMARY),
                "missing contrasts",
            )
            for k in ("se_ratio", "spatial_r", "abs_shift_se", "VS", "vmPFC"):
                info[k] = med(x[k] for x in rows) if rows[0][k] != "" else ""
            runs.append(info)
    print("Verified paired runs", ds, first["stratum"], kind, flush=True)
    return runs, contrasts, repeats


def summary(runs, contrasts, repeats):
    groups = []
    for ds in ("ds003745", "rf1"):
        for k in KINDS:
            for a, b in comparisons(ds):

                def pick(rows):
                    return [
                        r
                        for r in rows
                        if (r["dataset"], r["kind"], r["arm"], r["reference"])
                        == (ds, k, a, b)
                    ]

                rr, cc, pp = map(pick, (runs, contrasts, repeats))
                people = sorted({r["stratum"] for r in rr})
                require(
                    len(rr) == 12
                    and len(cc) == 264
                    and len(pp) == 132
                    and len(people) == 6,
                    "wrong group sizes",
                )
                record = dict(dataset=ds, kind=k, arm=a, reference=b, runs=12, people=6)
                for field in (
                    "columns",
                    "df",
                    "df_delta",
                    "se_ratio",
                    "sigma2_ratio",
                    "dvars_ratio",
                    "rho",
                    "rho_delta",
                    "spatial_r",
                    "abs_shift_se",
                    "VS",
                    "vmPFC",
                ):
                    record[field] = (
                        round(med(x[field] for x in rr), 6)
                        if rr[0][field] != ""
                        else ""
                    )
                record["min_df"] = min(x["df"] for x in rr)
                record["lower_se_runs"] = sum(x["se_ratio"] < 1 for x in rr)
                record["without_wide_se"] = round(
                    med(x["se_ratio"] for x in rr if x["stratum"] != "wide"), 6
                )
                record["wide_se"] = round(
                    med(x["se_ratio"] for x in rr if x["stratum"] == "wide"), 6
                )
                for field in ("arm_r", "ref_r"):
                    record[field] = round(
                        med(
                            med(x[field] for x in pp if x["stratum"] == s)
                            for s in people
                        ),
                        6,
                    )
                for i in (10, 14, 16, 17):
                    record[f"cope{i}_se_ratio"] = round(
                        med(x["se_ratio"] for x in cc if x["cope"] == i), 6
                    )
                groups.append(record)
    return groups


def verify_bridge(groups):
    for sub, source in (
        ("technical-comparison", "summary.tsv"),
        ("roi-precision", "summary.tsv"),
    ):
        for old in base.read_table(SOURCE / sub / source):
            r = next(
                t
                for t in groups
                if (t["dataset"], t["kind"], t["arm"], t["reference"])
                == (old["dataset"], old["kind"], "fd05", "current")
            )
            if sub == "technical-comparison":
                for k in (
                    "se_ratio",
                    "sigma2_ratio",
                    "spatial_r",
                    "df_delta",
                    "dvars_ratio",
                    "rho_delta",
                    "abs_shift_se",
                    "lower_se_runs",
                    "cope10_se_ratio",
                    "cope14_se_ratio",
                    "cope16_se_ratio",
                    "cope17_se_ratio",
                ):
                    require(
                        abs(r[k] - float(old[k])) < 2e-6, f"FD05 reference drift: {k}"
                    )
                for a, b in (
                    ("arm_r", "fd05_between_runs_r"),
                    ("ref_r", "current_between_runs_r"),
                ):
                    require(abs(r[a] - float(old[b])) < 2e-6, "repeat drift")
            else:
                require(
                    abs(r[old["roi"]] - float(old["median_voxel_se_ratio"])) < 2e-6,
                    "ROI drift",
                )


def ready(root, pair, kind):
    return all(
        (root / e["unit"] / f"{kind}-{arm}" / "verified.json").is_file()
        for _, e in pair
        for arm in e["columns"]
    )


def publish_report(root, tables, masks, verify_unsealed=False):
    report = root / "comparison"
    if verify_unsealed:
        require(report.is_dir() and report.resolve() == report, "bad report path")
        require(
            {p.name for p in report.iterdir()} == set(tables), "unexpected report files"
        )
        # Completion order can differ between runs. Compare entire records,
        # including multiplicity, without changing the original tables.
        with TemporaryDirectory(dir=root) as scratch:
            for name, data in tables.items():
                old, new = report / name, Path(scratch) / name
                require(old.is_file() and not old.is_symlink(), "bad table path")
                tab(new, data)
                require(
                    sorted(new.read_bytes().splitlines())
                    == sorted(old.read_bytes().splitlines()),
                    f"recomputed rows differ: {name}",
                )
    else:
        report.mkdir()
        for name, data in tables.items():
            tab(report / name, data)
    require(not (report / "complete.json").exists(), "already completed")
    base.save(
        report / "complete.json",
        dict(
            status="passed",
            plan=sha256(root / "plan.json"),
            verified_unsealed=verify_unsealed,
            code={
                f: sha256(ROOT / "code" / f)
                for f in (
                    "ablate_fd05.py",
                    "evaluate_fd05.py",
                    "compare_fd05.py",
                    "roi_fd05.py",
                )
            },
            masks=masks,
            reports={n: sha256(report / n) for n in tables},
        ),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label", required=True)
    p.add_argument(
        "--verify-unsealed",
        action="store_true",
        help="Recompute and compare every row before sealing an interrupted report.",
    )
    p.add_argument("--jobs", type=int, choices=range(1, 9), default=4)
    p.add_argument("--wait-minutes", type=int, choices=range(0, 121), default=0)
    args = p.parse_args()
    root = abc.paths(args.label)
    report = root / "comparison"
    with (root / ".comparison.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(
            report.exists() == args.verify_unsealed
            and not (report / "complete.json").exists(),
            "choose an unpublished comparison or verify existing unsealed tables",
        )
        checks = load_checks(root)
        masks = {k: sha256(ROOT / "masks" / n) for k, n in ROI_FILES.items()}
        tasks = [
            (checks[i : i + 2], kind)
            for i in range(0, len(checks), 2)
            for kind in KINDS
        ]
        deadline = time.monotonic() + args.wait_minutes * 60
        futures = []
        with ThreadPoolExecutor(args.jobs) as pool:
            while tasks:
                for pair, k in tasks.copy():
                    if ready(root, pair, k):
                        futures.append(pool.submit(compare_person, root, pair, k))
                        tasks.remove((pair, k))
                for f in futures:
                    if f.done():
                        f.result()
                if tasks:
                    require(time.monotonic() < deadline, "missing fit receipts")
                    time.sleep(10)
        results = [f.result() for f in futures]
        runs, contrasts, repeats = (
            [x for triplet in results for x in triplet[i]] for i in range(3)
        )
        groups = summary(runs, contrasts, repeats)
        require(
            len(groups) == 24
            and len(runs) == 288
            and len(contrasts) == 6336
            and len(repeats) == 3168,
            "wrong scope",
        )
        verify_bridge(groups)
        require(
            checks == load_checks(root)
            and masks == {k: sha256(ROOT / "masks" / n) for k, n in ROI_FILES.items()},
            "inputs changed",
        )
        publish_report(
            root,
            {
                "summary.tsv": groups,
                "runs.tsv": runs,
                "contrasts.tsv": contrasts,
                "repeat.tsv": repeats,
            },
            masks,
            args.verify_unsealed,
        )
        print(
            "PASS: verified inputs, original FD05 bridge, 288 paired run comparisons and 3168 cross-run checks."
        )


if __name__ == "__main__":
    main()
