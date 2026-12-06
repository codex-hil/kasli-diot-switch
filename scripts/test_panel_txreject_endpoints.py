#!/usr/bin/env python3
import csv,json,shutil,tempfile
from pathlib import Path
from review_panel_txreject_endpoints import check
csv.field_size_limit(20000000)
src=Path(__file__).resolve().parents[1]/'evidence/panel3-switch-txreject-ib4-v1-2026-10-24'
for mode in ('positive','manifest','chain','reset','async','init','status_chain','clock','txcount','extra_endpoint','missing_endpoint'):
 with tempfile.TemporaryDirectory(prefix='kd06-endpoints-') as d:
  p=Path(d);(p/'cdc-audit').mkdir();(p/'reports').mkdir()
  for f in ('source_manifest.json','reports/cdc_review.json','cdc-audit/cells-v2.tsv'):shutil.copyfile(src/f,p/f)
  (p/'cdc-audit/reset-pins.tsv').symlink_to(src/'cdc-audit/reset-pins.tsv')
  if mode=='manifest':
   f=p/'source_manifest.json';j=json.loads(f.read_text());j['source_digest']='bad';f.write_text(json.dumps(j))
  elif mode in ('extra_endpoint','missing_endpoint'):
   f=p/'reports/cdc_review.json';j=json.loads(f.read_text());r=next(x for x in j['paths'] if x['review']=='UNREVIEWED')
   if mode=='extra_endpoint':j['paths'].append(dict(r,destination='foreign/D'))
   else:j['paths'].remove(r)
   f.write_text(json.dumps(j))
  elif mode!='positive':
   f=p/'cdc-audit/cells-v2.tsv';rows=list(csv.DictReader(f.open(),delimiter='\t'));fields=list(rows[0])
   name='switch_system/g[0].u/rx_reset_sync/release_pipe_reg[1]'
   if mode=='status_chain':name='xilinxmultiregimpl111_reg'
   if mode in ('clock','txcount'):name=next(x['object'] for x in rows if 'tx_diagnostics.bank' in x['object'])
   r=next(x for x in rows if x['object']==name)
   if mode in ('chain','status_chain'):r['D_startpoints']='foreign/C'
   elif mode=='reset':r['PRE_startpoints']='foreign/C'
   elif mode=='async':r['ASYNC_REG']='0'
   elif mode=='init':r['INIT']="1'b0"
   elif mode=='clock':r['clocks']='foreign'
   elif mode=='txcount':rows.remove(r)
   with f.open('w') as out:
    w=csv.DictWriter(out,fieldnames=fields,delimiter='\t');w.writeheader();w.writerows(rows)
  try:check(p);ok=True
  except (AssertionError,KeyError):ok=False
  assert ok==(mode=='positive'),mode
  print('PASS endpoint control',mode)
