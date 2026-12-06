#!/usr/bin/env python3
"""Require explicit completion in each final CDC regression, not process exit alone."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
cases=[
 ('gray_encoding','cdc-gray-encoding.log','PASS Gray identities:',7),
 ('fifo_depth_sweep','cdc-fifo-all-depths.log','PASS CDC FIFO depth',7),
 ('reset_release','cdc-reset-regression.log','PASS asynchronous reset assertion',2),
 ('snapshot_mailbox','cdc-snapshot-regression.log','PASS coherent snapshot mailbox:',1),
 ('statistics_snapshot','cdc-statistics-snapshot.log','PASS RX/TX/broadcast frame+byte snapshot',1),
 ('packet_watchdog','cdc-watchdog-regression.log','PASS packet FIFO watchdog:',1),
 ('learning_async_2','cdc-v3-async-directed-2.log','PASS switch_async_tb 2 physical ports + CPU',1),
 ('learning_async_11','cdc-v3-async-directed-11.log','PASS switch_async_tb 11 physical ports + CPU',1),
 ('flood_async_2','cdc-v3-async-flood-2.log','PASS switch_async_tb 2 physical ports + CPU',1),
 ('learning_congestion_recovery_11','cdc-v3-traffic-11.log','PASS switch_traffic_tb 11 physical ports + CPU',1),
]
rows=[]
for name,filename,marker,count in cases:
 p=root/'evidence'/filename;s=p.read_text() if p.exists() else ''
 fail=any(x in s for x in ['(assertion failure)','(assertion error)','Traceback (most recent call last):'])
 status='FAIL' if fail else ('PASS' if s.count(marker)==count else 'INCOMPLETE')
 rows.append(dict(name=name,evidence='evidence/'+filename,status=status))
result=dict(toolchain='GHDL4.1.0 LLVM',project_version='prototype-v0.1-development',
 final_revision='CDC-v3',status='PASS' if all(x['status']=='PASS' for x in rows) else 'NOT_PASSED',
 tests=rows,analog_metastability_simulated=False,hardware_tested=False,
 source_manifest='evidence/cdc-test-manifest.json')
(root/'evidence/cdc-test-results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
sys.exit(result['status']!='PASS')
