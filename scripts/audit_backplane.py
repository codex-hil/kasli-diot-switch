#!/usr/bin/env python3
"""Trace named MGT links to hierarchical physical backplane slots."""
import hashlib
import json
from pathlib import Path
from pcb_pad_nets import extract
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'reference/diot-backplane/PCB-Layout/EDA-04211-V4_0_pcb.pcbdoc'
rows=[x for x in extract(p) if x['net'] and '_MGT_' in x['net']]
result={'commit':'23f3a08347a8720b953503a78f322ea19402d124',
        'pcb_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'pads':rows}
(ROOT/'evidence/backplane-serial-pads.json').write_text(json.dumps(result,indent=2)+'\n')
for n in range(1,9):
 for direction in ['Tx','Rx']:
  pads=[x for x in rows if x['net']==f'{n}_MGT_{direction}_P']
  assert len(pads)==2
  remote=[x for x in pads if 'Peripheral Slot' in (x['sheet'] or '')]
  assert len(remote)==1 and remote[0]['sheet'].endswith(f'Peripheral Slot {n}')
print('PASS: MGT1..8 map to backplane Peripheral Slot1..8 with explicit sheet identities')
