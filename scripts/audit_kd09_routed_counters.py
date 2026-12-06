#!/usr/bin/env python3
"""Exact routed RX lifetime-counter CE/reset structure; not a global CDC waiver."""
import csv,hashlib,json,re,sys
from pathlib import Path
out=Path(sys.argv[1]);rows=list(csv.DictReader((out/'reset-review/registers.tsv').open(),delimiter='\t'))
by={x['cell']:x for x in rows};assert len(by)==len(rows)==9666
retained=[x for x in rows if re.search(r'/total_reg\[\d+\]\[\d+\]$',x['cell'])];assert len(retained)==2112
for x in retained:
 assert '/hr_reg[1]/C' in x['reset_startpoints']
 assert '/pr_reg[1]/C' not in x['ce_startpoints']
 for start in filter(None,x['ce_startpoints'].split(',')):
  src=by[start.rsplit('/',1)[0]]
  assert src['clock']==x['clock'] and src['reset_startpoints']==x['reset_startpoints'],(x['cell'],start)
guards=[]
for port in range(3):
 base=f'switch_system/g[{port}].u/spacing_on.monitor/'
 clock=by[base+'total_reg[0][0]']['clock']
 for i,source in ((0,'pr_reg[1]'),(1,'guard_sync_reg[0]')):
  row=by[base+f'guard_sync_reg[{i}]']
  assert row['ASYNC_REG']=='1' and row['clock']==clock
  assert row['reset_startpoints']==base+'hr_reg[1]/C' and row['d_startpoints']==base+source+'/C'
  guards.append(row['cell'])
 for i in (0,1):
  row=by[base+f'pr_reg[{i}]']
  assert f'pma_a7_gtp_basex{port}_rx_init_rx_reset0_reg/C' in row['reset_startpoints']
  assert f'FDPE_{4*port+3}/C' in row['reset_startpoints']
log=(out/'reset-review.log').read_text();assert 'RX_SPACING_REGISTER_RESET_INVENTORY_COMPLETE' in log and 'ERROR:' not in log
route=hashlib.sha256((out/'route.dcp').read_bytes()).hexdigest()
assert route=='46ae15eb6e016316ded997fddfc59e7d600159b3e10a1c9f3465cb6791a5afb2'
result={'status':'PASS_ROUTED_RX_COUNTER_CE_RESET_SEPARATION_ONLY','route_sha256':route,'register_rows':len(rows),'retained_counter_ffs':len(retained),'counter_ce_reset_mismatches':0,'direct_pair_reset_to_counter_ce':0,'guard_flops':guards,'inventory_sha256':hashlib.sha256((out/'reset-review/registers.tsv').read_bytes()).hexdigest(),'toolchain':'Dell Vivado2025.2 read-only exact routed checkpoint','FPGA':'xc7a200tffg1156-3','configuration':'3SFP,W8,4KiB,CPUdisabled,KD09+trace0','limits':['Raw CDC/reset endpoint and trace RAM/control physical review still separate','No analog metastability/glitch/MTBF or hardware proof']}
(out/'routed_counter_reset_audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
