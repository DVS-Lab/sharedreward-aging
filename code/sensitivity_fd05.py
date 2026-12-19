#!/usr/bin/env python3
"""Read-only nuisance pilot sensitivity: split by actual column savings."""
import argparse
import csv
import sys
from pathlib import Path
import numpy as np

from compare_fd05 import PRIMARY, KINDS, ARMS, load, require, sha256, matrix


def design_ratio(old, new):
    """Contrast standard errors under unit, independent noise, FD05/current."""
    lengths = []
    for x, c in (old, new):
        v = c @ np.linalg.pinv(x)
        require(np.max(np.abs(v @ x - c)) < 1e-5, "nonestimable contrast")
        lengths.append(np.linalg.norm(v, axis=1))
    require(all(np.min(a) > 0 for a in lengths), "empty contrast")
    return float(np.median(lengths[1] / lengths[0]))


def checked_design(root, kind, arm, hashes):
    folder = root / f"{kind}-{arm}"
    paths = [folder / name for name in ("design.mat", "design.con")]
    for p in paths:
        require(sha256(p) == hashes[str(p.relative_to(root))], "design changed")
    return matrix(paths[0]), matrix(paths[1])[np.array(PRIMARY) - 1]


def report(root):
    folder = root / "technical-comparison"
    receipt = load(folder / "complete.json")
    require(
        receipt["status"] == "passed"
        and receipt["plan"] == sha256(root / "plan.json")
        and receipt["reports"]["runs.tsv"] == sha256(folder / "runs.tsv"),
        "comparison changed or incomplete",
    )
    with (folder / "runs.tsv").open(newline="") as f:
        table = list(csv.DictReader(f, delimiter="\t"))
    lookup = {(r["dataset"], r["stratum"], int(r["run"]), r["kind"]): r for r in table}
    require(len(lookup) == len(table) == 48, "missing or duplicated comparison")
    for run in load(root / "plan.json")["runs"]:
        unit = root / run["unit"]
        hashes = load(unit / "designs.json")
        for kind in KINDS:
            row = lookup.pop((run["dataset"], run["stratum"], int(run["run"]), kind))
            designs = [checked_design(unit, kind, arm, hashes) for arm in ARMS]
            row["independent_noise_se_ratio"] = design_ratio(*designs)
            row["saved"] = int(row["old"]) - int(row["new"])
    require(not lookup, "unmatched comparison")
    fields = [
        "df_delta",
        "independent_noise_se_ratio",
        "se_ratio",
        "sigma2_ratio",
        "rho_delta",
    ]
    out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    out.writerow(["dataset", "kind", "subset", "runs", "lower_se_runs", *fields])
    for ds in ("ds003745", "rf1"):
        for kind in KINDS:
            group = [r for r in table if r["dataset"] == ds and r["kind"] == kind]
            require(len(group) == 12, "incomplete group")
            for name, rows in [
                ("all", group),
                ("fewer_columns", [r for r in group if r["saved"] > 0]),
                ("same_or_more", [r for r in group if r["saved"] <= 0]),
                ("without_wide_pair", [r for r in group if r["stratum"] != "wide"]),
                ("wide_pair", [r for r in group if r["stratum"] == "wide"]),
            ]:
                if rows:
                    med = [
                        round(float(np.median([float(r[k]) for r in rows])), 6)
                        for k in fields
                    ]
                    out.writerow(
                        [
                            ds,
                            kind,
                            name,
                            len(rows),
                            sum(float(r["se_ratio"]) < 1 for r in rows),
                            *med,
                        ]
                    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pilot_directory", type=Path)
    report(p.parse_args().pilot_directory)
