#!/usr/bin/env python3
"""Replay actual mixed-simulation UART bytes against VHDL event references."""
import json,hashlib,sys
from pathlib import Path
from decode_panel_reject_counters import decode,StreamDecoder
p=Path(sys.argv[1]);raw=bytes(int(v) for v in (p/'kd03-bytes.txt').read_text().split())
assert len(raw)==3*211,'Need three complete UART packets'
packets=[decode(raw[i:i+211]) for i in range(0,len(raw),211)]
expected=[list(map(int,line.split())) for line in (p/'expected.txt').read_text().splitlines()]
assert len(expected)==2 and all(len(row)==27 for row in expected)
assert [v['sequence'] for v in packets]==[0,1,2] and all(v['link_mask']==7 for v in packets)
for index,row in zip((0,2),expected):
 packet=packets[index];assert packet['valid'] and packet['error']==0
 for port,bank in enumerate(packet['banks']):
  counters=list(bank['counters'].values());assert counters==row[8*port:8*port+8]
  assert bank['generation']==row[24+port]
  assert counters[4]==sum(counters[5:8]),'Overflow/cause conservation failed'
invalid=packets[1];assert not invalid['valid'] and invalid['error']==2 and all(b['counters'] is None for b in invalid['banks'])
for first,last in zip(packets[0]['banks'],packets[2]['banks']):
 assert last['generation']!=first['generation'] and all(last['counters'][k]>=v for k,v in first['counters'].items())
for chunk in (1,2,7,64,211,512):
 decoder=StreamDecoder();out=[]
 for start in range(0,len(raw),chunk):out+=decoder.feed(raw[start:start+chunk])
 assert out==packets and decoder.bad_packets==0 and not decoder.buffer
report=dict(status='PASS_MIXED_REAL_CSR_POLLER_UART_HOST_REPLAY',packet_versions=[v['version'] for v in packets],sequences=[v['sequence'] for v in packets],snapshot_validity=[v['valid'] for v in packets],packets=packets,expected=expected,raw_sha256=hashlib.sha256(raw).hexdigest(),scope='Synthetic source cause events through real VHDL counters/CSR/CDC and actual generated Migen poller/UART. No MAC/PHY, implementation/timing or hardware test.')
(p/'host-review.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
