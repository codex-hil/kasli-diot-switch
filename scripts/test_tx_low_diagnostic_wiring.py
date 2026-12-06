#!/usr/bin/env python3
"""Offline private cached library: real low FIFO diagnostic export, no datapath edit."""
import os,shutil,tempfile
from pathlib import Path
from ghdl_cached import r,run,flags
with tempfile.TemporaryDirectory(prefix='tx-low-diag-') as d:
 work=Path(d)/'work';shutil.copytree(r/'evidence/ghdl-llvm/work',work)
 private=[x if not x.startswith('--workdir=') else '--workdir='+str(work) for x in flags]
 for name in ('fifo_priority.vhd','switch_port_tx.vhd','switch_core.vhd'):
  print(run(['-a',*private,str(r/'adapters/satcat5'/name)]),end='')
 print(run(['-a',*private,str(r/'sim/tx_low_fault_tb.vhd')]),end='')
 print(run(['-e',*private,'tx_low_fault_tb']),end='')
 for args in ([],['-gINPUT_BYTES=8'],['-gFRAME_BYTES=1518','-gKBYTES=4','-gMAX_PKTS=16'],['-gINPUT_BYTES=8','-gFRAME_BYTES=1518','-gKBYTES=4','-gMAX_PKTS=16']):
  text=run(['-r',*private,'tx_low_fault_tb',*args,'--assert-level=error','--stop-time=300us'])
  print(text,end='');assert 'All tests completed.' in text
 print('PASS actual low FIFO metadata/data reject-cause routing, first-unsafe metadata capture/freeze, byte-exact drain/recovery')
