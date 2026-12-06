#!/usr/bin/env python3
"""Standalone monitor RTL simulation; execute on Dell through dell-build."""
import shutil,tempfile
from pathlib import Path
from ghdl_cached import r,run,flags
with tempfile.TemporaryDirectory(prefix='tx-progress-') as d:
 work=Path(d)/'work';shutil.copytree(r/'evidence/ghdl-llvm/work',work)
 private=[x if not x.startswith('--workdir=') else '--workdir='+str(work) for x in flags]
 for f in ('rtl/cdc_snapshot.vhd','rtl/fifo_trace_row_reader.vhd','rtl/fifo_trace_session_guard.vhd','rtl/fifo_trace_transport.vhd','rtl/fifo_trace_cfgbank.vhd','sim/fifo_trace_cfgbank_tb.vhd'):
  print(run(['-a',*private,str(r/f)]),end='')
 print(run(['-e',*private,'fifo_trace_cfgbank_tb']),end='')
 text=run(['-r',*private,'fifo_trace_cfgbank_tb','--assert-level=error','--stop-time=20us'])
 print(text,end='');assert 'All tests completed.' in text
