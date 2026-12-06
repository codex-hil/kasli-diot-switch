#!/usr/bin/env python3
import json
from copy import deepcopy
from pathlib import Path
from afxdp_fanin_live import raw_window,LinkNotReady
root=Path(__file__).resolve().parents[1]
p=root/'evidence/panel3-kd06-smoke-v1-2026-10-24/results/candidate-ready-window1.json'
j=json.loads(p.read_text());assert len(raw_window(j,6))>=2
for mode in ('default','wrong_version','json_edit','raw_edit','status','unsupported'):
 bad=deepcopy(j)
 try:
  if mode=='default':raw_window(bad)
  elif mode=='unsupported':raw_window(bad,7)
  else:
   if mode=='wrong_version':bad['version']=5
   elif mode=='json_edit':bad['packets'][0]['tx_reject_counters'][0]['data_only']+=1
   elif mode=='raw_edit':bad['raw_hex']=bad['raw_hex'][:-4]+'0000'
   elif mode=='status':bad['status']='FAIL'
   raw_window(bad,6)
 except ValueError:pass
 else:raise AssertionError(mode)
print('PASS explicit KD06 raw window; legacy default rejects6; six corrupted/wrong-version controls')
