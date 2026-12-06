#!/usr/bin/env python3
"""KD09 routed bounds; does not approve reset/status CDC endpoints or hardware."""
import json,re,sys
from pathlib import Path
d=Path(sys.argv[1]);manifest=json.loads((d/'source_manifest.json').read_text())
assert manifest['physical_ports']==3 and manifest['datapath_bytes']==8
assert manifest['rx_spacing_banks']==3 and manifest['uart_packet_bytes']==1371
assert manifest['uart_version']==9 and manifest['cpu_enabled'] is False
problems=[]
# There is a table-of-contents occurrence as well as the actual section title.
summary=(d/'bus_skew.rpt').read_text().split('1. Bus Skew Report Summary')[-1].split('2. Bus Skew Report Per Constraint')[0]
values=[tuple(map(float,m.groups())) for m in re.finditer(r'^\s+(?:Fast|Slow)\s+([\d.]+)\s+([\d.]+)\s+([-\d.]+)\s*$',summary,re.M)]
active_cpu_ports=manifest['logical_cpu_ports'] if manifest.get('cpu_enabled',True) else 0
expected=14 # exact candidate:12 asynchronous physical +2 same-clock idle CPU TX groups
if len(values)!=expected:problems.append(f'Expected {expected} Gray skew summaries, got {len(values)}')
if any(req!=4 or actual>req or slack<0 for req,actual,slack in values):problems.append('Failed/incorrect Gray skew bound')
ignored=[]
for line in (d/'ignored_exceptions.rpt').read_text().splitlines():
 if re.match(r'^\s*\d+\s',line):
  if not line.rstrip().endswith('Non-existent path'):ignored.append(line.strip())
if ignored:problems.append('Ignored live/overridden exception: '+str(len(ignored)))
s=(d/'route_timing.rpt').read_text();m=re.search(r'WNS\(ns\).*?\n\s*-+.*?\n\s*([-\d.]+)\s+([-\d.]+)\s+(\d+)\s+(\d+)\s+([-\d.]+)\s+([-\d.]+)',s,re.S)
if not m:raise SystemExit('Missing timing summary')
wns,tns,nfail,total,whs,ths=map(float,m.groups())
if min(wns,whs)<0 or tns!=0 or ths!=0 or nfail!=0:problems.append('Internal setup/hold failed')
checks={}
for name in ['no_clock','unconstrained_internal_endpoints']:
 m=re.search(r'checking '+name+r' \((\d+)\)',s);checks[name]=int(m[1]) if m else None
 if checks[name]!=0:problems.append(name+' not zero')
# Review remaining placement/skew methodology findings by exact structure.
method=(d/'methodology.rpt').read_text()
placement=re.findall(r'PDRC-190#\d+ Warning\n(.*?)(?=\n\n)',method,re.S)
for item in placement:
 m=re.search(r'The FDPE cell (\S+)/release_pipe_reg\[7\].*?load FDPE cell (\S+)/release_pipe_reg\[8\]',item,re.S)
 if not m or m[1]!=m[2]:problems.append('Unreviewed synchronizer placement finding')
redundant=re.findall(r'TIMING-33#\d+ Warning\n(.*?)(?=\n\n)',method,re.S)
cpu=manifest['physical_ports']
for item in redundant:
 if not re.search(rf'First endpoint covered by the constraint: switch_system/core/(?:gen_input\[{cpu}\]\.u_input/u_fifo|gen_output\[{cpu}\]\.u_output/u_fifo/u_fifo_lo)/u_pkt_fifo/gen_sync\[0\]\.u_[rw]2[rw]/D0_reg/D',item):
  problems.append('Unreviewed invalid/safely-timed skew constraint')
if len(redundant)!=2:problems.append('Unexpected safely-timed CPU skew group count')
expected_cpu={f'switch_system/core/gen_output[3].u_output/u_fifo/u_fifo_lo/u_pkt_fifo/gen_sync[0].u_{direction}/D0_reg/D' for direction in ('r2w','w2r')}
observed_cpu={re.search(r'First endpoint covered by the constraint: (\S+)',item)[1] for item in redundant}
if observed_cpu!=expected_cpu:problems.append('Unexpected exact CPU synchronous endpoints')
result=dict(part=manifest['part'],toolchain=manifest['toolchain'],source_digest=manifest['source_digest'],
 physical_ports=manifest['physical_ports'],cpu_ports=manifest['logical_cpu_ports'],cpu_enabled=manifest.get('cpu_enabled',True),
 gray_groups=len(values),asynchronous_gray_groups=len(values)-len(redundant),
 safely_timed_cpu_gray_groups=len(redundant),late_reset_chain_slice_spills=len(placement),max_gray_skew_ns=max((x[1] for x in values),default=None),
 min_gray_skew_slack_ns=min((x[2] for x in values),default=None),
 unexpected_ignored_exceptions=ignored,WNS_ns=wns,WHS_ns=whs,TNS_ns=tns,THS_ns=ths,**checks,
 status='FAIL' if problems else 'PASS_INTERNAL_PHYSICAL_BOUNDS',problems=problems,board_signoff=False)
(d/'kd09_physical_bounds.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
raise SystemExit(bool(problems))
