"""Read-only checks using portable Python; run from any working directory."""
from pathlib import Path
import ast
import runpy
import sys

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
if len(sys.argv) != 2 or sys.argv[1] not in ('audit', 'clean', 'freshness', 'syntax'):
    raise SystemExit('Usage: check.py audit|clean|freshness|syntax')
mode = sys.argv[1]
if mode == 'syntax':
    for folder in ('backend', 'tests'):
        for path in (BASE / folder).glob('*.py'):
            ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    print('Python syntax checks passed')
else:
    script = {'audit':'audit_dataset.py', 'clean':'clean_answers.py', 'freshness':'check_freshness.py'}[mode]
    sys.argv = [str(ROOT / script)] + ([str(ROOT / 'combined_dataset.csv')] if mode == 'audit' else [])
    runpy.run_path(str(ROOT / script), run_name='__main__')
