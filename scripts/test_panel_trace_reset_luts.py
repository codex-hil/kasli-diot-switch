#!/usr/bin/env python3
import csv,json,tempfile
from pathlib import Path
from check_panel_trace_reset_luts import check
p=Path(__file__).resolve().parents[1]/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25'
positive=check(p)
original={name:list(csv.DictReader((p/'methodology-inventory'/name).open(),delimiter='\t')) for name in ('luts.tsv','sinks.tsv')}
with tempfile.TemporaryDirectory() as d:
 q=Path(d);(q/'methodology-inventory').mkdir()
 for mode in ('wrong_truth','missing_sink','wrong_reset_source'):
  tables={name:[dict(r) for r in rows] for name,rows in original.items()}
  if mode=='wrong_truth':
   for r in tables['luts.tsv']:
    if r['cell']=='switch_system/admin/release_pipe[4]_i_1':r['INIT']="4'h0"
  elif mode=='missing_sink':tables['sinks.tsv'].pop()
  else:next(r for r in tables['sinks.tsv'] if r['sink'].endswith('/PRE'))['startpoints']='unexpected/C'
  for name,rows in tables.items():
   with (q/'methodology-inventory'/name).open('w') as f:
    w=csv.DictWriter(f,fieldnames=original[name][0].keys(),delimiter='\t');w.writeheader();w.writerows(rows)
  try:check(q)
  except AssertionError:pass
  else:raise AssertionError('Accepted '+mode)
print(json.dumps(dict(positive=positive,negative_controls=3,status='PASS_RESET_LUT_TESTS'),indent=2))
