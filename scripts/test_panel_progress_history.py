#!/usr/bin/env python3
import csv,tempfile
from pathlib import Path
from check_panel_progress_history import check
src=Path(__file__).resolve().parents[1]/'evidence/panel3-switch-progress-ib4-v1-2026-10-24/cdc-audit'
original=list(csv.DictReader((src/'history.tsv').open(),delimiter='\t'));fields=list(original[0])
for mode in ('positive','history_source','clock','conditional','lsb','missing'):
 with tempfile.TemporaryDirectory(prefix='kd07-history-') as d:
  p=Path(d);(p/'cdc-audit').mkdir();(p/'cdc-audit/cells.tsv').symlink_to(src/'cells.tsv');rows=[dict(x) for x in original]
  if mode=='history_source':next(r for r in rows if '/total_reg' in r['object'])['reset_startpoints']='reset_request_reg/C'
  elif mode=='clock':rows[0]['clock']='foreign'
  elif mode=='conditional':next(r for r in rows if r['object'].endswith('run_length_reg[1]'))['reset_startpoints']='foreign/C'
  elif mode=='lsb':next(r for r in rows if r['object'].endswith('run_length_reg[0]'))['reset_driver']='VCC/P'
  elif mode=='missing':rows.pop()
  with (p/'cdc-audit/history.tsv').open('w') as f:
   w=csv.DictWriter(f,fieldnames=fields,delimiter='\t');w.writeheader();w.writerows(rows)
  try:check(p);ok=True
  except (AssertionError,KeyError):ok=False
  assert ok==(mode=='positive'),mode
  print('PASS history reset control',mode)
