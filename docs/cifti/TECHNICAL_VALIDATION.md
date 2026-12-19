# CIFTI technical validation • Linux2, 18 December 2026

[Cooper handoff and ten-run diagnostic table](../COOPER_ANALYSIS_HANDOFF.md#behavior-figures-and-coverage)
| [Original pilot and prerequisites](README.md). This note supersedes earlier runtime and
pilot-status statements, not the scientific gates. No additional preprocessing,
VS-PPI, biological hypothesis test, target selection or cohort authorization.

## What was checked

Both clones started clean on main (aging f7970e6, RF1 285ce78).
SHA256 in logs/records/exclusion-ledger: retained-L1.tsv
`5be81a99863bcc0e276e2ea1db38729ed1b0e42d25d1618a635c2df291e03b35`,
retained-L2.tsv `78ea3eea75f8ef5bcbada721e63555023fcdb40a911ab526a0be2b0c4bb42ca6`.
The ledger provenance notes uncommitted edits at creation; today's ledger digest
matches its recorded SHA256. The pilot uses 10 selected runs only. Do not add
the second acquired but unretained older run. No new preprocessing required.

* All ten frozen nuisance matrices rebuilt exactly (max absolute difference 0).
  RF1: upstream fMRIPrep base plus rejected TEDANA components from metrics/mixing;
  not a claim that the CIFTI series is TEDANA-denoised. Older: original
  fMRIPrep columns, verified against original sidecar and raw checksum. The six
  a_comp_cor_00…05 columns differ in the newer reconstructions on all three older
  runs. Motion, FD and cosine columns agree. This tests **historical design parity**,
  not the scientific choice of which components should accompany those reconstructions.
  Checked nonsteady columns against initial frame indices without deleting volumes.
  Rechecked 10 full-trial and 7 phase design.mat and design.con pairs and input hashes.
* In engineering-v3/technical-v1/checks/UNIT, evidence.json and proxy-only.dscalar.nii
  record independent signals. The diagnostic mask intersects measured series quality
  (finite, positive mean, varying) with static brain overlap ≥0.5. Cortex also
  requires static FOV, sampled ribbon and prefill proxy ≥0.999 and an intact
  triangle on the induced mesh. Subcortex has a volume brain mask, **not** ribbon
  or equivalent per-frame FOV evidence. No pre-fill certification: prior dilation,
  motion and interpolation may obscure support. This does not set the reviewed
  acquisition/projection/timing flags. Exact pre-fill intermediates and independent
  review are still needed before a production support claim.
* Technical proxy, **before** variance checks: at 90/95/98/100% of runs the
  retained counts out of 91,282 locations are 84,452 / 81,734 / 81,734 / 81,734
  pooled, 89,348 at all four thresholds for RF1 (7 runs) and 82,462 at all four
  for ds003745 (3 runs). Small-denominator rounding, not equivalence of thresholds.
  Counts are not area, coverage-based exclusions, or an inference mask. Six people
  cannot establish scanner-era or age patterns. See the linked run medians and
  the private review figures for tSNR and smoothness.
* Pilot-only FILM uses a physical valid-only triangulation per hemisphere and
  voxel geometry separately for each subcortical structure. First original 91k
  full-trial fit passed 21 components, 90,610 valid locations for task COPE 10,
  481 seconds and about 416 MiB on disk. The older preprocessing runs had
  receipts of 3.19 and 3.69 hours (~7.5–7.8 GB each). Linear resource budgeting
  for 50 older reconstructions would be ~172 serial hours and ~385 GB before
  transient work/safety margin, not an instruction to launch. One L1 is too
  little to forecast per-variant runtimes reliably.

## Commands and outputs

```bash
cd /ZPOOL/data/projects/sharedreward-aging
umask  # inherited 0000; do not set here
export FSLDIR=/usr/local/fsl
export PATH="/ZPOOL/data/projects/rf1-sra-sharedreward/code/cifti:/ZPOOL/data/tools/anaconda/tug87422/envs/sharedreward-phase0/bin:$FSLDIR/share/fsl/bin:$PATH"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 FSLSUB_PARALLEL=1 PYTHONDONTWRITEBYTECODE=1
out=$PWD/derivatives/cifti-pilot/engineering-v3
rout=/ZPOOL/data/projects/rf1-sra-sharedreward/derivatives/cifti-pilot/engineering-v3
tech=(python -u -B code/cifti/technical-pilot --config code/cifti/example.json --manifest logs/records/exclusion-ledger/retained-L1.tsv)
"${tech[@]}" --stage validate
python -B code/cifti/check-technical --variant checks
python -B code/cifti/palm-fixture --pilot --resume
tail -n 4 "$out"/technical-original-*.nohup
tail -n 4 "$out/technical-adaptive-20261218-133342.nohup"
```

### Verified original variant (18 December 2026, 16:35 Eastern check)

All original receipts passed the read-only audit. Median run residual FWHM is
estimated on the left and right cortical meshes in mm, not an added kernel.

| Family | L1 runs | L2 people (two-run / single) | Residual L / R |
|---|---:|---:|---:|
| Pooled full trial | 10 | 6 (4 / 2) | 4.17 / 4.19 |
| RF1 phase-resolved | 7 | 4 (3 / 1) | 4.12 / 4.14 |

Full-trial residual medians by dataset were 4.20 / 4.29 (three older runs)
and 4.13 / 4.14 (seven RF1 runs). The two model families reuse the RF1
series. They are not 17 independent acquisitions. Original L1 elapsed times
summed to 101 minutes full trial and 74 minutes phase-resolved.

The pooled descriptive output matched a separate recomputation from the six
L2 maps. All 22 non-neutral contrasts had 81,734 common locations with
finite estimates and positive variance; the six neutral slots had zero.
There was no participant-level inference. The independent volumetric replay
also passed; see the [numerical check](../COOPER_ANALYSIS_HANDOFF.md#reproduce-without-overwriting).

### Verified adaptive variant (18 December 2026, evening Eastern check)

Both variants passed the read-only verifier. The 133342 launcher completed;
two earlier dependency wrappers stopped before adaptive work. No relaunch
is needed. The frozen nuisance matrices were unchanged for both variants.
Both full-trial and RF1 phase-resolved models have the same L1/L2 counts as
the original table above. The adaptive six-person descriptive means matched
independent recomputation, with 81,734 common locations for each of the 22
non-neutral contrasts and none in the six ignored slots. No inferential L3.

Median cortical FWHM by run, left / right in mm, on the technical support
mask. Achieved smoothness is remeasured on the series **before** the fit;
residual estimates are **after** FILM. The 5 mm test applies only to the former.

| Dataset | Runs | Original series | Adaptive series | Adaptive full-trial residual |
|---|---:|---:|---:|---:|
| ds003745 | 3 | 4.04 / 4.10 | 4.96 / 4.97 | 5.11 / 5.18 |
| RF1 | 7 | 4.88 / 5.22 | 4.88 / 5.22 | 4.24 / 4.32 |
| Pooled | 10 | 4.19 / 4.31 | 4.92 / 4.98 | 4.36 / 4.44 |

RF1 adaptive phase-resolved residual medians: 4.25 / 4.33 mm. Across 21
components per run, 206/210 were within 5 ± 0.35 mm (63/63 older, 143/147
RF1). Four RF1 components were already above tolerance (two cortical and
two amygdala measurements); they passed through unchanged with zero
kernel. None were unreliable or failed to converge. A passing technical
check does **not** imply matched residual smoothness between datasets.
The table uses the technical mask, not the earlier review mask in the
handoff. Neither defines final coverage or a production smoothing policy.

POSIX mode checks for Cooper passed on both technical-v1 trees (file
read/write and directory read/write/traverse), the replay receipt and
the volumetric index including lower levels. This was not a login test.

To inspect the completed jobs, run the read-only verifiers:

```bash
python -B code/cifti/check-technical --variant original
python -B code/cifti/check-technical --variant adaptive
```

Only when idle, to resume interrupted **pilot** stages in order (run through
nohup/setsid with a fresh log as in README for long work):

```bash
"${tech[@]}" --pilot --resume --stage validate
"${tech[@]}" --pilot --resume --stage original
"${tech[@]}" --pilot --resume --stage adaptive
```

Use locks and verified --resume, not file counts. If checksums disagree, stop.
The RF1 library is code/cifti/technical-engine. Source scripts without .py suffix
have separate checksums, preserving the original inventory. Do not revise a running
engine in place. The supported variant here is a frozen engineering check, not
the reviewed production path through stages.py. The label "original" means
no added blur, not raw fMRI. The temporary 5 mm diagnostic (±0.35 mm, up to
five search iterations) uses per-component Workbench -fwhm and -cifti-roi with
staged subject midthickness surfaces, never the AFNI 6 mm volume inputs.
Inspect smoothing/UNIT/smoothing.json and verification.json: within, excess,
unreliable and not_converged are distinct. Independent rereading and remeasurement
of the output, unchanged zero-kernel signals and no leakage outside support
are technical checks, not evidence every component reached 5 mm.

Under each engineering-v3/technical-v1/VARIANT/FAMILY: pooled fulltrial in aging,
RF1 phase in RF1. L1/UNIT has labeled cope, varcope, tstat, zstat, valid and
dof .dscalar.nii, residual.dtseries.nii, film.json (residual FWHM) and source.json.
L2/PERSON has run_count, cope, varcope and dof .dscalar.nii and runs.json. One
run passes through; two require both, inverse-variance combination and summed df.
The numerical cross-check uses the closed-form two-run solution. Pooled
L3-descriptive/ has order.tsv, design.json, common.dscalar.nii, counts.json
and descriptive.dscalar.nii. Only the intersection of finite, positive-variance
estimates for all six people, non-neutral task contrasts, intercept only.
No participant permutation tests. Tests include invalid order, mask holes,
passthrough and two-run precision, same-N mean and contrast order.

## PALM runtime resolved for synthetic validation

No system install or MATLAB changes. Under aging's ignored
`derivatives/cifti-pilot/octave-local-1/`, Ubuntu 24.04 APT package archives
were downloaded and extracted with dpkg-deb -x (not installed). tree/usr hosts
Octave 8.4.0 and dependencies. image/usr holds octave-image 2.14.0,
octave-statistics and octave-statistics-common 1.6.3. The image/palm-registry
is private to this runtime. The fixture sets OCTAVE_HOME and the dynamic
library paths only for octave-cli. It hashes the archives, registry, CLI and
PALM sources; preserve them. No changes to the shared installation
`/ZPOOL/data/tools/palm-alpha119`.

Use **palm-fixture**, not the older direct MATLAB/GIFTI command. The packaged
XML reader has no matching Octave binary. The adapter verifies an ASCII SRF
round trip for coordinates/faces and vertex-ordered NIfTI metric, mask and area
vectors. Explicit -s mesh.srf areas.nii, separate hemispheres, 26-neighbor
bwconncomp for volume with a three-voxel empty slab between labels. This differs
from the separate six-neighbor Python reference. Eight synthetic subjects,
one explicit positive intercept contrast, all 256 sign flips, -zstat -C 3.1
-Cstat mass (one-sided equivalent t(7)=4.813812). Each planted component:
minimum within-component cluster FWE p=1/256, Bonferroni ×3=0.01171875.
All three null minima=1. Read
`octave-synthetic/palm/validation.json` and each fixture's
`out_clusterm_ztstat_fwep.nii.gz` and commands.log. This validates execution
and detection on the fixture only, not clinical or population calibration.
Final variance groups, exchangeability, tails, multiplicity and actual inference
are decisions for Cooper and David.
