#!/usr/bin/env python3
"""Fresh source-proof admission with completely synthetic records and UART bytes."""
import json,os,tempfile,time
from pathlib import Path
from functools import reduce
from operator import xor
from unittest.mock import patch
import afxdp_fanin_live as live
from decode_panel_trace import StreamDecoder

def extend7(b,gen):
 p=bytearray(b'KD\x07'+b[3:22]);p+=gen.to_bytes(4,'little')*3;p+=b[22:]
 for _ in range(3):p+=b''.join(v.to_bytes(8,'little') for v in (100000+gen*1000,10,1,1,1,0,0,0))
 return p

def cap(seq,gen,count):
 raw=b''
 for offset in range(2):
  b=bytearray(b'KD\x06'+bytes([seq+offset,7,128]));b+=(gen+offset).to_bytes(4,'little')*4
  for p in range(3):b+=(count if p==2 else 0).to_bytes(8,'little')+bytes(64)
  b+=bytes(160);b=extend7(b,gen+offset);b[2]=8;b+=bytes([0,5,0,0,0,0,0,0])+bytes(448);b.append(reduce(xor,b,0));raw+=b
 dec=StreamDecoder();return dict(version=8,status='VALID_COUNTER_PACKETS',raw_hex=raw.hex(),packets=dec.feed(raw))
for fault in (None,'stale','pin','interface','xdp','nativecount','sequence','KD04','sourcecount','queue'):
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);d=root/'proof';d.mkdir();(root/'hashes.txt').write_text((live.SINGLE_PIN if fault!='pin' else 'bad')+' afxdp_rx_probe\n')
  summary=dict(status='PASS_BACKGROUND_RX_TRIAL',static_policy_review={'status':'PASS_OBSERVED_STATIC_POLICY'},independent_xdp_empty=True,independent_pcs_ready=True,pktgen_absent_after=True,rx_queue=0 if fault=='queue' else 1)
  generator=dict(status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',cleanup='owned pktgen module unloaded',mode='single',source='enp23s0',destination='enp21s0',count=1000,size_without_fcs=60,requested_pps=1000,pairs=[['enp23s0','enp21s0']],generator_result='errors: 0\nResult: OK: 1000000 usec, 1000 (60byte,0frags)')
  seq=dict(sequence_status='PASS_SEQUENCES',expected=1000,unique=999 if fault=='sequence' else 1000,missing=0,duplicates=0,reordered=0,invalid_sequence=0,foreign=0,wrong_source=0,malformed_frames=0)
  native=dict(status='PASS_RX_PROBE',zero_copy=True,statistics_valid=True,cleanup_ok=True,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0,packets=999 if fault=='nativecount' else 1000)
  empty=dict(ifindex=6 if fault=='interface' else 5,prog_id=0,drv_prog_id=0,skb_prog_id=0,hw_prog_id=0)
  receiver=dict(run=dict(rc=0,timeout=False,interrupted=False,finish_called=True,output=json.dumps(seq)+'\n'+json.dumps(native)),before=dict(empty),after_child=dict(empty),after_cleanup=dict(empty),stable_snapshots=dict(ack_sent=True,before=dict(fpga=cap(0,1,10),nic={'rx_errors':0,'rx_missed_errors':0,'tx_errors':0}),after=dict(fpga=cap(2,3,20 if fault=='sourcecount' else 1010),nic={'rx_errors':0,'rx_missed_errors':0,'tx_errors':0})))
  if fault=='xdp':receiver['after_cleanup']['prog_id']=99
  if fault=='KD04':receiver['stable_snapshots']['before']['fpga']['version']=4
  for name,obj in [('summary',summary),('receiver',receiver),('generator',generator)]: (d/(name+'.json')).write_text(json.dumps(obj))
  if fault=='stale':os.utime(d/'summary.json',(time.time()-301,)*2)
  with patch.object(live.socket,'if_nametoindex',return_value=5):
   try:q=live.source_proof(d,'enp23s0','enp21s0',8)
   except ValueError:assert fault is not None
   else:assert fault is None and q==1
 print('PASS KD08 source-proof replay',fault or 'success')
