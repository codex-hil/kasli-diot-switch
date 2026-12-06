#!/usr/bin/env python3
"""Run intentional PHY-error injection, allowing only its exact diagnostic report.

GHDL continues severity-error reports so the expected SatCat5 'Input interface
error' can be observed. Every other severity-error report/assertion is rejected;
testbench integrity assertions remain severity-failure and stop immediately.
"""
import argparse
import os
from pathlib import Path
import signal
import subprocess

r=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--ports',type=int,default=2)
p.add_argument('--width',type=int,default=4)
p.add_argument('--flood-only',action='store_true')
a=p.parse_args()
exe=r/'evidence/ghdl-llvm-fast/switch_rx_error_tb'
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
args=[str(exe),f'-gP={a.ports}',f'-gW={a.width}',
      '-gFLOOD_ONLY='+str(a.flood_only).lower(),'--assert-level=failure',
      '--ieee-asserts=disable-at-0','--stop-time=500us','--unbuffered']
print('CONFIG',a,'expected injected PHY diagnostic only; other error assertions remain gates',flush=True)
complete=False;unexpected=None;diagnostics=0
with subprocess.Popen(args,cwd=exe.parent,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                      text=True,start_new_session=True) as proc:
 for line in proc.stdout:
  print(line,end='',flush=True)
  if '(assertion error)' in line or '(report error)' in line:
   if '(report error): Input interface error' in line and line.rstrip().endswith('Input interface error'):
    diagnostics+=1
   else:
    unexpected=line.strip();os.killpg(proc.pid,signal.SIGTERM);break
  if 'All tests completed.' in line:
   complete=True;os.killpg(proc.pid,signal.SIGTERM);break
 code=proc.wait()
if unexpected or not complete:
 raise RuntimeError(f'Incomplete/failed RX_ER regression:exit={code},unexpected={unexpected}')
print(f'PASS RX_ER P={a.ports} W={a.width} FLOOD_ONLY={a.flood_only};expected PHY diagnostics={diagnostics}',flush=True)
