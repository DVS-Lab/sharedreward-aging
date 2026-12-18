"""Mac to Linux2: preview by default; send only this named source allowlist."""

import argparse
import json
from pathlib import Path
import subprocess
import hashlib

AG = Path(__file__).resolve().parents[2]
RF = AG.parent / "rf1-sra-sharedreward"
FILES = {
    RF: "dense design diagnostics film fixture guards inspect_runs pilot stages",
    AG: "aging cohort inventory smoke transfer",
}

# No shell interpolation of paths, credentials or file contents.
REMOTE = r"""
import sys,subprocess,os,hashlib,json
from pathlib import Path
def require(ok,error):
    if not ok:sys.exit(error)
base=Path('/ZPOOL/data/projects')
os.umask(0o077)
plans=[]
for name in ['rf1-sra-sharedreward','sharedreward-aging']:
    r=base/name
    def git(*args):
        return subprocess.check_output(['git','--no-optional-locks','-C',str(r),*args],text=True).strip()
    require(r.resolve()==r and git('rev-parse','--show-toplevel')==str(r),'unexpected root')
    remote=git('remote','get-url','origin').removesuffix('.git')
    require(remote in ['https://github.com/DVS-Lab/'+name,'git@github.com:DVS-Lab/'+name],'wrong origin')
    require(str(base/'rf1-sra-linux2') in (r/'code/project_config.sh').read_text(),'check configuration')
    print(name,git('branch','--show-current'),git('rev-parse','HEAD'),git('status','--short'))
    require(git('check-ignore','derivatives/cifti-pilot/x/test'),'pilot not ignored')
    for p in ['code','tests','docs','derivatives']:
        q=r/p
        require(q.resolve()==q and not q.is_symlink(),'redirected parent')
        if p!='derivatives':
            require(not (q/'cifti').exists() and not (q/'cifti').is_symlink(),'cifti destination exists; stop')
    for p in [base/'AGENTS.md',r/'AGENTS.md',r/'code/AGENTS.md',r/'tests/AGENTS.md',r/'docs/AGENTS.md']:
        require(not p.exists(),f'read local instructions first: {p}')
    for path,h in data['references'][name].items():
        require(hashlib.sha256((r/path).read_bytes()).hexdigest()==h,f'local contract changed: {path}')
    for path,source in data['files'][name].items():
        f=r/path
        require(f.resolve()==f and f.parent in [r/'code/cifti',r/'tests/cifti',r/'docs/cifti'],'invalid path')
        plans.append((f,source))
if data['copy']:
    for f,source in plans:
        f.parent.mkdir(exist_ok=True)
        require(f.resolve()==f,'redirected target')
        with f.open('x') as out:
            out.write(source)
        require(f.read_text()==source,'transfer mismatch')
print(('copied' if data['copy'] else 'remote preflight'),len(plans),'files')
"""


def bundle():
    files = {}
    refs = {}
    for r, names in FILES.items():
        paths = ["code/cifti/" + p + ".py" for p in names.split()] + [
            "code/cifti/example.json",
            "docs/cifti/README.md",
            "tests/cifti/" + ("test_pilot.py" if r == RF else "test_aging.py"),
        ]
        files[r.name] = {p: (r / p).read_text() for p in paths}
        frozen = ["code/project_config.sh"]
        if r == RF:
            frozen += ["templates/L1_task-sharedreward_model-1_type-act.fsf"]
        else:
            frozen += [
                "code/render_pooled_fsf.py",
                "templates/FULLTRIAL_CONTRAST_CANDIDATE.tsv",
                "templates/L1_task-sharedreward_model-1_type-act_seed-0_HPC.fsf",
            ]
        refs[r.name] = {p: hashlib.sha256((r / p).read_bytes()).hexdigest() for p in frozen}
    return dict(files=files, references=refs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    g = parser.add_mutually_exclusive_group()
    g.add_argument("--check-host", action="store_true")
    g.add_argument("--copy", action="store_true")
    args = parser.parse_args()
    b = bundle()
    for n, files in b["files"].items():
        print(n, sorted(files), flush=True)
    if args.check_host or args.copy:
        b["copy"] = args.copy
        script = "import json\ndata=json.loads(" + repr(json.dumps(b)) + ")\n" + REMOTE
        subprocess.run(
            [
                "ssh",
                "-o",
                "StrictHostKeyChecking=yes",
                "tug87422@cla19787.tu.temple.edu",
                "python3 -B -",
            ],
            input=script,
            text=True,
            check=True,
        )


if __name__ == "__main__":
    main()
