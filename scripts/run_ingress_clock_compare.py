#!/usr/bin/env python3
"""Fresh model validation, then bounded functional2/4KiB comparison; Dell only."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1];out=r/'evidence/ingress-clock-fast-2026-10-22'
out.mkdir(exist_ok=False)
model=out/'memory-model-validation.log'
with model.open('w') as f:
 result=subprocess.run([sys.executable,'scripts/test_memory_model.py'],cwd=r,stdout=f,stderr=subprocess.STDOUT)
if result.returncode or 'PASS word-wide functional SelectRAM model vs actual UNISIM' not in model.read_text():raise SystemExit('Fresh model validation failed')
(r/'evidence/memory-model-test.log').write_bytes(model.read_bytes())
report=dict(status='IN_PROGRESS',model_validation='PASS',cases={},scope='Functional logic with freshly UNISIM-validated word-wide RAM; not physical PCS/timing/hardware rootcause proof')
for size in (2,4):
 log=out/('input-'+str(size)+'k.log')
 with log.open('w') as f:
  result=subprocess.run(['timeout','180',sys.executable,'scripts/sim_ghdl.py','switch_ingress_clock_tb'],cwd=r,env=dict(os.environ,GHDL_FAST_MEMORY='1',GHDL_INGRESS_KBYTES=str(size)),stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text();passed=result.returncode==0 and 'PASS switch_ingress_clock_tb: all assertions reached completion' in text
 if not passed:report['status']='FAIL_OR_INCOMPLETE'
 report['cases'][str(size)]=dict(rc=result.returncode,status='PASS' if passed else 'FAIL_OR_INCOMPLETE',log=log.name)
 (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
 if not passed:raise SystemExit('Retained first failed/incomplete comparison; no further runs')
report['status']='PASS_FUNCTIONAL_TWO_BUFFER_CONFIGURATIONS'
report['hashes']={str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [r/'sim/switch_ingress_clock_tb.vhd',r/'sim/dpram_fast.vhd',r/'sim/dpram_model_tb.vhd',r/'rtl/switch_system.vhd']}
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
