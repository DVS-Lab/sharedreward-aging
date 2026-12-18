#!/usr/bin/env python3
"""Replay one completed pooled FEAT spec using new, isolated adapters. Preview by default."""
import argparse
import json
from pathlib import Path
import re
import sys

import nibabel as nb
import numpy as np
import pandas as pd

import run_L3stats as l3

ROOT = l3.ROOT
MEAN = "L3-mean-activation-20261019-171229"
AGE = "L3-FLAME1-age-interactions-20261019-091356"
LEDGER = ROOT / "logs/records/exclusion-ledger"
REFERENCE = ROOT.parent / "rf1-sra-sharedreward/resources/rf1_MNI152NLin6Asym_reference_grid.nii.gz"


def manifest(model):
    l3.require(re.fullmatch(r"[a-z0-9_-]+_cope-[0-9]+", model), "Invalid model name")
    label = MEAN if model.startswith("mean_") else AGE
    report = ROOT / "logs/records/L3-preliminary" / label
    spec = json.loads((report / (model + ".json")).read_text())
    source = ROOT / "derivatives/fsl/L3-preliminary" / label
    l3.require(json.loads((report / "completion.json").read_text())["complete"]
               and Path(spec["output"]) == source / model / "L3.gfeat", "Unverified source")
    for path in (LEDGER / "retained-L1.tsv", LEDGER / "retained-L2.tsv",
                 ROOT / "docs/exclusion_ledger.tsv", l3.TEMPLATES[spec["family"]]):
        hashes = {r["path"]: r["sha256"] for r in json.loads((report / "plan.json").read_text())["sources"]}
        l3.require(hashes[str(path)] == l3.sha(path), f"Frozen source changed: {path}")
    people = l3.read(source / (spec["family"] + "-subject-design.tsv"))
    for col in ("age", "retained_tsnr", "retained_mean_fd_mm", "rating_score"):
        if col in people:
            people[col] = pd.to_numeric(people[col], errors="raise")
    x, c, columns, names = l3.design(people, spec["family"])
    old = source / model
    l3.require(len(people) == spec["n"] and columns == spec["columns"] and names == spec["names"]
               and np.allclose(l3.matrix(old / "design.mat"), x, atol=1e-5, rtol=1e-6)
               and np.array_equal(l3.matrix(old / "design.con"), c), "Design drift")
    saved = l3.read(old / "ordered-inputs.tsv")
    l3.require(not people.duplicated(l3.KEY).any() and people[l3.KEY].equals(saved[l3.KEY]),
               "Input order mismatch")
    return old, spec, people, saved, x, c, columns, names


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", default="mean_act_cope-10")
    p.add_argument("--label", required=True)
    p.add_argument("--execute", action="store_true")
    args = p.parse_args()
    l3.require(re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,99}", args.label), "Unsafe label")
    dest = ROOT / "derivatives/volumetric-replay" / args.label
    l3.require(dest == dest.resolve() and not dest.exists() and not dest.is_symlink(),
               "Use a new label, no redirected paths")
    old, spec, people, saved, x, c, columns, names = manifest(args.model)
    print("Source:", old, "N:", len(people), "Group tests:", names, "New output:", dest, flush=True)
    if not args.execute:
        print("Preview only. --execute rechecks inputs, stages new adapters and fits one model.")
        return
    dest.mkdir(parents=True)
    l3.run_command([sys.executable, ROOT / "code/audit_group_readiness.py",
        "--l1-manifest", LEDGER / "retained-L1.tsv", "--subject-manifest", LEDGER / "retained-L2.tsv",
        "--reference", REFERENCE, "--fsl-root", ROOT / "derivatives/fsl", "--report-dir", dest / "readiness",
        "--mask-allowance", ROOT / "resources/age-mask-allowance-20261018.json"])
    l3.require(json.loads((dest / "readiness/summary.json").read_text())["computational_gate_passed"],
               "Readiness failed")
    rows = l3.ordered(l3.read(dest / "readiness/verified-pre-QC-candidates.tsv"),
                      people, spec["kind"], spec["cope"])
    l3.require(saved.equals(rows), "Current inputs differ from the frozen order or paths")
    reference = nb.load(REFERENCE)
    directory, common = l3.analysis_support(rows, reference)
    for name, mask in [("directory", directory), ("analysis", common)]:
        l3.require(np.array_equal(l3.image_values(old / f"{name}-mask.nii.gz", reference)>0, mask),
                   "Original support not reproduced")
    diagnostics = l3.audit_dof_inputs(rows, reference, common, dest / "dof-inputs.tsv", directory)
    l3.require(not diagnostics.status.eq("failed").any(), "DOF audit failed")
    rows.to_csv(dest / "ordered-inputs.tsv", sep="\t", index=False)
    staged = [l3.stage_input(r, dest / "inputs" / f"input-{i:04d}.feat", reference, common)
              for i, r in enumerate(rows.to_dict("records"))]
    fsf, output = dest / "design.fsf", dest / "L3.gfeat"
    fsf.write_text(l3.render(spec["family"], output, staged, x, c, columns, names, REFERENCE))
    l3.run_command(["feat_model", fsf.with_suffix("")])
    l3.require(np.allclose(l3.matrix(dest / "design.mat"), x, atol=1e-5, rtol=1e-6)
               and np.array_equal(l3.matrix(dest / "design.con"), c), "FEAT design drift")
    with (dest / "feat.log").open("x") as log:
        l3.run_command(["bash", ROOT / "code/L3stats.sh", fsf], log)
    check = l3.audit_fit(output, x, c, reference, common)
    deltas = {}
    for i in range(1, len(c)+1):
        for stat in ("cope", "varcope", "zstat"):
            f = Path("cope1.feat/stats") / f"{stat}{i}.nii.gz"
            original, replay = (l3.image_values(root / f, reference) for root in (old / "L3.gfeat", output))
            deltas[f.name] = float(np.max(np.abs(original[common]-replay[common])))
    l3.save_json(dest / "replay.json", dict(source=str(old), provisional=True,
                 fit_audited=True, results=check, max_abs_difference_inside_mask=deltas))
    print("Fit audited; compare numerical deltas:", deltas, flush=True)


if __name__ == "__main__":
    main()
