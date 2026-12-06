#!/usr/bin/env python3
"""Exact KD06 reset/status consumers. Retains all raw CDC findings."""
import csv,json,sys
from pathlib import Path
from check_kd06_reset_equivalence import check as reset_check
csv.field_size_limit(20000000)
def check(p):
 m=json.loads((p/'source_manifest.json').read_text())
 assert m['source_digest']=='62954223c0cf7706c5b888316a02af448785893f14ba451f85c7f93c1e66f77b' and m['uart_version']==6
 assert m['physical_ports']==3 and m['cpu_enabled'] is False
 rows=list(csv.DictReader((p/'cdc-audit/cells-v2.tsv').open(),delimiter='\t'));cells={r['object']:r for r in rows};assert len(cells)==len(rows)
 pins=list(csv.DictReader((p/'cdc-audit/reset-pins.tsv').open(),delimiter='\t'));reset_check(rows,pins)
 expected=set();chains=0
 for port,idx in enumerate((110,240,370)):
  reset='reset_request_reg_replica'+('' if port==0 else '_'+str(3-port))
  # PCS reset synchronizers use the common first replica for all three ports.
  for domain in ('rx','tx'):
   prefix=f'switch_system/g[{port}].u/{domain}_reset_sync/release_pipe_reg'
   first=cells[prefix+'[0]'];clock=first['clocks'];assert clock and clock!='ref125'
   for n in range(9):
    r=cells[prefix+f'[{n}]'];assert r['primitive']=='FDPE' and r['INIT']=="1'b1" and r['ASYNC_REG']=='1'
    assert r['clocks']==clock and r['clock_net']==first['clock_net']
    assert r['PRE_startpoints']=='reset_request_reg_replica/C'
    assert r['D_startpoints']==('' if n==0 else prefix+f'[{n-1}]/C')
   expected.add(('reset_request_reg_replica/C',prefix+'[0]/PRE'));chains+=1
  for tail in ('release_pipe_reg','mailbox/sr_reg'):
   prefix=f'switch_system/diagnostics[{port}].bank/{tail}'
   first=cells[prefix+'[0]'];assert first['clocks']==cells[f'switch_system/g[{port}].u/rx_reset_sync/release_pipe_reg[0]']['clocks']
   for n in range(2):
    r=cells[prefix+f'[{n}]'];assert r['primitive']=='FDPE' and r['INIT']=="1'b1" and r['ASYNC_REG']=='1'
    assert r['clocks']==first['clocks'] and r['clock_net']==first['clock_net']
    assert r['PRE_startpoints']==reset+'/C'
    assert r['D_startpoints']==('' if n==0 else prefix+'[0]/C')
   expected.add((reset+'/C',prefix+'[0]/PRE'));chains+=1
  # Independent status consumers each have their own two-flop destination chain.
  for a,b in ((f'switch_system/linktx/gen_sync[{port}].u_sync/D0_reg',f'switch_system/linktx/gen_sync[{port}].u_sync/D1_reg'),(f'xilinxmultiregimpl{idx}_reg',f'xilinxmultiregimpl{idx+1}_reg')):
   for name in (a,b):
    r=cells[name];assert r['ASYNC_REG']=='1' and r['INIT']=="1'b0" and r['clocks']=='ref125'
   assert cells[a]['D_startpoints']==f'link_tx{port}_reg/C' and cells[b]['D_startpoints']==a+'/C'
   expected.add((f'link_tx{port}_reg/C',a+'/D'));chains+=1
 j=json.loads((p/'reports/cdc_review.json').read_text());found=set()
 for r in j['paths']:
  if r['review']!='UNREVIEWED':continue
  key=(r['source'],r['destination']);assert key not in found;found.add(key)
  assert r['id']=='CDC-11' and r['severity']=='Critical' and r['exception']=='Max Delay Datapath Only'
 assert found==expected and len(found)==18
 tx=[r for r in rows if 'tx_diagnostics.bank' in r['object']]
 assert len(tx)==3414 and all(r['clocks']=='ref125' for r in tx)
 assert sum('/counters/totals_reg' in r['object'] for r in tx)==1024
 return dict(status='EXACT_KD06_RESET_STATUS_ENDPOINTS_REVIEWED',reviewed_endpoints=18,reviewed_chains=chains,reset_replicas=82,tx_clocked_cells=3414,tx_counter_ff=1024,scope='Independent link status consumers and asynchronous reset assertion with local synchronous release; retains raw warnings; no analog MTBF or hardware signoff')
if __name__=='__main__':
 p=Path(sys.argv[1]);j=check(p);(p/'cdc-audit/endpoint-proof.json').write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j))
