#!/usr/bin/env python3
import json
from copy import deepcopy
from pathlib import Path
from panel_counter_window import validate
p=Path(__file__).resolve().parents[1]/'evidence/kd07-mixed-2026-10-24/decoded.json'
packets=json.loads(p.read_text());a=packets[0];b=deepcopy(packets[2]);b['sequence']=(a['sequence']+1)&255
assert validate([a,b],7) and not validate(packets,7)
for mode in ('missing','port','generation','bool','counterreset','longest','schema','source','version'):
 x,y=deepcopy(a),deepcopy(b)
 if mode=='missing':del y['tx_progress']
 elif mode=='port':y['tx_progress'][1]['port']=2
 elif mode=='generation':y['tx_progress'][1]['generation']=x['tx_progress'][1]['generation']
 elif mode=='bool':y['tx_progress'][0]['counters']['reset_rise_edges']=False
 elif mode=='counterreset':y['tx_progress'][0]['counters']['sampled_cycles']=0
 elif mode=='longest':y['tx_progress'][0]['counters']['longest_blocked_run']=1000
 elif mode=='schema':del y['tx_progress'][1]['counters']['blocked_episodes']
 elif mode=='source':y['error_source']=4
 elif mode=='version':y['version']=6
 assert not validate([x,y],7),mode
print('PASS KD07 capture window: mixed UART decoded fields, nine rejection controls and invalid timeout window')
