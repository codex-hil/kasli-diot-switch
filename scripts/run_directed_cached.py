#!/usr/bin/env python3
"""Rerun the compiled directed TB at another port count (compile first)."""
import os,signal,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1];d=r/'evidence/ghdl-llvm-fast'
top=os.environ.get('GHDL_TEST_TOP','switch_directed_tb')
env=dict(os.environ,LD_LIBRARY_PATH=str(r/'tools/root/usr/lib/x86_64-linux-gnu'))
for n in sys.argv[1:]:
 print(f'CONFIG top={top} P={n} W={os.environ.get("GHDL_DATA_BYTES","16")} FLOOD_OVERRIDE={os.environ.get("GHDL_FLOOD_ONLY","top-default")}',flush=True)
 completed=False
 with subprocess.Popen([str(d/top),'-gP='+n,'-gW='+os.environ.get('GHDL_DATA_BYTES','16'),*(['-gFLOOD_ONLY=true'] if os.environ.get('GHDL_FLOOD_ONLY')=='1' else []),*(['-gSTALL_CPU=true'] if os.environ.get('GHDL_STALL_CPU')=='1' else []),*(['-gBURST_FRAMES='+os.environ['GHDL_TRAFFIC_FRAMES']] if 'GHDL_TRAFFIC_FRAMES' in os.environ else []),'--assert-level=error','--ieee-asserts=disable-at-0','--stop-time=15ms','--unbuffered'],cwd=d,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True) as p:
  for line in p.stdout:
   print(line,end='',flush=True)
   if 'All tests completed.' in line:
    completed=True;os.killpg(p.pid,signal.SIGTERM);break
  rc=p.wait()
 if not completed:raise RuntimeError(f'{n} physical ports: incomplete/failed, exit={rc}')
 print(f'PASS {top} {n} physical ports + CPU',flush=True)
