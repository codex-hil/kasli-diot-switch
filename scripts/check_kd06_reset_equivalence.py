#!/usr/bin/env python3
"""Exact KD06 reset replication connectivity proof; no general CDC waiver."""
import csv,json,sys
from pathlib import Path
csv.field_size_limit(20000000)
def check(cells,pins):
 replicas=[x for x in cells if x['object'].startswith('reset_request_reg')]
 assert len(replicas)==82 and len({x['object'] for x in replicas})==82
 for x in replicas:
  assert x['primitive']=='FDRE' and x['INIT']=="1'b1" and x['clocks']=='ref125'
 names={x['object'] for x in replicas}
 assert len(pins)==328 and {x['object'] for x in pins}==names
 index={(x['object'],x['pin']):x for x in pins};assert len(index)==328
 for pn in ('D','CE','R','C'):
  groups={(index[n,pn]['net'],index[n,pn]['drivers'],index[n,pn]['IS_INVERTED']) for n in names}
  assert len(groups)==1,(pn,'replica connectivity differs')
  net,drivers,inv=groups.pop();assert inv=='0'
  assert drivers
  if pn=='D':assert net=='reset_request_i_1_n_0' and drivers=='reset_request_i_1/O'
  if pn=='CE':assert net=='<const1>'
  if pn=='R':assert net=='<const0>'
 return dict(status='PASS_EXACT_RESET_REPLICA_CONNECTIVITY',reset_registers=82,checked_pins=328,scope='Same D/CE/R/C nets, drivers and inversion, identical FDRE init and ref125 clock; not full CDC or hardware signoff')
if __name__=='__main__':
 p=Path(sys.argv[1]);cells=list(csv.DictReader((p/'cells.tsv').open(),delimiter='\t'));pins=list(csv.DictReader((p/'reset-pins.tsv').open(),delimiter='\t'))
 result=check(cells,pins);(p/'reset-equivalence.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
