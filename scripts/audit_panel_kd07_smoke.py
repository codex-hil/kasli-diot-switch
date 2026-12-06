#!/usr/bin/env python3
"""Replay coherent UART bytes and finite case verdicts; no hardware actions."""
import hashlib,json
from pathlib import Path
from decode_panel_counters import StreamDecoder as Stream2
from decode_panel_reject_counters import StreamDecoder as Stream3
from decode_panel_first_fault import StreamDecoder as Stream4
from decode_panel_rx_tx import StreamDecoder as Stream5
from decode_panel_tx_reject import StreamDecoder as Stream6
from decode_panel_progress import StreamDecoder as Stream7
from panel_counter_window import validate
r=Path(__file__).resolve().parents[1];p=r/'evidence/panel3-kd07-smoke-v1-2026-10-24';d=p/'deploy';o=p/'results'
for line in (d/'hashes.txt').read_text().splitlines():
 h,n=line.split();assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h,n
s=json.loads((o/'summary.json').read_text());assert s['status']=='PASS_FINITE_FRAME_FORWARDING' and s['retained']=='KD07_4K_TX_PROGRESS_DIAGNOSTIC'
assert s['candidate_sha256']=='dc7258d81740495b85fd806385ac3e75ff616e17ab6d6c56eb05d74b7c9af32a'
assert '0x13636093' in (o/'jtag-identity.log').read_text().lower()
for label,version in [('before-ready',6),('candidate-ready',7),('final-ready',7)]:
 ready=json.loads((o/(label+'.json')).read_text());assert ready['status']=='PASS_FRESH_READY_WINDOW'
 capture=json.loads((o/Path(ready['windows'][-1]['capture']).name).read_text())
 decoder={3:Stream3,4:Stream4,5:Stream5,6:Stream6,7:Stream7}[version]();decoded=decoder.feed(bytes.fromhex(capture['raw_hex']))
 assert decoded==capture['packets'] and not decoder.bad_packets and validate(decoded,version)
 assert all(t['link_mask']==7 for t in decoded)
 if label!='before-ready':assert all(b['first_fault_raw']==0 and b['first_fault'] is None for t in decoded for b in t['banks'])
for label in ('candidate-ready','final-ready'):
 ready=json.loads((o/(label+'.json')).read_text());cap=json.loads((o/Path(ready['windows'][-1]['capture']).name).read_text())
 for t in cap['packets']:
  assert t['tx_first_fault_raw']==[0]*4
  assert all(row==dict(data_only=0,metadata_only=0,both=0) for row in t['tx_reject_counters'])
assert s['tx_overflow_before']==s['tx_overflow_after']==[0,0,0,0]
frames=json.loads((o/'frames.json').read_text());assert frames['status']=='PASS_FINITE_FRAME_FORWARDING' and len(frames['cases'])==24
for case in frames['cases']:
 assert not case['errors'] and case['received']=={str(i):int(i in case['expected_ports']) for i in range(3)}
assert all(all(v==0 for k,v in row.items() if k!='checked_eof') for row in s['counter_deltas'])
post=json.loads((o/'postcheck.json').read_text());assert post['status']=='PASS_NO_XDP_OR_PKTGEN_LINKS_UP'
release=json.loads((p/'lease-release.json').read_text());assert release['local_reacquire'] and release['remote_session_closed']
assert len(s['progress_deltas'])==3
assert all(row['sampled_cycles']>0 and row['accepted_byte_cycles']>0 and all(v>=0 for v in row.values()) for row in s['progress_deltas'])
progress_windows=[]
for label in ('candidate-ready','final-ready'):
 ready=json.loads((o/(label+'.json')).read_text());cap=json.loads((o/Path(ready['windows'][-1]['capture']).name).read_text());progress_windows.append(cap['packets'][-1]['tx_progress'])
report=dict(progress_before=progress_windows[0],progress_after=progress_windows[1],progress_deltas=s['progress_deltas'],status='PASS_REPLAYED_PHYSICAL_KD07_SMOKE',candidate_sha256=s['candidate_sha256'],frame_cases=24,counter_deltas=s['counter_deltas'],retained=s['retained'],leases_released=True,scope='Finite forwarding runtime case verdicts plus byte-replayed coherent UART, not sustained load/BER or asymmetric fan-in qualification. Frame utility recorded counts/errors rather than full raw frame captures.')
(p/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
