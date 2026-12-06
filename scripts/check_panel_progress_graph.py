#!/usr/bin/env python3
"""Exact KD07 progress held-bus graph, not a standalone CDC approval."""
import csv,json,hashlib,sys
from pathlib import Path
def check(p):
 manifest=json.loads((p/'source_manifest.json').read_text())
 assert manifest['source_digest']=='b11f2316a81f8cdeba33c65c657302f731b1af92f43f76424f1a3da9aa2ff34f' and manifest['uart_version']==7
 rows=list(csv.DictReader((p/'cdc-audit/cells.tsv').open(),delimiter='\t'));cells={r['object']:r for r in rows};assert len(cells)==len(rows)
 raw=json.loads((p/'reports/cdc_review.json').read_text());observed=set()
 for r in raw['paths']:
  if r['review']=='UNREVIEWED' and r['id']=='CDC-15':
   assert r['severity']=='Warning' and r['exception']=='Max Delay Datapath Only'
   pair=(r['source'],r['destination']);assert pair not in observed;observed.add(pair)
 expected=set()
 for port,pll in enumerate((0,2,4)):
  base=f'switch_system/g[{port}].progress_enabled.bank/mailbox'
  clock=f'pma_a7_gtp_basex{port}_cdcs7pll{pll}_clkout1'
  for name,clk,source in (('req_sync_reg',clock,'req_reg'),('ack_sync_reg','ref125','ack_reg')):
   for stage in range(2):
    r=cells[f'{base}/{name}[{stage}]']
    assert r['primitive']=='FDCE' and r['INIT']=="1'b0" and r['ASYNC_REG']=='1' and r['clocks']==clk
    assert r['D_startpoints']==f'{base}/'+(source if stage==0 else name+'[0]')+'/C'
  for name,clk in (('sr_reg',clock),('dr_reg','ref125')):
   for stage in range(2):
    r=cells[f'{base}/{name}[{stage}]']
    assert r['primitive']=='FDPE' and r['INIT']=="1'b1" and r['ASYNC_REG']=='1' and r['clocks']==clk
    assert r['PRE_startpoints']=='reset_request_reg/C'
    assert r['D_startpoints']==('' if stage==0 else f'{base}/{name}[0]/C')
  for bit in range(512):
   held=f'{base}/held_reg[{bit}]';dest=f'{base}/data_reg[{bit}]'
   a,b=cells[held],cells[dest]
   assert a['primitive']==b['primitive']=='FDCE' and a['INIT']==b['INIT']=="1'b0"
   assert a['clocks']==clock and b['clocks']=='ref125' and b['D_startpoints']==held+'/C'
   assert a['D_startpoints']==f'switch_system/g[{port}].u/progress.monitor/total_reg[{bit//64}][{bit%64}]/C'
   expected.add((held+'/C',dest+'/D'))
 assert observed==expected and len(observed)==1536
 return dict(status='PASS_EXACT_PROGRESS_GRAPH_ONLY',payload_bits=1536,synchronizer_stages=24,scope='Exact source bit/destination clock/control-chain connectivity; CE logic, raw reset/status endpoints and timing review remain required. Not CDC/hardware signoff.')
if __name__=='__main__':
 p=Path(sys.argv[1]);result=check(p);(p/'cdc-audit/progress-graph.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
