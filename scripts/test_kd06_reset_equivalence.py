#!/usr/bin/env python3
import copy,csv
from pathlib import Path
from check_kd06_reset_equivalence import check
csv.field_size_limit(20000000)
p=Path(__file__).resolve().parents[1]/'evidence/panel3-switch-txreject-ib4-v1-2026-10-24/cdc-audit'
c=list(csv.DictReader((p/'cells.tsv').open(),delimiter='\t'));r=list(csv.DictReader((p/'reset-pins.tsv').open(),delimiter='\t'))
for mode in ('positive','D','CE','R','C','driver','inversion','init','clock','primitive','missing','duplicate'):
 cells=copy.deepcopy(c);pins=copy.deepcopy(r)
 if mode in ('D','CE','R','C'):next(x for x in pins if x['pin']==mode)['net']='foreign_net'
 elif mode=='driver':pins[0]['drivers']='foreign/O'
 elif mode=='inversion':pins[0]['IS_INVERTED']='1'
 elif mode in ('init','clock','primitive'):
  x=next(x for x in cells if x['object']=='reset_request_reg');x[{'init':'INIT','clock':'clocks','primitive':'primitive'}[mode]]='wrong'
 elif mode=='missing':pins.pop()
 elif mode=='duplicate':pins[-1]=pins[0]
 try:check(cells,pins);ok=True
 except (AssertionError,KeyError):ok=False
 assert ok==(mode=='positive'),mode
 print('PASS reset-equivalence control',mode)
