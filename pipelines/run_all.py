# -*- coding: utf-8 -*-
"""Run the full pipeline in order. Steps 01-02 need the raw FAO and UN Comtrade downloads (see data/raw/README.md);
if they are absent, the processed tables shipped in data/inputs are used instead."""
import os, sys, glob, shutil, subprocess, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..'))
from seaweedopt.paths import RAW, INPUTS, RESULTS

RAW_NEEDED = {'01_macro_production.py': [os.path.join(RAW, 'fao_fishstat')],
              '02_macro_trade.py': [os.path.join(RAW, 'comtrade'), os.path.join(RAW, 'faostat')]}
SHIPPED = {'01_macro_production.py': ['macro_seaweed_production_long.csv'], '02_macro_trade.py': ['macro_comtrade_long.csv']}
only = sys.argv[1:]
for f in sorted(glob.glob(os.path.join(H, '[0-9][0-9]_*.py'))):
    n = os.path.basename(f)
    if only and not any(n.startswith(o) for o in only): continue
    if n in RAW_NEEDED and not all(os.path.isdir(d) for d in RAW_NEEDED[n]):
        for c in SHIPPED[n]: shutil.copy2(os.path.join(INPUTS, c), os.path.join(RESULTS, c))
        print(f'[skip] {n}: raw data not found, using shipped {", ".join(SHIPPED[n])}'); continue
    t = time.time(); print(f'[run ] {n}', flush=True)
    r = subprocess.run([sys.executable, f], capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'MPLBACKEND': 'Agg'})
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-3000:]); sys.exit(f'failed: {n}')
    print(f'       done in {time.time() - t:.0f} s')
