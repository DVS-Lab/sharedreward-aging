#!/usr/bin/env python3
"""Portable index of frozen, signed group results; optional Linux2 read-only file audit."""
import argparse
import csv
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
LAB = Path("/ZPOOL/data/projects")
AGE = LAB / "sharedreward-aging"
RF = LAB / "rf1-sra-sharedreward"
LABELS = ("L3-mean-activation-20261019-171229", "L3-FLAME1-age-interactions-20261019-091356")
PHASE = RF / "logs/records/phase-resolved-20261005-144746"


def rows(p):
    with p.open(newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def read(p):
    return json.loads(p.read_text())


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def records():
    names = {int(r["candidate_cope"]): r["contrast_name"]
             for r in rows(ROOT / "templates/FULLTRIAL_CONTRAST_CANDIDATE.tsv")}
    for label in LABELS:
        report = Path("logs/records/L3-preliminary") / label
        done = read(ROOT / report / "completion.json")
        plan = read(ROOT / report / "plan.json")["specifications"]
        require(done["complete"] and done["completed_models"] == len(plan), label)
        for spec in plan:
            fam, kind, n = (spec[k] for k in ("family", "kind", "cope"))
            model = f"{fam}_{kind}_cope-{n}"
            log = report / (model + ".json")
            result = read(ROOT / log)
            root = AGE / "derivatives/fsl/L3-preliminary" / label / model
            feat = root / "L3.gfeat/cope1.feat"
            require(all(spec[k] == result[k] for k in ("family","kind","cope","columns","names","n"))
                    and Path(result["output"]) == feat.parent
                    and [r["contrast"] for r in result["results"]] == list(range(1, len(spec["names"])+1)), model)
            for i, name in enumerate(spec["names"], 1):
                yield dict(label=label, model=model, family=fam, kind=kind, n=spec["n"],
                    task_cope=n, task_contrast=names[n], group_stat=i, group_contrast=name,
                    provisional=done["provisional"], model_dir=root,
                    cope=feat/f"stats/cope{i}.nii.gz", varcope=feat/f"stats/varcope{i}.nii.gz",
                    zstat=feat/f"stats/zstat{i}.nii.gz", thresholded=feat/f"thresh_zstat{i}.nii.gz",
                    cluster_mask=feat/f"cluster_mask_zstat{i}.nii.gz",
                    cluster_table=feat/f"cluster_zstat{i}_std.txt", mask=feat/"mask.nii.gz",
                    design=feat/"design.mat", contrasts=feat/"design.con", groups=feat/"design.grp",
                    smoothness=feat/"stats/smoothness", report=feat/"report.html", fsf=root/"design.fsf",
                    inputs=root/"ordered-inputs.tsv", subjects=root.parent/f"{fam}-subject-design.tsv",
                    directory_mask=root/"directory-mask.nii.gz", analysis_mask=root/"analysis-mask.nii.gz",
                    vmPFC=root/"roi-vmPFC-values.tsv", VS=root/"roi-VS-values.tsv" if kind=="act" else "",
                    roi_summary=AGE/report/"roi-results.tsv", roi_plot=AGE/"qc/L3-preliminary"/label/f"{fam}-roi.png",
                    support=AGE/report/"analysis-support.tsv", audit=AGE/log)


def verify(data, user, lower):
    import os
    import pwd
    import stat
    from functools import lru_cache
    account = pwd.getpwnam(user)
    groups = os.getgrouplist(user, account.pw_gid)
    count = 0

    @lru_cache(maxsize=16384)
    def check(p, directory=False):
        nonlocal count
        if p.parent != p:
            check(p.parent, True)
        s = p.stat()
        shift = 6 if s.st_uid == account.pw_uid else 3 if s.st_gid in groups else 0
        bit = 1 if directory else 4
        require((stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode) and s.st_size)
                and (s.st_mode >> shift) & bit, f"{user}: check type/size/access {p}")
        if p.is_symlink():
            check(p.resolve(strict=True), directory)
        count += not directory

    require(ROOT == AGE, "Run --verify on Linux2")
    for row in data:
        for k, v in row.items():
            if isinstance(v, Path):
                check(v, k == "model_dir")
    print(f"{len(data)} signed group maps, {count} files checked for {user}", flush=True)
    if not lower:
        return
    ready = AGE / "logs/records/L3-preliminary" / LABELS[0] / "readiness"

    def fit(path, nums):
        for f in ("design.mat", "design.con", "mask.nii.gz"):
            check(path/f)
        for i in nums:
            for statname in ("cope", "varcope", "zstat"):
                check(path/f"stats/{statname}{i}.nii.gz")

    primary = [n for n in range(1, 29) if n not in (7,8,9,20,21,22)]
    for i, r in enumerate(rows(ready/"l1-audit.tsv"), 1):
        require(r["status"] == "verified", r["path"])
        fit(Path(r["path"]), primary)
    require(i == 1326, i)
    print("Pooled L1:", i, flush=True)
    for i, r in enumerate(rows(ready/"verified-pre-QC-candidates.tsv"), 1):
        for k in ("cope_path", "varcope_path", "mask_path"):
            check(Path(r[k]))
        if r["strategy"] == "fixed_effects":
            fit(Path(r["mask_path"]).parent, [1])
    require(i == 15752, i)
    print("Pooled subject contrast inputs:", i, flush=True)
    for i, r in enumerate(rows(PHASE/"L1-all.tsv"), 1):
        ses, sub, run = r["session"], r["subject"], int(r["run"])
        feat = RF/f"derivatives/fsl/sub-{sub}/ses-{ses}/L1_task-sharedreward_ses-{ses}_model-1_type-act_run-{run}_smTo-6.feat"
        fit(feat, range(1,35))
    require(i == 655, i)
    for i, r in enumerate(rows(PHASE/"verified-subject-outputs.tsv"), 1):
        if r["strategy"] == "fixed_effects":
            for j in range(1,35):
                fit(Path(r["output"])/f"cope{j}.feat", [1])
        else:
            check(Path(r["output"]), True)
    require(i == 346, i)
    print(f"Phase L1 655, subject outputs {i}. All checked (POSIX read/traverse; not a login test).")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify", action="store_true")
    p.add_argument("--lower", action="store_true", help="Also check both repos' L1/L2 paths on Linux2")
    p.add_argument("--user", default=None)
    args = p.parse_args()
    data = list(records())
    require(len(data) == len({(r["model"],r["group_stat"]) for r in data}) == 50, "Index count")
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=data[0], delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    if args.verify or args.lower:
        import getpass
        require((ROOT/"docs/COOPER_RESULTS_INDEX.tsv").read_text() == out.getvalue(), "Index drift")
        verify(data, args.user or getpass.getuser(), args.lower)
    else:
        sys.stdout.write(out.getvalue())


if __name__ == "__main__":
    main()
