#!/usr/bin/env python3
"""Replay paired OOC resources and exact retained-counter reset-domain separation."""
import csv,hashlib,json,re
from pathlib import Path
r=Path(__file__).resolve().parents[1];versions={}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for v in ('v1','v2'):
 p=r/f'evidence/rx-spacing-logic-synth-{v}-2026-10-25';m=json.loads((p/'inputs.json').read_text())
 for name,h in m['files'].items():assert digest(p/name)==h,name
 for name,h in json.loads((p/'artifact_manifest.json').read_text()).items():assert digest(p/name)==h,name
 assert int((p/'remote.exit').read_text())==int((p/'reset_review.exit').read_text())==0
 assert 'PAIRED_RX_SPACING_LOGIC_SYNTHESIS_COMPLETE' in (p/'console.txt').read_text()
 assert 'RX_SPACING_REGISTER_RESET_INVENTORY_COMPLETE' in (p/'reset_console.txt').read_text()
 modes={}
 for enabled in ('false','true'):
  q=p/'results'/enabled;s=(q/'utilization.rpt').read_text();assert 'xc7a200tffg1156-3' in s and 'Synthesized' in s
  resources={k:int(re.search(r'\| '+re.escape(label)+r'\s*\|\s*(\d+)\s*\|',s)[1]) for k,label in [('lut','Slice LUTs*'),('ff','Slice Registers'),('bram36_tiles','Block RAM Tile'),('dsp','DSPs')]}
  cdc={id:dict(severity=sev,count=int(count)) for id,sev,count in re.findall(r'^(CDC-\d+)\s+(\w+)\s+(\d+)\s+.+$',(q/'cdc.rpt').read_text(),re.M)}
  modes[enabled]=dict(resources=resources,cdc=cdc,checkpoint_sha256=digest(q/'synth.dcp'))
 delta={k:modes['true']['resources'][k]-modes['false']['resources'][k] for k in modes['true']['resources']}
 rows=list(csv.DictReader((p/'reset-review/registers.tsv').open(),delimiter='\t'));by={x['cell']:x for x in rows};assert len(by)==len(rows)==delta['ff']
 retained=[x for x in rows if re.search(r'/total_reg\[\d+\]\[\d+\]$',x['cell'])];assert len(retained)==2112
 direct=[x['cell'] for x in retained if '/pr_reg[1]/C' in x['ce_startpoints']]
 mismatches=[]
 for x in retained:
  assert '/hr_reg[1]/C' in x['reset_startpoints']
  for start in filter(None,x['ce_startpoints'].split(',')):
   src=by.get(start.rsplit('/',1)[0])
   if src is None or src['clock']!=x['clock'] or src['reset_startpoints']!=x['reset_startpoints']:mismatches.append(dict(destination=x['cell'],source=start))
 if v=='v1':assert len(direct)==2112 and mismatches
 else:
  assert not direct and not mismatches
  for port in range(3):
   base=f'dut/g[{port}].u/spacing_on.monitor/'
   for i,source in ((0,'pr_reg[1]'),(1,'guard_sync_reg[0]')):
    a=by[base+f'guard_sync_reg[{i}]'];assert a['ASYNC_REG']=='1' and a['clock']==f'rx{port}' and a['d_startpoints']==base+source+'/C' and a['reset_startpoints']==base+'hr_reg[1]/C'
 # Added CDC10s are explicitly retained, not waived as a global pass.
 assert modes['true']['cdc']['CDC-10']['count']-modes['false']['cdc']['CDC-10']['count']==3
 versions[v]=dict(inputs_revision=m['revision'],modes=modes,delta=delta,retained_counter_ffs=len(retained),direct_pair_reset_to_counter_ce=len(direct),counter_ce_reset_mismatches=len(mismatches),register_rows=len(rows),counter_ce_domain_check='REQUIRES_REPAIR' if mismatches else 'STRUCTURE_VERIFIED',physical_signoff=False)
assert versions['v1']['modes']['false']['resources']==versions['v2']['modes']['false']['resources']
p=r/'evidence/rx-spacing-unit-v4-2026-10-25';u=json.loads((p/'summary.json').read_text());assert u['status']=='PASS'
for name,h in u['source_sha256'].items():assert digest(r/name)==h,name
assert 'PASS eight invalidation phases' in (p/'directed.log').read_text()
match=re.search(r'SNAPSHOTS count=(\d+) frames=(\d+) pairs=(\d+)',(p/'snapshot-stress.log').read_text());assert match and tuple(map(int,match.groups()))==(63,200,199)
q=r/'evidence/rx-spacing-integration-v4-2026-10-25';s=json.loads((q/'summary.json').read_text());assert s['status']=='PASS' and set(s['cases'])=={'cfgbank','system'}
for name,h in s['source_sha256'].items():assert digest(r/name)==h,name
for name in s['cases']:assert s['cases'][name]['passed'] and 'All tests completed.' in (q/(name+'.log')).read_text()
f=r/'evidence/rx-spacing-unit-v3-2026-10-25';failed=json.loads((f/'summary.json').read_text());assert failed['status']=='FAIL_OR_INCOMPLETE'
for name,h in failed['source_sha256'].items():assert digest(f/'source_snapshot'/name)==h,name
assert failed['source_sha256']['rtl/rx_spacing_monitor.vhd']==u['source_sha256']['rtl/rx_spacing_monitor.vhd']
result=dict(status='PASS_GUARDED_COUNTER_CE_STRUCTURE_AND_LOGICAL_TESTS_NOT_HARDWARE_QUALIFIED',toolchain='Vivado2025.2/GHDL4.1 LLVM18.1.8 on Dell',fpga='xc7a200tffg1156-3',configuration='Paired logicalP3/W8/4KiB switch,CPU initially off,extended diagnostics+trace0; no PCS/GTP/pinout/full-board timing',versions=versions,guard_unit=dict(invalidation_phases=8,coherent_snapshots=63,frames=200,pairs=199,integration='PASS',preserved_v3_failure='testbench duplicate settling wait; same RTL as corrected V4'),limits=['Synthesis only, no placement/routing or implementation timing signoff','Raw CDC reports retain3newCritical mailbox reset paths pending physical qualification','RDC counter CE separation is structural; no analog metastability/glitch/MTBF proof','Platform RX-reset tap and versioned telemetry not wired/deployed; retained KD08 unchanged'])
out=r/'evidence/rx-spacing-logic-synth-v2-2026-10-25/audit.json';out.write_text(json.dumps(result,indent=2)+'\n');print(result['status']);print(json.dumps(versions['v2']['delta']))
