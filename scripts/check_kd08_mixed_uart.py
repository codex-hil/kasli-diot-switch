#!/usr/bin/env python3
import json,hashlib,re
from pathlib import Path
from decode_panel_trace import decode,StreamDecoder
p=Path(__file__).resolve().parents[1]/'evidence/kd08-mixed-2026-10-25';text=(p/'run.txt').read_text()
assert 'All tests completed. Actual CSR and trace recorder -> Migen -> KD08 UART5295 bytes; stop/reset and independent errors.' in text
assert not re.search(r'assertion failure|^Failure:|^Fatal:|^ERROR:',text,re.I|re.M)
for n,h in json.loads((p/'input_hashes_v2.json').read_text()).items():
 assert hashlib.sha256((p/'inputs-v2'/n).read_bytes()).hexdigest()==h
 assert n+': OK' in text
raw=bytes(map(int,(p/'uart_bytes.txt').read_text().split()));assert len(raw)==5295
packets=[decode(raw[i:i+1059]) for i in range(0,len(raw),1059)];a,b,c,d,e=packets
assert [r['sequence'] for r in packets]==list(range(5))
assert all(r['valid'] for r in (a,b,c,d)) and not e['valid'] and e['error']==2 and e['error_source']==4
assert all(r['trace']['valid'] for r in (a,b,d,e)) and not c['trace']['valid'] and c['trace']['error']==5
assert [(r['trace']['first'],r['trace']['used'],r['trace']['next_index']) for r in (a,b,d,e)]==[(0,8,8),(8,3,0),(0,8,8),(8,3,0)]
assert a['trace']['rows'][0]['session']==b['trace']['rows'][0]['session']==1
assert d['trace']['rows'][0]['session']==e['trace']['rows'][0]['session']==2
assert c['trace']['rows'] is None and all(r['counters'] is None for r in e['tx_progress'])
for r in (a,b,d,e):
 for row in r['trace']['rows']:assert row['free']==166 and row['pending']==167
stream=StreamDecoder();out=[]
for i in range(0,len(raw),7):out+=stream.feed(raw[i:i+7])
assert out==packets and stream.bad_packets==0
(p/'decoded.json').write_text(json.dumps(packets,indent=2)+'\n');print('PASS actual VHDL CSR/recorder->Migen->sampled KD08 UART5295bytes,8+3/stop/reset/session2/independentcountererror')
