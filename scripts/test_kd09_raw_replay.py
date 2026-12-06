"""Synthetic replay/source metadata and real simulated trace fixtures; no I/O devices."""
import copy,json,tempfile
from pathlib import Path
from unittest.mock import patch
from functools import reduce
from operator import xor
from kd09_test_model import capture
from afxdp_fanin_live import raw_window
from kd09_fanin_provider import diagnostics_delta
from wait_panel_ready import ready
from afxdp_stable_snapshot import snapshot
from assemble_panel_rx_spacing_trace import from_capture
r=Path(__file__).resolve().parents[1]
a=capture(0,1,10);b=capture(2,3,1010)
assert ready(a) and len(raw_window(a,9))==2
# Native source proof traffic is deliberately not MTU-shaped; do not call that a clean RX experiment.
d=diagnostics_delta(raw_window(a,9)[-1],raw_window(b,9)[-1]);assert d['rx_spacing'][2]['counter_deltas']['raw_eofs']==1000 and not d['rx_spacing_window_clean']
for fault in ('raw','cached','version','nativeflag','rxflag','stale','invalid','decrease'):
 bad=copy.deepcopy(a)
 if fault=='raw':bad['raw_hex']=bad['raw_hex'][:-2]+'01'
 elif fault=='cached':bad['packets'][1]['rx_spacing'][1]['values']['pairs']+=1
 elif fault=='version':bad['version']=8
 elif fault=='nativeflag':bad['native_counter_window_valid']=False
 elif fault=='rxflag':bad['rx_spacing_transport_valid']=False
 else:
  frames=bytearray(bytes.fromhex(bad['raw_hex']));at=1371+1058+104
  if fault=='stale':frames[at+4:at+8]=(1).to_bytes(4,'little')
  elif fault=='invalid':frames[at]=4;frames[at+4:at+104]=bytes(100)
  else:frames[1371+1058+2*104+8:1371+1058+2*104+16]=bytes(8)
  frames[-1]=reduce(xor,frames[1371:-1],0)
  from decode_panel_rx_spacing import StreamDecoder
  bad['raw_hex']=frames.hex();bad['packets']=StreamDecoder().feed(frames)
 try:raw_window(bad,9)
 except ValueError:pass
 else:raise AssertionError(fault)
# Actual VHDL frozen row chunk bytes, paired with explicitly synthetic healthy native/RX counters.
raw=bytes(map(int,(r/'evidence/kd09-mixed-v1-2026-10-25/uart_bytes.txt').read_text().split()))
t=capture(0,1,0,trace_parts=[raw[602:1058],raw[1371+602:1371+1058]])
history=from_capture(t);assert history['uart_version']==9 and len(history['rows'])==11
bad=copy.deepcopy(t);bad['packets'][0]['trace']['rows'][0]['session']+=1
try:from_capture(bad)
except ValueError:pass
else:raise AssertionError('Cached trace tampering admitted')
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'capture.json';p.write_text(json.dumps(a))
 def watch(*args,**kwargs):return dict(rc=0,timeout=False,interrupted=False,output='rx_errors: 0\nrx_missed_errors: 0\ntx_errors: 0')
 with patch('afxdp_stable_snapshot.nic_stats',return_value={'rx_errors':0}):
  row=snapshot(watch,0,'fake',Path(tmp),'model',lambda:True,capture=p,version=9)
  assert row['fpga']==a
print('PASS KD09 raw replay8negative cases, readiness/stable snapshot, diagnostic deltas and11row trace assembly; synthetic traffic models only')
