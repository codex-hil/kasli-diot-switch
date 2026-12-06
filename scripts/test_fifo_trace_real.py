#!/usr/bin/env python3
"""Offline private cached library: real low FIFO diagnostic export, no datapath edit."""
import os,shutil,tempfile,subprocess
from pathlib import Path
from ghdl_cached import r,run,flags
with tempfile.TemporaryDirectory(prefix='tx-low-diag-') as d:
 work=Path(d)/'work';shutil.copytree(r/'evidence/ghdl-llvm/work',work)
 private=[x if not x.startswith('--workdir=') else '--workdir='+str(work) for x in flags]
 print(run(['-a',*private,str(r/'rtl/fifo_event_trace.vhd')]),end='')
 print(run(['-a',*private,str(r/'adapters/satcat5/fifo_packet.vhd')]),end='')
 for name in ('fifo_priority.vhd','switch_port_tx.vhd','switch_core.vhd'):
  print(run(['-a',*private,str(r/'adapters/satcat5'/name)]),end='')
 print(run(['-a',*private,str(r/'sim/fifo_trace_real_tb.vhd')]),end='')
 print(run(['-e',*private,'fifo_trace_real_tb']),end='')
 for args in ([],['-gSTALL=false'],['-gTRACE_ON=false'],['-gTRACE_ON=false','-gSTALL=false'],['-gOUT_HALF_NS=5'],['-gOUT_HALF_NS=5','-gSTALL=false'],['-gEXTRA_DRAIN=true'],['-gEXTRA_DRAIN=true','-gOUT_HALF_NS=5']):
  text=run(['-r',*private,'fifo_trace_real_tb',*args,'--assert-level=error','--stop-time=180us'])
  print(text,end='');assert 'All tests completed.' in text
 print('PASS controlled-stall and paced nonstalled real low FIFO models; not actual EKF wire trace')

 for arg,marker in (('-gINPUT_BYTES=4','EVENT_TRACE qualified only'),('-gKBYTES=2','EVENT_TRACE qualified only'),('-gMAX_PKTS=8','EVENT_TRACE qualified only'),('-gREQUEST_PRECOMMIT=true','EVENT_TRACE precommit not qualified')):
  try:run(['-r',*private,'fifo_trace_real_tb',arg,'--assert-level=error','--stop-time=180us'])
  except subprocess.CalledProcessError as error:
   assert marker in error.output,(arg,error.output)
   print('PASS expected scope rejection '+arg)
  else:raise AssertionError('Unsupported trace scope admitted '+arg)
