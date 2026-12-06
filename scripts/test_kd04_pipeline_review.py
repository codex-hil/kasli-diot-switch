#!/usr/bin/env python3
"""Mutation controls for actual mixed-simulation byte/reference replay; no I/O to HW."""
from pathlib import Path
import subprocess,sys,tempfile,shutil
root=Path(__file__).resolve().parents[1]
source=root/'evidence/kd04-pipeline-mixed-v1-2026-10-23/results'
review=root/'scripts/review_kd04_pipeline.py'
def run(path):
 return subprocess.run([sys.executable,str(review),str(path)],capture_output=True,text=True).returncode
assert run(source)==0
for name in ('metadata','counter','generation','invalid_valid','reserved','truncated'):
 with tempfile.TemporaryDirectory() as t:
  p=Path(t);shutil.copy(source/'expected.txt',p/'expected.txt')
  raw=bytearray(map(int,(source/'kd04-bytes.txt').read_text().split()))
  if name=='metadata':raw[18+64]^=1 # canonical field changes: compare must reject
  elif name=='counter':raw[18]^=1
  elif name=='generation':raw[6]^=1
  elif name=='invalid_valid':raw[235+5]|=128
  elif name=='reserved':raw[18+64+6]|=1<<5 # reserved metadata bit53
  else:raw.pop()
  if name!='truncated':
   packet=235 if name=='invalid_valid' else 0
   checksum=0
   for b in raw[packet:packet+234]:checksum^=b
   raw[packet+234]=checksum # do not rely only on checksum corruption
  (p/'kd04-bytes.txt').write_text('\n'.join(map(str,raw))+'\n')
  assert run(p)!=0,name
 print('PASS replay rejected '+name)
print('PASS actual KD04 replay and six negative controls')
