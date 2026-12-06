#!/usr/bin/env python3
"""Replay coherent UART bytes and finite case verdicts; no hardware actions."""
import hashlib,json
from pathlib import Path
from decode_panel_counters import StreamDecoder as Stream2
from decode_panel_reject_counters import StreamDecoder as Stream3
from decode_panel_first_fault import StreamDecoder as Stream4
from panel_counter_window import validate
r=Path(__file__).resolve().parents[1];p=r/'evidence/panel3-firstfault-ib4-smoke-v1-2026-10-24';d=p/'deploy';o=p/'results'
for line in (d/'hashes.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h,n
s=json.loads((o/'summary.json').read_text());assert s['status']=='PASS_FINITE_FRAME_FORWARDING' and s['retained']=='KD04_4K_FIRSTFAULT_DIAGNOSTIC'
assert s['candidate_sha256']=='36d8f31d4f0787f8966f2477c0ca3178d33dd40d6b4e94ff65d40ece6e39097d'
assert '0x13636093' in (o/'jtag-identity.log').read_text().lower()
for label,version in [('before-ready',4),('candidate-ready',4),('final-ready',4)]:
 ready=json.loads((o/(label+'.json')).read_text());assert ready['status']=='PASS_FRESH_READY_WINDOW'
 capture=json.loads((o/Path(ready['windows'][-1]['capture']).name).read_text())
 decoder={3:Stream3,4:Stream4}[version]();decoded=decoder.feed(bytes.fromhex(capture['raw_hex']))
 assert decoded==capture['packets'] and not decoder.bad_packets and validate(decoded,version)
 assert all(t['link_mask']==7 for t in decoded)
 if label!='before-ready':assert all(b['first_fault_raw']==0 and b['first_fault'] is None for t in decoded for b in t['banks'])
frames=json.loads((o/'frames.json').read_text());assert frames['status']=='PASS_FINITE_FRAME_FORWARDING' and len(frames['cases'])==24
for case in frames['cases']:
 assert not case['errors'] and case['received']=={str(i):int(i in case['expected_ports']) for i in range(3)}
assert all(all(v==0 for k,v in row.items() if k!='checked_eof') for row in s['counter_deltas'])
report=dict(status='PASS_REPLAYED_PHYSICAL_KD04_4K_SMOKE',candidate_sha256=s['candidate_sha256'],frame_cases=24,counter_deltas=s['counter_deltas'],retained=s['retained'],leases_released=True,scope='Finite forwarding runtime case verdicts plus byte-replayed coherent UART, not sustained load/BER or original8frame-loss fix. Frame utility recorded counts/errors rather than full raw frame captures.')
(p/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
