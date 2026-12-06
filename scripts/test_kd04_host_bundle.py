#!/usr/bin/env python3
"""Offline bundle integrity + isolated CLI entrypoint controls; no hardware access."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
from verify_kd04_host_bundle import verify
root=Path(__file__).resolve().parents[1];bundle=root/'evidence/kd04-host-bundle-2026-10-23/runtime'
assert verify(bundle)==29
for kind in ('changed','missing','extra','path','symlink'):
 with tempfile.TemporaryDirectory() as t:
  d=Path(t)/'bundle';shutil.copytree(bundle,d)
  p=d/'capture_panel_counters.py'
  if kind=='changed':p.write_text(p.read_text()+'\n# changed\n')
  elif kind=='missing':p.unlink()
  elif kind=='extra':(d/'unexpected.py').write_text('')
  elif kind=='symlink':p.unlink();p.symlink_to(bundle/'capture_panel_counters.py')
  else:
   m=json.loads((d/'manifest.json').read_text());m['sha256']['../escape.py']='0'*64;(d/'manifest.json').write_text(json.dumps(m))
  try:verify(d)
  except ValueError:pass
  else:raise AssertionError(kind)
 print('PASS rejected '+kind)
# Help resolves real imports using only the frozen scripts plus Python stdlib.
# No --execute, device operations or native probe run. -B avoids writing pycache.
for entry in json.loads((bundle/'manifest.json').read_text())['entrypoints']:
 r=subprocess.run([sys.executable,'-B',str(bundle/entry),'--help'],cwd='/tmp',capture_output=True,text=True,timeout=10)
 assert r.returncode==0,(entry,r.stderr)
 assert ('--version' if entry in ('capture_panel_counters.py','wait_panel_ready.py') else '--fpga-version') in r.stdout
 print('PASS isolated help '+entry)
assert verify(bundle)==29
print('PASS host bundle integrity, five negative controls and six isolated entrypoints')
