#!/usr/bin/env python3
"""Review exactly three reset-only CDC endpoints against routed structural evidence."""
import csv,hashlib,json,sys
from pathlib import Path
SOURCE='switch_system/g[2].u/rx_reset_sync/release_pipe_reg[8]'
BASE='switch_system/core/gen_input[2].u_input/u_fifo'
DESTINATIONS=[BASE+'/u_pkt_fifo/u_rst_rd/release_pipe_reg[0]',BASE+'/u_reset_out/release_pipe_reg[0]','switch_system/stats/gen_stats[2].blk_stats.u_stats/u_stats/u_snapshot_rx/dst_reset/release_pipe_reg[0]']

def validate(rows):
 cells={r['object']:r for r in rows if r['kind']=='cell'}
 chain={r['object']:r for r in rows if r['kind']=='chain'}
 prefix=SOURCE.rsplit('[',1)[0]
 assert len(rows)==13 and len(cells)==4 and len(chain)==9
 assert set(cells)=={SOURCE,*DESTINATIONS}
 for row in rows:
  assert row['primitive']=='FDPE' and row['INIT']=="1'b1" and row['ASYNC_REG']=='1',row
 clock='switch_system/g[2].u/rx_reset_sync/p2_eth_rx_clk'
 control='switch_system/g[2].u/rx_reset_sync/AS[0]'
 assert cells[SOURCE]['clock_net']==clock and cells[SOURCE]['control_net']==control and cells[SOURCE]['startpoints']=='rst'
 for n in range(9):
  row=chain[prefix+f'[{n}]']
  assert row['clock_net']==clock and row['control_net']==control
  assert row['startpoints']==('' if n==0 else prefix+f'[{n-1}]/C'),row
 common={SOURCE+'/C','switch_system/g[2].ar/D1_reg/C','xilinxmultiregimpl351_reg/C'}
 for dest in DESTINATIONS:
  row=cells[dest];expected=common|({BASE+'/gen_wdog.wdog_reset_reg/C'} if dest==DESTINATIONS[1] else set())
  assert set(row['startpoints'].split(','))==expected,row
  assert row['clock_net']==dest.rsplit('/',1)[0]+'/sys_clk',row
  assert row['control_net'],row
 return cells

def main():
 d=Path(sys.argv[1]);m=json.loads((d/'source_manifest.json').read_text());assert m['physical_ports']==11 and m['cpu_enabled'] is True
 top=d/'source_snapshot/build/full-11-wrap-learning/switch_top.v'
 assert hashlib.sha256(top.read_bytes()).hexdigest()==m['files']['build/full-11-wrap-learning/switch_top.v']
 assert 'assign rxup2 = xilinxmultiregimpl351;' in top.read_text()
 rows=list(csv.DictReader((d/'reset_fanout.tsv').open(),delimiter='\t'));cells=validate(rows)
 j=json.loads((d/'cdc_review.json').read_text());seen=set()
 for row in j['paths']:
  if row['review']!='UNREVIEWED':continue
  assert row['id']=='CDC-10' and row['severity']=='Critical' and row['exception']=='Max Delay Datapath Only',row
  assert row['source']==SOURCE+'/C' and row['destination'].endswith('/PRE'),row
  dest=row['destination'].removesuffix('/PRE');assert dest in DESTINATIONS and dest not in seen;seen.add(dest)
  row['review']='async_reset_assertion_aggregation_local_release'
 assert seen==set(DESTINATIONS)
 proof={'status':'PASS_EXACT_RESET_FANOUT_STRUCTURE','source_digest':m['source_digest'],'route_dcp_sha256':hashlib.sha256((d/'route.dcp').read_bytes()).hexdigest(),'raw_cdc_sha256':hashlib.sha256((d/'cdc_details.rpt').read_bytes()).hexdigest(),'audit_table_sha256':hashlib.sha256((d/'reset_fanout.tsv').read_bytes()).hexdigest(),'cells':cells,'scope':'Async reset assertion plus destination-local synchronized release; no numeric MTBF, analog/startup or board signoff'}
 (d/'reset_fanout_proof.json').write_text(json.dumps(proof,indent=2)+'\n')
 j['status']='ENDPOINTS_REVIEWED_NOT_HARDWARE_SIGNOFF';j['categories']['async_reset_assertion_aggregation_local_release']+=3;j['categories']['UNREVIEWED']=0
 j['exact_reset_fanout_review_count']=3
 (d/'cdc_review.json').write_text(json.dumps(j,indent=2)+'\n')
 print('PASS exact three endpoints; original critical findings and reports unchanged')
if __name__=='__main__':main()
