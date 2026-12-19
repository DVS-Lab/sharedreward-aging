#!/usr/bin/env python3
"""Aggregate precision check on established ROIs, without group-level inference."""
import argparse
import re
import numpy as np
import nibabel as nib
from nibabel.processing import resample_from_to
from concurrent.futures import ThreadPoolExecutor
from compare_fd05 import (
    KINDS,
    ARMS,
    BASE,
    ROOT,
    PRIMARY,
    vector,
    load,
    require,
    fingerprints,
    sha256,
    l1_path,
    tab,
    save,
    plan,
)

ROI_FILES = {
    "VS": "seed-vs.nii.gz",
    "vmPFC": "VMPFC-mask-neurovault-resliced-bin.nii.gz",
}


def precision(folder, row, kind):
    ref = nib.load(l1_path(ROOT / "derivatives/fsl", row, kind) / "mask.nii.gz")
    model = [folder / row["unit"] / f"{kind}-{arm}" for arm in ARMS]
    for fit in model:
        require(
            load(fit / "verified.json")["files"] == fingerprints(fit), "fit changed"
        )
    masks = {}
    for name, file in ROI_FILES.items():
        if kind != "act" and name == "VS":
            continue
        mask = resample_from_to(
            nib.load(ROOT / "masks" / file), (ref.shape, ref.affine), order=0
        )
        masks[name] = (mask.get_fdata() > 0) & (ref.get_fdata() > 0)
    out = []
    for i in PRIMARY:
        v, w = [vector(fit / "stats", f"varcope{i}", ref) for fit in model]
        for name, mask in masks.items():
            keep = mask & (v > 0) & (w > 0)
            require(keep.any(), "no matched positive variance")
            out.append(
                dict(
                    dataset=row["dataset"],
                    stratum=row["stratum"],
                    kind=kind,
                    run=int(row["run"]),
                    roi=name,
                    cope=i,
                    nvox=int(keep.sum()),
                    se_ratio=float(np.median(np.sqrt(w[keep] / v[keep]))),
                )
            )
    return out


def collapse(rows):
    results = []
    for ds in ("ds003745", "rf1"):
        for kind, region in (("act", "VS"), ("act", "vmPFC"), ("ppi_seed-vs", "vmPFC")):
            subset = [
                r
                for r in rows
                if (r["dataset"], r["kind"], r["roi"]) == (ds, kind, region)
            ]
            pool = {}
            for r in subset:
                maps = pool.setdefault((r["stratum"], r["run"]), {})
                require(r["cope"] not in maps, "duplicate effect")
                maps[r["cope"]] = r["se_ratio"]
            require(
                len(pool) == 12 and all(set(x) == set(PRIMARY) for x in pool.values()),
                "wrong scope",
            )
            values = np.array([np.median(list(a.values())) for a in pool.values()])
            results.append(
                dict(
                    dataset=ds,
                    kind=kind,
                    roi=region,
                    n=len(values),
                    median_voxel_se_ratio=round(float(np.median(values)), 6),
                    lower_se_runs=int((values < 1).sum()),
                    min_voxels=min(r["nvox"] for r in subset),
                    max_voxels=max(r["nvox"] for r in subset),
                )
            )
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label", required=True)
    args = p.parse_args()
    require(
        re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{1,70}", args.label), "invalid label"
    )
    root = BASE / args.label
    require(
        root.resolve() == root
        and ROOT.as_posix() == "/ZPOOL/data/projects/sharedreward-aging",
        "Linux2 only",
    )
    completed = load(root / "technical-comparison/complete.json")
    require(
        completed["status"] == "passed"
        and completed["plan"] == sha256(root / "plan.json"),
        "not complete",
    )
    roster = load(root / "plan.json")
    require(roster == plan(), "pilot inputs changed")
    masks = {n: sha256(ROOT / "masks" / p) for n, p in ROI_FILES.items()}
    with ThreadPoolExecutor(6) as pool:
        parts = pool.map(
            lambda x: precision(root, *x),
            [(r, k) for r in roster["runs"] for k in KINDS],
        )
        rows = [entry for part in parts for entry in part]
    summary = collapse(rows)
    d = root / "roi-precision"
    d.mkdir()
    tab(d / "precision.tsv", rows)
    tab(d / "summary.tsv", summary)
    save(
        d / "complete.json",
        dict(
            status="passed",
            plan=completed["plan"],
            masks=masks,
            reports={p.name: sha256(p) for p in d.glob("*.tsv")},
            source=sha256(ROOT / "code/roi_fd05.py"),
        ),
    )
    print("Verified paired voxelwise SE within VS / vmPFC, not SE of ROI averages.")


if __name__ == "__main__":
    main()
