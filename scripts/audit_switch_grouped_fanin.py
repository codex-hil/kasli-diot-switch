#!/usr/bin/env python3
"""Replay full-switch synthetic grouped traffic and its frozen Wishbone histories."""
import hashlib,json,re,zlib
from pathlib import Path
from decode_fifo_trace import bulk
r=Path(__file__).resolve().parents[1];p=r/'evidence/switch-grouped-fanin-v1-2026-10-25'
s=json.loads((p/'summary.json').read_text());assert s['status']=='PASS' and 'GHDL 4.1.0' in s['toolchain']
matched=0
for name,digest in s['source_sha256'].items():
 assert hashlib.sha256((r/name).read_bytes()).hexdigest()==digest,name
 saved=r/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25/source_snapshot'/name
 if saved.is_file():assert hashlib.sha256(saved.read_bytes()).hexdigest()==digest,name;matched+=1
fixture=(r/'sim/switch_grouped_fanin_tb.vhd').read_text()
headers=re.findall(r'x"([0-9A-F]+)"',fixture.split('constant headers:hdrs:=(')[1].split(');')[0])
fcs=re.findall(r'x"([0-9A-F]+)"',fixture.split('constant fcs:crcs:=(')[1].split(');')[0]);assert len(headers)==len(fcs)==300
for src in range(3):
 for seq in range(100):
  body=bytes.fromhex(headers[100*src+seq])+bytes((src*61+seq*17+i)%256 for i in range(58,1514))
  assert len(body)==1514 and zlib.crc32(body).to_bytes(4,'little')==bytes.fromhex(fcs[100*src+seq])
rows=[];hashes={}
for batch in (1,2,4,10):
 for phase in (0,3):
  name=f'batch{batch}-phase{phase}';case=s['cases'][name];assert case['rc']==0 and case['passed'] is True
  f=p/(name+'.log');text=f.read_text();hashes[f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
  assert 'PASS full3switch same-average grouped fanin CRC FDB payload counter trace' in text and 'All tests completed.' in text
  schedules=re.findall(r'SCHEDULE batch=(\d+) phase=(\d+) mean_pps_per_source=(\d+) source_frames=(\d+) source_cycles=(\d+)',text)
  assert len(schedules)==1 and tuple(map(int,schedules[0]))==(batch,phase,20000,100,625000)
  inputs=re.findall(r'SWITCH src=(\d+) rx=(\d+) overflow=(\d+) crc=(\d+) phy=(\d+) first_free=(\d+) first_pending=(\d+) first_valid=\x27([01])\x27',text)
  assert len(inputs)==3
  for src,rx,ov,crc,phy,free,pending,valid in inputs:
   assert int(rx)==(1 if int(src)==0 else 101) and all(int(x)==0 for x in (ov,crc,phy,free,pending,valid))
  counts=re.findall(r'FANIN offered=(\d+) accepted=(\d+) tx_drop=(\d+)',text);assert len(counts)==1
  offered,accepted,dropped=map(int,counts[0]);assert offered==accepted+dropped==200 and ((dropped==0)==(batch==1))
  replies=[]
  for bits in re.findall(r'WB_TRACE_REPLY ([01X]+)',text):
   assert len(bits)==448 and set(bits)<=set('01');value=int(bits,2);replies.append([(value>>(32*i))&0xffffffff for i in range(14)])
  history=None;commits=[]
  if dropped:
   history=bulk(replies)
   unsafe=[x for x in history['rows'] if x['event']&16];assert unsafe and unsafe[0]['pending']==unsafe[0]['free']+1
   faults=re.findall(r'TX_FIRST free=(\d+) pending=(\d+)',text);assert len(faults)==1
   assert tuple(map(int,faults[0]))==(unsafe[0]['free'],unsafe[0]['pending'])
   commits=[x for x in history['rows'] if x['event']&6 and x['pending']==190]
   assert commits and history['rows'][-1]['event']&4
   (p/(name+'-history.json')).write_text(json.dumps(history,indent=2)+'\n')
  else:assert not replies
  rows.append(dict(batch=batch,phase_ns=phase,offered=offered,received=accepted,dropped=dropped,ingress_frames=[int(x[1]) for x in inputs],ingress_errors=0,history_rows=0 if history is None else len(history['rows']),mtu_commit_intervals_cycles=[b['cycle']-a['cycle'] for a,b in zip(commits,commits[1:])],wall_s=case['wall_s']))
assert len(s['cases'])==len(rows)==8
result=dict(hardware_access=False,independent_fixture_fcs_checks=300,status='PASS_REPLAYED_FULL3_GROUPED_FANIN',matched_kd08_snapshot_sources=matched,cases=rows,log_sha256=hashes,scope='Synthetic GMII full3-switch CRC/parser/FDB/nativeTX simulation, functional RAM; not PCS/GTP/physical arrivals or hardware root cause',toolchain=s['toolchain'])
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
