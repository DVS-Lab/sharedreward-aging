# FD05 component comparison — volumetric L1 only

Follow-up to the [two-model nuisance pilot](FD05_NUISANCE_PILOT.md), not
a change in the pipeline or the imaging ledger. Same 12 people (six per
dataset), 24 retained acquisitions, full-trial activation, VS-PPI and 22
non-neutral contrasts. The pilot deliberately samples high-motion cases and
wide designs. Keep all participant data and private logs on Linux2.

| Arm | Spike regressors | Continuous FD | Six aCompCor | Rejected TEDANA time courses |
|---|---|---|---|---|
| current (original FEAT replay) | No | Yes | Yes | RF1 only |
| fd05 | Yes | No | No | No |
| A | Yes | No | Yes | No |
| B | Yes | No | No | RF1 only |
| C | Yes | No | Yes | RF1 only |

All arms contain six motion parameters, cosine and nonsteady-state (NSS)
regressors. One spike per frame strictly above 0.5 mm FD, merged with
any NSS indicator for that frame. No DVARS spikes or frame deletion.
Same prepared BOLD and same seed time course throughout. This is not
a comparison of independently denoised BOLD or seed signals.

The [runner](../code/ablate_fd05.py) validates the original plan,
confound hashes and input receipts, and checks the entire fMRIPrep prefix
against the original headerless FSL matrix. A uses the original
`a_comp_cor_00`–`05` values. B uses the remaining RF1 columns after that
verified fMRIPrep prefix (the rejected component series appended by
`rf1-sra-linux2/code/genTedanaConfounds.py`); C uses both. No new ICA.
For single-echo ds003745, **B = fd05 and C = A**. Only A is fit anew
there. The 48 equivalent slots are not extra observations: there are
24 new ds003745 and 72 new RF1 FILM fits. An input link to the original
pilot BOLD is read-only by convention; do not edit through the link.

## Inspect on Linux2

Use the [shared environment](COOPER_ANALYSIS_HANDOFF.md#open-an-existing-map)
and check the inherited umask. The original label is
`fd05-pairs-20261218-1946`; the new label is `fd05-abc-20261218-2129`.
The following inspection is read-only with respect to scientific outputs.

```bash
cd /ZPOOL/data/projects/sharedreward-aging
abc=fd05-abc-20261218-2129
dest=derivatives/nuisance-pilot/$abc
tail -n 6 "$dest.nohup" "$dest-evaluate.nohup" "$dest-evaluate-verify.nohup"
find "$dest" -name verified.json | wc -l
```

For this label the original evaluator stopped after writing its four TSVs,
before creating its completion receipt (missing save function). The
`-evaluate-verify.nohup` log is the authoritative evaluation check. The
corrected evaluator's `--verify-unsealed` mode recomputes all metrics from
the existing fits, checks the original FD05 summaries and requires the
exact same rows, including multiplicity, in each existing TSV before
publishing a missing receipt. It never rewrites a table or replaces a
receipt. Fresh runs use the normal evaluator without that option.

Require the fitting log's final PASS, the verification PASS and the
report receipt. Only after the workers have finished:

```bash
python -B code/ablate_fd05.py --label "$abc" --stage check
cat "$dest/comparison/complete.json"
column -ts $'\t' "$dest/comparison/summary.tsv"
```

The [technical plot](../code/plot_fd05_components.py) uses the aggregate
summary only. For a new copy choose an unused output filename:

```bash
python -B code/plot_fd05_components.py "$dest/comparison/summary.tsv" "$dest/precision-copy.png"
```

## How to read the comparison

The [evaluator](../code/evaluate_fd05.py) checks fit fingerprints and all
primary task contrasts. It recomputes the spike-only vs current summaries,
including ROI precision and run agreement, as a check against the original
verified report. No output tables are published until all tasks finish
and the cross-check passes.

- Ratios are **arm / reference** on matched voxels, not quotients of group
  medians. For SE, residual variance and residual temporal differences,
  smaller is lower; e.g., SE ratio 0.95 means a 5% smaller modeled SE.
  Each comparison uses the same positive-variance voxels. The A vs fd05
  and C vs B comparisons add aCompCor without and with TEDANA. B vs fd05
  and C vs A add TEDANA without and with aCompCor. C vs current isolates
  replacing continuous FD with spikes while keeping both families
  (A vs current for ds003745). Do not pool the two datasets' TEDANA effects.
- `runs.tsv` and `contrasts.tsv` contain matched run and contrast metrics.
  For SE, first take the voxel median of the square root of the paired
  VARCOPE ratio, then the median over contrasts, then runs. `VS` and
  `vmPFC` are the same statistic restricted to covered voxels, not the
  SE of an ROI mean. No VS-to-itself PPI. `spatial_r` compares two
  models on one acquisition. `repeat.tsv` instead compares the COPE
  maps of run 1 vs run 2 within each model. The summary takes the
  median over contrasts within person and then across six people.
- `rho_delta` is the paired change in Spearman correlation of FD with
  temporal differences of FILM residuals on identical unflagged adjacent
  pairs. `dvars_ratio` uses the median RMS difference, not standardized
  fMRIPrep DVARS. `wide_se` summarizes the original extra wide-design
  pair (one person); `without_wide_se` summarizes the other 10 runs.
  See the original pilot for metric definitions and limitations.
- The 24 summary rows represent 3 ds003745 and 9 RF1 comparisons for
  each model type, not independent tests. No group inference, new QC
  rules, seed processing, or CIFTI or production model changes.

## Reproduce only with a separate, approved label

After the original pilot is verified and idle, from the project root with
the shared environment and resources available, choose a **new** label.
Do not launch a second copy of an active run.

```bash
(
  set -euC
  test "$(umask)" = 0000
  export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
  export FSLSUB_PARALLEL=1 PYTHONDONTWRITEBYTECODE=1
  unset DISPLAY
  abc=fd05-abc-$(date +%Y%m%d-%H%M%S)
  dest=derivatives/nuisance-pilot/$abc
  python -B code/pilot_fd05.py --label fd05-pairs-20261218-1946 --stage check
  python -B code/ablate_fd05.py --label "$abc" --stage plan
  nohup setsid -f -w bash -c '
    set -euC
    python -u -B code/ablate_fd05.py --label "$1" --stage prepare --jobs 8
    python -u -B code/ablate_fd05.py --label "$1" --stage fit --jobs 16
    python -u -B code/evaluate_fd05.py --label "$1" --jobs 6 >"$2-evaluate.nohup" 2>&1
  ' paired "$abc" "$dest" >"$dest.nohup" 2>&1 </dev/null &
  echo "$abc"
)
```

The initial batch ran the same evaluator under its own nohup with
`--wait-minutes 100` so it could read completed pairs as they became
available. The commands above run it after all fits instead. A missing
receipt, interrupted fit, or failed check requires review. Never edit
a receipt, overwrite a partial fit, or redirect production paths to
the pilot.
