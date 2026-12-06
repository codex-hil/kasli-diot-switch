from pathlib import Path
import hashlib,json,shutil,sys
sys.path.insert(0,str(Path.cwd()/'scripts'))
from summarize_fifo_observer import summarize
r=Path('evidence/ingress-background-v1-2026-10-23')
report=json.loads((r/'summary.json').read_text());assert report['status']=='PASS'
observations={}
for label in ('baseline','2','4'):
 text=(r/f'{label}.log').read_text()
 for n in range(3):
  assert f'ASYNC counts port={n} received=16 expected=16' in text
  expected=6 if label!='baseline' and n!=0 else 0
  assert f'BACKGROUND counts port={n} received={expected}' in text
 d=summarize(text);assert len(d['instances'])==6
 for n in range(3):assert any(f'gen_input({n}):' in path for path in d['instances'])
 assert sum(v['overflow_reports'] for v in d['instances'].values())==0
 (r/f'{label}-observations.json').write_text(json.dumps(d,indent=2)+'\n')
 observations[label]={path.split('gen_input')[1].split(':')[0]:v for path,v in d['instances'].items() if 'gen_input' in path}
negative=(r/'negative.log').read_text();assert 'Duplicate broadcast detected' in negative
files=['sim/dpram_fast.vhd','sim/switch_ingress_background_tb.vhd','sim/switch_ingress_background_template.vhd','rtl/switch_system.vhd','scripts/run_ingress_background.py','scripts/make_ingress_background_test.py','scripts/make_fifo_observer.py']
audit=dict(baseline_revision='0cb35db',toolchain='GHDL LLVM, cached functional RAM, Dell isolated work library',FPGA_target='XC7A200TFFG1156-3; no synthesis/implementation in this run',configuration='3 physical MAC interfaces + disabled CPU, W8 core125MHz, RX clocks ±50ppm; no PCS',scored_unicast_per_case=48,broadcast_inputs_per_mixed_case=6,broadcast_output_copies_per_mixed_case=12,scope='Finite burst with drain. Not sustained line rate, hardware loss reproduction or 4KiB fix proof. Reuses prior UNISIM validation.',hashes={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in files},input_observations=observations)
(r/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
shutil.copy('/tmp/kasli-mixed-controls.log',r/'control-tests.log')
print(json.dumps(observations,indent=2))
