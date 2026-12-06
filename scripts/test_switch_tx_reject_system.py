#!/usr/bin/env python3
"""Private current-source library, real whole-switch extended TX CSR pressure."""
import os,shutil,tempfile,subprocess
from pathlib import Path
from ghdl_cached import r,run,flags
with tempfile.TemporaryDirectory(prefix='tx-reject-system-') as d:
 work=Path(d)/'work';shutil.copytree(r/'evidence/ghdl-llvm-fast/work',work)
 private=[x.replace('ghdl-llvm/','ghdl-llvm-fast/') if not x.startswith('--workdir=') else '--workdir='+str(work) for x in flags]
 adapters=sorted((r/'adapters/satcat5').glob('*.vhd'));names={f.name for f in adapters}
 files=[f for f in sorted((r/'reference/satcat5/src/vhdl/common').glob('*.vhd')) if f.name not in names]
 files+=adapters+sorted((r/'rtl').glob('*.vhd'))+[r/'sim/switch_tx_reject_system_tb.vhd',r/'sim/switch_tx_overflow_system_tb.vhd']
 print(run(['-i',*private,*map(str,files)]),end='')
 for top in ('switch_tx_reject_system_tb','switch_tx_overflow_system_tb'):print(run(['-m',*private,top]),end='')
 print(run(['-a',*private,str(r/'sim/dpram_fast.vhd')]),end='')
 for top in ('switch_tx_reject_system_tb','switch_tx_overflow_system_tb'):
  print(run(['-e',*private,top]),end='')
  args=['-gW=8'] if top=='switch_tx_reject_system_tb' else []
  result=run(['-r',*private,top,*args,'--assert-level=error','--stop-time=400us'])
  print(result,end='');assert 'All tests completed.' in result
  print('PASS whole-switch diagnostic mode '+top)
 print('PASS extended W8 TX cause/first-state CSR and legacy TX bank compatibility')
