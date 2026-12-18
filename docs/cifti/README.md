# Shared Reward CIFTI activation • bounded engineering handoff

**December 2026:** see the [technical validation update](TECHNICAL_VALIDATION.md) for the tested Octave/PALM path, ten-run diagnostics, and segregated proxy-only FILM demonstration. Earlier runtime notes below reflect the original attempts.

### Linux2 collaboration

See [AGENTS.md](../../AGENTS.md). Private means off GitHub, not owner-only.
Use the lab login shell and check its inherited umask before launching. Keep
sensitive scratch and secrets separate from published outputs. Do not copy
modes from a workstation. Use Git fast-forwards for code updates.

The RF1 `code/cifti/permission-compat.json` table maps **only** the exact file
hashes of the audited permissions patch to prior computation keys (RF1
`51cf68f4`, aging `da4ddb7e`). `source_sha256` records actual source hashes in
new project metadata. A further edit uses its own digest. All data, container,
configuration and result checks remain in force. Do not regenerate the table
to bypass stale inputs or rewrite an old completion receipt.

## Linux2 • engineering-v3 • updated 2026-12-18

Both Linux2 main trees were clean before transfer: RF1 9a9ce1e414fc5d39ddfd74d9f1ada086c68c27e4, aging edda83a3597e8d1f168abf11ba000fe55318939c. Only code/cifti, tests/cifti, docs/cifti and ignored derivatives/cifti-pilot. No new FEAT-named directories. Production searches are scoped to FSL, fMRIPrep or harmonized trees. Never commit the derivatives or private run logs. No automatic push.

**Observed, not a scientific release.** 19 pilot unit tests passed locally and on Linux2. 668 RF1 series have one 91,282-location spatial axis fingerprint; 638 header passes, 28 runs with two candidate surface sets (27 retained), 2 reviewed-correction runs whose CIFTIs postdate the correction by timestamp but require source confirmation before expansion. No such flags among the seven selected runs. No prior dense series found for 100 older runs. Exact design.mat and design.con parity (max absolute difference 0) for seven phase and ten pooled designs; this does not prove signal or residual parity.

Both synthetic Linux2 FILM tests recovered the planted +700 (median 701.91 phase and 702.05 pooled); fixed effects and one-run passthrough passed. Surface FILM needed an induced valid-only mesh, not zero padding. Workbench 2.0.1 masked-hole maximum change 0. Independent sign-flip reference passed. PALM alpha119 **blocked**: configured MATLAB R2025a license expired (error 10), no working Octave found. MATLAB also needs a short private TMPDIR for its IPC socket. Do not count the reference as a PALM run.

**Reconstruction status (pilot only).** Both older participants passed both acquired 202-frame, TR 2.02 s series on the RF1 brain-model axis. No gross failure was evident in the reconstruction or BOLD coregistration montages. Only three older runs are eligible. Six aCompCor columns differ from the original volume-only pipeline; motion, FD and cosine columns agree. Retain the reference design and resolve nuisance provenance before modeling. No participant CIFTI FILM, added smoothing, PPI or production job was launched.

**Bounded pilot handoff.** The two reconstructions took 3 h 12 min and 3 h 42 min (7.54 and 7.83 GB logical size at completion). At that mean, another 41 eligible people would require roughly 141 serial hours and 315 GB; this is not a launch plan or peak storage estimate. Each job requested 8 processes, 2 OMP threads and 32 GB. Child maximum RSS was about 1 GiB each, not whole-job peak memory. Keep resource headroom and do not extrapolate throughput to simultaneous jobs.

The pooled signal proxy passed for 10 retained runs (4 RF1 and 2 older participants). All 10 have static ribbon-mask, tSNR and baseline smoothness diagnostics. Compare the two indicator series, not just the filled CIFTI signal: even a fully varying time series can have poor static support and lower tSNR. The split at 50% is a sensitivity diagnostic, not an exclusion. The two earlier interrupted RF1 attempts have verified later results; the aging status counter also matches two old MATLAB temporary files. These do not represent missing runs. No final support, nuisance, exclusion, smoothing or inference policy was selected.

Fresh isolated FreeSurfer, fMRIPrep 25.2.5, 91k, 8 processes, 2 OMP threads, 32,000 MB. Scoped preflight plus --skip-bids-validation follows the selective DataLad workflow. Read-only BIDS and license; private TemplateFlow copy. The version warning concerns alignment reporting with precomputed FreeSurfer; inspect registrations directly. The separate fsLR-without-density warning concerns optional surfaces, not the dedicated CIFTI workflow. Require both actual dtseries and geometry checks.

| Frozen baseline | Expected | Task-ready | Approved | People | Selected runs |
|---|---:|---:|---:|---:|---:|
| RF1 |668|655|581|315|7|
| Older |100|89|82|43|3|

Use the reviewed exclusion ledger, not the pre-QC handoff or old file globs. Inputs pinned by SHA256 in cohort.py. The selected IDs are only in the private pilot table. Seed 20261217, both eligible runs, one single-run case per dataset. RF1 highest/lowest historical volumetric baseline means and a low coverage challenge, not CIFTI-derived or chosen by results. Repaired sources retained, baseline only. No source changes. The retained samples share ages 20–76 (ranges alone do not establish matching); age versus RF1 dummy r=.055. This is inventory, not an age-effect analysis.

Local smoke-v2 results: 10 tests passed. Both feat_model and actual Mac surface and volumetric FILM recovered positive planted COPE1 (700 → 701.91 phase, 702.05 full trial). GIFTI/NIfTI components reassembled on fixture axes. L2 numerical check and passthrough passed. RF1 37.5 s, 9.8 MiB; aging 25.0 s, 8.8 MiB including first plotting cache. Peak parent RSS 99/146 MiB, peak child 112/103 MiB, not coincident job peaks. Independent positive-tail cluster mass reference: 8 synthetic subjects, all 256 sign flips, Z 3.1 converted to t(7)=4.8138, per-component null maximum then Bonferroni ×3. All three planted fixtures p=.01172, no null clusters. Not PALM, calibration or biological evidence. Group geometry is synthetic with separate cortical meshes, vertex areas and six-connected within-label volume edges. PALM commands use a separating slab, one positive contrast, explicit areas, raw FWE p convention and Z-equivalent threshold. Check runtime, volume adjacency, file naming and output semantics before accepting results. A cluster-level finding would not imply significance at every vertex. FLAME1 instead uses estimates and variances for mixed-effects weighting; not the same test. [PALM guide](https://fsl.fmrib.ox.ac.uk/fsl/docs/statistics/palm/user_guide.html).

Synthetic report paths in each clone: derivatives/cifti-pilot/smoke-v2/fixture/{diagnostics.png,synthetic.json,complete.json}. Pooled offline/{inventory.tsv,discrepancies.tsv,environment.json,sources.json,pilot.tsv,overlap.json} and synthetic-l3/sign-flips.json under the same version. Missing host checks are not_run. Tested local inventory --offline, preprocessing preview, fixtures, resume and validation. Workbench not on Mac; the adapter test uses a stub, and wb-hole requires the real binary. No real smoothness distribution, coverage comparison, cost estimate, participant parity or prewhitening claim yet.

## Initial transfer (historical; do not repeat)

The original transfer tool refuses pre-existing pilot folders. Its initial file list predates the Linux2 Workbench adapter and ribbon-proxy; these were synchronized separately. Do not use it to update installed code.

## Linux2 reproduction (inventory, design, fixtures and RF1 coverage tested)

Run Bash blocks individually. Stop on errors. Do not enable errexit on an interactive SSH session. No scripts edit your environments.

```bash
cd /ZPOOL/data/projects/sharedreward-aging
conda activate sharedreward-phase0
export FSLDIR=/usr/local/fsl
export PATH="$FSLDIR/share/fsl/bin:$PATH"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 FSLSUB_PARALLEL=1
export PYTHONDONTWRITEBYTECODE=1
umask  # inspect the inherited session value (usually 0000 on Linux2)
aging=/ZPOOL/data/projects/sharedreward-aging
rfroot=/ZPOOL/data/projects/rf1-sra-sharedreward
out="$aging/derivatives/cifti-pilot/engineering-v3"
export PATH="$rfroot/code/cifti:$PATH"
ag=(python -B "$aging/code/cifti/aging.py" --config "$aging/code/cifti/example.json" --manifest "$aging/logs/records/exclusion-ledger/retained-L1.tsv")
rf=(python -B "$rfroot/code/cifti/pilot.py" --config "$rfroot/code/cifti/example.json" --manifest "$out/inventory/rf1.tsv")
python -B -m unittest discover -s "$rfroot/tests/cifti" -v
python -B -m unittest discover -s "$aging/tests/cifti" -v
"${ag[@]}" inventory --dry-run
"${ag[@]}" inventory --pilot --resume
"${ag[@]}" preprocess --dry-run
"${ag[@]}" status
```

Inspect privately: inventory/environment.json, sources.json, discrepancies.tsv, inventory.tsv, rf1.tsv and pilot.tsv. Verify per-run 91k series and axes, echo combination, raw/expected TR and length, command options, reconstruction and surfaces (including reviewed assignment freshness), alternate candidates, container flags and version, read-only binds, FS license, TemplateFlow cache completeness, threads, quota, load and scratch headroom. Check sibling preprocessing trees manually too. Do not infer absence solely from standard paths. Recheck identified candidates before reuse. Header records alone do not demonstrate measurement support. --resume verifies a snapshot, not a new census; for a fresh inventory choose a new version in both config copies and update out and rf accordingly.

```bash
"${ag[@]}" fixture --pilot --resume
"${rf[@]}" fixture --pilot --resume
"${ag[@]}" synthetic-l3 --pilot --resume
"${ag[@]}" design --pilot --resume
"${rf[@]}" design --pilot --resume
# Independently, only where binaries and help are verified:
# Blocked on working PALM runtime: "${ag[@]}" palm --pilot --resume
"${ag[@]}" wb-hole --pilot --resume
"${rf[@]}" wb-hole --pilot --resume
```

For long commands use this helper after inventory, one stage per repo at a time. Unique logs and printed PIDs. Never kill another job or remove locks. An exit or a submitted PID is not a validated completion.

```bash
detach_sr() {
  local log
  [[ -d "$out" && "$(realpath "$out")" == "$out" ]] || return 1
  log="$out/job-$(date +%Y%m%d-%H%M%S)-$BASHPID-$RANDOM.nohup"
  ( set -o noclobber; exec nohup setsid -f -w "$@" >"$log" 2>&1 </dev/null ) &
  printf 'Monitor PID %s, log %s\n' "$!" "$log"
}
# Already launched; for a fresh, reviewed first pilot only:
# detach_sr "${ag[@]}" preprocess --participant-index 1 --resources-reviewed --pilot --resume
# RF1 is independent of the reconstruction lock.
# Already complete: detach_sr "${rf[@]}" coverage --pilot --resume
"${ag[@]}" status
ps -u "$(id -un)" -o pid,etime,pcpu,rss,comm
ls -lt "$out"/*.nohup
find "$out/preprocessing" -name commands.log -exec tail -n 8 {} \;
```

The companion RF1 ribbon diagnostic finished and all seven outputs verified. Inspect regions.tsv and geometry.png within the RF1 ribbon-proxy run directories; ignore hidden attempts. Static mask and acquisition footprint are proxies. Verify existing results with the RF1 lock idle:

```bash
detach_sr python -B "$rfroot/code/cifti/ribbon-proxy" \
  --config "$rfroot/code/cifti/example.json" --manifest "$out/inventory/rf1.tsv" \
  --vm "$aging/masks/VMPFC-mask-neurovault-resliced-bin.nii.gz" \
  --vs "$aging/masks/seed-vs.nii.gz" --pilot --resume
```

Check preprocessing/<selected>/before.json, commands.log, prep/*.html, audit-*.json, nuisance-*.json, cost.json, and preprocessing-checks/<selected>/complete.json. Inspect native T1, ribbon, registration, functional alignment and coverage BEFORE a second subject. Verify both acquired runs even for a one-run participant. Only retained runs can enter the design. Never overwrite partial reconstructions. If a reconstruction fails, inspect the private work and logs before authorizing any new attempt. A restart checks completed outputs; automatic in-place reconstruction recovery is disabled. Use observed elapsed time and peak storage from this first case to budget further runs. No extrapolation from synthetic fixtures.

```bash
# Already submitted. In a fresh pilot only, AFTER visual review and resource checks:
# detach_sr "${ag[@]}" preprocess --participant-index 2 --resources-reviewed --first-registration-reviewed --pilot --resume
# After successful validation of both:
detach_sr "${ag[@]}" coverage --pilot --resume
```

## Private vmPFC comparison

Sync both main branches by fast-forward before setup. Use the environment and variables above. These commands use separate diagnostic locks; they read only completed, sealed pilot runs. Index 1 is the two-retained-run case. Index 2 is the one-retained-run case: inspect both acquired runs, but only its retained run enters the comparison. Never infer inclusion from the presence of an image.

```bash
cd /ZPOOL/data/projects/sharedreward-aging
older=(python -B code/cifti/older-ribbon-proxy --config code/cifti/example.json)
review=(python -B code/cifti/review-pilot --config code/cifti/example.json)
# Preview, then process the first certified reconstruction (or verify it).
"${older[@]}" --participant-index 1
"${older[@]}" --participant-index 1 --pilot --resume
# Select 0 for RF1 only; 1 adds the completed first reconstruction.
"${review[@]}" --older-count 1 --pilot --resume
python -B code/cifti/review-tsnr --config code/cifti/example.json --older-count 1 --pilot --resume
# Both certified reconstructions are complete. Verify and skip their reports:
"${older[@]}" --participant-index 2 --pilot --resume
"${review[@]}" --older-count 2 --pilot --resume
python -B code/cifti/review-tsnr --config code/cifti/example.json --older-count 2 --pilot --resume
```

For a long step use detach_sr with the array and arguments, and verify completion before the next step. Inspect `$out/review/v2-older-2/{vmpfc.tsv,vmpfc.png,rf1-location.png,ds003745-location.png,native.tsv}`. Location panels illustrate the lowest mask-overlap run per dataset and its retained companion if present. Colored voxels are the warped vmPFC volume outside the static run mask. Overlap JSON is Dice on that native T1 grid, not the surface coverage denominator.

The pooled script calls the RF1 ribbon diagnostic, staging just the required geometry and warp in the private working directory so container visibility does not require a broader write mount. The 32k surface summary weights the ≥50% vmPFC parcel by each participant’s midthickness area. Mask = mean fractional BOLD brain-mask overlap before filling; signal = area with finite, positive-mean, temporally varying CIFTI data. Both are proxies. Static FOV does not reproduce framewise motion or distortion correction. Neither estimate establishes recoverable neural signal.

For older pilots with retained working files, native.tsv measures the same signal criterion on native vertices before and after metric dilation in the original workflow. Native area is a separate denominator: cortex mask intersected with ≥50% vmPFC membership, weighted by native midthickness area. Filled = fraction newly meeting that criterion; mask = fractional overlap on these vertices. Preserve the work files. No certification sidecars or exclusions are created.

The separate `review/signal-2/signal.tsv` splits vmPFC vertices by static mask fraction (<0.5 vs ≥0.5) as a diagnostic only. Report surface-area-weighted medians among finite, positive-mean, varying unsmoothed CIFTI series. Temporal SNR is time mean / sample SD before modeling. Compare within runs, not raw intensity units across acquisitions. Empty groups are blank. Do not transfer this split to exclusion lists. Use --older-count 2 after the second review to include its eligible run.

## Baseline smoothness review (no smoothing or model fitting)

After the corresponding review-pilot, use the same environment. Count 1 compares 7 RF1 runs with 2 runs from the first older reconstruction. Count 2 requires the verified second reconstruction and its retained run (10 runs total). Never mix a provisional and a complete report.

```bash
baseline=(python -B code/cifti/review-baseline --config code/cifti/example.json)
"${baseline[@]}" --older-count 1
"${baseline[@]}" --older-count 1 --pilot --resume
# Complete 10-run report:
"${baseline[@]}" --older-count 2 --pilot --resume
```

Private `$out/review/baseline-1/` (or `baseline-2/`): cortex.png, estimates.tsv and summary.tsv. The tool verifies original CIFTI and subject-specific midthickness checksums. Temporally demeaned neighboring correlations on native subject geometry in fsLR correspondence give Gaussian-equivalent FWHM (mm), not a smoothing kernel or a residual estimate. Volumetric neighbors stay within labels and axes. There is no pooled volume FWHM. Estimates using positive, varying, finite series (signal) must reproduce the saved diagnostics. For sensitivity, overlap50 additionally requires both endpoints to have ≥50% static mask overlap. vm_ gates restrict edges to the cortical vmPFC parcel. Surface and volume mask sources differ; these checks do not certify signal or impose exclusions. Fewer than 40 edges or invalid estimates are blank, 40–99 are flagged descriptively. Small parcels can be unstable even above that count. Participant summaries use the median of each person's available runs before taking the dataset median. These deliberately selected participants cannot determine a population difference or a smoothing target.

## Later, after measurement support is verified

Read rf1-sra-sharedreward/docs/cifti/README.md for required geometry and reviewed support sidecars. Neither signal-only maps nor the static ribbon proxy certify pre-fill support. Exact replay and inclusion policy remain pending. Use a fresh version for changed support. Do not launch a second reconstruction just because config changed; separately verified sources need manual matching. The isolated copies above solve container visibility for the diagnostic only, not for participant smoothing.

Run each line independently after inspecting the last successful completion; prefix a long command with detach_sr and wait for completion before its dependent stage. The --dataset rf1 flag permits a separate RF1-only full-trial pilot stage. Never combine the phase and full-trial estimates. Repeat L1, L2 and descriptive mean with --variant adaptive only after smoothing review.

```bash
"${rf[@]}" l1 --variant original --pilot --resume
"${rf[@]}" l2 --variant original --pilot --resume
"${ag[@]}" l1 --variant original --pilot --resume
"${ag[@]}" l2 --variant original --pilot --resume
"${ag[@]}" mean --variant original --pilot --resume
"${rf[@]}" smooth --pilot --resume
"${ag[@]}" smooth --pilot --resume
"${rf[@]}" l1 --variant adaptive --pilot --resume
"${rf[@]}" l2 --variant adaptive --pilot --resume
"${ag[@]}" l1 --variant adaptive --pilot --resume
"${ag[@]}" l2 --variant adaptive --pilot --resume
"${ag[@]}" mean --variant adaptive --pilot --resume
"${rf[@]}" validate
"${ag[@]}" validate
```

Stage validation verifies recorded artifacts, not absence of missing future stages. In engineering-v3 inspect {phase OR fulltrial}/UNIT/{coverage,design,smooth,L1-original,L1-adaptive}; L2/VARIANT and summary-DATASET are adjacent. The generic hidden-attempt count can also match MATLAB temporary files or active transactions: inspect paths. Keep neutral slots but ignore neutral-weighted contrasts. The descriptive pilot mean is unweighted on common positive-variance support, not a hypothesis test. David and Cooper decide expansion, support, smoothing, family, inference, thresholds, tails, multiplicity, exchangeability and variance groups. No cohort jobs queued.
