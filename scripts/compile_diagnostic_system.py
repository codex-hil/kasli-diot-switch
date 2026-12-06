#!/usr/bin/env python3
"""Compile scored diagnostic-system TB against the current prepared fast library."""
import os
import shutil
import subprocess
import sys
from ghdl_cached import r, run, flags, out
subprocess.run([sys.executable, str(r/'scripts/make_diagnostic_system_test.py')], check=True)
flags = [s.replace('ghdl-llvm/', 'ghdl-llvm-fast/') for s in flags]
top = 'switch_diagnostic_system_tb'
print(run(['-a', *flags, str(r/'build/diagnostics'/f'{top}.vhd')]), end='')
print(run(['-e', *flags, '-Werror=binding', top]), end='')
dest = r/'evidence/ghdl-llvm-fast'/top
staged = dest.with_suffix('.new')
shutil.copyfile(out/top, staged)
staged.chmod(0o755)
os.replace(staged, dest)
print('PASS: compiled diagnostic-system fixture against prepared fast switch library')
