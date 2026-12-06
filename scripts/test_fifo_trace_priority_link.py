#!/usr/bin/env python3
"""Offline private cached library: real low FIFO diagnostic export, no datapath edit."""
import os,shutil,tempfile,subprocess
from pathlib import Path
from ghdl_cached import r,run,flags
with tempfile.TemporaryDirectory(prefix='tx-low-diag-') as d:
 work=Path(d)/'work';shutil.copytree(r/'evidence/ghdl-llvm/work',work)
 private=[x if not x.startswith('--workdir=') else '--workdir='+str(work) for x in flags]
 for name in ('rtl/cdc_snapshot.vhd','rtl/fifo_event_trace.vhd','rtl/fifo_trace_row_reader.vhd','rtl/fifo_trace_session_guard.vhd','rtl/fifo_trace_transport.vhd','adapters/satcat5/fifo_packet.vhd'):
  print(run(['-a',*private,str(r/name)]),end='')
 for name in ('fifo_priority.vhd','switch_port_tx.vhd','switch_core.vhd'):
  print(run(['-a',*private,str(r/'adapters/satcat5'/name)]),end='')
 print(run(['-a',*private,str(r/'sim/fifo_trace_priority_link_tb.vhd')]),end='')
 print(run(['-e',*private,'fifo_trace_priority_link_tb']),end='')
 for args in ([],['-gOUT_HALF_NS=5']):
  text=run(['-r',*private,'fifo_trace_priority_link_tb',*args,'--assert-level=error','--stop-time=180us'])
  print(text,end='');assert 'All tests completed.' in text
 print('PASS controlled-stall and paced nonstalled real low FIFO models; not actual EKF wire trace')
