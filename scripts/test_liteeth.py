#!/usr/bin/env python3
"""Run pinned upstream digital BASE-X tests and explicit forced BASE-X tests."""
import subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1]
modules=['test.test_pcs_1000basex','test.test_basex_status','test.test_basex_boundary',
 'test.test_a7_1000basex','test.test_basex_refclk','test.test_basex_pma']
subprocess.run([sys.executable,'-m','unittest','-v',*modules],cwd=r/'reference/liteeth',check=True)
subprocess.run([sys.executable,str(r/'scripts/test_basex_forced.py')],check=True)
