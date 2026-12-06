#!/usr/bin/env python3
"""Readout CDC/CSR simulation; Dell only, private existing-library copy."""
import shutil,tempfile
from pathlib import Path
from ghdl_cached import r,run,flags
with tempfile.TemporaryDirectory(prefix='tx-progress-csr-') as d:
 work=Path(d)/'work';shutil.copytree(r/'evidence/ghdl-llvm/work',work)
 private=[x if not x.startswith('--workdir=') else '--workdir='+str(work) for x in flags]
 for f in ('rtl/diagnostic_snapshot.vhd','rtl/diagnostic_cfgbus.vhd','rtl/tx_progress_monitor.vhd','rtl/tx_progress_cfgbank.vhd','rtl/ethernet_port.vhd','sim/tx_progress_cfgbank_tb.vhd'):
  print(run(['-a',*private,str(r/f)]),end='')
 print(run(['-e',*private,'tx_progress_cfgbank_tb']),end='')
 text=run(['-r',*private,'tx_progress_cfgbank_tb','--assert-level=error','--stop-time=10us'])
 print(text,end='');assert 'All tests completed.' in text

 adapters=sorted((r/'adapters/satcat5').glob('*.vhd'));overrides={f.name for f in adapters}
 files=[f for f in sorted((r/'reference/satcat5/src/vhdl/common').glob('*.vhd')) if f.name not in overrides]
 files+=adapters+sorted((r/'rtl').glob('*.vhd'))
 print(run(['-i',*private,*map(str,files)]),end='')
 print(run(['-m',*private,'switch_system']),end='')
 for mode in ('false','true'):
  print(run(['-r',*private,'switch_system','-gTX_PROGRESS_DIAGNOSTICS='+mode,'--stop-time=1ns','--ieee-asserts=disable-at-0']),end='')
 print('PASS full switch elaboration with TX progress disabled/enabled; not functional whole-switch qualification')
