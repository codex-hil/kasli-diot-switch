#!/usr/bin/env python3
import hashlib,json,sys
from pathlib import Path
from decode_panel_rx_spacing import decode,StreamDecoder,LENGTH
r=Path(__file__).resolve().parents[1];out=r/'evidence/kd09-mixed-v1-2026-10-25'
pins=json.loads((out/'inputs.json').read_text())
for name,digest in pins.items():assert hashlib.sha256((out/'source'/name).read_bytes()).hexdigest()==digest,name
assert json.loads((out/'remote-inputs.json').read_text())==pins
log=(out/'vivado.log').read_text()
assert 'All tests completed. Actual CSR and trace recorder -> Migen -> KD09 UART6855 bytes' in log
assert 'ERROR:' not in log and 'Failure:' not in log and 'Fatal:' not in log
raw=bytes(int(v) for v in (out/'uart_bytes.txt').read_text().split())
assert len(raw)==5*LENGTH
rows=[decode(raw[LENGTH*i:LENGTH*(i+1)]) for i in range(5)]
for i,item in enumerate(rows):
 assert item['sequence']==i
 assert item['valid']==(i!=4)
 assert item['trace']['valid']==(i!=2)
 assert [bank['valid'] for bank in item['rx_spacing']]==([True,False,True] if i==2 else [True]*3)
 for p,bank in enumerate(item['rx_spacing']):
  if bank['valid']:
   assert bank['error']==0 and bank['generation']>0
   for n,name in enumerate(('raw_eofs','matching_eofs','pairs','below_2000','below_3125','below_5000','below_6250','error_frames','invalidations','minimum_interval','timer_expiries')):
    assert bank['values'][name]==100+100*p+n,(i,p,name)
  else:assert bank['error']==4 and bank['generation']==0 and bank['values'] is None
stream=StreamDecoder();decoded=[]
for i in range(0,len(raw),7):decoded+=stream.feed(raw[i:i+7])
assert decoded==rows and stream.bad_packets==0
(out/'decoded.json').write_text(json.dumps(rows,indent=2)+'\n')
(out/'audit.json').write_text(json.dumps({'status':'PASS_ACTUAL_CSR_MIGEN_KD09_UART_HOST_DECODE','toolchain':'Dell Vivado2025.2 XSim private GCC runtime','FPGA':'xc7a200tffg1156-3 simulation target only','baseline':'273963c plus exact source pins','packets':5,'sampled_uart_bytes':len(raw),'source_sha256':pins,'limitations':['Synthetic DEV9 live words, not actual monitor/RX frames','No platform or physical CDC/timing/resource/hardware qualification']},indent=2)+'\n')
print('PASS actual CSR to KD09 sampled UART:5packets/6855bytes, independent RX1/trace/counter faults, exact words/recovery/host7byte stream replay')
