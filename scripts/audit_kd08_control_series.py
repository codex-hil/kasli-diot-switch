#!/usr/bin/env python3
"""Replay all attempted finite controls; no discarded attempts or PASS retry."""
import hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=root/'evidence/kd08-control-series-v1-2026-10-25'
protocol=json.loads((p/'protocol.json').read_text());state=json.loads((p/'series.json').read_text())
assert protocol['maximum_attempts']==state['maximum_attempts']==3
assert protocol['stop_first_failure'] is state['stop_first_failure'] is True
assert protocol['bitstream_change'] is state['programmed'] is False
assert hashlib.sha256((p/'series.py').read_bytes()).hexdigest()==protocol['series_script_sha256']
attempts=state['attempts'];assert 1<=len(attempts)<=3
assert sorted(x.name for x in p.glob('attempt-*'))==[f'attempt-{i}' for i in range(1,len(attempts)+1)]
replayed=[]
for i,row in enumerate(attempts,1):
 assert row['attempt']==i
 trial=p/f'attempt-{i}'
 assert hashlib.sha256((trial/'deploy/hashes.txt').read_bytes()).hexdigest()==protocol['source_manifest_sha256']
 assert int((trial/'remote.exit').read_text())==row['exit']
 runtime=json.loads((trial/'results/summary.json').read_text());assert runtime['status']==row['status']
 if row['exit']!=0:assert i==len(attempts),'Continued after failure'
 subprocess.run([sys.executable,str(root/'scripts/audit_kd08_control_trace.py'),str(trial)],check=True)
 audit=json.loads((trial/'audit.json').read_text())
 assert (audit['status']=='PASS_REPLAYED_FINITE_LOSSLESS_CONTROL')==(row['exit']==0)
 replayed.append(dict(attempt=i,status=audit['status'],streams=audit['streams'],rx_delta=audit['rx_delta'],tx_delta=audit['tx_delta'],history=audit['history_observation']))
passed=len(attempts)==3 and all(x['exit']==0 for x in attempts)
assert state['status']==('PASS_THREE_FINITE_CONTROLS_NOT_ROOT_CAUSE_FIX' if passed else 'STOPPED_FIRST_FAILURE')
result=dict(status='PASS_REPLAYED_THREE_FINITE_CONTROLS' if passed else 'STOPPED_FIRST_FAILURE_REPLAYED',attempts=replayed,scope=protocol['scope'])
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
