import copy,json
from pathlib import Path
from panel_counter_window import validate
from wait_panel_ready import ready
p=Path(__file__).resolve().parents[1]
rows=json.loads((p/'evidence/kd08-mixed-2026-10-25/decoded.json').read_text())
assert validate(rows[:4],8) # Counters valid even when trace source separately times out.
assert not validate(rows,8) # Packet4 counter source error must reject readiness.
assert not validate(rows[:2],7)
for fault in ('version','missing','port','expose','count','next','session','index'):
 r=copy.deepcopy(rows[:2]);t=r[1]['trace']
 if fault=='version':r[1]['version']=7
 elif fault=='missing':del r[1]['trace']
 elif fault=='port':t['port']=True
 elif fault=='expose':t['valid']=False
 elif fault=='count':t['used']=0
 elif fault=='next':t['next_index']=8
 elif fault=='session':t['rows'][1]['session']=99
 elif fault=='index':t['rows'][0]['index']=0
 assert not validate(r,8),fault
assert ready(dict(status='VALID_COUNTER_PACKETS',packets=rows[:4],sequence_gaps=0,generations_advance=True))
print('PASS explicit KD08 passive counter readiness, independent trace errors and8negative controls; no traffic admission')
