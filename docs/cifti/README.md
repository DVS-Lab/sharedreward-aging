# Shared Reward CIFTI activation • bounded engineering handoff

## Linux2 • engineering-v3 • 2026-12-17

Both Linux2 main trees were clean before transfer: RF1 9a9ce1e414fc5d39ddfd74d9f1ada086c68c27e4, aging edda83a3597e8d1f168abf11ba000fe55318939c. Only code/cifti, tests/cifti, docs/cifti and ignored derivatives/cifti-pilot. No new FEAT-named directories. Production searches are scoped to FSL, fMRIPrep or harmonized trees. Never commit the derivatives or private run logs. No automatic push.

**Observed, not a scientific release.** 12 unit tests passed. 668 RF1 series have one 91,282-location spatial axis fingerprint; 638 header passes, 28 runs with two candidate surface sets (27 retained), 2 reviewed-correction runs whose CIFTIs postdate the correction by timestamp but require source confirmation before expansion. No such flags among the seven selected runs. No prior dense series found for 100 older runs. Exact design.mat and design.con parity (max absolute difference 0) for seven phase and ten pooled designs; this does not prove signal or residual parity.

Both synthetic Linux2 FILM tests recovered the planted +700 (median 701.91 phase and 702.05 pooled); fixed effects and one-run passthrough passed. Surface FILM needed an induced valid-only mesh, not zero padding. Workbench 2.0.1 masked-hole maximum change 0. Independent sign-flip reference passed. PALM alpha119 **blocked**: configured MATLAB R2025a license expired (error 10), no working Octave found. MATLAB also needs a short private TMPDIR for its IPC socket. Do not count the reference as a PALM run.

**First reconstruction submitted, not certified.** Check the private logs below before any action. Single T1w, fresh isolated FreeSurfer, fMRIPrep 25.2.5, 91k, 8 processes, 2 OMP threads, 32,000 MB. Scoped preflight plus --skip-bids-validation follows the existing selective DataLad workflow (unrelated annex images are absent). Read-only BIDS and license; private TemplateFlow copy. The version warning concerns BOLD/anatomical alignment reporting with precomputed FreeSurfer; check registrations directly. The separate fsLR-without-density warning is from optional surface output, not the dedicated CIFTI workflow. Require both actual dtseries and geometry checks. No second participant queued. No participant FILM, participant adaptive smoothing, PPI or production group inference authorized by these checks.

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
umask 077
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
  log=$(mktemp "$out/job-XXXXXXXX.nohup") || return 1
  nohup setsid -f -w "$@" >"$log" 2>&1 </dev/null &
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

The companion RF1 ribbon diagnostic is independent of the pooled reconstruction. Its first preview produced viable anatomy overlays; an initial caption failure was fixed and the seven-run pass started detached. After completion, check all seven regions.tsv and geometry.png files under the RF1 pilot's ribbon-proxy directory, ignoring hidden attempts. This is a static mask proxy, not full acquisition support. Rerun only when the RF1 lock is idle:

```bash
detach_sr python -B "$rfroot/code/cifti/ribbon-proxy" \
  --config "$rfroot/code/cifti/example.json" --manifest "$out/inventory/rf1.tsv" \
  --vm "$aging/masks/VMPFC-mask-neurovault-resliced-bin.nii.gz" \
  --vs "$aging/masks/seed-vs.nii.gz" --pilot --resume
```

Check preprocessing/<selected>/before.json, commands.log, prep/*.html, audit-*.json, nuisance-*.json, cost.json, and preprocessing-checks/<selected>/complete.json. Inspect native T1, ribbon, registration, functional alignment and coverage BEFORE a second subject. Verify both acquired runs even for a one-run participant. Only retained runs can enter the design. Never overwrite partial reconstructions. If a reconstruction fails, inspect the private work and logs before authorizing any new attempt. A restart checks completed outputs; automatic in-place reconstruction recovery is disabled. Use observed elapsed time and peak storage from this first case to budget further runs. No extrapolation from synthetic fixtures.

```bash
# After first review only:
detach_sr "${ag[@]}" preprocess --participant-index 2 --resources-reviewed --first-registration-reviewed --pilot --resume
# After successful validation of both:
detach_sr "${ag[@]}" coverage --pilot --resume
```

## Later, after measurement support is verified

Read rf1-sra-sharedreward/docs/cifti/README.md for required geometry and reviewed support sidecars. Neither signal-only maps nor the RF1 static ribbon proxy certify pre-fill support. Exact replay, inclusion policy and older-dataset anatomy QC remain pending. Use a fresh version for changed support. Do not launch a second reconstruction just because config changed; separately verified sources need manual matching and the older-dataset Workbench mount must be checked first.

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
