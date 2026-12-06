#!/usr/bin/env python3
"""Review internal full11+CPU benchmark; never approves board programming."""
import argparse,hashlib,json,re,subprocess,sys
from pathlib import Path
from check_resources import check

def pulse_width(text):
 match=re.search(r'WNS\(ns\).*?\n\s*-+[^\n]*\n\s*([^\n]+)',text,re.S)
 if not match:raise ValueError('Missing design timing summary')
 values=match[1].split()
 if len(values)!=12:raise ValueError('Incomplete setup/hold/pulse-width summary')
 wpws,tpws=float(values[8]),float(values[9]);failed,total=int(values[10]),int(values[11])
 return dict(WPWS_ns=wpws,TPWS_ns=tpws,failing_endpoints=failed,total_endpoints=total,passed=wpws>=0 and tpws==0 and failed==0 and total>0)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);a=p.parse_args();d=a.directory.resolve()
 m=json.loads((d/'source_manifest.json').read_text());assert m['physical_ports']==11 and m['cpu_ports']==1 and m['cpu_enabled'] is True
 result=dict(status='PENDING_REPORTS',product_signoff=False,board_programming_allowed=False,source_digest=m['source_digest'],problems=[])
 required=['synth_utilization.rpt','route_utilization.rpt','route_timing.rpt','route_drc.rpt','cdc_details.rpt','bus_skew.rpt','methodology.rpt','ignored_exceptions.rpt','route_status.rpt','route.log','build.OK','build.exit']
 missing=[name for name in required if not (d/name).is_file()];result['missing_reports']=missing
 for name,digest in m['files'].items():
  f=d/'source_snapshot'/name
  if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=digest:result['problems'].append('Source mismatch: '+name)
 if missing or result['problems']:
  (d/'internal_qualification.json').write_text(json.dumps(result,indent=2)+'\n');return 2
 if (d/'build.OK').read_text().strip()!='COMPLETE' or (d/'build.exit').read_text().strip()!='0':result['problems'].append('Build not completed')
 result['resources']=[check(d/name) for name in required[:2]]
 if not all(x['resource_limits_met'] for x in result['resources']):result['problems'].append('Resource budget failed')
 root=Path(__file__).resolve().parents[1]
 for name in ('classify_cdc.py','check_cdc_physical.py'):
  arg=d/'cdc_details.rpt' if name=='classify_cdc.py' else d
  proc=subprocess.run([sys.executable,str(root/'scripts'/name),str(arg)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  (d/(name.removesuffix('.py')+'.log')).write_text(proc.stdout)
  code=proc.returncode
  if name=='classify_cdc.py' and code and (d/'reset_fanout.tsv').exists():
   review=subprocess.run([sys.executable,str(root/'scripts/review_full11_reset_fanout.py'),str(d)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   (d/'review_full11_reset_fanout.log').write_text(review.stdout);code=review.returncode
  if code:result['problems'].append(name+' failed')
 result['pulse_width']=pulse_width((d/'route_timing.rpt').read_text())
 if not result['pulse_width']['passed']:result['problems'].append('Pulse width failed')
 timing=(d/'route_timing.rpt').read_text()
 result['boundary_missing_delays']={name:int(re.search('checking '+name+r' \((\d+)\)',timing)[1]) for name in ('no_input_delay','no_output_delay')}
 route_status=(d/'route_status.rpt').read_text()
 match=re.search(r'# of nets with routing errors[.\s:]+(\d+)',route_status,re.I)
 result['routing_error_nets']=int(match[1]) if match else None
 if result['routing_error_nets']!=0:result['problems'].append('Routing errors or missing route status count')
 log=(d/'route.log').read_text()
 for marker in ('PASS SYSTEM GLOBAL CLOCK BUFFER:','PASS RAW SYSTEM CLOCK FANOUT:'):
  if not re.search('^'+marker,log,re.M):result['problems'].append('Missing routed wiring audit: '+marker)
 drc=(d/'route_drc.rpt').read_text().split('1. REPORT SUMMARY')[-1].split('2. REPORT DETAILS')[0]
 found=re.search(r'Checks found:\s*(\d+)',drc)
 rows=re.findall(r'^\|\s*([A-Z][A-Z0-9_-]*-\d+)\s*\|\s*(Error|Critical Warning|Warning|Advisory)\s*\|[^\n]*?\|\s*(\d+)\s*\|',drc,re.M)
 if found is None or sum(int(x[2]) for x in rows)!=int(found[1]):result['problems'].append('Missing/incomplete DRC summary')
 result['raw_drc_summary']=rows
 result['retained_boundary_critical_rules']=[r for r,s,n in rows if s=='Critical Warning' and r in ('NSTD-1','UCIO-1')]
 if any(s=='Error' or (s=='Critical Warning' and r not in ('NSTD-1','UCIO-1')) for r,s,n in rows):result['problems'].append('Unexpected blocking DRC')
 result['status']='FAIL_INTERNAL_BENCHMARK' if result['problems'] else 'PASS_INTERNAL_BENCHMARK_NOT_BOARD_SIGNOFF'
 (d/'internal_qualification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));return bool(result['problems'])
if __name__=='__main__':raise SystemExit(main())
