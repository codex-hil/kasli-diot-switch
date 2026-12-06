#!/usr/bin/env python3
"""Freeze Python runtime dependency closure. No device access or program execution."""
import argparse,ast,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ENTRYPOINTS=('run_afxdp_single.py','run_afxdp_probe.py','run_afxdp_duplex.py','run_afxdp_cycle.py','capture_panel_counters.py','wait_panel_ready.py')
def freeze(destination):
 destination=Path(destination);destination.mkdir(exist_ok=False,parents=True)
 todo=list(ENTRYPOINTS);files={}
 while todo:
  name=todo.pop()
  if name in files:continue
  source=ROOT/'scripts'/name;raw=source.read_bytes();tree=ast.parse(raw)
  files[name]=raw
  for node in ast.walk(tree):
   candidates=[]
   if isinstance(node,ast.Import):candidates += [v.name.split('.')[0]+'.py' for v in node.names]
   if isinstance(node,ast.ImportFrom) and node.module:candidates += [node.module.split('.')[0]+'.py']
   if isinstance(node,ast.Constant) and isinstance(node.value,str) and node.value.endswith('.py'):candidates += [node.value]
   for candidate in candidates:
    if Path(candidate).name==candidate and (ROOT/'scripts'/candidate).is_file():todo.append(candidate)
 for name,raw in files.items():(destination/name).write_bytes(raw)
 pins={name:hashlib.sha256(raw).hexdigest() for name,raw in sorted(files.items())}
 # Refuse a source update racing the dependency walk/copy.
 assert all(hashlib.sha256((ROOT/'scripts'/n).read_bytes()).hexdigest()==v for n,v in pins.items())
 manifest=dict(baseline_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),protocol=4,default_protocol=2,entrypoints=list(ENTRYPOINTS),sha256=pins,scope='Python runtime scripts only. Explicit --fpga-version4/--version4. Native probe/libraries, bitstream, mapping proofs, board leases and physical validation are separate prerequisites.',dependency_method='Recursive AST local import and literal Python subprocess filename closure; no script executed by packager')
 (destination/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);a=p.parse_args();m=freeze(a.destination);print('Frozen',len(m['sha256']),'runtime scripts')
