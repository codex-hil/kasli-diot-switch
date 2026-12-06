#!/usr/bin/env python3
import csv,tempfile
from pathlib import Path
from check_panel_progress_enables import check
src=Path(__file__).resolve().parents[1]/'evidence/panel3-switch-progress-ib4-v1-2026-10-24/cdc-audit/enables.tsv'
original=list(csv.DictReader(src.open(),delimiter='\t'));fields=list(original[0])
for mode in ('positive','truth','input','source','missing'):
 with tempfile.TemporaryDirectory(prefix='kd07-enables-') as d:
  p=Path(d);(p/'cdc-audit').mkdir();rows=[dict(x) for x in original]
  if mode=='truth':rows[0]['INIT']="8'h80"
  elif mode=='input':rows[0]['inputs']=rows[0]['inputs'].replace('/req_reg/Q','/foreign/Q')
  elif mode=='source':rows[0]['startpoints']='foreign/C'
  elif mode=='missing':rows.pop()
  with (p/'cdc-audit/enables.tsv').open('w') as f:
   w=csv.DictWriter(f,fieldnames=fields,delimiter='\t');w.writeheader();w.writerows(rows)
  try:check(p);ok=True
  except (AssertionError,KeyError):ok=False
  assert ok==(mode=='positive'),mode
  print('PASS progress enable control',mode)
