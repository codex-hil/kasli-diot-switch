#!/usr/bin/env python3
"""Mutation controls of exact candidate proof; original evidence is read-only."""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
r=Path(__file__).resolve().parents[1];src=r/'evidence/panel3-switch-rxtx-ib4-v1-2026-10-24'
for mode in ('positive','manifest','async','init','fanout','chain','unreviewed','txclock','txcount'):
 with tempfile.TemporaryDirectory(prefix='diot-kd05-cdc-') as d:
  p=Path(d)
  for f in ('source_manifest.json','reports/remote-artifacts.sha256','reports/cdc_review.json','cdc-audit-v2/reset.tsv','cdc-audit-v2/tx-clocks.tsv'):
   dest=p/f;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src/f,dest)
  (p/'reports/route.dcp').symlink_to((src/'reports/route.dcp').resolve())
  if mode=='manifest':
   f=p/'source_manifest.json';j=json.loads(f.read_text());j['source_digest']='bad';f.write_text(json.dumps(j))
  elif mode in ('async','init','fanout','chain'):
   f=p/'cdc-audit-v2/reset.tsv';lines=f.read_text().splitlines();idx=1 if mode!='chain' else 4;v=lines[idx].split('\t')
   if mode=='async':v[4]='0'
   elif mode=='init':v[3]="1'b0"
   elif mode=='fanout':v[7]='foreign_reg/C'
   else:v[7]='foreign_reg/C'
   lines[idx]='\t'.join(v);f.write_text('\n'.join(lines)+'\n')
  elif mode=='unreviewed':
   f=p/'reports/cdc_review.json';j=json.loads(f.read_text());next(x for x in j['paths'] if x['review']=='UNREVIEWED')['source']='foreign_reg/C';f.write_text(json.dumps(j))
  elif mode in ('txclock','txcount'):
   f=p/'cdc-audit-v2/tx-clocks.tsv';lines=f.read_text().splitlines()
   if mode=='txclock':lines[1]=lines[1].rsplit('\t',1)[0]+'\tforeign_clk'
   else:lines.pop()
   f.write_text('\n'.join(lines)+'\n')
  result=subprocess.run([sys.executable,str(r/'scripts/review_panel_rxtx_cdc.py'),str(p)],capture_output=True,text=True)
  assert (result.returncode==0)==(mode=='positive'),(mode,result.stdout,result.stderr)
  print('PASS exact CDC control',mode)
