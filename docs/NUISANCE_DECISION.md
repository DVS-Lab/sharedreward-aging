# Shared Reward nuisance model: keep the existing specification

**Decision • 19 December 2026.** Retain the original full-trial volumetric
activation and VS-PPI fits for the pooled analysis. No nuisance-driven refit,
new exclusions, changes to L2/L3 inputs or switch to a different BOLD series.
Use the established nuisance provenance as the starting point for separate
CIFTI validation; this comparison did not test CIFTI or authorize a rollout.
It does not change the separate RF1 phase-resolved or no-TEDANA workflows.

## What “existing” means

- Both datasets: six rigid-body motion parameters, continuous framewise
  displacement (FD), six aCompCor time courses (`a_comp_cor_00`–`05`),
  cosine terms and nonsteady-state indicators. No new 0.5 or 0.9 mm FD spikes.
  This is distinct from run-level motion QC.
- Single-echo ds003745: use the recorded matrix under
  `sharedreward-aging/derivatives/fsl/confounds_fmriprep/`.
- Multi-echo RF1: keep the rejected TEDANA component time courses appended
  to that base specification in `rf1-sra-linux2/derivatives/fsl/confounds_tedana/`.
  These are production regressors, **not** files from `tedana-audit/`.
- Paths are relative to `/ZPOOL/data/projects/`. Use the stamped inputs and
  the same harmonized, target-6 mm BOLD and seed extraction. Do not substitute
  newly generated columns into an archived fit. The [expanded check](EXPANDED_VS.md)
  describes two runs with historical aCompCor values and the sensitivity check.

## Why keep it?

The [paired activation and VS-PPI pilot](FD05_NUISANCE_PILOT.md) deliberately
included challenging designs (12 people, 24 runs). The simpler FD05 model
replaced continuous FD with spikes above 0.5 mm and omitted both component
families. Median whole-brain contrast SE rose 16.6% / 25.5% for activation
and 10.8% / 20.8% for PPI (ds003745 / RF1). See [component arms A–C](FD05_COMPONENTS.md).

The expanded check covered **activation only**: all 43 retained ds003745
participants (82 runs) and 50 randomly sampled RF1 participants (92 runs;
seed 20261218). The 706 evaluations comprise 174 archived baselines, 40
reused alternatives and 492 new fits. The common VS contained 117 voxels.

| Check | ds003745 | RF1 |
|---|---:|---:|
| Win − loss (COPE 10), mean signed voxel Z: existing → FD05 | 0.744 → 0.594 | 0.368 → 0.401 |
| Same metric, component arms A / B / C | 0.707 / = FD05 / = A | 0.368 / 0.427 / 0.373 |
| Median paired change in residual temporal RMS, FD05 vs existing, brain / VS | +23.3% / +13.8% | +53.1% / +13.1% |
| Median absolute VS FD association: existing → FD05 | 0.134 → 0.127 | 0.076 → 0.110 |
| Existing run-to-run VS ICC(A,1), COPE 10 / 14 | 0.263 / −0.324 | −0.069 / −0.005 |
| Existing VS COPE 14 mean [descriptive 95% CI] | 0.96 [−9.93, 11.84] | 2.10 [−4.70, 8.91] |

COPE 10 sums the three partner win − loss contrasts. COPE 14 is
(friend win − loss) − (stranger win − loss). Mean Z averages signed
voxels, then retained runs per person, then people; it is not a group Z.
The COPE 14 intervals included zero under every arm. Repeatability used
only two-run people (39 and 42). No alternative provided a consistent
gain across both datasets, precision and repeatability. Do not select a
model for the largest observed response in one dataset.

For fair comparison where archived FILM residuals were unavailable, the
expanded analysis reconstructed unwhitened residuals as prepared BOLD
minus design × saved coefficients for **every** model. Temporal RMS and
Spearman FD association used the same unflagged adjacent frames. RMS
measures residual variability, not motion alone. These diagnostics do not
establish unbiasedness, test alternative TEDANA PCA criteria, or compare
separately denoised images.

See the [Cooper handoff](COOPER_ANALYSIS_HANDOFF.md) for production inputs
and the [Linux2 retention review](LINUX2_RETENTION_REVIEW.md) for what must
be preserved. The pilot fits are not group inputs.
