"""Rebuild the generated tables and figures of the paper and its supplement in a new folder.

    python rebuild.py <repository root> <new output folder>
"""
from pathlib import Path
import argparse
import subprocess
import sys
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('repo', type=Path, help='Root of the public ids-drift-localization checkout')
parser.add_argument('output', type=Path, help='New output directory')
a = parser.parse_args()
folder = Path(__file__).resolve().parent
code = a.repo.resolve() / 'update_code'
r = code / 'results'
dest = a.output.resolve()
dest.mkdir(parents=True, exist_ok=False)
tables = dest / 'tables'
def run(script, *args):
    subprocess.run([sys.executable, str(folder / (script + '.py')), *map(str,args)], check=True)
run('make_tables',r/'34',tables)
run('make_tables_followups',r/'56'/'20261229T233941Z_b346580b'/'56_ledger.csv',tables)
run('make_tables_xn15',r/'57'/'57_tests.csv',code,tables)
run('make_tables_fr9',r/'58'/'58_raw.csv',tables)
run('make_figures',r,dest/'figs')
print('Tables and figures written to',dest)
