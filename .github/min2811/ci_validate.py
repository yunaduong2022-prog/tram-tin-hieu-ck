"""Validate the actual PR merge candidate against its current base, not a stale snapshot."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
import patch2811 as p

HERE = Path(__file__).resolve().parent

def main(repo):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])
    parents = git('rev-list', '--parents', '-n', '1', 'HEAD').decode().split()
    if len(parents) != 3:
        raise RuntimeError('Expected GitHub pull request merge commit, not branch HEAD')
    base = parents[1]
    with tempfile.TemporaryDirectory(prefix='min2811-ci-') as td:
        root = Path(td)
        before = root / 'base'; before.mkdir()
        stage = root / 'stage'; stage.mkdir()
        for f in p.MODIFIED + (p.OLD_HM,):
            (before / f).write_bytes(git('show', f'{base}:{f}'))
        for f in p.NEW:
            if subprocess.run(['git','-C',str(repo),'cat-file','-e',f'{base}:{f}'],capture_output=True).returncode == 0:
                raise RuntimeError(f'Base already contains {f}')
        for f in ('patch2811.py','anchors.json','min_memory_ui2811.py','test_2811.py','verify_data.py'):
            shutil.copyfile(HERE/f, stage/f)
        p.stage(before, stage)
        for f in (stage/'changed.txt').read_text().splitlines():
            if p.norm((stage/'after'/f).read_bytes()) != p.norm((repo/f).read_bytes()):
                raise RuntimeError(f'Merge candidate does not match expected patch: {f}')
        if p.norm((before/p.OLD_HM).read_bytes()) != p.norm((repo/p.OLD_HM).read_bytes()):
            raise RuntimeError('Old heatmap unexpectedly modified')
        subprocess.run([sys.executable,'-m','unittest','-v','test_2811'],cwd=stage,check=True)
        subprocess.run([sys.executable,str(stage/'verify_data.py'),str(repo),'24'],cwd=stage,check=True)
        print('PASS: merged source, structural tests and real EOD equivalence',flush=True)

if __name__=='__main__':
    main(Path.cwd().resolve())
