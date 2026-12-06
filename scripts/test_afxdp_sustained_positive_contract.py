#!/usr/bin/env python3
"""Replay actual 4KiB native records against the established positive contract."""
import copy,json
from pathlib import Path
from run_afxdp_probe import sequence_result
root=Path(__file__).resolve().parents[1]
s=json.loads((root/'evidence/afxdp-kd04-ib4-sustained-v1-2026-10-24/results/cycle-max-80k-10s/summary.json').read_text())
for nic,e in s['receivers'].items():
 records=[json.loads(v) for v in e['output'].splitlines() if v.startswith('{')]
 assert sequence_result(records,800000)
 for kind in ('status','missing','duplicate','wrong_source','expected'):
  bad=copy.deepcopy(records);seq=next(v for v in bad if 'sequence_status' in v)
  if kind=='status':seq['sequence_status']='PASS'
  elif kind=='missing':seq['missing']=1;seq['unique']-=1
  elif kind=='duplicate':seq['duplicates']=1
  elif kind=='wrong_source':seq['wrong_source']=1
  else:seq['expected']-=1
  assert not sequence_result(bad,800000),(nic,kind)
 print('PASS '+nic+' positive and five native-sequence mutations')
