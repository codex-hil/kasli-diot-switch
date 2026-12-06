#!/usr/bin/env python3
"""Offline measured-report gate. Never programs or declares product acceptance."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from check_resources import check
r=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);a=p.parse_args();d=a.directory.resolve()
m=json.loads((d/'source_manifest.json').read_text())
assert m['physical_ports']==3 and m['cpu_enabled'] is False
result={'status':'PENDING_REPORTS','product_signoff':False,'source_digest':m['source_digest'],'problems':[]}
required=['synth_utilization.rpt','route_utilization.rpt','bus_skew.rpt','cdc_details.rpt','route_timing.rpt','methodology.rpt','ignored_exceptions.rpt','route_drc.rpt']
result['missing_reports']=[f for f in required if not (d/f).is_file()]
for name,wanted in m['files'].items():
 f=d/'source_snapshot'/name
 if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=wanted:result['problems'].append('Frozen source mismatch: '+name)
def save(code):
 (d/'offline_qualification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));raise SystemExit(code)
if result['problems']:result['status']='FAIL_SOURCE_HASHES';save(1)
if result['missing_reports']:save(2)
def run(script,*args,allow_failure=False):
 cmd=[sys.executable,str(r/'scripts'/script),*map(str,args)]
 t=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (d/(script.removesuffix('.py')+'.log')).write_text(t.stdout)
 if t.returncode and not allow_failure:result['problems'].append(script+' failed')
 return t.returncode
result['resources']=[check(d/name) for name in required[:2]]
if not all(x['resource_limits_met'] for x in result['resources']):result['problems'].append('Resource budget failed')
if (d/'reset_replica_proof.json').exists():run('review_panel_reset_replicas.py',d)
run('classify_cdc.py',d/'cdc_details.rpt',allow_failure=True)
if not (d/'cdc_review.json').exists():result['problems'].append('Missing CDC ledger')
else:
 ledger=json.loads((d/'cdc_review.json').read_text())
 if any(x['review']=='UNREVIEWED' for x in ledger['paths']):
  reviewer=('review_panel_firstfault_ib4_cdc.py' if m.get('ingress_kbytes',2)==4 else 'review_panel_firstfault_cdc.py') if m.get('uart_version')==4 else 'review_panel_switch_cdc.py'
  run(reviewer,d)
 ledger=json.loads((d/'cdc_review.json').read_text())
 if not ledger['paths'] or any(x['review']=='UNREVIEWED' for x in ledger['paths']):result['problems'].append('Unreviewed CDC paths')
run('check_cdc_physical.py',d)
# Check Vivado's rule/severity/count summary, including explicitly empty reports.
drc=(d/'route_drc.rpt').read_text()
import re
summary=drc.split('1. REPORT SUMMARY')[-1].split('2. REPORT DETAILS')[0]
found=re.search(r'Checks found:\s*(\d+)',summary)
rows=re.findall(r'^\|\s*([A-Z][A-Z0-9_-]*-\d+)\s*\|\s*(Error|Critical Warning|Warning|Advisory)\s*\|[^\n]*?\|\s*(\d+)\s*\|',summary,re.M)
if found is None or sum(int(x[2]) for x in rows)!=int(found[1]):result['problems'].append('Missing/incomplete DRC summary')
if any(x[1] in ('Error','Critical Warning') for x in rows):result['problems'].append('Blocking DRC violations')
result['drc_summary']=rows
result['status']='FAIL' if result['problems'] else 'PASS_OFFLINE_REPORTS_ONLY'
save(bool(result['problems']))
