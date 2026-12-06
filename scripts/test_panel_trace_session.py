#!/usr/bin/env python3
import csv,json,tempfile
from pathlib import Path
from check_panel_trace_session import check
p=Path(__file__).resolve().parents[1]/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25'
positive=check(p);original=list(csv.DictReader((p/'trace-graph-v2/graph.tsv').open(),delimiter='\t'))
with tempfile.TemporaryDirectory() as d:
 q=Path(d);(q/'trace-graph-v2').mkdir();(q/'source_manifest.json').symlink_to(p/'source_manifest.json')
 for name,cell,pin,field,value in [('token_local_reset','guard/token_reg[0]','CLR','startpoints','local_queue_reset/C'),('dirty_no_local','guard/dirty_reg','PRE','startpoints','reset_request_reg_replica_1/C'),('release_bypass','link/dr_reg[1]','D','startpoints','')]:
  rows=[dict(r) for r in original]
  next(r for r in rows if r['cell']=='switch_system/trace_enabled.bank/'+cell and r['pin']==pin)[field]=value
  with (q/'trace-graph-v2/graph.tsv').open('w') as f:
   w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t');w.writeheader();w.writerows(rows)
  try:check(q)
  except AssertionError:pass
  else:raise AssertionError('Accepted '+name)
print(json.dumps(dict(positive=positive,negative_controls=3,status='PASS_SESSION_CONNECTIVITY_TESTS'),indent=2))
