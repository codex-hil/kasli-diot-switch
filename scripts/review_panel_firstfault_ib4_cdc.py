#!/usr/bin/env python3
"""Exact candidate-only reset fanout proof; no constraints/netlist changes."""
import csv,hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'source_manifest.json').read_text())
assert m['physical_ports']==3 and m['cpu_enabled'] is False and m['uart_version']==4 and m['rx_counters_per_bank']==8 and m['metadata_words_per_bank']==1
assert m['ingress_kbytes']==4 and m['egress_kbytes']==4
assert m['source_digest']=='21eb9f18a38868d751e14fc20b114687ac2cd74393093da4db35a70d54288e9b'
top=p/'source_snapshot/build/panel3-switch-firstfault-ib4-w8/panel_diagnostic.v';assert hashlib.sha256(top.read_bytes()).hexdigest()==m['files']['build/panel3-switch-firstfault-ib4-w8/panel_diagnostic.v']
assert top.read_text().count(".IBUF_KBYTES(3'd4)")==1
for port,idx in enumerate((121,251,381)):assert f'assign rxup{port} = xilinxmultiregimpl{idx};' in top.read_text()
rows=list(csv.DictReader((p/'reset_fanout_v2.tsv').open(),delimiter='\t'));assert len(rows)==24
cells={r['object']:r for r in rows if r['kind']=='cell'};chain={r['object']:r for r in rows if r['kind']=='chain'};assert len(cells)==6 and len(chain)==18
for r in rows:assert r['primitive']=='FDPE' and r['INIT']=="1'b1" and r['ASYNC_REG']=='1',r
reviewed=set();expected_cells=set();expected_chain=set()
for port,domain in ((1,'rx'),(2,'rx')):
 parent=f'switch_system/g[{port}].u/{domain}_reset_sync';prefix=parent+'/release_pipe_reg';source=prefix+'[8]';expected_cells.add(source)
 clock=parent+({'0rx':'/CLK','1rx':'/release_pipe_reg[0]_0','2rx':'/release_pipe_reg[0]_0'}.get(str(port)+domain,f'/p{port}_eth_tx_clk'))
 control=parent+('/release_pipe_reg[8]_0[0]' if domain=='rx' else '/release_pipe_reg[0]_0[0]')
 assert cells[source]['clock_net']==clock and cells[source]['control_net']==control and cells[source]['startpoints']=='reset_request_reg/C'
 for n in range(9):
  name=prefix+f'[{n}]';expected_chain.add(name);r=chain[name]
  assert r['clock_net']==clock and r['control_net']==control
  assert r['startpoints']==('' if n==0 else prefix+f'[{n-1}]/C'),r
 if domain=='rx':
  base=f'switch_system/core/gen_input[{port}].u_input/u_fifo';tails=('u_pkt_fifo/u_rst_rd','u_reset_out')
  fan={source+'/C',f'switch_system/g[{port}].ar/D1_reg/C',f'xilinxmultiregimpl{(121,251,381)[port]}_reg/C'}
 else:
  base=f'switch_system/core/gen_output[{port}].u_output/u_fifo/u_fifo_lo';tails=('u_pkt_fifo/u_rst_wr','u_reset_in')
  fan={source+'/C',f'switch_system/g[{port}].atx/D1_reg/C',f'link_tx{port}_reg/C'}
 for tail in tails:
  dest=base+'/'+tail+'/release_pipe_reg[0]';expected_cells.add(dest);r=cells[dest]
  expected=fan|({base+'/gen_wdog.wdog_reset_reg/C'} if domain=='rx' and tail=='u_reset_out' else set())
  assert set(r['startpoints'].split(','))==expected,r
  assert r['clock_net']==dest.rsplit('/',1)[0]+'/sys_clk' and r['control_net']
  reviewed.add((source+'/C',dest+'/PRE'))
assert set(cells)==expected_cells and set(chain)==expected_chain and len(reviewed)==4
normal={}
for port,idx in enumerate((110,240,370)):
 for domain in ('rx','tx'):normal['reset_request_reg/C',f'switch_system/g[{port}].u/{domain}_reset_sync/release_pipe_reg[0]/PRE']='async_assertion_independent_local_reset_release'
 for tail in ('mailbox/sr_reg[0]/PRE','release_pipe_reg[0]/PRE'):normal['reset_request_reg/C',f'switch_system/diagnostics[{port}].bank/{tail}']='async_assertion_independent_local_reset_release'
 for dest in (f'switch_system/linktx/gen_sync[{port}].u_sync/D0_reg/D',f'xilinxmultiregimpl{idx}_reg/D'):normal[f'link_tx{port}_reg/C',dest]='independent_status_consumers_not_recombined'
j=json.loads((p/'cdc_review.json').read_text());seen=set();normal_seen=set()
for row in j['paths']:
 key=row['source'],row['destination']
 if key in normal:
  assert key not in normal_seen;normal_seen.add(key)
  assert (row['id']=='CDC-11' and row['exception']=='Max Delay Datapath Only') or (row['id']=='CDC-9' and row['review']=='tool_recognized_synchronizer'),row
  row['review']=normal[key]
 elif row['review']=='UNREVIEWED':
  assert row['id']=='CDC-10' and row['severity']=='Critical' and row['exception']=='Max Delay Datapath Only' and key in reviewed and key not in seen,row
  seen.add(key);row['review']='async_reset_assertion_aggregation_local_release_exact_routed_proof'
assert normal_seen==set(normal) and seen==reviewed
proof=dict(status='PASS_EXACT_FOUR_RESET_FANOUT_ENDPOINTS',source_digest=m['source_digest'],route_dcp_sha256=hashlib.sha256((p/'route.dcp').read_bytes()).hexdigest(),raw_cdc_sha256=hashlib.sha256((p/'cdc_details.rpt').read_bytes()).hexdigest(),structural_table_sha256=hashlib.sha256((p/'reset_fanout_v2.tsv').read_bytes()).hexdigest(),cells=cells,scope='Exact FDPE/INIT/ASYNC_REG, source release chain and reset-only cones into destination-local release; no analog/MTBF/hardware claim')
(p/'reset_fanout_proof.json').write_text(json.dumps(proof,indent=2)+'\n')
(p/'cdc_review_unreviewed.json').write_text((p/'cdc_review.json').read_text())
from collections import Counter
j['categories']=dict(Counter(r['review'] for r in j['paths']));assert not j['categories'].get('UNREVIEWED')
j.update(status='ENDPOINTS_REVIEWED_NOT_HARDWARE_SIGNOFF',exact_reset_fanout_review_count=4,panel_fanout_review_count=len(normal_seen));(p/'cdc_review.json').write_text(json.dumps(j,indent=2)+'\n');print('PASS exact4 reset cones and18 panel reset/status fanout endpoints; raw report unchanged')
