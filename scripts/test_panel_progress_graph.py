#!/usr/bin/env python3
import csv,json,shutil,tempfile
from pathlib import Path
from check_panel_progress_graph import check
src=Path(__file__).resolve().parents[1]/'evidence/panel3-switch-progress-ib4-v1-2026-10-24'
for mode in ('positive','manifest','held_source','data_source','clock','sync','reset_chain','extra','missing'):
 with tempfile.TemporaryDirectory(prefix='kd07-graph-') as tmp:
  p=Path(tmp);(p/'cdc-audit').mkdir();(p/'reports').mkdir()
  for f in ('source_manifest.json','reports/cdc_review.json','cdc-audit/cells.tsv'):shutil.copy2(src/f,p/f)
  if mode=='manifest':
   f=p/'source_manifest.json';j=json.loads(f.read_text());j['source_digest']='bad';f.write_text(json.dumps(j))
  elif mode in ('extra','missing'):
   f=p/'reports/cdc_review.json';j=json.loads(f.read_text());row=next(r for r in j['paths'] if r['review']=='UNREVIEWED' and r['id']=='CDC-15')
   if mode=='extra':j['paths'].append(dict(row,source='foreign/C'))
   else:j['paths'].remove(row)
   f.write_text(json.dumps(j))
  elif mode!='positive':
   f=p/'cdc-audit/cells.tsv';rows=list(csv.DictReader(f.open(),delimiter='\t'));fields=list(rows[0]);base='switch_system/g[0].progress_enabled.bank/mailbox/'
   tail={'held_source':'held_reg[0]','data_source':'data_reg[0]','clock':'held_reg[0]','sync':'req_sync_reg[0]','reset_chain':'sr_reg[1]'}[mode]
   row=next(r for r in rows if r['object']==base+tail)
   if mode=='clock':row['clocks']='foreign'
   elif mode=='sync':row['ASYNC_REG']='0'
   else:row['D_startpoints']='foreign/C'
   with f.open('w') as out:
    w=csv.DictWriter(out,fieldnames=fields,delimiter='\t');w.writeheader();w.writerows(rows)
  try:check(p);ok=True
  except (AssertionError,KeyError):ok=False
  assert ok==(mode=='positive'),mode
  print('PASS exact progress graph control',mode)
