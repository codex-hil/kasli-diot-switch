#!/usr/bin/env python3
"""Replay synthetic schedule outcomes and verify the actual KD08 FIFO source pins."""
import hashlib,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=root/'evidence/fifo-pacing-burst-v1-2026-10-25'
s=json.loads((p/'summary.json').read_text());assert s['status']=='PASS'
for name,digest in s['source_sha256'].items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
for name in ('rtl/fifo_event_trace.vhd','adapters/satcat5/fifo_packet.vhd'):
 saved=root/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25/source_snapshot'/name
 assert hashlib.sha256(saved.read_bytes()).hexdigest()==s['source_sha256'][name]
rows=[];hashes={}
for batch in (1,2,4,8,10):
 phase_outcomes=[]
 for phase in (0,3,7):
  name=f'batch{batch}-phase{phase}';assert s['cases'][name]==dict(rc=0,passed=True)
  log=p/(name+'.log');text=log.read_text();hashes[log.name]=hashlib.sha256(log.read_bytes()).hexdigest()
  assert 'All tests completed.' in text and 'severity failure' not in text
  matches=re.findall(r'RESULT batch=(\d+) phase=(\d+) offered=(\d+) received=(\d+) drops=(\d+) schedule_cycles=(\d+)',text)
  assert len(matches)==1
  b,ph,n,received,dropped,cycles=map(int,matches[0]);assert (b,ph,n,cycles)==(batch,phase,200,625000) and received+dropped==n
  assert (dropped==0)==(batch<=2)
  row=dict(batch=batch,phase_ns=phase,offered=n,received=received,dropped=dropped,schedule_cycles=cycles,derived_average_pps=n/(cycles*8e-9))
  if batch>2:
   faults=re.findall(r'FIRST_REJECT ordinal=(\d+) free=(\d+) pending=(\d+) first_unsafe_free=(\d+) first_unsafe_pending=(\d+)',text);assert len(faults)==1
   ordinal,free,pending,uf,up=map(int,faults[0]);assert pending>free and up==uf+1
   row['first_reject']=dict(ordinal=ordinal,free=free,pending=pending,first_unsafe_free=uf,first_unsafe_pending=up)
  phase_outcomes.append((received,dropped));rows.append(row)
 assert len(set(phase_outcomes))==1
assert len(s['cases'])==len(rows)==15
result=dict(status='PASS_REPLAYED_SYNTHETIC_SAME_AVERAGE_FIFO',toolchain='GHDL 4.1.0 / LLVM 18.1.8 / GNAT 13.3.0 on Dell',source_baseline='41e3d16 plus pinned testbench and runner',fifo_matches_kd08_snapshot=True,hardware_access=False,cases=rows,log_sha256=hashes,scope='Functional RAM FIFO simulation; synthetic fabric input, not PHY replay or evidence that EKF emitted this traffic; no synthesis/timing/resource claim')
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
