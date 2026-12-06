#!/usr/bin/env python3
"""Synthetic offline passive telemetry and smoke rollback bundle guard checks."""
import copy,hashlib,tempfile
from pathlib import Path
from functools import reduce
from operator import xor
from kd09_test_model import capture
from decode_panel_rx_spacing import StreamDecoder
from kd09_smoke_checks import assess
from prepare_kd09_smoke import prepare,CANDIDATE,GOLDEN

def cap(final=False,fault=None):
 c=capture(2 if final else 0,3 if final else 1,8 if final else 0);raw=bytearray.fromhex(c['raw_hex'])
 for off in (0,1371):
  for p in range(3):
   n=8 if final else 0;m=2 if final else 0;pairs=1 if final else 0
   flags=2 if final else 0
   if fault=='held':flags|=4
   if fault=='missing':n=m=pairs=0;flags=0
   words=(n,m,pairs,0,0,0,0,int(fault=='error'),6 if final else 0,31250000 if pairs else (1<<64)-1,int(fault=='expiry'),flags)
   at=off+1058+104*p+8
   raw[at:at+96]=b''.join(v.to_bytes(8,'little') for v in words)
  raw[off+1370]=reduce(xor,raw[off:off+1370],0)
 c['raw_hex']=raw.hex();c['packets']=StreamDecoder().feed(raw);return c
assert assess(cap(),cap(True))['status']=='PASS_PASSIVE_RX_SMOKE_COUNTERS'
for fault in ('held','missing','error','expiry'):
 try:assess(cap(),cap(True,fault))
 except ValueError:pass
 else:raise AssertionError('Invalid RX smoke accepted: '+fault)
with tempfile.TemporaryDirectory() as t:
 out=Path(t)/'smoke';m=prepare(out);d=out/'deploy';s=(d/'remote_main.py').read_text()
 assert m['candidate_version']==9 and m['baseline_and_rollback_version']==8
 assert m['files']['candidate.bit']==CANDIDATE and m['files']['golden.bit']==GOLDEN
 for n,h in m['files'].items():assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h
 for guard in ("ready('before-ready',8)","ready('candidate-ready',9)","ready('restore-ready',8)","s['changed'] and not passed and candidate_attempted",'max(90,int((r/bit).stat().st_size*16/1000000)+20)',"fcntl.flock(0,fcntl.LOCK_EX|fcntl.LOCK_NB)","'0x13636093'",'RESTORATION_FAILED_UNKNOWN',"s['rx_spacing_smoke']=assess"):
  assert guard in s,guard
 assert (d/'decode_panel_rx_spacing.py').is_file() and (d/'rx_spacing_window.py').is_file()
print('PASS synthetic RX smoke,4negative cases, exact candidate/rollback pins and structural lease/identity/timeout/restore guards; no hardware')
