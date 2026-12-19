# Expanded VS diagnostic: activation, full trial, COPE 10

**Outcome (19 December 2026):** [Retain the existing specification](NUISANCE_DECISION.md).
The completed comparison does not need to be rerun.

A bounded nuisance sensitivity check, not new exclusion criteria, production
models, age effects or a population comparison. See [the arm definitions](FD05_COMPONENTS.md).
Use one anatomical VS mask (masks/seed-vs.nii.gz), nearest neighbour on the
analysis grid. Require identical 117 voxels inside all fitted masks and
positive VARCOPE at each voxel. Verify the *actual* design contrast is
[-1,1,-1,1,-1,1,0,...]: sum of the three partner win-minus-loss effects.
No PPI, neutral analysis, CIFTI or new L2/L3.

## Fixed sample

Frozen imaging ledger, no additional ratings or motion filters. Include all
43 retained ds003745 (82 runs) and sample 50 of 315 retained RF1 without
replacement (92 runs), Python 3.11 random.Random(20261218).sample on sorted
subject IDs before inspecting outcomes, keeping all retained runs. No
replacement of inconvenient cases. No extra weighting of two-run participants.
The initial six deliberately selected ds003745 people are part of the 43;
the two random RF1 participants also in the pilot stay in the sample.

[Runner](../code/expand_vs.py): reference = actual archived activation FEAT.
Reuse 40 verified alternative fits from the two pilots. Prepare 158 new runs
and fit 140 ds003745 and 352 RF1 alternative activation models. Check stamps,
task design, contrast estimability, mask, FEAT normalization and mean image.
Use the recorded FEAT run mask, not a regenerated upstream brain mask.
Two RF1 runs from one person have a reviewed upstream mask fingerprint
transition and different current aCompCor values. Use the six historical
columns from the stamped nuisance file only after checking them against
design.mat. Require the remaining base confounds to match the current file.
Report this explicitly and repeat the RF1 summaries without this person.
Do not project those exceptions onto future production analyses.

## Inspect the Linux2 run

From /ZPOOL/data/projects/sharedreward-aging with the shared environment:

```bash
d=derivatives/nuisance-pilot/vs-fd05-20261218-2315
tail -n 8 "$d.nohup" "$d-report.nohup"
find "$d" -name verified.json | wc -l
for dataset in ds003745 rf1; do
  for name in models paired run-order; do
    column -ts $'\t' "$d/vs-$dataset/$name.tsv"
  done
done
```

The fit log must end with PASS for 492 new + 40 reused receipts. The
[reporter](../code/report_vs.py) can produce the ds003745 report early.
The last PASS checks both datasets, 706 maps including archived baselines.
Verify complete.json in each report directory against plan.json and report
hashes. All files and logs under derivatives stay on Linux2. No Git publication
of participant-level results.

- models.tsv: mean signed VS COPE and mean signed voxel Z, averaged over
  voxels per run, then runs per person and people per sample. Z is not a
  group statistic. Positive counts refer to the COPE sign, not significance.
- paired.tsv: paired changes (model minus reference) with descriptive 95%
  t intervals across people. SE ratio = voxel median of matched
  sqrt(VARCOPE model / VARCOPE reference), then mean across runs within
  participant and median over participants. Not the SE of an ROI average.
  Treat changes in estimate and precision separately. Report df alongside.
- run-order.tsv: only people with both runs, run 2 minus run 1. A run
  difference does not establish habituation. Do not interpret raw COPE
  differences between studies as a test of age or acquisition effects.

Commands used with a fresh approved label ONLY (do not launch again for
the existing run). Inherit Linux2 umask 0000. Limit BLAS/OpenMP to one
thread; run in a detached shell with private-to-Linux2 logs. Do not
overwrite an incomplete run or an existing receipt.

```bash
python -B -u code/expand_vs.py --label "$label" --stage prepare --jobs 8
python -B -u code/expand_vs.py --label "$label" --stage fit --jobs 16
# Redirect the preceding two stages together to derivatives/nuisance-pilot/$label.nohup.
python -B -u code/report_vs.py --label "$label" --wait-minutes 300
```
