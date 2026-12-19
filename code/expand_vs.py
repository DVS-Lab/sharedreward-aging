#!/usr/bin/env python3
"""Fixed expanded VS sensitivity comparison. Volumetric activation only."""
import argparse
import fcntl
import os
from pathlib import Path
import random
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import nibabel as nib
from nibabel.processing import resample_from_to

import audit_group_readiness as gr
import ablate_fd05 as abc
from ablate_fd05 import (
    ROOT,
    SOURCE,
    BASE,
    base as b,
    require,
    sha256,
    read,
    save,
    matrix,
)
from compare_fd05 import vector

SEED = 20261218
L2 = b.LEDGER.with_name("retained-L2.tsv")
FROZEN_L2 = "78ea3eea75f8ef5bcbada721e63555023fcdb40a911ab526a0be2b0c4bb42ca6"
ABC = BASE / "fd05-abc-20261218-2129"
VS = ROOT / "masks/seed-vs.nii.gz"
ALLOW = ROOT / "resources/age-mask-allowance-20261018.json"
DATASETS = ("ds003745", "rf1")


def select(l1, l2):
    gr.validate_manifests(l1, l2)
    ids = {d: sorted(r["subject"] for r in l2 if r["dataset"] == d) for d in DATASETS}
    require(
        [len(set(ids[d])) for d in DATASETS] == [43, 315] and len(l2) == 358,
        "retained pool changed",
    )
    keep = set(random.Random(SEED).sample(ids["rf1"], 50))
    rows = [r for r in l1 if r["dataset"] == "ds003745" or r["subject"] in keep]
    require(
        [sum(r["dataset"] == d for r in rows) for d in DATASETS] == [82, 92],
        "run count changed",
    )
    return sorted(rows, key=b.key)


def historical(names, raw, old, design, reviewed):
    """Check the archived columns against the fitted model BEFORE using them."""
    require(
        old.shape == (len(raw), design.shape[1] - 10)
        and old.shape[1] >= len(names)
        and np.isfinite(old).all()
        and np.allclose(design[:, 10:], old - old.mean(0), atol=1e-6, rtol=1e-6),
        "production design mismatch",
    )
    diff = np.flatnonzero((np.abs(old[:, : len(names)] - raw) > 1e-6).any(0)).tolist()
    if diff:
        require(
            reviewed and diff == list(range(6)) and names[:6] == abc.ACOMP,
            "unexpected fMRIPrep drift",
        )
        raw = raw.copy()
        raw[:, :6] = old[:, :6]
    return raw, diff


def reference(r):
    return b.l1_path(ROOT / "derivatives/fsl", r, "act")


def region(ref):
    image = nib.load(ref / "mask.nii.gz")
    v = (
        resample_from_to(nib.load(VS), (image.shape, image.affine), order=0).get_fdata()
        > 0
    )
    require(v.sum() == 117 and np.all(image.get_fdata()[v] > 0), "incomplete VS")
    return image, v


def check_cope(f):
    c = matrix(f / "design.con")[9]
    require(
        np.array_equal(c[:6], [-1, 1, -1, 1, -1, 1]) and not c[6:].any(),
        "not win - loss",
    )


def stats_files(f):
    return {
        k: sha256(f / "stats" / k)
        for k in (
            "dof",
            "cope10.nii.gz",
            "varcope10.nii.gz",
            "zstat10.nii.gz",
            "tstat10.nii.gz",
        )
    }


def inspect(r, q, previous, allow):
    ref = reference(r)
    s = b.fsf_settings(ref / "design.fsf")
    require(
        r["input"] == q["input"] == s["feat_files(1)"]
        and s["confoundev_files(1)"] == r["confounds"]
        and float(q["high_motion_fd_threshold_mm"]) == 0.5,
        "QC or inputs changed",
    )
    warnings = []
    gr.check_stamp(
        ref,
        "l1",
        "act",
        [],
        required_inputs=[*gr.check_events(s, r), r["confounds"]],
        required_images=[r["input"], r["mask"]],
        mask_allowance=allow,
        allowed_mask=r["mask"],
        warnings=warnings,
    )
    b.audit(ref, "act")
    check_cope(ref)
    log = (ref / "report_log.html").read_text()
    factors = re.findall(
        r"fslmaths prefiltered_func_data_thresh -mul (\S+) prefiltered_func_data_intnorm",
        log,
    )
    require(
        len(factors) == 1
        and float(factors[0]) > 0
        and "fslmaths prefiltered_func_data_intnorm filtered_func_data" in log
        and "film_gls --in=filtered_func_data --rn=stats --pd=design.mat --thr=100.0 --sa --ms=5 --con=design.con"
        in log,
        "unexpected preprocessing",
    )
    names, values = b.build(Path(q["confounds"]))
    old = np.loadtxt(r["confounds"], ndmin=2)
    raw, diff = historical(
        names,
        np.array(values),
        old,
        matrix(ref / "design.mat"),
        bool(warnings) and r["dataset"] == "rf1",
    )
    x, flags, aliases, extra = abc.variants(names, raw, old, r["dataset"])
    _, cols, fd, _ = b.simplified(names, raw)
    require(
        len(fd) == int(q["n_volumes"])
        and int((fd > 0.5).sum()) == int(q["high_motion_volumes"])
        and np.isclose(fd[1:].mean(), float(q["mean_fd_mm"]))
        and sum(n.startswith("non_steady_state") for n in names)
        == int(q["nonsteady_state_volumes"]),
        "FD/NSS drift",
    )
    models = {"fd05": (x, cols), **extra}
    image, v = region(ref)
    require(
        (vector(ref / "stats", "varcope10", image)[v] > 0).all(), "invalid VS variance"
    )
    record = dict(
        r,
        unit=previous["unit"] if previous else "-".join(map(str, b.key(r))),
        reuse=bool(previous),
        scale=factors[0],
        flags=flags,
        aliases=aliases,
        cols={a: m[1] for a, m in models.items()},
        warnings=warnings,
        drift=diff,
        raw=q["confounds"],
        raw_sha256=sha256(Path(q["confounds"])),
        current_sha256=sha256(Path(r["confounds"])),
        archive={
            f: sha256(ref / f)
            for f in (
                "design.mat",
                "design.con",
                "design.fsf",
                "pooled-model-inputs.json",
                "mask.nii.gz",
                "mean_func.nii.gz",
            )
        },
        stats=stats_files(ref),
    )
    if previous:
        require(
            not warnings
            and previous["mask_sha256"] == record["archive"]["mask.nii.gz"]
            and all(
                previous[k] == record[k]
                for k in ("scale", "raw_sha256", "current_sha256", "input", "confounds")
            )
            and all(
                record["archive"][k] == h for k, h in previous["sources"]["act"].items()
            ),
            "pilot source changed",
        )
    return record, models


def plan(jobs):
    require(
        sha256(L2) == FROZEN_L2 and sha256(b.LEDGER) == b.FROZEN,
        "retained manifests changed",
    )
    rows = select(b.read_table(b.LEDGER), b.read_table(L2))
    q = {b.key(r): r for r in b.read_table(b.QC)}
    prev = {b.key(r): r for r in read(SOURCE / "plan.json")["runs"]}
    seal = read(ABC / "comparison/complete.json")
    require(
        seal["status"] == "passed"
        and seal["plan"] == sha256(ABC / "plan.json")
        and seal["masks"]["VS"] == sha256(VS)
        and read(ABC / "plan.json")["source_sha256"] == sha256(SOURCE / "plan.json"),
        "pilot seal",
    )
    allow = gr.load_mask_allowance(ALLOW)
    with ThreadPoolExecutor(min(8, jobs)) as pool:
        pairs = list(
            pool.map(lambda r: inspect(r, q[b.key(r)], prev.get(b.key(r)), allow), rows)
        )
    records = [r for r, _ in pairs]
    affected = [b.key(r) for r in records if r["drift"]]
    require(
        len(affected) == 2
        and affected[0][:3] == affected[1][:3]
        and sum(bool(r["warnings"]) for r in records) == 2,
        "review provenance before continuing",
    )
    require(
        len({r["unit"] for r in records}) == 174
        and sum(r["reuse"] for r in records) == 16
        and sum(len(m) for r, m in pairs if not r["reuse"]) == 492,
        "scope",
    )
    info = dict(
        seed=SEED,
        ledger=b.FROZEN,
        subjects=FROZEN_L2,
        runs=records,
        inputs={
            str(p): sha256(p)
            for p in (
                VS,
                ALLOW,
                b.QC,
                ABC / "comparison/complete.json",
                Path(__file__),
                Path(b.__file__),
                Path(abc.__file__),
                *(
                    Path(os.environ["FSLDIR"]) / "bin" / cmd
                    for cmd in ("fslmaths", "feat_model", "film_gls")
                ),
            )
        },
    )
    print(
        "PASS: 43 ds003745 + 50 RF1 participants, 174 runs; 2 reviewed archival exceptions. 492 new activation fits, 40 reused.",
        flush=True,
    )
    return info, pairs


def location(dest, r, a):
    if a == "current":
        return reference(r)
    arm = r["aliases"].get(a, a)
    root = (SOURCE if arm == "fd05" else ABC) if r["reuse"] else dest
    return root / r["unit"] / f"act-{arm}"


def prepare(dest, pair):
    r, models = pair
    if r["reuse"]:
        return
    work = dest / r["unit"]
    work.mkdir()
    ref = reference(r)
    for arm, (x, _) in models.items():
        conf = work / f"{arm}.tsv"
        np.savetxt(conf, x, fmt="%.17g", delimiter="\t")
        b.render(location(dest, r, arm), ref, conf, "act")
    b.command(
        work,
        "fslmaths",
        r["input"],
        "-mas",
        ref / "mask.nii.gz",
        "masked",
        "-odt",
        "float",
    )
    b.command(work, "fslmaths", "masked", "-mul", r["scale"], "bold", "-odt", "float")
    b.command(work, "fslmaths", "bold", "-Tmean", "mean_func")
    x, y = [nib.load(p / "mean_func.nii.gz") for p in (work, ref)]
    require(
        np.allclose(x.affine, y.affine)
        and np.allclose(x.get_fdata(), y.get_fdata(), atol=1e-4, rtol=1e-6),
        "mean mismatch",
    )
    save(work / "prepared.json", prepared(work, models))


def prepared(work, models):
    files = (
        ["bold.nii.gz"]
        + [f"{a}.tsv" for a in models]
        + [f"act-{a}/design.{s}" for a in models for s in ("mat", "con", "fsf")]
    )
    return {n: sha256(work / n) for n in files}


def queue(dest, pair):
    r, models = pair
    ref = reference(r)
    task = matrix(ref / "design.mat")[:, :10]
    work = dest / r["unit"]
    result = []
    if r["reuse"]:
        src = SOURCE / r["unit"]
        require(
            read(src / "prepared.json")["bold"] == sha256(src / "bold.nii.gz")
            and (ABC / r["unit"] / "bold.nii.gz").resolve() == src / "bold.nii.gz",
            "pilot BOLD",
        )
    else:
        require(
            work.resolve() == work
            and read(work / "prepared.json") == prepared(work, models),
            "prepared data changed",
        )
    for a, (x, _) in models.items():
        f = location(dest, r, a)
        require(
            f.resolve() == f
            and np.array_equal(x, np.loadtxt(f.parent / f"{a}.tsv", ndmin=2)),
            "wrong candidate",
        )
        b.audit(f, "act")
        d = matrix(f / "design.mat")
        require(
            np.array_equal(task, d[:, :10])
            and np.allclose(d[:, 10:], x - x.mean(0), rtol=1e-6, atol=1e-6),
            "model changed",
        )
        if r["reuse"]:
            require(
                read(f / "verified.json")["files"] == b.fingerprints(f),
                "pilot result changed",
            )
        else:
            result.append((r["dataset"], -x.shape[1], f))
    return result


def target(label):
    require(re.fullmatch(r"vs-fd05-[0-9-]{8,32}", label), "bad label")
    dest = BASE / label
    require(
        ROOT == Path("/ZPOOL/data/projects/sharedreward-aging")
        and dest.resolve() == dest,
        "Linux2 only",
    )
    require(
        subprocess.check_output(["bash", "-c", "umask"], text=True).strip() == "0000",
        "check inherited umask",
    )
    return dest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label", required=True)
    p.add_argument(
        "--stage", choices=["plan", "prepare", "fit", "check"], default="plan"
    )
    p.add_argument("--jobs", type=int, choices=range(1, 17), default=8)
    args = p.parse_args()
    dest = target(args.label)
    os.environ.pop("DISPLAY", None)
    os.environ["FSLOUTPUTTYPE"] = "NIFTI_GZ"
    with (BASE / ".pilot.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info, pairs = plan(args.jobs)
        if args.stage == "plan":
            return
        with ThreadPoolExecutor(min(8, args.jobs)) as pool:
            if args.stage == "prepare":
                dest.mkdir()
                save(dest / "plan.json", info)
                list(pool.map(lambda pair: prepare(dest, pair), pairs))
            require(read(dest / "plan.json") == info, "plan changed")
            tasks = sorted(
                t
                for group in pool.map(lambda pair: queue(dest, pair), pairs)
                for t in group
            )
        require(len({f for _, _, f in tasks}) == 492, "scope")
        print("PASS: verified all paired designs and prepared inputs.", flush=True)
        if args.stage == "prepare":
            return
        fits = [f for _, _, f in tasks]
        if args.stage == "fit":
            with ThreadPoolExecutor(args.jobs) as pool:
                list(pool.map(b.fit, fits))

        def verify(f):
            require(
                read(f / "verified.json")["files"] == b.fingerprints(f), "changed fit"
            )

        with ThreadPoolExecutor(min(8, args.jobs)) as pool:
            list(pool.map(verify, fits))
        print(
            "PASS: 492 new and 40 reused alternative activation receipts verified.",
            flush=True,
        )


if __name__ == "__main__":
    main()
