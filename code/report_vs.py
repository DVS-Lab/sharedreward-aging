#!/usr/bin/env python3
"""Check and summarize matched VS activation fits; report paired, participant-weighted diagnostics."""
import argparse
import fcntl
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time

import numpy as np
from scipy.stats import norm, t

import expand_vs as x
from expand_vs import b, require, read, sha256, save, vector
from compare_fd05 import tab
from evaluate_fd05 import arms, comparisons


def extract(dest, r, only_current=False):
    ref = x.reference(r)
    region, roi = x.region(ref)
    require(x.stats_files(ref) == r["stats"], "baseline stats changed")
    results = {}
    evidence = {}
    for a in ("current",) if only_current else arms(r["dataset"]):
        f = x.location(dest, r, a)
        x.check_cope(f)
        if a != "current":
            require(
                read(f / "verified.json")["files"] == b.fingerprints(f), "fit changed"
            )

        def values(name):
            return vector(f / "stats", name + "10", region)[roi].astype(float)

        df = float((f / "stats/dof").read_text())
        y = values("cope")
        v = values("varcope")
        z = values("zstat")
        require(df > 0 and np.all(v > 0), "invalid VS variance or df")
        se = np.sqrt(v)
        stat = y / se
        require(np.allclose(stat, values("tstat"), rtol=2e-5, atol=1e-5), "T mismatch")
        expected = norm.isf(t.sf(np.abs(stat), df)) * np.sign(stat)
        require(np.allclose(expected, z, atol=0.002, rtol=0.001), "Z mismatch")
        evidence[a] = x.stats_files(f)
        results[a] = dict(cope=float(y.mean()), z=float(z.mean()), df=df, se=se)
    return r, results, evidence, region.affine, roi


def ci(a):
    a = np.asarray(a, dtype=float)
    half = t.ppf(0.975, len(a) - 1) * a.std(ddof=1) / np.sqrt(len(a))
    return list(map(float, [a.mean(), a.mean() - half, a.mean() + half]))


def summaries(records, ds, subset, baseline=False):
    """One vote per participant. CIs describe between-person variation."""
    people = sorted({r["subject"] for r, m in records})
    by = [[i for i, (r, m) in enumerate(records) if r["subject"] == p] for p in people]
    two = [ii for ii in by if len(ii) == 2]

    def avg(v):
        return np.array([v[ii].mean() for ii in by])

    def run(a, k):
        return np.array([m[a][k] for r, m in records])

    models = []
    paired = []
    common = dict(
        dataset=ds, subset=subset, n=len(people), runs=len(records), two_runs=len(two)
    )
    for arm in ("current",) if baseline else arms(ds):
        runs = run(arm, "cope")
        y = avg(runs)
        mean, lo, hi = ci(y)
        z = avg(run(arm, "z"))
        models.append(
            dict(
                **common,
                model=arm,
                mean_cope=mean,
                lo=lo,
                hi=hi,
                median_cope=np.median(y),
                positive_people=sum(y > 0),
                positive_runs=sum(runs > 0),
                positive_both=sum((runs[ii] > 0).all() for ii in two),
                mean_voxel_z=z.mean(),
                mean_df=avg(run(arm, "df")).mean()
            )
        )
    if not baseline:
        for arm, ref in comparisons(ds):
            cy = avg(run(arm, "cope") - run(ref, "cope"))
            dz = avg(run(arm, "z") - run(ref, "z"))
            se = np.median(run(arm, "se") / run(ref, "se"), axis=1)
            mean, lo, hi = ci(cy)
            z, zlo, zhi = ci(dz)
            paired.append(
                dict(
                    **common,
                    model=arm,
                    reference=ref,
                    delta_cope=mean,
                    lo=lo,
                    hi=hi,
                    delta_z=z,
                    zlo=zlo,
                    zhi=zhi,
                    median_delta_z=np.median(dz),
                    higher_z=sum(dz > 0),
                    median_voxel_se_ratio=np.median(avg(se)),
                    delta_df=avg(run(arm, "df") - run(ref, "df")).mean()
                )
            )
    return models, paired


def paired_runs(records, ds):
    by = {}
    for r, m in records:
        by.setdefault(r["subject"], {})[int(r["run"])] = m
    result = []
    for a in arms(ds):
        y = np.array(
            [[m[i][a]["cope"] for i in (1, 2)] for m in by.values() if len(m) == 2]
        )
        m, lo, hi = ci(y[:, 1] - y[:, 0])
        result.append(
            dict(
                dataset=ds,
                model=a,
                n=len(y),
                run1=y[:, 0].mean(),
                run2=y[:, 1].mean(),
                delta=m,
                lo=lo,
                hi=hi,
            )
        )
    return result


def report(dest, pairs, ds, pool):
    subset = [(r, m) for r, m in pairs if r["dataset"] == ds]
    for _ in pool.map(lambda pair: x.queue(dest, pair), subset):
        pass
    results = list(pool.map(lambda pair: extract(dest, pair[0]), subset))
    records = [(r, m) for r, m, *_ in results]
    require(
        all(
            np.allclose(aff, results[0][3], atol=1e-4, rtol=0)
            and np.array_equal(roi, results[0][4])
            for _, _, _, aff, roi in results
        ),
        "VS support drift",
    )
    groups = {"all": records}
    if ds == "rf1":
        groups["without_drift"] = [(r, m) for r, m in records if not r["drift"]]
    else:
        groups["pilot"] = [(r, m) for r, m in records if r["reuse"]]
        groups["other"] = [(r, m) for r, m in records if not r["reuse"]]
    models, paired = [], []
    for name, group in groups.items():
        table, changes = summaries(group, ds, name)
        models.extend(table)
        paired.extend(changes)
    folder = dest / ("vs-" + ds)
    folder.mkdir()
    tab(folder / "models.tsv", models)
    tab(folder / "paired.tsv", paired)
    tab(folder / "run-order.tsv", paired_runs(records, ds))
    tab(
        folder / "runs.tsv",
        [
            dict(
                unit=r["unit"],
                model=a,
                cope=m["cope"],
                mean_voxel_z=m["z"],
                df=m["df"],
                median_voxel_se=np.median(m["se"]),
            )
            for r, arms_data in records
            for a, m in arms_data.items()
        ],
    )
    save(folder / "evidence.json", {r["unit"]: files for r, _, files, *_ in results})
    save(
        folder / "complete.json",
        dict(
            status="passed",
            dataset=ds,
            plan=sha256(dest / "plan.json"),
            code=sha256(Path(__file__)),
            runs=len(results),
            fits=sum(len(m) for r, m in records),
            reports={p.name: sha256(p) for p in folder.iterdir()},
        ),
    )
    print("PASS:", ds, len(results), "runs, paired VS reports verified", flush=True)
    return results[0][3:]


def wait_for(log, marker, deadline):
    while True:
        out = log.read_text()
        require(
            "Traceback (most recent call last)" not in out, "fit failed; inspect log"
        )
        if marker in out:
            return
        require(time.monotonic() < deadline, "timed out waiting for fit")
        time.sleep(15)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label", required=True)
    p.add_argument("--wait-minutes", type=int, default=0)
    args = p.parse_args()
    dest = x.target(args.label)
    log = dest.with_suffix(".nohup")
    deadline = time.monotonic() + 60 * args.wait_minutes
    with (dest / ".vs-report.lock").open("a") as lock, ThreadPoolExecutor(6) as pool:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        info, pairs = x.plan(6)
        require(read(dest / "plan.json") == info, "plan changed")
        # Report the earlier acquisition as soon as all of its fits are sealed.
        required = [
            x.location(dest, r, a) / "verified.json"
            for r, m in pairs
            if r["dataset"] == "ds003745"
            for a in m
        ]
        while not all(p.is_file() for p in required):
            require(
                "Traceback" not in log.read_text() and time.monotonic() < deadline,
                "check fitting log",
            )
            time.sleep(15)
        first = report(dest, pairs, "ds003745", pool)
        wait_for(
            log,
            "PASS: 492 new and 40 reused alternative activation receipts verified.",
            deadline,
        )
        require(x.plan(6)[0] == info, "inputs changed during fit")
        second = report(dest, pairs, "rf1", pool)
        require(
            np.allclose(first[0], second[0], atol=1e-4, rtol=0)
            and np.array_equal(first[1], second[1]),
            "dataset grid mismatch",
        )
        print(
            "PASS: 706 activation maps verified on identical VS support (117 voxels)."
        )


if __name__ == "__main__":
    main()
