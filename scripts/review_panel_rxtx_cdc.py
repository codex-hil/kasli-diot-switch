#!/usr/bin/env python3
"""Exact KD05 routed candidate only. No waivers or report modifications."""
import csv,hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'source_manifest.json').read_text())
assert m['source_digest']=='84c332d6f58cdc146b6ee19b7f9e43caab7b301d9dcd6e6c944681f1d793b181'
assert m['uart_version']==5 and m['physical_ports']==3 and m['cpu_enabled'] is False
route=p/'reports/route.dcp'
expected=dict(line.split(None,1)[::-1] for line in (p/'reports/remote-artifacts.sha256').read_text().splitlines())
# sha256sum separates fields with two spaces; normalize filename.
expected={k.strip():v for k,v in expected.items()}
assert hashlib.sha256(route.read_bytes()).hexdigest()==expected['route.dcp']
rows=list(csv.DictReader((p/'cdc-audit-v2/reset.tsv').open(),delimiter='\t'));assert len(rows)==24
cells={r['object']:r for r in rows if r['kind']=='cell'};chains={r['object']:r for r in rows if r['kind']=='chain'}
assert len(cells)==6 and len(chains)==18
for r in rows:assert r['primitive']=='FDPE' and r['INIT']=="1'b1" and r['ASYNC_REG']=='1'
reviewed=set();used_cells=set();used_chain=set()
for domain in ('rx','tx'):
 parent=f'switch_system/g[2].u/{domain}_reset_sync';prefix=parent+'/release_pipe_reg';source=prefix+'[8]'
 clock=parent+('/release_pipe_reg[0]_0' if domain=='rx' else '/p2_eth_tx_clk')
 control=parent+'/reset_request'
 r=cells[source];used_cells.add(source)
 assert r['clock_net']==clock and r['control_net']==control and r['startpoints']=='reset_request_reg/C'
 for n in range(9):
  name=prefix+f'[{n}]';r=chains[name];used_chain.add(name)
  assert r['clock_net']==clock and r['control_net']==control
  assert r['startpoints']==('' if n==0 else prefix+f'[{n-1}]/C')
 if domain=='rx':
  base='switch_system/core/gen_input[2].u_input/u_fifo';tails=('u_pkt_fifo/u_rst_rd','u_reset_out')
  fan={source+'/C','switch_system/g[2].ar/D1_reg/C','xilinxmultiregimpl381_reg/C'}
 else:
  base='switch_system/core/gen_output[2].u_output/u_fifo/u_fifo_lo';tails=('u_pkt_fifo/u_rst_wr','u_reset_in')
  fan={source+'/C','switch_system/g[2].atx/D1_reg/C','link_tx2_reg/C'}
 for tail in tails:
  dest=base+'/'+tail+'/release_pipe_reg[0]';r=cells[dest];used_cells.add(dest)
  inputs=fan|({base+'/gen_wdog.wdog_reset_reg/C'} if domain=='rx' and tail=='u_reset_out' else set())
  assert set(r['startpoints'].split(','))==inputs
  assert r['clock_net']==dest.rsplit('/',1)[0]+'/sys_clk' and r['control_net']
  reviewed.add((source+'/C',dest+'/PRE'))
assert set(cells)==used_cells and set(chains)==used_chain
normal=set()
for port,idx in enumerate((110,240,370)):
 for domain in ('rx','tx'):normal.add(('reset_request_reg/C',f'switch_system/g[{port}].u/{domain}_reset_sync/release_pipe_reg[0]/PRE'))
 for tail in ('mailbox/sr_reg[0]/PRE','release_pipe_reg[0]/PRE'):normal.add(('reset_request_reg/C',f'switch_system/diagnostics[{port}].bank/{tail}'))
 for dest in (f'switch_system/linktx/gen_sync[{port}].u_sync/D0_reg/D',f'xilinxmultiregimpl{idx}_reg/D'):normal.add((f'link_tx{port}_reg/C',dest))
j=json.loads((p/'reports/cdc_review.json').read_text());found=set()
for r in j['paths']:
 if r['review']!='UNREVIEWED':continue
 key=(r['source'],r['destination']);assert key not in found;found.add(key)
 assert r['exception']=='Max Delay Datapath Only'
 if key in normal:assert r['id']=='CDC-11'
 else:assert key in reviewed and r['id']=='CDC-10' and r['severity']=='Critical'
assert found==normal|reviewed and len(found)==22
clocks=list(csv.DictReader((p/'cdc-audit-v2/tx-clocks.tsv').open(),delimiter='\t'))
assert len(clocks)==814 and all(r['clocks']=='ref125' for r in clocks)
assert sum('/counters/totals_reg' in r['object'] for r in clocks)==256
result={'status':'EXACT_ENDPOINTS_REVIEWED_NOT_HARDWARE_SIGNOFF','source_digest':m['source_digest'],'reset_cones':4,'panel_reset_status_endpoints':18,'tx_clocked_cells':814,'tx_counter_flops':256,'tx_clock':'ref125','scope':'Retains raw warnings; local asynchronous assertion/synchronous release and independent status consumers; no analog MTBF claim'}
(p/'cdc-audit-v2/proof.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
