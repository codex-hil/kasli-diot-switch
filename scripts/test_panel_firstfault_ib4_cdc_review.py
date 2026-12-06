#!/usr/bin/env python3
"""Fail-closed controls for the exact KD04 routed reset-cone review; no tools/HW."""
from pathlib import Path
import json,shutil,subprocess,sys,tempfile
root=Path(__file__).resolve().parents[1];src=root/'evidence/panel3-switch-firstfault-ib4-v1-2026-10-24'
for change in ('none','primitive','chain','fanin','missing','ledger','digest','buffer'):
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)
  for name in ['source_manifest.json','reset_fanout_v2.tsv','cdc_details.rpt','route.dcp']:
   shutil.copyfile(src/name,p/name)
  shutil.copyfile(src/'cdc_review_unreviewed.json',p/'cdc_review.json')
  name='source_snapshot/build/panel3-switch-firstfault-ib4-w8/panel_diagnostic.v'
  (p/name).parent.mkdir(parents=True);shutil.copyfile(src/name,p/name)
  table=p/'reset_fanout_v2.tsv';rows=table.read_text().splitlines()
  if change=='primitive':rows[1]=rows[1].replace('FDPE','FDRE')
  elif change=='chain':
   index=next(i for i,r in enumerate(rows) if r.startswith('chain') and 'release_pipe_reg[1]\t' in r)
   fields=rows[index].split('\t');fields[-1]='';rows[index]='\t'.join(fields)
  elif change=='fanin':rows[2]+=',unexpected_data_reg/C'
  elif change=='missing':rows.pop()
  elif change=='ledger':
   ledger=json.loads((p/'cdc_review.json').read_text())
   row=next(r for r in ledger['paths'] if r['review']=='UNREVIEWED' and r['id']=='CDC-10');row['source']='unknown_reg/C'
   (p/'cdc_review.json').write_text(json.dumps(ledger))
  elif change=='buffer':
   m=json.loads((p/'source_manifest.json').read_text());m['ingress_kbytes']=2;(p/'source_manifest.json').write_text(json.dumps(m))
  elif change=='digest':
   m=json.loads((p/'source_manifest.json').read_text());m['source_digest']='0'*64;(p/'source_manifest.json').write_text(json.dumps(m))
  table.write_text('\n'.join(rows)+'\n')
  r=subprocess.run([sys.executable,str(root/'scripts/review_panel_firstfault_ib4_cdc.py'),str(p)],capture_output=True,text=True)
  assert (r.returncode==0)==(change=='none'),(change,r.stdout,r.stderr)
 print('PASS exact routed review control '+change)
