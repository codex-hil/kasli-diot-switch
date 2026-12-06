#!/usr/bin/env python3
import csv,json,tempfile
from pathlib import Path
from check_panel_trace_resets import check
p=Path(__file__).resolve().parents[1]/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25'
positive=check(p)
original=list(csv.DictReader((p/'reset_inventory.tsv').open(),delimiter='\t'))
with tempfile.TemporaryDirectory() as d:
 q=Path(d);(q/'reports').mkdir();(q/'trace-graph-v2').symlink_to(p/'trace-graph-v2')
 for name in ('source_manifest.json','artifact_verification.json'):(q/name).symlink_to(p/name)
 for mode in ('replica','sync_stage','monitor_reset','missing_endpoint'):
  rows=[dict(r) for r in original];raw=json.loads((p/'reports/cdc_review.json').read_text())
  if mode=='missing_endpoint':
   raw['paths'].pop(next(i for i,r in enumerate(raw['paths']) if r['review']=='UNREVIEWED' and r['id']!='CDC-15'))
  else:
   cell,pin,field={'replica':('reset_request_reg_replica_1','D','drivers'),'sync_stage':('switch_system/g[0].u/tx_reset_sync/release_pipe_reg[1]','D','startpoints'),'monitor_reset':('switch_system/g[0].u/progress.monitor/total_reg[0][0]','R','startpoints')}[mode]
   next(r for r in rows if r['cell']==cell and r['pin']==pin)[field]='CORRUPTED'
  with (q/'reset_inventory.tsv').open('w') as f:
   w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t');w.writeheader();w.writerows(rows)
  (q/'reports/cdc_review.json').write_text(json.dumps(raw))
  try:check(q)
  except AssertionError:pass
  else:raise AssertionError('Accepted '+mode)
print(json.dumps(dict(positive=positive,negative_controls=4,status='PASS_RESET_SUBSET_TESTS'),indent=2))
