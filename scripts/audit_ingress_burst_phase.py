#!/usr/bin/env python3
"""Replay payload verdicts, applied offsets and passive FIFO samples offline."""
import json,re,hashlib
from pathlib import Path
from summarize_fifo_observer import summarize
r=Path(__file__).resolve().parents[1]
p=r/'evidence/dell-ingress-burst-phase-v1-2026-10-23/ingress-burst-phase-v1-2026-10-23'
manifest=json.loads((p/'provenance.json').read_text())
for name,digest in manifest['files'].items():assert hashlib.sha256((p/name).read_bytes()).hexdigest()==digest,name
s=json.loads((p/'summary.json').read_text());assert s['status']=='PASS' and len(s['cases'])==9
assert s['reject_control']=='PASS_DATA_CAPACITY_REJECTION_AND_RECOVERY'
ctrl=(p/'reject-control.log').read_text();assert ctrl.count('FIFO_REJECT ')==1 and "data_safe='0' packet_safe='1'" in ctrl and 'PASS controlled stall2KiB' in ctrl
reports={}
for name,case in s['cases'].items():
 text=(p/(name+'.log')).read_text()
 assert case['passed']
 if name=='negative':
  assert case['rc']==1 and 'Duplicate broadcast detected' in text
  continue
 assert case['rc']==0 and case['reject_reports']==0 and 'FIFO_REJECT ' not in text and "overflow='1'" not in text
 assert 'PASS mixed tagged unicast/broadcast order and payload/FCS' in text and 'All tests completed.' in text
 for n in range(3):
  assert f'ASYNC counts port={n} received=16 expected=16' in text
  assert f'BACKGROUND counts port={n} received={0 if n==0 else 6}' in text
 starts={int(n):int(t) for n,t in re.findall(r'SCORE_BEGIN port=(\d+) time=(\d+) fs',text)}
 assert set(starts)=={0,1,2}
 for n,key in ((1,'start1_cycles'),(2,'start2_cycles')):
  assert abs(starts[n]-starts[0]-case[key]*8000000)<10000000,'Offset not exercised'
 periods={}
 burst={(int(n),int(seq)):int(t) for n,seq,t in re.findall(r'BURST_START port=(\d+) seq=(\d+) time=(\d+) fs',text)}
 assert len(burst)==6
 for n in range(3):
  period=burst[n,1]-burst[n,0]
  # RX half-periods are4ns + (n-1)*200fs; exact1538 input clock periods.
  expected=1538*(8000000+(n-1)*400)
  assert period==expected,'Input was not paced at the intended minimum IFG'
  periods[n]=period
 reports[name]=dict(main_start_period_fs=periods,start_offsets_fs={n:starts[n]-starts[0] for n in starts},observer=summarize(text),unique_unicast_output_frames=48,broadcast_output_copies=12)
assert len(reports)==8
out=dict(status='PASS_REPLAYED_MINIMUM_IFG_PHASES',profiles=reports,scope='Eight minimum-IFG functional-RAM cases, four phase pairs at2/4KiB; not hardware root cause, exhaustive phase coverage, measured occupancy maxima or an implementation report.',raw_sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.glob('*.log'))})
(p/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(out['status'])
