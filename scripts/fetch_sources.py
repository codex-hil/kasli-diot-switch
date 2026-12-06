#!/usr/bin/env python3
"""Fetch source revisions recorded by this audit, without touching other projects."""
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
for src in json.loads((ROOT/'sources.lock.json').read_text()):
 dst=ROOT/'reference'/src['name']
 if not dst.exists():
  subprocess.run(['git','clone','--no-checkout',src['url'],str(dst)],check=True)
 got=subprocess.run(['git','-C',str(dst),'cat-file','-e',src['commit']],check=False)
 if got.returncode:
  subprocess.run(['git','-C',str(dst),'fetch','--depth','1','origin',src['commit']],check=True)
 current=subprocess.check_output(['git','-C',str(dst),'rev-parse','HEAD'],text=True).strip()
 if current!=src['commit']:
  subprocess.run(['git','-C',str(dst),'checkout','--detach',src['commit']],check=True)
 if src['name'] in ['ethernet-switch','wr-switch-hdl']:
  subprocess.run(['git','-C',str(dst),'submodule','update','--init','--depth','1'],check=True)
