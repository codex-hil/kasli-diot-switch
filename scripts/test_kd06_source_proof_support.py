#!/usr/bin/env python3
"""Synthetic capture regression for explicit KD06 single-source instrumentation."""
import copy,json,tempfile
from pathlib import Path
from functools import reduce
from operator import xor
from decode_panel_tx_reject import decode
from afxdp_trial_checks import fpga_counters
from afxdp_stable_snapshot import snapshot

def packet(seq,gen,count):
 b=bytearray(b'KD\x06'+bytes([seq,7,128]));b+=gen.to_bytes(4,'little')*4
 for p in range(3):b+=(count if p==2 else 0).to_bytes(8,'little')+bytes(64)
 b+=bytes(160);b.append(reduce(xor,b,0));return decode(b)
def capture(seq,gen,count):return dict(version=6,status='VALID_COUNTER_PACKETS',sequence_gaps=0,generations_advance=True,packets=[packet(seq,gen,count),packet(seq+1,gen+1,count)])
a=capture(0,1,10);b=capture(2,3,1010)
assert fpga_counters(a,b)[2]['checked_eof']==1000
for mutation in ('txdelta','cpuhistory','txstale','rxerror','wrongversion'):
 x,y=copy.deepcopy(a),copy.deepcopy(b)
 if mutation=='txdelta':y['packets'][-1]['tx_overflow'][1]=1
 elif mutation=='cpuhistory':
  for p in x['packets']+y['packets']:p['tx_overflow'][3]=1
 elif mutation=='txstale':y['packets'][-1]['tx_generation']=y['packets'][0]['tx_generation']
 elif mutation=='rxerror':y['packets'][-1]['banks'][2]['counters']['crc_error_cause']=1
 elif mutation=='wrongversion':y['version']=4
 try:fpga_counters(x,y)
 except ValueError:pass
 else:raise AssertionError(mutation)
with tempfile.TemporaryDirectory() as d:
 def fake(cmd,lease,timeout):
  if cmd[0]=='ethtool':return dict(rc=0,timeout=False,interrupted=False,output='rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0\n')
  assert cmd[-1]=='6';Path(cmd[cmd.index('--output')+1]).write_text(json.dumps(a));return dict(rc=0,timeout=False,interrupted=False,output='')
 result=snapshot(fake,0,'enp21s0',d,'baseline',lambda:True,version=6)
 assert result['fpga']['version']==6
print('PASS explicit KD06 stable/source proof support, RX delta1000, TX history/delta/generation and RX/schema controls; fake capture I/O only')
