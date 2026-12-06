#!/usr/bin/env python3
"""Read-only integrity check of frozen Python bundle, never imports/executes it."""
import argparse,hashlib,json,re
from pathlib import Path

def verify(directory):
 directory=Path(directory);manifest=json.loads((directory/'manifest.json').read_text())
 if manifest.get('protocol')!=4 or manifest.get('default_protocol')!=2:raise ValueError('Wrong bundle protocol')
 pins=manifest.get('sha256',{})
 if not isinstance(pins,dict) or not pins:raise ValueError('Empty/invalid bundle')
 for name,pin in pins.items():
  if not re.fullmatch(r'[A-Za-z0-9_]+\.py',name) or not isinstance(pin,str) or not re.fullmatch(r'[0-9a-f]{64}',pin):raise ValueError('Invalid bundle entry')
  p=directory/name
  if p.is_symlink() or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=pin:raise ValueError('Missing/changed bundle script: '+name)
 if {p.name for p in directory.glob('*.py')}!=set(pins):raise ValueError('Unlisted Python script')
 if not set(manifest.get('entrypoints',[]))<=set(pins):raise ValueError('Missing entrypoint')
 return len(pins)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);a=p.parse_args();print('PASS bundle integrity:',verify(a.directory),'scripts')
