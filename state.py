"""Durable private data-branch worktree. Never force-push or reset existing state."""
from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path

ROOT=Path('.data')

def git(*args, cwd=None, check=True):
    p=subprocess.run(['git',*args],cwd=cwd,text=True,capture_output=True)
    if check and p.returncode:
        # Avoid echoing remote URLs or authentication details.
        raise RuntimeError('Git operation failed: '+args[0])
    return p


def prepare():
    if ROOT.exists():
        raise RuntimeError('Data worktree already exists; refusing to overwrite it')
    remote=git('ls-remote','--exit-code','--heads','origin','data',check=False)
    if remote.returncode==0:
        git('fetch','--depth=1','origin','refs/heads/data:refs/remotes/origin/data')
        git('worktree','add','--detach',str(ROOT),'refs/remotes/origin/data')
        if not (ROOT/'observations').exists():
            raise RuntimeError('Existing data branch lacks observations; refuse silent reset')
        if any(p.is_symlink() for p in ROOT.rglob('*')):
            raise RuntimeError('Data branch contains symlinks; refusing writes')
    elif remote.returncode==2:
        git('worktree','add','--detach',str(ROOT),'HEAD')
        git('checkout','--orphan','observatory-data-initial',cwd=ROOT)
        git('rm','-rf','--ignore-unmatch','.',cwd=ROOT)
        (ROOT/'observations').mkdir(parents=True)
    else:
        raise RuntimeError('Cannot determine whether data branch exists')


def save():
    if not (ROOT/'.git').is_file():
        raise RuntimeError('Data worktree missing')
    if not list((ROOT/'observations').glob('*/*.json.gz')):
        raise RuntimeError('No observation to persist')
    git('add','--','observations','protocols','reports','README.md',cwd=ROOT)
    for path in ('raw','calibration'):
        if (ROOT/path).exists():
            git('add','--',path,cwd=ROOT)
    if git('diff','--cached','--quiet',cwd=ROOT,check=False).returncode==0:
        print('No changed observation files')
        return
    git('-c','user.name=github-actions[bot]','-c','user.email=41898282+github-actions[bot]@users.noreply.github.com',
        'commit','-m','data: append observation '+os.getenv('GITHUB_RUN_ID','local'),cwd=ROOT)
    # Fast-forward only. A conflict fails visibly instead of losing another run's data.
    git('push','origin','HEAD:refs/heads/data',cwd=ROOT)
    print('Observation history and reports committed to data branch.')

if __name__=='__main__':
    if sys.argv[1:] not in (['prepare'],['save']):
        raise SystemExit('Usage: python state.py prepare|save')
    (prepare if sys.argv[1]=='prepare' else save)()
