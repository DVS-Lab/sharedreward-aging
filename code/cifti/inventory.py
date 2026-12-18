"""Pooled inventory, phase-independent run selection and preprocessing gates."""

import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from cohort import ROOT, PIN, CROSS, resolve, counts
from guards import RF, BASE, UP, write, table, check, project, probe, environment, digest, run
from inspect_runs import inspect, rf_source, unit, surfaces
from design import PHASE, contract
from dense import mesh
import numpy as np
import nibabel as nb
import render_pooled_fsf as pooled


def full():
    return pooled.render(
        "act", pooled.SOURCES["act"], ROOT / "templates/FULLTRIAL_CONTRAST_CANDIDATE.tsv"
    )


def parity():
    phase = contract(PHASE.read_text())
    trial = contract(full())
    cross = json.loads(CROSS.read_text())
    check(len(cross["common_contrasts"]) == 28, "incomplete crosswalk")
    for c in cross["common_contrasts"]:
        name, w = c["contrast"], c["outcome_weights"]
        i, j = c["fulltrial_activation_cope"], c["rf1_phase_activation_cope"]
        check(
            trial[i - 1] == (name, w + [0]) and phase[j - 1] == (name, w + [0] * 5),
            f"crosswalk mismatch {i}/{j}",
        )
    for c in cross["rf1_only_decision_contrasts"]:
        check(phase[c["cope"] - 1] == (c["name"], c["vector"]), "decision drift")
    return dict(phase=phase, fulltrial=trial)


def paths(r, prep=None, fs=None):
    s = "sub-" + r["subject"]
    n = int(r["run"])
    raw = ROOT / f"sourcedata/ds003745/{s}/func/{s}_task-sharedreward_run-{n:02d}_bold.nii.gz"
    ref = ROOT / "derivatives/fsl" / r["dataset"] / s
    if r["session"]:
        raw = rf_source(r)[2]
        ref = ref / ("ses-" + r["session"])
    ref = ref / f"L1_task-sharedreward_model-fulltrial_type-act_run-{n}_sm-6.feat"
    return prep or ROOT / "derivatives/fmriprep", fs or ROOT / "derivatives/freesurfer", raw, ref


def read_header(r):
    args = rf_source(r) if r["dataset"] == "rf1" else paths(r)
    return inspect(r, *args, "", False)


def inventory(d, manifest, cfg, offline):
    data = resolve(manifest, cfg["seed"])
    from guards import rows

    age = {}
    for dataset, path in [
        ("rf1", ROOT.parent / "rf1-sra-linux2/bids/participants.tsv"),
        ("ds003745", ROOT / "participants-srndna.tsv"),
    ]:
        if not path.is_file():
            continue
        for row in rows(path):
            k = (dataset, row["participant_id"].removeprefix("sub-"))
            check(k not in age, "duplicate demographics")
            age[k] = row["age"]
    demo = {}
    scores = []
    for dataset in ["rf1", "ds003745"]:
        keys = {(r["dataset"], r["subject"]) for r in data if r["retained"] and r["dataset"] == dataset}
        values = [float(age[k]) for k in sorted(keys) if age.get(k, "").replace(".", "", 1).isdigit()]
        scores.extend((v, int(dataset == "rf1")) for v in values)
        demo[dataset] = dict(
            retained=len(keys), matched=len(values), span=[min(values), max(values)] if values else None
        )
    if all(demo[k]["span"] for k in ["rf1", "ds003745"]):
        demo.update(
            shared_age_span=[
                max(v["span"][0] for v in demo.values()),
                min(v["span"][1] for v in demo.values()),
            ],
            age_dataset_r=float(np.corrcoef(np.asarray(scores).T)[0, 1]),
        )
    write(d / "overlap.json", demo)
    env = environment(d)
    env["offline"] = offline
    if not offline:
        image = Path(cfg["image"])
        tf = Path(cfg["templateflow"])
        env.update(
            image=str(image),
            image_present=image.is_file(),
            license_present=Path(cfg["fs_license"]).is_file(),
            templateflow={p.name: sum(1 for x in p.glob("*") if x.is_file()) for p in tf.glob("tpl-*")},
        )
        if image.is_file() and shutil.which("apptainer"):
            env["container_help"] = probe(
                ["apptainer", "run", "--cleanenv", "--containall", str(image), "--help"], d, 90
            )
    write(d / "environment.json", env)
    write(d / "crosswalk.json", parity())
    write(
        d / "sources.json",
        dict(
            repos=[project(p, p.name) for p in [RF, ROOT]],
            checksums={str(p): h for p, h in PIN.items()},
            selection="volumetric baseline extremes, minimum coverage, seeded single/paired by dataset",
            config=cfg,
            counts=counts(data),
            not_measured="no new participant metrics" if offline else "headers only",
        ),
    )
    axis = ""
    seen = {}
    if not offline:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=4) as pool:
            headers = list(pool.map(read_header, data, chunksize=3))
    for i, r in enumerate(data):
        if offline:
            args = rf_source(r) if r["dataset"] == "rf1" else paths(r)
            info = inspect(r, *args, axis, True)
        else:
            info = headers[i]
            if axis and info["axis"] and info["axis"] != axis:
                info.update(state="failed", problems=info["problems"] + ";axis order/geometry mismatch")
        info["age"] = age.get((r["dataset"], r["subject"]), "")
        if info["state"] in ["header_passed", "review"] and not axis:
            axis = info["axis"]
        r.update(info)
        r["fulltrial_feat"] = str(paths(r)[3])
        r["alternate_candidates"] = ""
        if not offline and r["dataset"] != "rf1":
            cands = []
            for tree in (ROOT / "derivatives").iterdir():
                if not tree.is_dir() or tree.name in (
                    "cifti-pilot",
                    "fmriprep",
                    "fsl",
                    "harmonized",
                    "qc",
                ):
                    continue
                for alt in [tree, tree / "fmriprep", tree / "freesurfer"]:
                    sub = alt / ("sub-" + r["subject"])
                    if (sub / "surf/lh.white").exists() or list(
                        sub.glob("func/*_task-sharedreward_*91k_bold.dtseries.nii")
                    ):
                        cands.append(str(sub))
            r["alternate_candidates"] = ";".join(cands)
        for name in (
            "reference_feat",
            "fulltrial_feat",
            "raw_bold",
            "cifti",
            "confounds",
            "source_events",
        ):
            f = Path(r[name])
            if not offline and f.is_file():
                seen[str(f)] = [f.stat().st_size, f.stat().st_mtime_ns]
            elif not offline and f.is_dir() and r[name]:
                for p in [f / "design.mat", f / "design.con", f / "design.fsf"]:
                    if p.is_file():
                        seen[str(p)] = digest(p)
    write(d / "reference-fingerprints.json", seen)
    table(d / "inventory.tsv", data)
    table(d / "pilot.tsv", [r for r in data if r["selection"]])
    table(d / "rf1.tsv", [r for r in data if r["dataset"] == "rf1"])
    table(
        d / "discrepancies.tsv",
        [
            dict(unit=unit(r), state=r["state"], reason=r["problems"])
            for r in data
            if r["state"] != "header_passed"
        ]
        or [dict(unit="", state="none", reason="")],
    )
    print(counts(data), flush=True)


def participants(data):
    return sorted(
        {r["subject"] for r in data if r["dataset"] == "ds003745" and r["selection"]},
        key=lambda s: (-sum(r["subject"] == s and bool(r["selection"]) for r in data), s),
    )


def plan(s, cfg, w):
    bids = ROOT / "sourcedata/ds003745"
    return [
        "apptainer",
        "run",
        "--cleanenv",
        "--containall",
        "--no-mount",
        "hostfs",
        "--env",
        "TEMPLATEFLOW_HOME=/pilot/templateflow",
        "--env",
        "MPLCONFIGDIR=/pilot/mpl",
        "-B",
        f"{bids}:/bids:ro",
        "-B",
        f'{cfg["fs_license"]}:/license.txt:ro',
        "-B",
        f"{w}:/pilot:rw",
        cfg["image"],
        "/bids",
        "/pilot/prep",
        "participant",
        "--participant-label",
        s,
        "--task-id",
        "sharedreward",
        "--skip-bids-validation",
        "--cifti-output",
        "91k",
        "--output-spaces",
        "MNI152NLin6Asym",
        "fsLR",
        "--fs-subjects-dir",
        "/pilot/fs",
        "--fs-license-file",
        "/license.txt",
        "--nprocs",
        str(cfg["nprocs"]),
        "--omp-nthreads",
        str(cfg["threads"]),
        "--mem",
        str(cfg["mem_mb"]),
        "--stop-on-first-crash",
        "-w",
        "/pilot/work",
    ]


def preflight(s, data, cfg, env):
    check(
        1 <= cfg["nprocs"] <= 12 and 12000 <= cfg["mem_mb"] <= 48000 and cfg["minimum_free_gb"] >= 100,
        "resource cap",
    )
    for field in ["image", "fs_license", "templateflow"]:
        x = Path(cfg[field])
        check(
            x.is_absolute()
            and ":" not in str(x)
            and "," not in str(x)
            and x.resolve().is_relative_to("/ZPOOL/data/tools"),
            "unsafe container path",
        )
    check(cfg["image"] == "/ZPOOL/data/tools/fmriprep-25.2.5.simg", "unreviewed image")
    check(
        (ROOT / "sourcedata/ds003745").resolve() == ROOT / "sourcedata/ds003745",
        "unexpected source root",
    )
    check(
        Path(cfg["fs_license"]).is_file() and Path(cfg["fs_license"]).stat().st_size > 0,
        "license missing",
    )
    check(Path(cfg["image"]).is_file() and env["container_help"]["exit"] == 0, "container probe failed")
    check(
        "25.2.5" in cfg["image"] and env["templateflow"].get("tpl-fsLR", 0) > 0,
        "check container and template cache",
    )
    for flag in [
        "--skip-bids-validation",
        "--cifti-output",
        "--output-spaces",
        "--task-id",
        "--fs-subjects-dir",
        "--mem",
        "--omp-nthreads",
    ]:
        check(flag in env["container_help"]["text"], "inspect container help: " + flag)
    check("--no-mount" in env["commands"]["apptainer run --help"]["text"], "inspect isolation flags")
    sub = ROOT / "sourcedata/ds003745" / ("sub-" + s)
    check(sum(p.is_file() for p in sub.glob("anat/*_T1w.nii.gz")) == 1, "expected one T1w")
    # The DataLad checkout deliberately lacks other tasks. Verify the selected
    # images here instead of running the whole-dataset validator inside the job.
    check(len(list(sub.glob("func/*_task-sharedreward_*_bold.nii.gz"))) == 2, "BOLD set")
    files = [
        sub.parent / "dataset_description.json",
        *sub.glob("anat/*T1w.nii.gz"),
        *sub.glob("fmap/*.nii.gz"),
    ]
    check(all(x.is_file() for x in files), "missing anatomical or fieldmap file")
    for f in files[1:]:
        check(len(nb.load(f).shape) >= 3, "invalid anatomical or fieldmap image")
    assoc = []
    for meta in sub.glob("fmap/*.json"):
        obj = json.loads(meta.read_text())
        targets = obj.get("IntendedFor", [])
        assoc.extend([targets] if isinstance(targets, str) else targets)
        files.append(meta)
    check(
        any("phasediff" in x.name for x in files) and any("magnitude" in x.name for x in files),
        "unverified fieldmaps",
    )
    for r in data:
        if r["dataset"] != "ds003745" or r["subject"] != s:
            continue
        check(
            not r["cifti"] and not r["alternate_candidates"] and not json.loads(r["geometry"])["native"],
            "existing reconstruction/series: inspect for reuse",
        )
        raw = Path(r["raw_bold"])
        check(
            raw.is_file() and any(t.endswith("/" + raw.name) for t in assoc),
            "verify IntendedFor and BOLD",
        )
        image = nb.load(raw)
        meta = raw.with_name(raw.name[:-7] + ".json")
        inherited = sub.parent / "task-sharedreward_bold.json"
        m = {}
        for j in (inherited, meta):
            if j.is_file():
                m.update(json.loads(j.read_text()))
                files.append(j)
        check(
            image.shape[3] == r["n"] and abs(float(m["RepetitionTime"]) - float(r["tr"])) < 1e-5,
            "timing",
        )
        files.append(raw)
    return {str(f): digest(f) for f in [*files, Path(cfg["image"])]}


def preprocess(s, db, cfg, env, w, reviewed):
    resources = environment(w)
    write(w / "before.json", resources)
    check(reviewed, "confirm load, scratch/quota, cached templates, bindings, and version")
    check(shutil.disk_usage(w).free >= cfg["minimum_free_gb"] * 10**9, "insufficient disk")
    mem = int(
        next(
            t.split()[1]
            for t in Path("/proc/meminfo").read_text().splitlines()
            if t.startswith("MemAvailable:")
        )
    )
    check(
        mem > cfg["mem_mb"] * 1200
        and os.getloadavg()[0] + cfg["nprocs"] <= len(os.sched_getaffinity(0)),
        "load/memory",
    )
    check(
        not any(
            k.startswith(("APPTAINER_BIND", "SINGULARITY_BIND", "APPTAINERENV_", "SINGULARITYENV_"))
            for k in os.environ
        ),
        "remove inherited container overrides",
    )
    tf = Path(cfg["templateflow"])
    check(not any(x.is_symlink() for x in tf.rglob("*")), "review linked cache files")
    # copytree also imports the cache owner's permissions, including on directories.
    cache = w / "templateflow"
    cache.mkdir()
    for src in tf.rglob("*"):
        dest = cache / src.relative_to(tf)
        if src.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest, follow_symlinks=False)
    start = time.monotonic()
    run(plan(s, cfg, w), w)
    report = w / f"prep/sub-{s}.html"
    check(report.is_file() and report.stat().st_size > 0, "missing report")
    audit = []
    axis = ""
    for r in db:
        if r["dataset"] != "ds003745" or r["subject"] != s:
            continue
        a = inspect(r, *paths(r, w / "prep", w / "fs"), axis)
        audit.append(a)
        write(w / f'audit-{r["run"]}.json', a)
        check(
            a["state"] in ("header_passed", "review") and len(json.loads(a["geometry"])["native"]) == 6,
            "check output series and surfaces",
        )
        axis = a["axis"]
        for surf in surfaces(a).values():
            mesh(surf, 32492)
        conf = list(
            (w / f"prep/sub-{s}/func").glob(
                f'*_task-sharedreward_run-{int(r["run"]):02d}_desc-confounds_timeseries.tsv'
            )
        )
        check(len(conf) == 1, "new confounds missing")
        old = Path(r["raw_confounds"])
        from generate_fsl_confounds import build

        names, y = build(conf[0])
        oldnames, x = build(old)
        check(names == oldnames and len(y) == len(x) == r["n"], "new/old nuisance mismatch")
        write(
            w / f'nuisance-{r["run"]}.json',
            dict(
                columns=names,
                old=digest(old),
                new=digest(conf[0]),
                max_abs_by_column=np.max(np.abs(np.array(x) - np.array(y)), axis=0).tolist(),
            ),
        )
    check(len(audit) == 2, "expected both acquisitions")
    write(
        w / "cost.json",
        dict(
            seconds=time.monotonic() - start,
            bytes=sum(p.stat().st_size for p in w.rglob("*") if p.is_file() and not p.is_symlink()),
            visual_registration_review="required before second",
        ),
    )
