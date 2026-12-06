#!/usr/bin/env python3
import hashlib,json,tempfile
from pathlib import Path
from check_panel_trace_ram_methodology import check
p=Path(__file__).resolve().parents[1]/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25'
positive=check(p)
with tempfile.TemporaryDirectory() as d:
 q=Path(d);(q/'reports').mkdir()
 for mode in ('unknown_ram','negative_setup'):
  artifacts=json.loads((p/'artifact_verification.json').read_text())
  for name in ('methodology.rpt','route_timing.rpt'):
   text=(p/'reports'/name).read_text()
   if mode=='unknown_ram' and name=='methodology.rpt':text=text.replace('trace_on.recorder/memory_reg_0','trace_on.recorder/unknown_ram')
   if mode=='negative_setup' and name=='route_timing.rpt':text=text.replace('0.137','-0.137')
   (q/'reports'/name).write_text(text)
   next(x for x in artifacts if x['file']==name)['sha256']=hashlib.sha256((q/'reports'/name).read_bytes()).hexdigest()
  (q/'artifact_verification.json').write_text(json.dumps(artifacts))
  try:check(q)
  except AssertionError:pass
  else:raise AssertionError('Accepted '+mode)
print(json.dumps(dict(positive=positive,negative_controls=2,status='PASS_RAM_METHODOLOGY_TESTS'),indent=2))
