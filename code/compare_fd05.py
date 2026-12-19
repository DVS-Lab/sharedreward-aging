#!/usr/bin/env python3
"""Read-only measurements for the fixed 24-run FD pilot. No statistical inference."""
import argparse
import csv
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import time
import numpy as np
import nibabel as nib
from scipy.stats import spearmanr
from pilot_fd05 import (
    ROOT,
    KINDS,
    ARMS,
    BASE,
    l1_path,
    require,
    plan,
    save,
    sha256,
    selected_contrasts,
    fingerprints,
    publish_text,
    matrix,
    build,
)

PRIMARY = [i for i, _, _ in selected_contrasts()]


def load(path):
    return json.loads(path.read_text())


def img(path, ref):
    f = nib.load(path)
    require(
        f.shape[:3] == ref.shape[:3]
        and np.allclose(f.affine, ref.affine, rtol=0, atol=1e-4),
        f"unaligned: {path}",
    )
    return f


def vector(folder, name, ref):
    a = img(folder / (name + ".nii.gz"), ref).get_fdata(dtype=np.float32)
    require(a.ndim == 3 and np.isfinite(a).all(), f"nonfinite {folder/name}")
    return a


def corr(x, y):
    require(x.size > 1 and x.std() > 0 and y.std() > 0, "constant or empty image")
    return float(np.corrcoef(x, y)[0, 1])


def replay_error(a, b):
    require(
        a.shape == b.shape and np.allclose(a, b, rtol=1e-5, atol=1e-5),
        "reference replay differs",
    )
    return float(np.max(np.abs(a - b)))


def paired_metrics(a, b, va, vb):
    require(len(a) > 1 and np.all(va > 0) and np.all(vb > 0), "invalid paired support")
    return dict(
        se_ratio=float(np.median(np.sqrt(vb / va))),
        se_current=float(np.median(np.sqrt(va))),
        se_fd05=float(np.median(np.sqrt(vb))),
        spatial_r=corr(a, b),
        abs_shift_se=float(np.median(abs(b - a) / np.sqrt(va))),
    )


def residual_motion(res, fd, flags):
    # Both frames of an adjacent pair must be usable in BOTH arms. FD[0] is undefined.
    allowed = np.ones(len(fd), bool)
    allowed[flags] = False
    edges = allowed[:-1] & allowed[1:]
    require(
        res.ndim == 2 and res.shape[1] == len(fd) and edges.sum() >= 20,
        "insufficient contiguous frames",
    )
    diff = np.diff(res, axis=1)[:, edges]
    rms = np.sqrt(np.mean(diff**2, axis=0, dtype=np.float64))
    rho = spearmanr(rms, fd[1:][edges]).statistic
    require(np.isfinite(rho), "undefined FD correlation")
    return dict(
        adjacent_pairs=int(edges.sum()),
        fd_dvars_rho=float(rho),
        dvars_median=float(np.median(rms)),
    )


def run_result(root, row, kind):
    d = root / row["unit"]
    ref = l1_path(ROOT / "derivatives/fsl", row, kind)
    f = nib.load(ref / "mask.nii.gz")
    a, b = [d / f"{kind}-{arm}" for arm in ARMS]
    for fit in (a, b):
        require(
            load(fit / "verified.json")["files"] == fingerprints(fit),
            "incomplete or changed fit",
        )
    for suffix in ("mat", "con"):
        require(
            np.array_equal(
                matrix(a / f"design.{suffix}"), matrix(ref / f"design.{suffix}")
            ),
            "design drift",
        )
    source, current, candidate = [folder / "stats" for folder in (ref, a, b)]
    ac, bc = [float((p / "dof").read_text()) for p in (current, candidate)]
    require(
        ac == float((source / "dof").read_text()) and min(ac, bc) > 0, "dof mismatch"
    )
    sig0, sig1 = [vector(p, "sigmasquareds", f) for p in (current, candidate)]
    errors = [replay_error(vector(source, "sigmasquareds", f), sig0)]
    mask = f.get_fdata() > 0
    reg = mask & (sig0 > 0) & (sig1 > 0)
    require(
        reg.sum() > 0 and np.array_equal(mask & (sig0 > 0), mask & (sig1 > 0)),
        "residual support changed",
    )
    info = dict(
        dataset=row["dataset"],
        stratum=row["stratum"],
        run=int(row["run"]),
        kind=kind,
        fd=row["mean_fd"],
        spikes=row["spikes"],
        old=row["cols"],
        new=len(row["new_cols"]),
        voxels=int(reg.sum()),
        current_df=ac,
        fd05_df=bc,
        df_delta=bc - ac,
        sigma2_ratio=float(np.median(sig1[reg] / sig0[reg])),
    )
    names, x = build(Path(row["raw"]))
    fd = np.array(x)[:, names.index("framewise_displacement")]
    for arm, stats in zip(ARMS, (current, candidate)):
        im = img(stats / "res4d.nii.gz", f)
        res = im.get_fdata(dtype=np.float32, caching="unchanged")[reg]
        m = residual_motion(res, fd, row["flagged"])
        info.update({arm + "_" + k: v for k, v in m.items()})
    info["rho_delta"] = info["fd05_fd_dvars_rho"] - info["current_fd_dvars_rho"]
    info["dvars_ratio"] = info["fd05_dvars_median"] / info["current_dvars_median"]
    metrics = []
    for i in PRIMARY:
        ca, cb, va, vb = [
            vector(p, name + str(i), f)
            for name in ("cope", "varcope")
            for p in (current, candidate)
        ]
        for name, z in (("cope", ca), ("varcope", va)):
            errors.append(replay_error(vector(source, name + str(i), f), z))
        require(
            np.array_equal(reg & (va > 0), reg & (vb > 0)), "contrast support mismatch"
        )
        keep = reg & (va > 0) & (vb > 0)
        metrics.append(
            dict(
                cope=i,
                n=int(keep.sum()),
                **paired_metrics(ca[keep], cb[keep], va[keep], vb[keep]),
            )
        )
    for name in ("se_ratio", "abs_shift_se", "spatial_r"):
        info[name] = float(np.median([m[name] for m in metrics]))
    info["max_replay_delta"] = max(errors)
    return info, metrics


def repeated(root, rows, kind):
    require(len(rows) == 2 and [int(r["run"]) for r in rows] == [1, 2], "pair mismatch")
    first = rows[0]
    ref = nib.load(l1_path(ROOT / "derivatives/fsl", first, kind) / "mask.nii.gz")
    dirs = [root / r["unit"] / f"{kind}-{arm}" / "stats" for arm in ARMS for r in rows]
    keep = np.logical_and.reduce(
        [
            img(
                l1_path(ROOT / "derivatives/fsl", r, kind) / "mask.nii.gz", ref
            ).get_fdata()
            > 0
            for r in rows
        ]
    )
    pairs = []
    for i in PRIMARY:
        both = keep & np.logical_and.reduce(
            [vector(p, f"varcope{i}", ref) > 0 for p in dirs]
        )
        ca, cb, fa, fb = [vector(p, f"cope{i}", ref)[both] for p in dirs]
        pairs.append(
            dict(
                dataset=first["dataset"],
                stratum=first["stratum"],
                kind=kind,
                cope=i,
                paired_voxels=int(both.sum()),
                current_r=corr(ca, cb),
                fd05_r=corr(fa, fb),
            )
        )
    return pairs


def tab(path, rows):
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(rows)
    publish_text(path, text=buf.getvalue())


def aggregate(runs, contrasts, pairs):
    group = []
    for ds in ("ds003745", "rf1"):
        for kind in KINDS:

            def subset(items):
                return [r for r in items if r["dataset"] == ds and r["kind"] == kind]

            rr = subset(runs)
            cc = subset(contrasts)
            pp = subset(pairs)
            require(
                len(rr) == 12 and len(cc) == 12 * 22 and len(pp) == 6 * 22,
                "incomplete pilot group",
            )
            rec = dict(dataset=ds, kind=kind, people=6, runs=len(rr))
            med = lambda a: round(float(np.median(a)), 6)
            for k in (
                "old",
                "new",
                "df_delta",
                "sigma2_ratio",
                "se_ratio",
                "spatial_r",
                "abs_shift_se",
                "current_fd_dvars_rho",
                "fd05_fd_dvars_rho",
                "rho_delta",
                "dvars_ratio",
            ):
                rec[k] = med([r[k] for r in rr])
            rec["max_replay_delta"] = max(r["max_replay_delta"] for r in rr)
            rec["lower_se_runs"] = sum(r["se_ratio"] < 1 for r in rr)
            rec["lower_variance_runs"] = sum(r["sigma2_ratio"] < 1 for r in rr)
            for arm in ARMS:
                rec[arm + "_between_runs_r"] = med(
                    [
                        med([r[arm + "_r"] for r in pp if r["stratum"] == s])
                        for s in sorted({x["stratum"] for x in rr})
                    ]
                )
            rec["pairs_with_higher_r"] = sum(
                med([r["fd05_r"] for r in pp if r["stratum"] == s])
                > med([r["current_r"] for r in pp if r["stratum"] == s])
                for s in sorted({x["stratum"] for x in rr})
            )
            for i in (10, 14, 16, 17):
                rec[f"cope{i}_se_ratio"] = med(
                    [r["se_ratio"] for r in cc if r["cope"] == i]
                )
            group.append(rec)
    return group


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label", required=True)
    p.add_argument("--jobs", type=int, default=4, choices=range(1, 9))
    p.add_argument("--wait-minutes", type=int, default=0, choices=range(0, 121))
    args = p.parse_args()
    require(
        re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{1,70}", args.label), "invalid label"
    )
    root = BASE / args.label
    require(
        root.resolve() == root
        and ROOT == Path("/ZPOOL/data/projects/sharedreward-aging"),
        "invalid root",
    )
    require(
        subprocess.check_output(["bash", "-c", "umask"], text=True).strip() == "0000",
        "inherited umask",
    )
    manifest = load(root / "plan.json")
    require(plan() == manifest, "inputs changed")
    roster = manifest["runs"]
    deadline = time.monotonic() + args.wait_minutes * 60

    def one(item):
        r, kind = item
        needed = [root / r["unit"] / f"{kind}-{arm}" / "verified.json" for arm in ARMS]
        while not all(x.is_file() for x in needed):
            require(time.monotonic() < deadline, "timed out waiting for fits")
            time.sleep(10)
        info, metrics = run_result(root, r, kind)
        print("Validated matched pair", r["unit"], kind, flush=True)
        return info, [
            dict(
                dataset=r["dataset"],
                stratum=r["stratum"],
                run=int(r["run"]),
                kind=kind,
                **m,
            )
            for m in metrics
        ]

    def repeat(item):
        rows, kind = item
        return repeated(root, rows, kind)

    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(one, [(r, k) for r in roster for k in KINDS]))
        repeats = list(
            pool.map(
                repeat, [(roster[i : i + 2], k) for i in range(0, 24, 2) for k in KINDS]
            )
        )
    runs = [info for info, _ in results]
    contrasts = [c for _, cs in results for c in cs]
    pairs = [item for pp in repeats for item in pp]
    summary = aggregate(runs, contrasts, pairs)
    require(plan() == manifest, "input drift")
    report = root / "technical-comparison"
    report.mkdir()
    for filename, data in [
        ("runs", runs),
        ("contrasts", contrasts),
        ("repeat", pairs),
        ("summary", summary),
    ]:
        tab(report / (filename + ".tsv"), data)
    save(
        report / "complete.json",
        dict(
            status="passed",
            models=len(runs) * 2,
            contrasts=len(contrasts),
            pairs=len(pairs),
            source=sha256(Path(__file__)),
            plan=sha256(root / "plan.json"),
            reports={p.name: sha256(p) for p in report.glob("*.tsv")},
        ),
    )
    print(
        "PASS: archived replay and matched results for 48 comparisons; 1056 paired contrasts; 528 repeat checks."
    )


if __name__ == "__main__":
    main()
