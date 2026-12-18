"""Resolve the reviewed visit by identifier. No glob-based cohort expansion."""

from collections import defaultdict, Counter
import json
from pathlib import Path
from guards import RF, check, rows, digest, signature

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "logs/records"
KEEP = LOG / "exclusion-ledger/retained-L1.tsv"
QC = LOG / "analysis-qc-run-level.tsv"
L2 = KEEP.with_name("retained-L2.tsv")
PRE = LOG / "full-analysis-20260930-203949-441196/L1-task-ready.tsv"
PHASE = RF / "logs/records/phase-resolved-20261005-144746/L1-all.tsv"
CROSS = LOG / "20261005-contrast-crosswalk-verification.json"
BASELINE = LOG / "susan-vs-afni-6mm-full.tsv"
PIN = {
    KEEP: "5be81a99863bcc0e276e2ea1db38729ed1b0e42d25d1618a635c2df291e03b35",
    QC: "f536c6162f8c859fa9b0535cd0b096ec8aeb04dcaf7dbedd1777d7233fd8ad75",
    L2: "78ea3eea75f8ef5bcbada721e63555023fcdb40a911ab526a0be2b0c4bb42ca6",
    PRE: "1d46f25516e389f9f902401a46b69b68983e33ea8be32af504c9a140f0cfc425",
    PHASE: "03f9847f21bbae829c328c396d80e709a687e9a7abb955fcf34ed48a79ee5d1e",
    CROSS: "4ee9df80e698301f3ff7f09551b47fcf652274bec52c37d6d308485c0180c906",
    BASELINE: "e78f71ce4c97a6c4d4f3909feb1ec137409f440ea84407676dc7ca54889114ea",
}


def index(data, subject=False):
    out = {}
    for r in data:
        d, s, t = r.get("dataset", "rf1"), r["subject"], r["session"]
        check((d, t) in [("rf1", "01"), ("ds003745", "")] and s.isdecimal(), "unexpected visit")
        k = (d, s, t) if subject else (d, s, t, int(r["run"]))
        check(k not in out and (subject or k[-1] in (1, 2)), f"duplicate/invalid {k}")
        out[k] = r
    return out


def resolve(manifest, seed):
    check(manifest.resolve() == KEEP, "use reviewed retained-L1 manifest")
    for p, h in PIN.items():
        check(digest(p) == h, f"changed frozen evidence {p}; review before pilot")
    allruns, task, keep, phase = [index(rows(p)) for p in (QC, PRE, KEEP, PHASE)]
    subjects = index(rows(L2), True)
    smooth = index(r for r in rows(BASELINE) if r["method"] == "baseline")
    check(keep.keys() <= task.keys() <= allruns.keys(), "unmatched runs")
    check(phase.keys() == {k for k in task if k[0] == "rf1"}, "phase cohort mismatch")
    groups = defaultdict(list)
    for k in keep:
        groups[k[:3]].append(k)
        for name in ["confounds", "source_events", "harmonized_events", "input", "mask"]:
            check(keep[k][name] == task[k][name], "changed retained reference")
    check(groups.keys() == subjects.keys(), "unmatched participants")
    for k, g in groups.items():
        check(
            sorted(x[-1] for x in g) == sorted(map(int, subjects[k]["runs"].split(","))), "run mismatch"
        )
    why = {}

    def choose(d, label, score, n=2):
        q = [k for k, g in groups.items() if k[0] == d and k not in why and len(g) == n]
        k = min(q, key=lambda k: (score(groups[k]), signature([seed, k])))
        why[k] = label

    def baseline(g, sign):
        if not all(k in smooth for k in g):
            return float("inf")
        return sign * sum(float(smooth[k]["classic_fwhm_combined"]) for k in g) / len(g)

    choose("rf1", "low baseline proxy", lambda g: baseline(g, 1))
    choose("rf1", "high baseline proxy", lambda g: baseline(g, -1))
    choose("rf1", "coverage challenge", lambda g: min(float(allruns[k]["coverage_pct"]) for k in g))
    choose("rf1", "one retained run", lambda g: 0, 1)
    choose("ds003745", "two retained runs", lambda g: 0)
    choose("ds003745", "one retained run", lambda g: 0, 1)
    result = []
    for k, r in sorted(allruns.items()):
        d, s, t, i = k
        a = task.get(k, {})
        result.append(
            dict(
                dataset=d,
                subject=s,
                session=t,
                run=i,
                n=int(r["n_volumes"]),
                tr=r["tr_seconds"],
                nonsteady=r["nonsteady_state_volumes"],
                coverage_pct=r["coverage_pct"],
                baseline_proxy=smooth.get(k, {}).get("classic_fwhm_combined", ""),
                task_ready=int(k in task),
                retained=int(k in keep),
                selection=why.get(k[:3], "") if k in keep else "",
                source_events=a.get("source_events", ""),
                ev_source=a.get("harmonized_events", ""),
                confounds=a.get("confounds", ""),
                raw_confounds=r["confounds"],
                mask=r["mask"],
                reference=r["input"],
            )
        )
    return result


def counts(data):
    return {
        d: dict(
            expected=len(q),
            task_ready=sum(r["task_ready"] for r in q),
            retained=sum(r["retained"] for r in q),
            pilot=sum(bool(r["selection"]) for r in q),
            people=len({r["subject"] for r in q if r["retained"]}),
        )
        for d in ["rf1", "ds003745"]
        for q in [[r for r in data if r["dataset"] == d]]
    }
