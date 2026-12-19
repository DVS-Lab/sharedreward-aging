# Paired nuisance pilot: full-trial volumetric activation and VS-PPI

Follow-up: [A/B/C component comparison](FD05_COMPONENTS.md), using the same inputs.

Technical comparison only. No change to production confounds, exclusions,
BOLD, seed time series, CIFTI work, higher-level analyses or approved models.
Linux2 project root: `/ZPOOL/data/projects/sharedreward-aging`.
The label is `fd05-pairs-20261218-1946`. Ignore raw logs, participant rows,
maps and intermediate output in Git. Do not use these fits in a group analysis.

## Results — 18 December 2026

All 96 fit receipts passed a second check. All 48 current-model replays
matched the archived designs, degrees of freedom, residual variances and
primary COPE/VARCOPE values (maximum absolute image difference 0).
The comparison verified 1,056 contrast pairs and 528 between-run checks.
Source revisions: [fits](../code/pilot_fd05.py) ee3685a,
[comparisons](../code/compare_fd05.py) 12cbeb5,
[ROI](../code/roi_fd05.py) 476dfcb, [plot](../code/plot_fd05.py) and
size sensitivity c96bc19. Inspect `precision.png` at the pilot root.

**No run had lower median whole-brain contrast SE under FD05**, in either
model. The table reports medians of paired changes or ratios, not ratios
of separate sample medians. Positive SE changes mean less precision.

| Dataset | Model | Δ residual df | Contrast SE | Residual variance | Same-run map r | Run 1 vs 2 r: current → FD05 |
|---|---|---:|---:|---:|---:|---:|
| ds003745 | Activation | −1.5 | +16.6% | +16.2% | .846 | −.058 → −.034 |
| ds003745 | VS-PPI | −1.5 | +10.8% | +13.9% | .814 | .032 → −.024 |
| RF1 | Activation | +10.5 | +25.5% | +39.4% | .603 | .050 → .106 |
| RF1 | VS-PPI | +10.5 | +20.8% | +39.2% | .618 | .032 → .028 |

In these **selected** runs the older dataset had 152/2,424 frames
above 0.5 mm and RF1 had 225/3,060. The only missing FD was the first frame
of each run. There were 9 and 13 NSS frames respectively; none overlapped
the flagged motion frames in this pilot. Nuisance column counts increased
in 6/12 ds003745 and 3/12 RF1 runs. They decreased in 5/12 and 9/12;
one ds003745 run had the same number. Those frequencies are not cohort
estimates.

Even restricting to runs with fewer nuisance columns, median activation
and PPI SE rose 18.1% and 10.3% in ds003745, and 26.7% and 18.1% in RF1.
Omitting the extra wide-design pair in RF1 still gave +24.3% and +16.3%.
For that pair, holding noise fixed would have favored FD05 (design-only
ratios 0.721 and 0.765). Instead, observed residual variance was about
3.2 times as large and SE ratios were 1.310 and 1.320. This is a stress
test, not proof that every component is useful.

| Dataset | VS activation SE | vmPFC activation SE | VS-PPI in vmPFC SE |
|---|---:|---:|---:|
| ds003745 | +10.2% | +9.9% | +10.2% |
| RF1 | +15.6% | +19.2% | +17.3% |

Residual temporal differences on unflagged adjacent pairs were larger
under FD05 in all 48 comparisons. Their association with FD was mixed:
the signed correlation decreased in 23/48. Across the six people per
dataset, between-run spatial agreement was weak and did not consistently
favor a model. It increased in 4/6 and 3/6 ds003745 participants and
3/6 and 3/6 RF1 participants (activation, PPI respectively).
Precision is model-based; these data cannot establish unbiasedness or
whether regression removes part of the task signal. Keep production
unchanged pending a separate decision. To attribute a difference, change
one nuisance family at a time on the same runs and keep the task, VS
series and comparison metrics fixed.

## Design

- Start with the fixed [retained imaging ledger](../logs/records/exclusion-ledger/retained-L1.tsv).
  Among 39 ds003745 and 266 RF1 people with **both** runs, order people within
  dataset by total number of FD > 0.5 mm frames, breaking ties with summed
  run mean FD (each rounded to 0.001 mm) then identifier. Take ranks nearest
  10%, 50%, 85%, 95%, 100% and the remaining person with the widest original
  nuisance matrix. No contrast results were used. This intentionally overweights
  high motion and wide designs; it is neither random nor population-representative.
- 6 people × 2 datasets × 2 runs × 2 model types × 2 specifications = 96
  FILM fits. No phase-resolved models or DMN PPI. The 24 runs are repeated
  measures on 12 people. The 22 contrasts are correlated, not 22 replications.
- **Current:** the exact historical run-specific nuisance file: six motion
  parameters, continuous FD, six aCompCor columns, cosine and nonsteady (NSS) terms, plus rejected
  TEDANA time courses for RF1. No new fMRIPrep or TEDANA run.
- **FD05:** the same six rigid-body motion and cosine terms, plus a single
  indicator per frame in the union of NSS and fMRIPrep framewise displacement
  strictly greater than 0.5 mm. No continuous FD, DVARS, aCompCor or TEDANA
  components. No frames deleted, extra neighbors flagged, timing shifts,
  time-series filter changes or new participant exclusions. Gaps in the
  residual diagnostic do not alter the fit.
- Recover each analysis input from the original smoothed volume, FEAT mask
  and intensity multiplier in the report. Check the resulting mean image.
  Regenerate each design with feat_model; compare the full current matrix
  and the task, physiology, interaction and contrast columns between arms.
  Use the exact saved VS series, **not** a different extraction per fit.
  Run the original FILM prewhitening and parameter estimation options;
  no FEAT poststats or new cluster inference. Check all current primary
  COPEs, VARCOPEs, residual variance and df against the archived outputs
  (float estimates atol/rtol 1e-5, equal df). Neutral-weighted and
  physiological contrasts remain in the designs but are not evaluated.

## Reproduce and inspect

Use the [Linux2 setup](COOPER_ANALYSIS_HANDOFF.md#open-an-existing-map),
including the inherited shell umask. The [fit script](../code/pilot_fd05.py)
limits concurrent FILM fits to 16 and checks the frozen inputs. The
[comparison](../code/compare_fd05.py) verifies fit hashes and returns no
finished report until **both** arms and all cross-run checks succeed.

```bash
cd /ZPOOL/data/projects/sharedreward-aging
job=derivatives/nuisance-pilot/fd05-pairs-20261218-1946
cat "$job/technical-comparison/complete.json"
column -ts $'\t' "$job/technical-comparison/summary.tsv"
column -ts $'\t' "$job/roi-precision/summary.tsv"
python -B code/sensitivity_fd05.py "$job" | column -ts $'\t'
python -B code/pilot_fd05.py --label fd05-pairs-20261218-1946 --stage check
```

For an independent repeat only, with resources approved and a **new** label:

```bash
(
  set -euC
  test "$(umask)" = 0000
  export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
  export FSLSUB_PARALLEL=1 PYTHONDONTWRITEBYTECODE=1
  unset DISPLAY
  label=fd05-pairs-$(date +%Y%m%d-%H%M%S)
  python -B code/pilot_fd05.py --label "$label" --stage plan
  mkdir -p derivatives/nuisance-pilot
  nohup setsid -f -w bash -c '
    set -eu
    python -u -B code/pilot_fd05.py --label "$1" --stage prepare --jobs 8
    python -u -B code/pilot_fd05.py --label "$1" --stage fit --jobs 16
    python -u -B code/compare_fd05.py --label "$1" --jobs 4
    python -u -B code/roi_fd05.py --label "$1"
    root="derivatives/nuisance-pilot/$1"
    python -B code/plot_fd05.py "$root/technical-comparison/summary.tsv" "$root/precision.png"
  ' paired "$label" > "derivatives/nuisance-pilot/$label.nohup" 2>&1 </dev/null &
  echo "$label"
)
```

Keep `plan.json`, per-fit `verified.json`, `technical-comparison/complete.json`
and `roi-precision/complete.json` together. Plotting requires Matplotlib.
Preparation requires a new label. If interrupted after preparation,
check that workers are idle, inspect logs and use fit with the original label
only if there are no incomplete stats directories. Verified fits are checked
and skipped; partial fits are never overwritten. Do not submit a second
comparison if one is active or a report already exists.

## Reading the diagnostics

- `runs.tsv`: one row per acquisition and model type. Residual variance
  = median voxel-wise ratio of FILM sigmasquareds on identical positive
  support. df = FILM-reported residual degrees of freedom, not a quality score.
  Residual DVARS here means the RMS of temporal differences of FILM res4d
  across the same voxels, not standardized fMRIPrep DVARS. Compute Spearman
  correlation with FD at the second frame on the exact same adjacent pairs
  in both arms. Omit pairs touching an NSS or FD > 0.5 mm frame, not the
  adjacent volumes from the model. Residual coupling is a diagnostic, not
  direct evidence for or against motion bias.
- `contrasts.tsv`: 22 non-neutral contrasts × 48 matched comparisons.
  Standard error (SE) ratio = median across common voxels of
  sqrt(VARCOPE_FD05 / VARCOPE_current), not ratio of mean z or mean SE.
  Also spatial Pearson correlation of COPE maps and median absolute paired
  COPE change divided by the current SE. Same contrast numbers in both
  arms. The support is the shared set of brain voxels with positive
  residual and contrast variance within that run, not a thresholded map.
- `repeat.tsv`: correlation of the two unthresholded run COPE maps
  across voxels valid in both runs and both arms. This is within-person
  spatial consistency, **not** an ICC or population reliability estimate.
- `summary.tsv`: each run contributes equally. Collapse contrasts by
  within-run median and then runs by dataset and model median. For
  cross-run agreement collapse contrasts within each person and then
  take the median across six people. A ratio below 1 indicates a
  smaller value under FD05. More degrees of freedom, smaller standard
  errors and lower residual variance are not interchangeable. No tests
  of significance or model selection based on age or group effects.
- `roi-precision/summary.tsv`: the same SE ratio on the covered voxels
  of `masks/seed-vs.nii.gz` (activation) and
  `masks/VMPFC-mask-neurovault-resliced-bin.nii.gz` (activation and
  connectivity). Resample the existing masks with nearest neighbor to
  each grid, intersect with each FEAT mask, and use positive variance
  in both fits. This is **not** the SE of a spatially averaged ROI
  effect. Do not interpret the seed's interaction with itself.
- [Size sensitivity](../code/sensitivity_fd05.py): compare the same run-level
  summaries in subsets defined by column counts. For each task contrast
  `c` and saved design `X`, the norm of `c @ pinv(X)` gives its SE under
  independent errors with unit variance. Compare FD05/current for each
  contrast and use the same median aggregation. This isolates design
  geometry only. It does not account for FILM prewhitening or residual
  variance and should not replace the observed VARCOPE ratios.
  Subsets overlap and the extra wide-design pair is one person per dataset.

These two specifications change several regressors together. They cannot
isolate aCompCor, TEDANA, the continuous FD term, or the spikes individually.
The VS time series is fixed; spike regression does not clean that series
before the interaction is formed. This comparison says nothing directly
about a different seed-processing strategy, a 0.9 mm fit, CIFTI, or the
excluded runs. Do not use the stress sample to set exclusion thresholds.
