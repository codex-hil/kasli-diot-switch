#!/usr/bin/env python3
"""Require completion of final PHY-abort regressions, not expected diagnostics alone."""
from pathlib import Path
import json
r=Path(__file__).resolve().parents[1]
cases=[('unit_all_six_widths','frame-abort-unit.log','PASS frame abort:width',6),
 ('learning_2_cpu','rx-error-after-2-learning-final.log','PASS RX_ER P=2 W=4 FLOOD_ONLY=False',1),
 ('flood_2_cpu','rx-error-after-2-flood-final.log','PASS RX_ER P=2 W=4 FLOOD_ONLY=True',1),
 ('learning_11_cpu','rx-error-after-11-learning-final.log','PASS RX_ER P=11 W=16 FLOOD_ONLY=False',1),
 ('async_baseline_2_cpu','rxer-async-2-learning.log','PASS switch_async_tb 2 physical ports + CPU',1)]
rows=[]
for name,file,marker,count in cases:
 p=r/'evidence'/file;s=p.read_text() if p.exists() else ''
 # The dedicated runner allows ONLY the exact injected PHY diagnostic and fails
 # on every other error-level report/assertion. The marker is emitted only then.
 failure=any(x in s for x in ['(assertion failure)','Traceback (most recent call last):'])
 rows.append({'name':name,'evidence':'evidence/'+file,'status':'FAIL' if failure else ('PASS' if s.count(marker)==count else 'INCOMPLETE')})
j={'project_version':'prototype-v0.1-development','revision':'RXER-v1','toolchain':'GHDL4.1.0 LLVM',
 'status':'PASS' if all(x['status']=='PASS' for x in rows) else 'NOT_PASSED','tests':rows,
 'source_manifest':'evidence/rxer-test-manifest.json','hardware_tested':False,
 'before_fix_evidence':'evidence/rx-error-before.log'}
(r/'evidence/rxer-test-results.json').write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j,indent=2))
raise SystemExit(j['status']!='PASS')
