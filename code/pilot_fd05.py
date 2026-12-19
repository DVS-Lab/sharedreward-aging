#!/usr/bin/env python3
"""Paired volumetric Shared Reward nuisance pilot. Writes only to a new ignored tree."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import time

import numpy as np

from audit_group_readiness import (
    ROOT,
    require,
    selected_contrasts,
    check_events,
    check_stamp,
    fsf_settings,
    read_table,
)
from audit_l1_contrasts import audit, matrix
from audit_outputs import l1_path
from generate_fsl_confounds import build, sha256
from project_files import publish_text

BASE = ROOT / "derivatives/nuisance-pilot"
LEDGER = ROOT / "logs/records/exclusion-ledger/retained-L1.tsv"
QC = ROOT / "logs/records/analysis-qc-run-level.tsv"
KINDS = ("act", "ppi_seed-vs")
ARMS = ("current", "fd05")
MOTION = ["trans_x", "trans_y", "trans_z", "rot_x", "rot_y", "rot_z"]
FSL_ARGS = [
    "--in=../bold",
    "--rn=stats",
    "--pd=design.mat",
    "--thr=100.0",
    "--sa",
    "--ms=5",
    "--con=design.con",
]
FROZEN = "5be81a99863bcc0e276e2ea1db38729ed1b0e42d25d1618a635c2df291e03b35"


def save(path, data):
    publish_text(
        path, text=json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )


def key(r):
    return r["dataset"], r["subject"], r["session"], int(r["run"])


def select():
    require(sha256(LEDGER) == FROZEN, "retained manifest changed")
    qc = {key(r): r for r in read_table(QC)}
    by = {}
    for r in read_table(LEDGER):
        k = key(r)
        q = qc[k]
        require(
            r["input"] == q["input"] and float(q["high_motion_fd_threshold_mm"]) == 0.5,
            "QC mismatch",
        )
        with open(r["confounds"]) as f:
            cols = len(f.readline().split())
        by.setdefault(k[:3], []).append(
            dict(
                r,
                raw=q["confounds"],
                cols=cols,
                spikes=int(q["high_motion_volumes"]),
                mean_fd=float(q["mean_fd_mm"]),
                nss=int(q["nonsteady_state_volumes"]),
                n=int(q["n_volumes"]),
            )
        )
    sample = []
    for ds in ("ds003745", "rf1"):
        eligible = [
            k
            for k, rs in by.items()
            if k[0] == ds and {int(r["run"]) for r in rs} == {1, 2} and len(rs) == 2
        ]
        eligible.sort(
            key=lambda k: (
                sum(r["spikes"] for r in by[k]),
                sum(round(r["mean_fd"], 3) for r in by[k]),
                k,
            )
        )
        require(
            len(eligible) == (39 if ds == "ds003745" else 266), "two-run pool changed"
        )
        picks = {
            eligible[round((len(eligible) - 1) * p / 100)]: f"p{p}"
            for p in (10, 50, 85, 95, 100)
        }
        picks[
            max(
                (k for k in eligible if k not in picks),
                key=lambda k: max(r["cols"] for r in by[k]),
            )
        ] = "wide"
        for k, label in picks.items():
            for r in sorted(by[k], key=key):
                sample.append(
                    dict(r, stratum=label, unit=f"{ds}-{label}-run{int(r['run'])}")
                )
    require(len(sample) == len({key(r) for r in sample}) == 24, "pilot scope")
    return sample


def simplified(names, values):
    require(len(names) == len(set(names)), "duplicate nuisance names")
    columns = MOTION + [n for n in names if n.startswith("cosine")]
    require(
        len(columns) > 6 and np.isfinite(values).all(),
        "missing cosine or invalid values",
    )
    base = values[:, [names.index(c) for c in columns]]
    fd = values[:, names.index("framewise_displacement")]
    nss = values[
        :, [i for i, n in enumerate(names) if n.startswith("non_steady_state")]
    ]
    require(
        np.array_equal(nss, np.eye(len(fd))[:, : nss.shape[1]]),
        "unexpected NSS positions",
    )
    spikes = fd > 0.5
    flagged = np.flatnonzero(spikes | (nss != 0).any(axis=1))
    x = np.column_stack((base, np.eye(len(fd))[:, flagged]))
    require(
        np.linalg.matrix_rank(x - x.mean(0)) == x.shape[1],
        "dependent candidate confounds",
    )
    return x, columns + [f"indicator_frame_{i}" for i in flagged], fd, flagged


def prepare(r):
    names, values = build(Path(r["raw"]))
    values = np.array(values)
    old = np.loadtxt(r["confounds"], ndmin=2)
    require(
        old.shape == (r["n"], r["cols"]) and np.isfinite(old).all(),
        "bad production confounds",
    )
    require(
        np.allclose(old[:, : len(names)], values, atol=1e-6, rtol=0),
        "confound source drift",
    )
    x, cols, fd, flags = simplified(names, values)
    require(
        int((fd > 0.5).sum()) == r["spikes"]
        and np.isclose(fd[1:].mean(), r["mean_fd"])
        and r["nss"] == sum(n.startswith("non_steady_state") for n in names),
        "FD or NSS drift",
    )
    sources = {}
    scale = None
    mask = None
    for kind in KINDS:
        ref = l1_path(ROOT / "derivatives/fsl", r, kind)
        settings = fsf_settings(ref / "design.fsf")
        evs = check_events(settings, r)
        if kind != "act":
            evs.append(ROOT / "masks/seed-vs.nii.gz")
            require(
                Path(settings["fmri(custom11)"]).is_file(), "VS time course missing"
            )
        require(
            settings["feat_files(1)"] == r["input"]
            and settings["confoundev_files(1)"] == r["confounds"],
            "saved inputs differ",
        )
        check_stamp(
            ref,
            "l1",
            kind,
            [],
            required_inputs=[*evs, r["confounds"]],
            required_images=[r["input"], r["mask"]],
        )
        audit(ref, kind)
        log = (ref / "report_log.html").read_text()
        factors = re.findall(
            r"fslmaths prefiltered_func_data_thresh -mul (\S+) prefiltered_func_data_intnorm",
            log,
        )
        require(
            len(factors) == 1 and float(factors[0]) > 0 and scale in (None, factors[0]),
            "normalization changed",
        )
        scale = factors[0]
        require(
            "film_gls --in=filtered_func_data --rn=stats --pd=design.mat --thr=100.0 --sa --ms=5 --con=design.con"
            in log
            and "fslmaths prefiltered_func_data_intnorm filtered_func_data" in log,
            "unexpected preprocessing or FILM",
        )
        here = ref / "mask.nii.gz"
        require(
            mask is None or sha256(mask) == sha256(here), "act/PPI FEAT masks differ"
        )
        mask = here
        sources[kind] = ref
    return x, cols, fd, flags, scale, mask, sources


def plan():
    rows = select()
    for r in rows:
        x, cols, _, flags, scale, mask, refs = prepare(r)
        r.update(
            new_cols=cols,
            flagged=flags.tolist(),
            scale=scale,
            mask_sha256=sha256(mask),
            raw_sha256=sha256(Path(r["raw"])),
            current_sha256=sha256(Path(r["confounds"])),
            sources={
                k: {
                    f: sha256(ref / f)
                    for f in (
                        "design.mat",
                        "design.con",
                        "design.fsf",
                        "pooled-model-inputs.json",
                    )
                }
                for k, ref in refs.items()
            },
        )
    return dict(
        runs=rows,
        code=sha256(Path(__file__)),
        ledger=sha256(LEDGER),
        qc=sha256(QC),
        tools={
            cmd: sha256(Path(os.environ["FSLDIR"]) / "bin" / cmd)
            for cmd in ("film_gls", "feat_model", "fslmaths")
        },
    )


def command(folder, *args):
    with (folder / "commands.log").open("a") as log:
        print(" ".join(map(str, args)), file=log, flush=True)
        subprocess.run(
            [str(a) for a in args],
            cwd=folder,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )


def render(folder, ref, confounds, kind):
    folder.mkdir()
    text = (ref / "design.fsf").read_text()
    for setting, value in [
        ("fmri(outputdir)", folder / "unused"),
        ("confoundev_files(1)", confounds),
    ]:
        text, n = re.subn(
            "^set " + re.escape(setting) + r" .*$",
            f'set {setting} "{value}"',
            text,
            flags=re.M,
        )
        require(n == 1, "unexpected FSF layout")
    (folder / "design.fsf").write_text(text)
    command(folder, "feat_model", "design", confounds)
    audit(folder, kind)
    width = 10 if kind == "act" else 21
    src = matrix(ref / "design.mat")
    x = matrix(folder / "design.mat")
    require(
        np.array_equal(src[:, :width], x[:, :width]),
        "task or physiological columns changed",
    )
    require(
        np.array_equal(
            matrix(ref / "design.con")[:, :width],
            matrix(folder / "design.con")[:, :width],
        ),
        "contrast vectors changed",
    )
    if folder.name.endswith("current"):
        require(np.array_equal(x, src), "original design replay failed")
    else:
        z = np.loadtxt(confounds, ndmin=2)
        require(
            np.allclose(x[:, width:], z - z.mean(axis=0), rtol=1e-6, atol=1e-6),
            "candidate columns changed",
        )


def stages(dest, r):
    work = dest / r["unit"]
    x, cols, fd, flags, scale, mask, refs = prepare(r)
    conf = work / "fd05.tsv"
    work.mkdir()
    np.savetxt(conf, x, fmt="%.17g", delimiter="\t")
    for kind in KINDS:
        for arm in ARMS:
            render(
                work / f"{kind}-{arm}",
                refs[kind],
                r["confounds"] if arm == "current" else conf,
                kind,
            )
    command(work, "fslmaths", r["input"], "-mas", mask, "masked", "-odt", "float")
    command(work, "fslmaths", "masked", "-mul", scale, "bold", "-odt", "float")
    command(work, "fslmaths", "bold", "-Tmean", "mean_func")
    import nibabel as nib

    a, b = [nib.load(p / "mean_func.nii.gz") for p in (work, refs["act"])]
    require(
        np.allclose(a.affine, b.affine)
        and np.allclose(a.get_fdata(), b.get_fdata(), atol=1e-4, rtol=1e-6),
        "FEAT mean not reproduced",
    )
    save(
        work / "designs.json",
        {
            str(p.relative_to(work)): sha256(p)
            for p in work.glob("*/design.*")
            if p.suffix in (".mat", ".con")
        },
    )
    save(
        work / "prepared.json",
        dict(bold=sha256(work / "bold.nii.gz"), nuisance=sha256(conf)),
    )


def fingerprints(folder):
    files = [
        "design.mat",
        "design.con",
        "design.fsf",
        "stats/dof",
        "stats/sigmasquareds.nii.gz",
        "stats/res4d.nii.gz",
    ]
    files.extend(
        f"stats/{name}{i}.nii.gz"
        for i, _, _ in selected_contrasts()
        for name in ("cope", "varcope")
    )
    return {f: sha256(folder / f) for f in files}


def fit(folder):
    receipt = folder / "verified.json"
    if receipt.exists():
        require(
            json.loads(receipt.read_text())["files"] == fingerprints(folder),
            "changed fit",
        )
        return
    require(
        not (folder / "stats").exists(),
        "incomplete stats; inspect before a fresh label",
    )
    start = time.monotonic()
    command(folder, "film_gls", *FSL_ARGS)
    require(float((folder / "stats/dof").read_text()) > 0, "no residual df")
    save(receipt, dict(files=fingerprints(folder), elapsed=time.monotonic() - start))
    print("FILM complete", folder.relative_to(folder.parent.parent), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label", required=True)
    p.add_argument(
        "--stage", choices=("plan", "prepare", "fit", "check"), default="plan"
    )
    p.add_argument("--jobs", type=int, default=8, choices=range(1, 17))
    a = p.parse_args()
    require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{1,70}", a.label), "bad label")
    require(ROOT == Path("/ZPOOL/data/projects/sharedreward-aging"), "Linux2 only")
    require(
        BASE.resolve() == BASE
        and subprocess.check_output(["bash", "-c", "umask"], text=True).strip()
        == "0000",
        "check root or inherited umask",
    )
    dest = BASE / a.label
    require(dest.resolve() == dest, "redirected output")
    os.environ.pop("DISPLAY", None)
    os.environ["FSLOUTPUTTYPE"] = "NIFTI_GZ"
    manifest = plan()
    print(
        "Preflight passed: 24 runs, activation + VS-PPI, archived nuisance vs FD > 0.5.",
        flush=True,
    )
    if a.stage == "plan":
        return
    BASE.mkdir(exist_ok=True)
    with (BASE / ".pilot.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if a.stage == "prepare":
            dest.mkdir()
            save(dest / "plan.json", manifest)
            with ThreadPoolExecutor(a.jobs) as pool:
                list(pool.map(lambda r: stages(dest, r), manifest["runs"]))
            print("Prepared 24 identical-input pairs, 96 verified designs.")
            return
        require(
            json.loads((dest / "plan.json").read_text()) == manifest,
            "pilot inputs changed",
        )
        folders = []
        for r in manifest["runs"]:
            work = dest / r["unit"]
            receipt = json.loads((work / "prepared.json").read_text())
            require(
                receipt
                == dict(
                    bold=sha256(work / "bold.nii.gz"),
                    nuisance=sha256(work / "fd05.tsv"),
                ),
                "prepared data changed",
            )
            for kind in KINDS:
                for arm in ARMS:
                    folder = work / f"{kind}-{arm}"
                    require(folder.resolve() == folder, "redirected fit")
                    audit(folder, kind)
                    for f in ("design.mat", "design.con"):
                        require(
                            sha256(folder / f)
                            == json.loads((work / "designs.json").read_text())[
                                str((folder / f).relative_to(work))
                            ],
                            "design changed",
                        )
                    folders.append(folder)
        require(len(folders) == 96, "pilot scope")
        if a.stage == "fit":
            with ThreadPoolExecutor(a.jobs) as pool:
                list(pool.map(fit, folders))
        else:
            for folder in folders:
                require(
                    json.loads((folder / "verified.json").read_text())["files"]
                    == fingerprints(folder),
                    "fit changed",
                )
        print("Verified 96 FILM receipts. Run the separate numerical audit.")


if __name__ == "__main__":
    main()
