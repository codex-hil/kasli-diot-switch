#!/usr/bin/env python3
"""Replay positive hardware fixture and corrupt copies; no live devices."""
import json,shutil,tempfile
from pathlib import Path
from audit_afxdp_kd04_matrix import audit_trial,PROFILE,BANKS
root=Path(__file__).resolve().parents[1]
source=root/'evidence/afxdp-kd04-ib4-sustained-v1-2026-10-24/results/cycle-max-80k-10s'
queues=dict.fromkeys(BANKS,1)
assert audit_trial(source,PROFILE,queues)['unique']==2400000
for kind in ('sequence','cleanup','telemetry','budget','deadline','policy'):
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)
  for f in source.glob('*.json'):shutil.copyfile(f,p/f.name)
  s=json.loads((p/'summary.json').read_text())
  if kind=='sequence':
   e=s['receivers']['enp21s0'];rows=e['output'].splitlines()
   for i,line in enumerate(rows):
    if line.startswith('{') and 'sequence_status' in line:
     r=json.loads(line);r['missing']=1;r['unique']-=1;rows[i]=json.dumps(r)
   e['output']='\n'.join(rows)
  elif kind=='cleanup':s['cleanup']['enp21s0']['prog_id']=1
  elif kind=='telemetry':s['baseline_snapshot']['fpga']['packets'][0]['valid']=False
  elif kind=='deadline':s['baseline_snapshot']['finished_monotonic_ns']=min(e['deadline_ns'] for e in s['receivers'].values())
  elif kind=='budget':
   w=json.loads((p/'generator-watch.json').read_text());w['command_budget']['remaining_ns']=0;(p/'generator-watch.json').write_text(json.dumps(w))
  else:
   target=p/'policy-after-profile-hashes.json';v=json.loads(target.read_text());v.pop(next(iter(v)));target.write_text(json.dumps(v))
  (p/'summary.json').write_text(json.dumps(s))
  try:audit_trial(p,PROFILE,queues)
  except (AssertionError,ValueError,KeyError,RuntimeError):pass
  else:raise AssertionError(kind)
 print('PASS rejected replay mutation '+kind)
print('PASS prior hardware fixture and six negative controls')
