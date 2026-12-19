# Linux2 retention review • 19 December 2026

**Read-only inventory, not a deletion list or authorization.** No files were
removed, moved, repacked or regenerated. No permissions, locks, models, job
state or receipts were changed. See the [nuisance decision](NUISANCE_DECISION.md).
Roots below are relative to `/ZPOOL/data/projects/`:

- **A** = `sharedreward-aging` (pooled analysis; audit revision `5741473`)
- **R** = `rf1-sra-sharedreward` (RF1 sibling; `845250f`)
- **U** = `rf1-sra-linux2` (shared upstream data; `1c60f1de` checkout)

ZPOOL reported **90% used, 5.73 TiB available**. Allocated sizes use
512-byte filesystem blocks, not a promise of reclaimed capacity. The scope
is Shared Reward and related RF1 TEDANA experiments, **not** a sweep of
other projects, home directories or lab users' scratch.

## What to consider first

| Priority | Narrow scope | Files | Allocated | Disposition |
|---|---|---:|---:|---|
| 1 | A nuisance pilots, intermediate `masked.nii.gz` only | 182 | 13.35 GiB | Lowest risk; retained normalized outputs verified |
| 2 | A / R SUSAN comparison images, inputs present and no newer | 747 | 60.98 GiB | Conditional on accepting the cost of regenerating images |
| Hold | R SUSAN comparisons with newer inputs and masks | 18 | 1.55 GiB | Establish historical input identity first |
| Hold | U cohort TEDANA PCA experiment | 1,123,131 | 10.61 TiB | Immutable repair dependency; see below |
| Hold | U earlier TEDANA sentinel and targeted benchmark | 47,352 | 453.45 GiB | Separate audit inputs; archive review |

**13.35 GiB** is the first review set. Including the conditional set would
bring that to **74.33 GiB**, not counting any TEDANA file. The
[aggregate inventory](LINUX2_RETENTION_SETS.tsv) records exact bytes and
metadata fingerprints. The two RF1 SUSAN sets use the **same directory
and suffix**; the table is not a list of filesystem commands.

### Pilot intermediates

Under A `derivatives/nuisance-pilot/`, only the immediate
`<unit>/masked.nii.gz` in `fd05-pairs-20261218-1946` (24) and
`vs-fd05-20261218-2315` (158) are candidates. The
[pilot](../code/pilot_fd05.py) and [expansion](../code/expand_vs.py) create
these before intensity normalization. All 182 retained `bold.nii.gz` files
matched their prepared SHA-256; the intermediate is not a required entry
in the prepared or fit receipts. All five sets of summary reports matched
their receipts. Keep plans, source masks, normalized images, designs, mean
images, seed series, fit products, diagnostics, logs and receipts.

The three pilot directories together occupy **124.27 GiB including** those
intermediates. They contain 96 + 96 + 492 fit receipts. The component pilot
`fd05-abc-20261218-2129` has **24 links into the pairs pilot**. The expanded
report reuses prior fits. Do not remove any of these directories wholesale.

### Independent smoothing test

Only `*_desc-susanKernelFWHM6_bold.nii.gz` under A and R
`derivatives/smoothing-validation/` is in scope. All **100 + 665** image
paths matched the [saved comparison](../logs/records/susan-vs-afni-6mm-full.tsv)
(2,295 measurements). All have sidecars identifying their output; 765
SUSAN QC files are present. Preserve the sidecars, runlists, QC, summary
tables and logs. Both inputs and masks exist. For **18 RF1 images** both
are newer than the image. This is a warning, not proof of changed voxel
data. Ten match the path, size and mtime in the [October mask review](../resources/age-mask-allowance-20261018.json);
eight do not appear there. That allowance is for existing FEAT outputs only,
not SUSAN regeneration. Older timestamps likewise do not prove byte identity.

The [comparison audit](../code/audit_susan_comparison.py) needs the actual
images; after any removal, the historical paths would be unavailable until
the images were restored or regenerated. Confirm whether exact replay is
required. Retain the baseline and AFNI `smoothToFWHM6` production images
in `harmonized/` in **both** projects.

## Old TEDANA experiment: archive review, not disposable scratch

U `derivatives/tedana-audit/cohort-pca-v1/` is the multi-task FastICA
benchmark, **not** production TEDANA and not the FD05 pilots. The
[cohort record](https://github.com/DVS-Lab/rf1-sra-linux2/blob/main/docs/tedana-cohort-pca.md)
covers 2,781 acquisitions × AIC/KIC/MDL = **8,343** method/run combinations.
The original validation recorded zero failures. The
[November space audit](https://github.com/DVS-Lab/rf1-sra-linux2/blob/main/logs/records/20261115-074111_rf1-storage-audit-20261115-074111.md)
reported 10,869.21 GiB allocated. The live scan also found 10,869.21 GiB
(11,670,721,124,864 allocated bytes in regular files, excluding directory
overhead). File counts and total logical bytes match the installation
record; no per-file timestamp or full image equality is implied.

| Within the frozen tree | Live files | Allocated |
|---|---:|---:|
| Benchmark per-echo accepted, rejected and denoised series | 99,960 | 5.95 TiB |
| Benchmark combined, denoised, whitened and accepted/rejected combined series | 41,676 | 2.42 TiB |
| Earlier failed attempts (all types) | 5,727 | 65.81 GiB |

These are subsets, **not** additional capacity. The two benchmark rows alone
are 8.37 TiB of possible cold-storage material. They are not proven duplicates.
Similar optcom voxel values are not a byte-identity or header check.

**Why the hold:** U `work/reviewed-install-archive-v1/installation.json`
records 1,123,131 file paths, sizes and nanosecond mtimes in
`plan.cohort_tree`, including 1,117,396 benchmark entries, the failed
attempts and eight root files. The [repair guard](https://github.com/DVS-Lab/rf1-sra-linux2/blob/1c60f1de82e2c6a4df403b50f79e3fb1e4098c4b/code/install_reviewed_repairs.py#L388)
requires equality of the whole tree. Removing even the failed attempts, or
adding an inventory inside that tree, would violate the check. Protect the
original repair receipts and 11 historical input lineage entries as well.

The read-only recheck validated the frozen manifest against the original
validation and paired all 2,781 rows across methods using
`code/report_tedana_cohort_eras.py`. All 22 aggregate table lines matched the
[November era report](https://github.com/DVS-Lab/rf1-sra-linux2/blob/main/logs/records/20261120-102748_tedana-era-results-20261120-102748.md).
This is **not** a fresh validation of every NIfTI. The
`historical-cohort/` subdirectory of the repair archive has matching copies
of the manifest and validation, plus lineage, but not the component summary
or benchmark images. It is **not** a verified full backup.

Before considering removal, follow the [upstream retention requirements](https://github.com/DVS-Lab/rf1-sra-linux2/blob/main/docs/storage-audit.md):
check cross-task consumers with their owners, preserve historical inputs,
per-fit provenance, mixing matrices, metrics, decision records and downstream
comparisons. Obtain approval for a separate, private, off-pool archive;
verify content hashes **and** restore paths/mtimes, replay the compact report
from that copy, and agree on an archive-aware verification plan that preserves
the original receipts and safeguards. A same-pool move would not reclaim space.
Do not run the historical benchmark checker against a changed live roster.

The separate U `derivatives/tedana-audit/benchmark/` holds earlier sentinel
and targeted comparisons. Review independently: upstream audit scripts
consume these files. Keep its status, configuration, logs, component and
design tables as well. The similarly named U `work/wave2-tedana-*` scratch
directories together account for under 2 MiB; they are not the large experiment.

## Keep, including similarly named paths

For scale, A `derivatives/` totals 452.60 GiB including its pilot and
validation sets. Its production and handoff trees include `fsl/` (246.67 GiB),
`fmriprep/` (29.93 GiB), `cifti-pilot/` (23.49 GiB) and `harmonized/` (20.69 GiB).
These sizes are context, not cleanup estimates.

- U `derivatives/tedana/` (~420 GiB) and `derivatives/fsl/confounds_tedana/`
  (~0.35 GiB) are production, not the benchmark. The retained L1 table
  references the production matrices for 581 RF1 runs. Keep production
  fMRIPrep, source echoes, masks, event and confound files, repair inputs,
  manifests and original QC, including historical versions.
- Keep U `derivatives/smoothness-evaluation-6mm-v1/`,
  `wave2-no-tedana-afni6-v1/`, `afni6-v1/`, `afni6-stats-v1/` and R
  `derivatives/fsl-no-tedana-afni6-v1/`. The December RF1 activation
  analyses are a separate workflow, not rejected pilot fits.
- Preserve A and R volumetric, CIFTI, source, group, ROI and behavioral
  analyses, including A `derivatives/volumetric-replay/` (1,737 links),
  `derivatives/analysis_refresh_archive/`, `derivatives/fsl/replaced-models/` and existing handoff
  records. Some legacy derivatives are Git-tracked. Never treat a whole
  `derivatives/`, `work/` or unnamed pilot tree as disposable.
- Low value: A `derivatives/fsl-smoothing-test.feat/` (~44 MiB; retain
  the reference design and logs), `derivatives/inspection-exports/`
  (~36 MiB; verify another copy first). No meaningful regular-file space
  was identified in the A or R project `work/` trees.

## Checks and limits

No direct references to the comparison trees were found in the retained
L1/L2 tables, Cooper result index or RF1 phase-resolved L1 table inspected.
The symlink scan targeted `derivatives`, `work`, `resources`, `masks`,
`templates` and `code` where present under A and R. In A, only the 24
internal normalized BOLD links among 38,183 links resolved into the reviewed
trees. **R link review pending:** the read-only scan was still traversing
the RF1 FEAT tree at publication. Confirm its results before any cleanup.
This is not a search of every external consumer or path in arbitrary scripts.
The pilot and SUSAN files listed in the inventory are untracked, standalone
regular files. Process visibility was incomplete across accounts; no
snapshot of open files can certify future inactivity. Before any action
recheck live jobs, readers, locks, tracked paths, historical sources, hard
links, symlinks and backups with the lab, then obtain approval for exact
targets. Do not follow links, change groups or permissions, remove locks
or modify saved receipts. Keep per-file inventories on authorized storage.

### Read-only recheck of the five review sets

From Linux2 after this documentation is available in A, use the shared
Python 3.11 environment and the inherited umask. This compares a SHA-256 of
sorted absolute paths, sizes and nanosecond mtimes, **not** a content hash
or permission to remove files. It does not rescan TEDANA or revalidate the
scientific outputs.

```bash
python -B - <<'PY'
from collections import defaultdict
import csv, hashlib, os, stat
from pathlib import Path

root = Path("/ZPOOL/data/projects")
a = root / "sharedreward-aging"
def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))

sets = defaultdict(list)
def regular(path):
    if path != path.resolve(strict=True):
        raise ValueError("unexpected link; stop")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("not a standalone regular file; stop")
    return info

for label in ("fd05-pairs-20261218-1946", "vs-fd05-20261218-2315"):
    folder = a / "derivatives/nuisance-pilot" / label
    sets[label].extend(folder.glob("*/masked.nii.gz"))

for row in rows(a / "logs/records/susan-vs-afni-6mm-full.tsv"):
    if row["method"] != "fsl_susan_kernel":
        continue
    path = Path(row["image"])
    project = {"ds003745": a, "rf1": root / "rf1-sra-sharedreward"}[row["dataset"]]
    if not path.is_relative_to(project / "derivatives/smoothing-validation") or not path.name.endswith("_desc-susanKernelFWHM6_bold.nii.gz"):
        raise ValueError("unexpected SUSAN path; stop")
    stamp = regular(path).st_mtime_ns
    meta, = rows(Path(str(path).removesuffix(".nii.gz") + "_susan.tsv"))
    if meta["output"] != str(path):
        raise ValueError("sidecar mismatch; stop")
    sources = [Path(meta[k]) for k in ("input", "mask")]
    if not all(s.is_file() for s in sources):
        raise ValueError("missing source; stop")
    flag = "newer" if max(s.stat().st_mtime_ns for s in sources) > stamp else "present"
    sets[row["dataset"] + "-" + flag].append(path)

record = rows(a / "docs/LINUX2_RETENTION_SETS.tsv")
if set(sets) != {r["set"] for r in record}:
    raise ValueError("set membership changed; stop")
for r in record:
    files = sets[r["set"]]
    digest, size = hashlib.sha256(), 0
    for path in sorted(files, key=str):
        s = regular(path)
        digest.update(f"{path}\t{s.st_size}\t{s.st_mtime_ns}\n".encode())
        size += s.st_blocks * 512
    if (len(files) != len(set(files)) or len(files) != int(r["regular_files"])
            or size != int(r["allocated_bytes"]) or digest.hexdigest() != r["path_size_mtime_sha256"]):
        raise ValueError(r["set"] + " changed; stop")
    print(r["set"], len(files), size, r["status"])
PY
```
