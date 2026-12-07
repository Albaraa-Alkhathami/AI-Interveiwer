"""Export current proposed sources, not local runtime/model/cache or secrets.

This is a clean-checkout simulation, not a git clone or a claim of publication.
"""
from pathlib import Path
import os
import shutil
import subprocess
import uuid

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parent


def main():
    destination = BASE/'cache'/('fresh-checkout-'+uuid.uuid4().hex[:10])
    destination.mkdir()
    tracked = subprocess.check_output(['git','ls-files','-z'], cwd=ROOT).decode().split('\0')
    for name in filter(None, tracked):
        source = ROOT/name
        if source.name in ('.env','.key') or source.suffix in ('.key','.pem'):
            continue
        target = destination/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    for current, dirs, files in os.walk(BASE):
        dirs[:] = [d for d in dirs if d not in ('runtime','models','cache','reports','__pycache__','.git')]
        for name in files:
            if name=='.env' or name.endswith(('.key','.pem','.log')):
                continue
            source = Path(current)/name
            target = destination/'local_interviewer'/source.relative_to(BASE)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source,target)
    print(destination)


if __name__=='__main__':
    main()
