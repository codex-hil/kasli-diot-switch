#!/usr/bin/env python3
import shutil,tempfile
from pathlib import Path
from ghdl_cached import r,run,flags
with tempfile.TemporaryDirectory(prefix='tx-progress-reset-') as d:
 work=Path(d)/'work';shutil.copytree(r/'evidence/ghdl-llvm/work',work)
 private=[x if not x.startswith('--workdir=') else '--workdir='+str(work) for x in flags]
 for f in ('rtl/tx_progress_monitor.vhd','rtl/ethernet_port.vhd','sim/ethernet_tx_progress_reset_tb.vhd'):
  print(run(['-a',*private,str(r/f)]),end='')
 print(run(['-e',*private,'ethernet_tx_progress_reset_tb']),end='')
 text=run(['-r',*private,'ethernet_tx_progress_reset_tb','--assert-level=error','--stop-time=5us'])
 print(text,end='');assert 'All tests completed.' in text
