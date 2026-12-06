#!/usr/bin/env python3
"""Exact routed CE equations; leaves raw reset/status CDC gate outstanding."""
import csv,json,sys
from pathlib import Path
def check(p):
 rows=list(csv.DictReader((p/'cdc-audit/enables.tsv').open(),delimiter='\t'));assert len(rows)==3072
 by={r['object']:r for r in rows};assert len(by)==3072
 for port in range(3):
  base=f'switch_system/g[{port}].progress_enabled.bank/mailbox'
  for kind in ('held','data'):
   if kind=='held':
    primitive,init='LUT2',"4'h6";sources={'ack_reg/C','req_sync_reg[1]/C'}
    inputs={'I0':{base+'/ack_reg/Q'},'I1':{base+'/req_sync_reg[1]/Q'}}
   else:
    primitive,init='LUT3',"8'h82";sources={'ack_sync_reg[1]/C','pending_reg/C','req_reg/C'}
    inputs={'I0':{base+'/pending',base+'/pending_reg/Q'},'I1':{base+'/ack_sync_reg[1]/Q',base+'/out[0]'},'I2':{base+'/req__0',base+'/req_reg/Q'}}
    if port!=0:inputs={key:{value for value in values if value.endswith('/Q')} for key,values in inputs.items()}
   for bit in range(512):
    r=by[f'{base}/{kind}_reg[{bit}]'];assert r['pin']=='CE'
    assert r['primitive']==primitive and r['INIT']==init
    assert set(r['startpoints'].split(','))=={base+'/'+s for s in sources}
    found={key:set(value.split(',')) for key,value in (item.split('=',1) for item in r['inputs'].split(';'))}
    assert found==inputs
 # Explicit truth tables: held updates iff request changed; destination captures
 # iff pending and synchronized acknowledgement matches this request toggle.
 for ack in (0,1):
  for req in (0,1):
   assert ((6>>(ack+2*req))&1)==(ack!=req)
   for pending in (0,1):assert ((0x82>>(pending+2*ack+4*req))&1)==(pending and ack==req)
 return dict(status='PASS_EXACT_PROGRESS_ENABLE_EQUATIONS',flop_enables=3072,held_bits=1536,data_bits=1536,scope='held CE=request XOR ack; destination CE=pending AND ack_sync==request; bit graph/reset/status/timing review remains separate; not hardware signoff')
if __name__=='__main__':
 p=Path(sys.argv[1]);j=check(p);(p/'cdc-audit/enable-proof.json').write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j))
