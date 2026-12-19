# Cooper: Shared Reward analysis handoff

Linux2 audit • 18 December 2026 • preliminary, not a final model specification.
The [signed result index](COOPER_RESULTS_INDEX.tsv) is the starting point for group maps.
Each row is one **group test**, with the original task COPE, group statistic number, sign,
sample size, absolute Linux2 paths and model record. Paths are not Mac or GitHub downloads.
The volume and CIFTI trees are independent. No CIFTI result replaces a volume result.

**19 December update:** [Keep the existing nuisance model](NUISANCE_DECISION.md)
for full-trial activation and VS-PPI. The FD05 comparisons are diagnostics only:
use the same retained lists and group inputs. The [storage inventory](LINUX2_RETENTION_REVIEW.md)
distinguishes the production RF1 TEDANA regressors from experimental images.

## Open an existing map

Use your own Linux2 login, with the shared project mounts and FSL initialization.
Inherit the lab shell permissions (normally 0000); check, don't reset them. Keep participant
tables, derived data, working logs and new plots in ignored storage, never in commits.
Don't edit originals, follow adapter symlinks for writes, or launch saved FSFs in place.

```bash
cd /ZPOOL/data/projects/sharedreward-aging
umask
export FSLDIR=/usr/local/fsl
export PATH="/ZPOOL/data/tools/anaconda/tug87422/envs/sharedreward-phase0/bin:$FSLDIR/share/fsl/bin:$PATH"
export MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1
python -B code/index_volumetric.py --verify --lower
cut -f2,5-9 docs/COOPER_RESULTS_INDEX.tsv
f=derivatives/fsl/L3-preliminary/L3-mean-activation-20261019-171229/mean_act_cope-10/L3.gfeat/cope1.feat
fslinfo "$f/stats/zstat1.nii.gz"
head -n 4 "$f/cluster_zstat1_std.txt"
head -n 8 "$f/design.con"
```

The verifier compares the checked-in TSV with the completed plans, checks nonempty
files, and evaluates POSIX read/traversal bits for the caller (or `--user LOGIN`).
It checked all 551 distinct referenced files for Cooper's account, plus lower-level
paths. This is a mode check, not impersonation or a claim of fresh numerical refits.
Open the NIfTIs in FSLeyes in an interactive graphical session; use the same-grid
`../rf1-sra-sharedreward/resources/rf1_MNI152NLin6Asym_reference_grid.nii.gz`
as the grid reference. For anatomy use an aligned anatomical underlay, not the grid file.
Use the unthresholded map plus the corresponding mask/thresholded map; cluster tables
with headers only are possible. Do not choose the display contrast by a peak or filename alone.

## Which rows go in?

Use [retained-L1](../logs/records/exclusion-ledger/retained-L1.tsv) for runs and
[retained-L2](../logs/records/exclusion-ledger/retained-L2.tsv) for participants and run strategy.
Join by dataset, subject, visit and, when relevant, numeric run. Keep IDs and visit as strings;
older visit is empty. Never combine the extra RF1 visit, a superseded two-run result,
or an excluded run just because a directory exists.

| Dataset | Imaging participants / runs | Two-run fixed / one-run direct | Behavioral eligible | Imaging + ratings participants / retained runs |
|---|---:|---:|---:|---:|
| ds003745 | 43 / 82 | 39 / 4 | 33 | 30 / 58 |
| RF1 | 315 / 581 | 266 / 49 | 285 | 260 / 478 |
| Pooled | 358 / 663 | 305 / 53 | 318 | 290 / 536 |

The historical [September pre-QC audit](../logs/records/full-analysis-20260930-203949-441196/final/summary.json)
covered 744 runs (89 older, 655 RF1) and 393 participants (47 older, 346 RF1).
All 1,488 L1 and 786 subject-level paths in that audit still resolve as directories,
including 351 two-run and 42 one-run participants per type. That is a directory
inventory, **not** current group eligibility or proof every original adapter is unchanged. See
[ledger](exclusion_ledger.tsv), [summary](../logs/records/exclusion-ledger/summary.tsv),
`logs/records/exclusion-ledger/{provenance.json,subject-status.tsv,iqr-thresholds.tsv}`
and `logs/records/analysis-qc-run-level.tsv`. The pending scenarios agree.
The imaging rules include source/event restrictions, missed-trial checks and dataset-specific
motion, tSNR and coverage screens. Ratings eligibility is separate. The frozen models
remain **provisional**: the recorded
[mask allowance](../resources/age-mask-allowance-20261018.json) covers 20 L1 fingerprints,
not permission to waive arbitrary changes. Preserve original stamps. Re-audit for any
new inputs; never infer byte identity from matching geometry.

### Lower-level results

Within this repo use
[the retained input index](../logs/records/L3-preliminary/L3-mean-activation-20261019-171229/readiness/verified-pre-QC-candidates.tsv).
Despite the inherited filename this particular readiness folder used the **retained** manifests.
`l1-audit.tsv` (absolute path column), `subject-audit.tsv` and `summary.json` are beside it.
Both activation and VS-PPI have 663 L1 runs and 358 subject results each: 305
actual L2 fixed-effects folders and 53 L1 passthroughs per type. The 15,752 subject-input
rows give COPE, VARCOPE and mask paths for each eligible contrast and type.
Under `derivatives/fsl/{ds003745/sub-ID,rf1/sub-ID/ses-01}/`:

* `L1_task-sharedreward_model-fulltrial_type-T_run-R_sm-6.feat/stats/{cope,varcope,zstat}K.nii.gz`.
  T = act or ppi_seed-vs. R = 1 or 2. Use this slot directly for one-run subjects.
* `L2_task-sharedreward_model-fulltrial_type-T_sm-6.gfeat/copeK.feat/stats/{cope,varcope,zstat}1.nii.gz`.
  Each enclosing .feat has mask.nii.gz, design.mat and design.con. Never renumber the
  original task contrast when selecting the L2 subfolder.

RF1 **phase-resolved**, activation only: under `/ZPOOL/data/projects/rf1-sra-sharedreward`,
`logs/records/phase-resolved-20261005-144746/{L1-all.tsv,verified-subject-outputs.tsv,summary.json}`
index 655 runs and 346 participants (309 fixed, 37 direct), **before** pooled imaging QC.
See output column for absolute subject paths. L1:
`derivatives/fsl/sub-ID/ses-01/L1_task-sharedreward_ses-01_model-1_type-act_run-R_smTo-6.feat`;
L2: `L2_task-sharedreward_ses-01_model-1_type-act_smTo-6.gfeat` alongside. Same stats convention.
Do not merge phase-resolved and full-trial estimates or substitute alternative denoising or DMN runs.

## Contrast selection and group output layout

Read the [crosswalk](CONTRAST_CROSSWALK.md), [exact weights](../templates/FULLTRIAL_CONTRAST_CANDIDATE.tsv)
and [verification](../logs/records/20261005-contrast-crosswalk-verification.json).
C = computer, F = friend, S = stranger. Pooled models use whole trials; RF1 phase models
separate decision and outcome. Matching labels do not imply the same epoch.

* Pooled activation 1–28, VS-PPI 1–28 interactions plus 29 physiological (omit).
  Skip 7–9 and 20–22 (neutral weight) in both families. Do not remove EVs or shift numbering.
* Shared slots 1–6: loss/win pairs C, F, S. 10: sum of the three win-minus-loss gaps.
  11/12: F minus S/C summed over wins and losses. 13: F + S − 2C across both.
  14–16: F−S, S−C, F−C differences of gaps. 17–19: same differences for wins.
  23–26: 2F−S−C over both, wins, losses, gaps respectively. Weights are not averages.
* Pooled **27/28** are F−S/F−C losses → RF1 **31/32**. RF1 27–30 and 33–34 are
  decision-related; no pooled equivalent.

Completed labels below are relative to `derivatives/fsl/L3-preliminary/`, mirrored by
`logs/records/L3-preliminary/` and `qc/L3-preliminary/`. Use completed labels, not
the prior failed attempts or exploratory non-FEAT age runs.

| Label | Family | Task input | Models × signed tests | N |
|---|---|---|---:|---:|
| L3-mean-activation-20261019-171229 | mean | activation 10,11,12 | 3 × 2 | 358 |
| L3-FLAME1-age-interactions-20261019-091356 | age | act and ppi_seed-vs 10,11,12,14,16,17 | 12 × 2 | 358 |
| same | age-ratings | both 17 | 2 × 4 | 290 |
| same | age-ratings-interaction | both 17 | 2 × 6 | 290 |

These are FLAME1, robust deweighting off. Centered age (decades), retained tSNR and
mean FD, RF1 indicator (also centered for the pooled mean); no sex covariate.
Rating = centered raw friend-win minus stranger-win. Interaction = product of centered
age and rating, retaining main effects. Test pairs are + then −: mean or age alone;
additive rating then age; interaction, rating, age. Confirm each name in design.con.
**Group 1 is not necessarily the age effect.**

Model = FAMILY_KIND_cope-K. At label root: FAMILY-subject-design.tsv.
Model folder: ordered-inputs.tsv, directory-mask.nii.gz, analysis-mask.nii.gz,
design.fsf and FEAT input adapters. In `MODEL/L3.gfeat/cope1.feat/` find
`stats/{cope,varcope,zstat}J.nii.gz`, stats/smoothness, mask.nii.gz, design.mat,
design.grp, design.con, thresh_zstatJ.nii.gz, cluster_mask_zstatJ.nii.gz,
cluster_zstatJ_std.txt, report.html. K is the task input; J is a signed group row.
Use COPEs for magnitudes, not Z scores. Label record folder: plan.json, completion.json,
MODEL.json, MODEL_dof-inputs.tsv, analysis-support.tsv and roi-results.tsv.
The 30 ROI tests are separate HC3 fits for the focal predictor only, not all signed maps:
vmPFC for both, VS for activation. Use private MODEL/roi-{VS,vmPFC}-values.tsv and
QC FAMILY-roi.png; don't compare activation and PPI on one numerical scale.

## Reproduce without overwriting

**Tested on Linux2, 18 December 2026.** The independent 358-person replay
`derivatives/volumetric-replay/cooper-check-20261218-131459/replay.json`
passed for `mean_act_cope-10`. The ordered inputs, design.mat and design.con
matched byte-for-byte. For both signs, maximum absolute differences inside
the group mask were zero for COPE, VARCOPE and Z. The fitted mask, thresholded
Z maps and cluster labels also matched voxel-for-voxel with identical affines.
This tests reproducibility of that model under the recorded provisional mask
policy; it does not validate other specifications or settle the exclusions.

After the environment block above, run this once per **new** label. Preview checks
frozen hashes, model specification, matrix and participant order. Execution rechecks
all retained inputs and common support, stages new adapters, runs one FEAT model,
audits its outputs and reports differences from the original. Allow time for disk I/O.

```bash
(
  set -euC
  test "$(umask)" = 0000
  label=cooper-check-$(date +%Y%m%d-%H%M%S)
  python -B code/replay_volumetric.py --label "$label"
  mkdir -p derivatives/volumetric-replay
  log=derivatives/volumetric-replay/$label.nohup
  nohup setsid -f -w python -u -B code/replay_volumetric.py --label "$label" --execute > "$log" 2>&1 </dev/null &
  echo "$! $log"
)
```

Tail the printed log and check `derivatives/volumetric-replay/LABEL/replay.json`
and feat.log. An adapter directory or running process is **not** a pass. Specify
`--model age_ppi_seed-vs_cope-17` on both calls to select a different frozen model.
Never recycle an incomplete label.

For a changed design use [run_L3stats.py](../code/run_L3stats.py) and the
[model guide](L3_FEAT_AGE_RATINGS.md), not the exact-replay validator.
The original plan-only command is `python -B code/run_L3stats.py --stage plan --label NEW_UNIQUE_LABEL --with-interactions --mask-allowance resources/age-mask-allowance-20261018.json`.
This writes a plan; choose another fresh label to execute.
In a separately versioned analysis script in code/, keep ordered() and input checks.
Choose K and kind in the spec loop and CONTRASTS; confirm against the crosswalk and
actual weights. Build covariates by keyed one-to-one join before design(); edit
the column order, target indices/contrast vectors, names and ROI target together.
Use a separate template entry for changed FEAT settings
(`templates/L3_template_pooled_FAMILY_flame1.fsf`); render() writes subject inputs
and numeric design. Check finite values, rank, residual df, mask and sample order;
review rendered .mat/.con/.grp, then use a fresh label for --stage inputs before
--stage wholebrain or all. Do not reuse the old mask exception list for new deviations.

## Behavior, figures and coverage

[Behavior inventory](BEHAVIORAL_RESULTS_INVENTORY.md) • [raw ratings](RAW_RATINGS_ANALYSIS.md)
• [exploratory RT](EXPLORATORY_TRIAL_BEHAVIOR.md). Start with
`qc/ratings-raw/behavioral-eligibility.tsv` (primary_included),
`logs/records/ratings-qc-subject-level.tsv`, `logs/records/analysis-subject-dispositions.tsv`,
`participants-srndna.tsv` and `../rf1-sra-linux2/bids/participants.tsv`.
Primary = raw, six valid nonconstant cells, exclude loss > win within **any** partner;
ties alone are allowed. Do not apply the older aggregate rule or imaging-only screens
to the standalone behavior sample. See model-specific N for RT and sensitivities.

| Outputs | Scripts under code/ |
|---|---|
| qc/ratings-raw/ | analyze_raw_ratings.py, plot_rating_age.py, plot_rating_gaps.py, check_ratings_ceiling.py, analyze_loss_rating_age.py |
| qc/ratings-normalized/ | plot_normalized_loss_ratings.py, plot_normalized_rating_gaps.py, check_normalized_gap_sex.py |
| qc/ratings-comparison/ | plot_ratings_comparison.py: bar-summary.tsv, age-tests.tsv, age-predictions.tsv, raw and normalized PNG/SVG |
| qc/trial-behavior-exploratory/ | explore_trial_behavior.py, plot_absolute_rt_age.py, plot_next_trial_rt_age.py, analyze_rt_switch_ratings.py |

To adapt an existing plot, keep the saved inputs and model tables together, e.g.
`python -B code/plot_ratings_comparison.py --output-dir "derivatives/figure-work/ratings-$(date +%Y%m%d-%H%M%S)"`.
Check each script's --help; defaults may write to the original qc/ folder. For imaging
figures use the signed index and ROI tables above rather than re-running FEAT for a plot.
Cooper and David own scientific specifications, exclusions, interpretation and final art.

**Volume vmPFC.** See [coverage table](../logs/records/vmpfc-support/vmpfc-support-20261019-171229/model-coverage-summary.tsv),
participant-coverage.tsv and vmpfc-coverage-summary.png beside it (16 models, 5,456
participant-model rows, not independent people). In
`derivatives/qc/vmpfc-support/vmpfc-support-20261019-171229/MODEL/`:
vmpfc-roi.nii.gz and {pooled,rf1,ds003745}_{mask,support}-frequency.nii.gz.
Of 1,516 ROI voxels, the 358-person intersection retains 939 by mask alone, 630
(41.6%) after requiring positive variance. For 290: 949 then 647 (42.7%).
VS activation retains 117/117. Do not substitute a frequency threshold for actual
model support or infer a new participant exclusion from this diagnostic.

**CIFTI pilot only.** [Technical validation, commands and PALM results](cifti/TECHNICAL_VALIDATION.md)
• [Original operational guide](cifti/README.md).
Under `derivatives/cifti-pilot/engineering-v3/review/` see v2-older-2/vmpfc.tsv
and vmpfc.png, signal-2/signal.tsv and baseline-2/{summary.tsv,cortex.png}.
Six selected people, ten retained runs. Medians across runs, not cohort estimates:

| Dataset | People / runs | vmPFC static mask fraction (range) | Varying signal | vmPFC tSNR below / ≥ half mask overlap | Baseline cortical FWHM L / R mm |
|---|---:|---|---:|---:|---:|
| ds003745 | 2 / 3 | 81.7% (67.1–98.8%) | 100% | 9.75 / 34.07 | 4.04 / 4.11 |
| RF1 | 4 / 7 | 92.4% (82.3–99.1%) | 99.9% | 10.94 / 34.37 | 4.88 / 5.19 |

The 50% division is diagnostic. Mask fraction is cortical, area-weighted and
run-specific; it is not directly comparable to the volumetric group intersection.
Nonzero signal after projection does not establish sampling before filling.
Newer older-dataset reconstructions have different aCompCor estimates; distinguish
frozen design replication from adopting nuisance regressors from new preprocessing.
Both original and adaptive CIFTI variants passed the [bounded validation](cifti/TECHNICAL_VALIDATION.md#verified-adaptive-variant-18-december-2026-evening-eastern-check):
10 full-trial L1 runs / 6 L2 participants, 7 RF1 phase L1 runs / 4 L2
participants and a six-person descriptive common mask. The 5 mm series
test met tolerance in 206/210 components; four were already above it.
Residual smoothness still differed between datasets. No CIFTI cohort
release, hypothesis testing or final smoothing target is implied.
