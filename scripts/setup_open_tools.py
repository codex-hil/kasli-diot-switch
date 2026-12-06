#!/usr/bin/env python3
"""Extract pinned Ubuntu24 tools in this project; no sudo or shared image edits."""
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.parse
import urllib.request
ROOT=Path(__file__).resolve().parents[1]
lock=json.loads((ROOT/'toolchains.lock.json').read_text())
packages=ROOT/'tools/debs';packages.mkdir(parents=True,exist_ok=True)
private=ROOT/'tools/root';private.mkdir(parents=True,exist_ok=True)
for item in lock['debian_packages']:
 p=packages/item['filename']
 if not p.exists():
  name,version,_=urllib.parse.unquote(p.name).split('_',2)
  subprocess.run(['apt-get','download',f'{name}={version}'],cwd=packages,check=True)
 if hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:
  raise RuntimeError(f'Package hash mismatch: {p}')
 subprocess.run(['dpkg-deb','-x',str(p),str(private)],check=True)
lib=private/'usr/lib/x86_64-linux-gnu'
for name,target in [('libLLVM-18.so.18.1','libLLVM.so.18.1'),('libz.so','/usr/lib/x86_64-linux-gnu/libz.so.1')]:
 p=lib/name
 if not p.is_symlink() and not p.exists():p.symlink_to(target)
vital=ROOT/'tools/vital95';vital.mkdir(exist_ok=True)
for item in lock['vital95']:
 p=vital/item['filename']
 if not p.exists():
  url=f"https://raw.githubusercontent.com/ghdl/ghdl/{lock['vital_source_commit']}/libraries/vital95/{p.name}"
  p.write_bytes(urllib.request.urlopen(url).read())
 if hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:
  raise RuntimeError(f'VITAL hash mismatch: {p}')
print('Verified private tool packages and VITAL sources; system GCC/zlib required for LLVM linking')
