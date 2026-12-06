#!/usr/bin/env python3
"""Summarize current RX diagnostic logs without upgrading partial runs to PASS."""
import json
import re
from pathlib import Path
r=Path(__file__).resolve().parents[1]
cases={
 'all_banks_learning_11':('diagnostics-system-all-banks-11-learning.log','PASS switch_diagnostic_system_tb 11 physical ports + CPU'),
 'all_banks_flood_11':('diagnostics-system-all-banks-11-flood.log','PASS switch_diagnostic_system_tb 11 physical ports + CPU'),
 'flood_cpu_backpressure_11':('rxdiag-flood-11-overload.log','PASS flood_overload_tb 11 physical ports + CPU'),
 'learning_load_11':('rxdiag-learning-11-load.log','PASS switch_traffic_tb 11 physical ports + CPU'),
}
results={}
for name,(filename,token) in cases.items():
 p=r/'evidence'/filename
 text=p.read_text() if p.exists() else ''
 failed=bool(re.search(r'\((?:assertion|report) (?:failure|error)\)|simulation failed|Traceback',text))
 complete='All tests completed.' in text and token in text
 status='FAIL' if failed else ('PASS' if complete else 'INCOMPLETE_NOT_PASS')
 entry={'log':'evidence/'+filename,'status':status}
 if name.startswith('all_banks'):
  ports=sorted(set(map(int,re.findall(r'PASS actual switch diagnostic bank port=(\d+)',text))))
  entry['banks_checked']=ports
  if status=='PASS' and ports!=list(range(12)):entry['status']='FAIL_MISSING_BANKS'
 if name=='learning_load_11':
  rates=[tuple(map(int,m)) for m in re.findall(r'RATE port=(\d+) span=(\d+) target=(\d+)',text)]
  entry['completed_rate_checks']=[{'port':p,'span_cycles':s,'target_cycles':t} for p,s,t in rates]
  congestion=re.search(r'PASS congestion: received=(\d+) submitted=(\d+)',text)
  if congestion:
   got,sent=map(int,congestion.groups());entry['completed_congestion_phase']={'submitted':sent,'received':got,'dropped':sent-got}
  if status=='PASS' and (sorted(p for p,_,_ in rates)!=list(range(11)) or not congestion):entry['status']='FAIL_MISSING_LOAD_PHASE'
 results[name]=entry
out={'scope':'digital simulation only; current-source RXDIAG-v1; no hardware traffic or SoC claim',
 'all_complete_pass':all(v['status']=='PASS' for v in results.values()),'tests':results}
(r/'evidence/rxdiag-test-results.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
if any(v['status'].startswith('FAIL') for v in results.values()):raise SystemExit(1)
