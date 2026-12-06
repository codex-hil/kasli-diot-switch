#!/usr/bin/env python3
"""Score actual XSim UART sample bytes, never synthesize a success packet."""
import argparse,json
from pathlib import Path
from decode_panel_tx_reject import StreamDecoder
p=argparse.ArgumentParser();p.add_argument('bytes_file',type=Path);a=p.parse_args()
values=[int(line) for line in a.bytes_file.read_text().splitlines()]
assert len(values)==1197 and all(0<=v<256 for v in values)
raw=bytes(values);decoder=StreamDecoder();records=[]
for i in range(0,len(raw),17):records+=decoder.feed(raw[i:i+17])
assert len(records)==3 and decoder.bad_packets==0 and decoder.skipped_bytes==0 and not decoder.buffer
assert [r['sequence'] for r in records]==[0,1,2]
for r in (records[0],records[2]):
 assert r['valid'] and r['error']==0 and r['error_source']==0 and r['link_mask']==7
 for bank in r['banks']:
  assert bank['counters']['checked_eof']>255
  assert all(v==0 for k,v in bank['counters'].items() if k!='checked_eof')
  assert bank['first_fault_raw']==0
 tx=r['tx_overflow'];assert tx[0]==tx[1]==tx[3] and tx[0]>255 and tx[2]==0
for record in (records[0],records[2]):
 assert record['tx_first_fault_raw']==[0x800a0000002e002d,0,0,0x8002000000210020]
 assert record['tx_reject_counters'][0]['data_only']==record['tx_overflow'][0]
 assert record['tx_reject_counters'][1]['metadata_only']==record['tx_overflow'][1]
 assert record['tx_reject_counters'][3]['both']==record['tx_overflow'][3]
r=records[1];assert not r['valid'] and r['error']==2 and r['error_source']==2
assert r['tx_reject_counters']==[None]*4 and r['tx_first_fault_raw']==[None]*4
assert r['tx_overflow'] is None and all(b['counters'] is None for b in r['banks'])
assert records[0]['tx_overflow']==records[2]['tx_overflow']
assert [b['counters'] for b in records[0]['banks']]==[b['counters'] for b in records[2]['banks']]
assert records[2]['tx_generation']>records[0]['tx_generation']
assert all(b['generation']>a['generation'] for a,b in zip(records[0]['banks'],records[2]['banks']))
print(json.dumps({'status':'PASS_XSIM_UART_DECODE','bytes':len(raw),'records':records},indent=2))
