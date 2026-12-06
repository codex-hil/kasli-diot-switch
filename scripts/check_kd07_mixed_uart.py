#!/usr/bin/env python3
import json,hashlib,re
from pathlib import Path
from decode_panel_progress import decode,StreamDecoder
p=Path(__file__).resolve().parents[1]/'evidence/kd07-mixed-2026-10-24'
s=(p/'run.txt').read_text();assert 'All tests completed. Combined actual CSR RX/TX/progress3 -> Migen -> KD07 UART1809 bytes; progress1 timeout and recovery.' in s
assert not re.search(r'assertion failure|^Failure:|^Fatal:|^ERROR:',s,re.I|re.M)
for n,h in json.loads((p/'input_hashes.json').read_text()).items():
 assert hashlib.sha256((p/'inputs'/n).read_bytes()).hexdigest()==h,n
 assert n+': OK' in s
raw=bytes(map(int,(p/'uart_bytes.txt').read_text().split()));assert len(raw)==1809
packets=[decode(raw[n:n+603]) for n in range(0,len(raw),603)]
a,b,c=packets;assert [x['sequence'] for x in packets]==[0,1,2]
assert a['valid'] and c['valid'] and not b['valid'] and b['error']==2 and b['error_source']==4
assert all(row['counters'] is None for row in b['tx_progress']) and b['tx_overflow'] is None
for row in b['banks']:assert row['counters'] is None and row['first_fault_raw'] is None
for packet in (a,c):
 assert packet['tx_first_fault_raw']==[0x800a0000002e002d,0,0,0x8002000000210020]
 for port,row in enumerate(packet['tx_progress']):
  assert list(row['counters'].values())==[0x100000000+1000+port,0x100000000+50,20,2,10,1,1,5]
for x,y in zip(a['tx_progress'],c['tx_progress']):assert 0<((y['generation']-x['generation'])&0xffffffff)<2**31
stream=StreamDecoder();rows=[]
for i in range(0,len(raw),7):rows+=stream.feed(raw[i:i+7])
assert rows==packets and not stream.bad_packets
(p/'decoded.json').write_text(json.dumps(packets,indent=2)+'\n')
(p/'status.json').write_text(json.dumps(dict(status='PASS_MIXED_KD07_CSR_UART_HOST',bytes=1809,packets=3,toolchain='Vivado2025.2 XSim/Dell isolated runtime',fpga='xc7a200tffg1156-3 simulation target',revision='d21c0e5 plus frozen test/generator inputs',scope='Real VHDL CSR/mailboxes and generated Migen collector/UART; synthetic event/metadata/progress values; not hardware, actual PCS or implementation qualification'),indent=2)+'\n')
print('PASS mixed KD07 real CSR -> collector ->1809 sampled UART bytes -> strict host decoder, progress1 timeout suppression and recovery')
