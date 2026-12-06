#!/usr/bin/env python3
"""Exact KD07 reset/status consumers. Retains all raw CDC findings."""
import csv,json,sys
from pathlib import Path
csv.field_size_limit(20000000)
def check(p):
 m=json.loads((p/'source_manifest.json').read_text())
 assert m['source_digest']=='b11f2316a81f8cdeba33c65c657302f731b1af92f43f76424f1a3da9aa2ff34f' and m['uart_version']==7
 assert m['physical_ports']==3 and m['cpu_enabled'] is False
 rows=list(csv.DictReader((p/'cdc-audit/cells.tsv').open(),delimiter='\t'));cells={r['object']:r for r in rows};assert len(cells)==len(rows)
 assert len([r for r in rows if r['object'].startswith('reset_request_reg')])==1
 assert cells['reset_request_reg']['primitive']=='FDRE' and cells['reset_request_reg']['INIT']=="1'b1" and cells['reset_request_reg']['clocks']=='ref125'
 expected=set();chains=0
 for port,idx in enumerate((110,240,370)):
  reset='reset_request_reg'
  # PCS reset synchronizers use the common first replica for all three ports.
  for domain in ('rx','tx'):
   prefix=f'switch_system/g[{port}].u/{domain}_reset_sync/release_pipe_reg'
   first=cells[prefix+'[0]'];clock=first['clocks'];assert clock and clock!='ref125'
   for n in range(9):
    r=cells[prefix+f'[{n}]'];assert r['primitive']=='FDPE' and r['INIT']=="1'b1" and r['ASYNC_REG']=='1'
    assert r['clocks']==clock and r['clock_net']==first['clock_net']
    assert r['PRE_startpoints']=='reset_request_reg/C'
    assert r['D_startpoints']==('' if n==0 else prefix+f'[{n-1}]/C')
   expected.add(('reset_request_reg/C',prefix+'[0]/PRE'));chains+=1
  for tail in ('release_pipe_reg','mailbox/sr_reg'):
   prefix=f'switch_system/diagnostics[{port}].bank/{tail}'
   first=cells[prefix+'[0]'];assert first['clocks']==cells[f'switch_system/g[{port}].u/rx_reset_sync/release_pipe_reg[0]']['clocks']
   for n in range(2):
    r=cells[prefix+f'[{n}]'];assert r['primitive']=='FDPE' and r['INIT']=="1'b1" and r['ASYNC_REG']=='1'
    assert r['clocks']==first['clocks'] and r['clock_net']==first['clock_net']
    assert r['PRE_startpoints']==reset+'/C'
    assert r['D_startpoints']==('' if n==0 else prefix+'[0]/C')
   expected.add((reset+'/C',prefix+'[0]/PRE'));chains+=1
  prefix=f'switch_system/g[{port}].progress_enabled.bank/mailbox/sr_reg'
  first=cells[prefix+'[0]'];expected.add((reset+'/C',prefix+'[0]/PRE'))
  for n in range(2):
   r=cells[prefix+f'[{n}]'];assert r['primitive']=='FDPE' and r['INIT']=="1'b1" and r['ASYNC_REG']=='1'
   assert r['clocks']==f'pma_a7_gtp_basex{port}_cdcs7pll{2*port}_clkout1'
   assert r['clock_net']==first['clock_net'] and r['PRE_startpoints']==reset+'/C'
   assert r['D_startpoints']==('' if n==0 else prefix+'[0]/C')
  chains+=1
  # Independent status consumers each have their own two-flop destination chain.
  for a,b in ((f'switch_system/linktx/gen_sync[{port}].u_sync/D0_reg',f'switch_system/linktx/gen_sync[{port}].u_sync/D1_reg'),(f'xilinxmultiregimpl{idx}_reg',f'xilinxmultiregimpl{idx+1}_reg')):
   for name in (a,b):
    r=cells[name];assert r['ASYNC_REG']=='1' and r['INIT']=="1'b0" and r['clocks']=='ref125'
   assert cells[a]['D_startpoints']==f'link_tx{port}_reg/C' and cells[b]['D_startpoints']==a+'/C'
   expected.add((f'link_tx{port}_reg/C',a+'/D'));chains+=1
 j=json.loads((p/'reports/cdc_review.json').read_text());found=set()
 for r in j['paths']:
  if r['review']!='UNREVIEWED' or r['id']=='CDC-15':continue
  key=(r['source'],r['destination']);assert key not in found;found.add(key)
  assert r['id']=='CDC-11' and r['severity']=='Critical' and r['exception']=='Max Delay Datapath Only'
 assert found==expected and len(found)==21
 tx=[r for r in rows if 'tx_diagnostics.bank' in r['object']]
 assert len(tx)==3414 and all(r['clocks']=='ref125' for r in tx)
 assert sum('/counters/totals_reg' in r['object'] for r in tx)==1024
 return dict(status='EXACT_KD07_RESET_STATUS_ENDPOINTS_REVIEWED',reviewed_endpoints=21,reviewed_chains=chains,reset_registers=1,tx_clocked_cells=3414,tx_counter_ff=1024,scope='Independent link status consumers and asynchronous reset assertion with local synchronous release; retains raw warnings; no analog MTBF or hardware signoff')
if __name__=='__main__':
 p=Path(sys.argv[1]);j=check(p);(p/'cdc-audit/endpoint-proof.json').write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j))
