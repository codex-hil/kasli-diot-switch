#!/usr/bin/env python3
"""Run upstream SatCat5 tests using actual 7-series UNISIM functional models."""
import os
import signal
from pathlib import Path
import subprocess
import sys
active_child=[None]
def terminate_owned(signum,frame):
 child=active_child[0]
 if child is not None and child.poll() is None:
  try:os.killpg(child.pid,signal.SIGTERM)
  except ProcessLookupError:pass
 raise SystemExit(128+signum)
signal.signal(signal.SIGTERM,terminate_owned)
ROOT=Path(__file__).resolve().parents[1]
TOOLS=ROOT/'tools/root/usr'
BACKEND=os.environ.get('GHDL_BACKEND','llvm')
GHDL=TOOLS/('bin/ghdl-'+BACKEND)
VHDL=Path('/srv/codex-hil-data/toolchains/amd/Xilinx/2025.2/Vivado/data/vhdl/src/unisims')
FAST=os.environ.get('GHDL_FAST_MEMORY')=='1'
OUT=ROOT/('evidence/ghdl-'+BACKEND+('-fast' if FAST else ''))
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'unisim').mkdir(exist_ok=True)
(OUT/'work').mkdir(exist_ok=True)
env=dict(os.environ,LD_LIBRARY_PATH=str(TOOLS/'lib/x86_64-linux-gnu'),LIBRARY_PATH=str(TOOLS/'lib/x86_64-linux-gnu'))
flags=['--std=93c','-frelaxed','--ieee=synopsys']
if BACKEND=='llvm': flags += ['-O2']
def call(args):
 print('RUN', ' '.join(str(x) for x in (args if len(args)<24 else [*args[:8],f'...({len(args)} arguments)'])),flush=True)
 subprocess.run([str(GHDL),*map(str,args)],cwd=OUT,env=env,check=True)
# Build a private IEEE library including VITAL (not shipped in distro GHDL).
(OUT/'ieee').mkdir(exist_ok=True)
flags += ['-Pieee']
ieee_src=TOOLS/'lib/ghdl/src/ieee'
for name in ['std_logic_1164','numeric_std']:
 for suffix in ['.vhdl','-body.vhdl']:
  call(['-a',*flags,'--work=ieee','--workdir=ieee',ieee_src/'v93'/(name+suffix)])
for name in ['math_real','math_complex']:
 for suffix in ['.vhdl','-body.vhdl']:
  call(['-a',*flags,'--work=ieee','--workdir=ieee',ieee_src/(name+suffix)])
for name in ['std_logic_textio','std_logic_arith','std_logic_unsigned','std_logic_misc','std_logic_misc-body']:
 call(['-a',*flags,'--work=ieee','--workdir=ieee',TOOLS/'lib/ghdl/src/synopsys'/(name+'.vhdl')])
for name in ['vital_timing','vital_timing-body','vital_primitives','vital_primitives-body']:
 call(['-a',*flags,'--work=ieee','--workdir=ieee',ROOT/'tools/vital95'/(name+'.vhdl')])
call(['-a',*flags,'--work=unisim','--workdir=unisim',VHDL/'unisim_VPKG.vhd',VHDL/'unisim_retarget_VCOMP.vhd'])
call(['-i',*flags,'--work=unisim','--workdir=unisim',*sorted((VHDL/'primitive').glob('*.vhd')),*sorted((VHDL/'retarget').glob('*.vhd'))])
base=ROOT/'reference/satcat5'
files=[*sorted((base/'src/vhdl/common').glob('*.vhd')),base/'src/vhdl/xilinx/7series_mem.vhd',base/'src/vhdl/xilinx/7series_sync.vhd',*sorted((base/'sim/vhdl').glob('*.vhd'))]
files += sorted((ROOT/'scripts').glob('switch_core_*p_tb.vhd'))
files = [f for f in files if f.name not in ['switch_core.vhd','fifo_priority.vhd','switch_port_tx.vhd','eth_statistics.vhd','mac_core.vhd','switch_port_rx.vhd','tcam_table.vhd','tcam_core.vhd','fifo_smol_async.vhd','fifo_packet.vhd','eth_frame_check.vhd','mac_lookup.vhd','7series_sync.vhd']]
files += sorted((ROOT/'adapters/satcat5').glob('*.vhd'))
files += sorted((ROOT/'rtl').glob('*.vhd'))
files += [ROOT/'sim/switch_directed_tb.vhd',ROOT/'sim/ingress_fifo_capacity_tb.vhd',ROOT/'sim/switch_ingress_clock_tb.vhd']
call(['-i',*flags,'--workdir=work','-Punisim',*files])
compile_only='--compile-only' in sys.argv
tops=[a for a in sys.argv[1:] if a!='--compile-only'] or ['switch_core_tb']
if FAST:
 if 'PASS word-wide' not in (ROOT/'evidence/memory-model-test.log').read_text():
  raise RuntimeError('Validate word RAM against UNISIM before using accelerated simulation')
 for top in tops: call(['-m',*flags,'--workdir=work','-Punisim',top])
 call(['-a',*flags,'--workdir=work','-Punisim',ROOT/'sim/dpram_fast.vhd'])
 print('Functional simulation using word-wide SelectRAM model; synthesis still uses unmodified7-series primitives',flush=True)
for top in tops:
 call(['-e' if FAST else '-m',*flags,'--workdir=work','-Punisim',top])
 if compile_only: continue
 args=[str(GHDL),'-r',*flags,'--workdir=work','-Punisim',top,'--assert-level=error','--stop-time=15ms','--ieee-asserts=disable-at-0','--unbuffered']
 if top=='switch_ingress_clock_tb': args += ['-gIBUF_KBYTES='+os.environ.get('GHDL_INGRESS_KBYTES','2')]
 if top=='switch_directed_tb': args += ['-gP='+os.environ.get('GHDL_PORTS','2')]
 print('RUN', ' '.join(args),flush=True)
 completed=False
 with subprocess.Popen(args,cwd=OUT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,start_new_session=True) as proc:
  active_child[0]=proc
  for line in proc.stdout:
   print(line,end='',flush=True)
   if 'All tests completed.' in line:
    completed=True
    os.killpg(proc.pid, signal.SIGTERM)
    break
  code=proc.wait();active_child[0]=None
 if not completed:
  raise RuntimeError(f'{top}: no completion marker (exit={code}); not a PASS')
 print(f'PASS {top}: all assertions reached completion; stopped idle simulation',flush=True)
