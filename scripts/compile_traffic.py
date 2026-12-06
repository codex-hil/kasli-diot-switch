#!/usr/bin/env python3
"""Compile a traffic TB against the already built fast functional library."""
import shutil,sys
from ghdl_cached import r,run,flags,out
flags=[s.replace('ghdl-llvm/','ghdl-llvm-fast/') for s in flags]
top=sys.argv[1] if len(sys.argv)>1 else 'switch_traffic_tb'
print(run(['-a',*flags,str(r/'sim'/(top+'.vhd'))]),end='')
print(run(['-e',*flags,'-Werror=binding',top]),end='')
dest=r/'evidence/ghdl-llvm-fast'/top
tmp=dest.with_suffix('.new')
shutil.copy2(out/top,tmp)
tmp.replace(dest)
