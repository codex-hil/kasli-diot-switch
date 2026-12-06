#!/usr/bin/env python3
"""Review exact panel-only reset/status fanout endpoints.

Raw Vivado findings remain intact. Unknown or changed endpoints fail closed.
Run classify_cdc.py first; its nonzero exit flags endpoints needing this review.
"""
import hashlib,json,sys
from pathlib import Path
p=Path(sys.argv[1]);m=json.loads((p/'source_manifest.json').read_text())
assert m['physical_ports']==3 and m['cpu_enabled'] is False
j=json.loads((p/'cdc_review.json').read_text());expected={}
for port,idx in enumerate([110,240,370]):
 for domain in ['rx','tx']:
  expected[('reset_request_reg/C',f'switch_system/g[{port}].u/{domain}_reset_sync/release_pipe_reg[0]/PRE')]='async_assertion_independent_local_reset_release'
 expected[(f'link_tx{port}_reg/C',f'switch_system/linktx/gen_sync[{port}].u_sync/D0_reg/D')]='independent_status_consumers_not_recombined'
 expected[(f'link_tx{port}_reg/C',f'xilinxmultiregimpl{idx}_reg/D')]='independent_status_consumers_not_recombined'
if m.get('uart_version')==2:
 for port in range(3):
  for tail in ['mailbox/sr_reg[0]/PRE','release_pipe_reg[0]/PRE']:
   expected[('reset_request_reg/C',f'switch_system/diagnostics[{port}].bank/{tail}')]='async_assertion_independent_local_reset_release'
replicas={'reset_request_reg'}
proof=p/'reset_replica_proof.json'
if proof.exists():
 q=json.loads(proof.read_text())
 assert q['status']=='PASS_IDENTICAL_RESET_REGISTER_INPUTS' and q['source_digest']==m['source_digest']
 assert q['route_dcp_sha256']==hashlib.sha256((p/'route.dcp').read_bytes()).hexdigest()
 assert q['report_sha256']==hashlib.sha256((p/'reset-replicas-v2.tsv').read_bytes()).hexdigest()
 replicas=set(q['equivalent_cells'])
seen=set()
for row in j['paths']:
 source=row['source']
 if source.removesuffix('/C') in replicas:source='reset_request_reg/C'
 key=(source,row['destination'])
 if row['review']!='UNREVIEWED':
  if key in expected and row['id']=='CDC-9' and row['review']=='tool_recognized_synchronizer':
   assert key not in seen;seen.add(key)
  continue
 assert row['id']=='CDC-11' and row['exception']=='Max Delay Datapath Only' and key in expected,row
 assert key not in seen
 seen.add(key);row['review']=expected[key]
assert seen==set(expected),(set(expected)-seen)
j['status']='ENDPOINTS_REVIEWED_NOT_HARDWARE_SIGNOFF';j['panel_fanout_review_count']=len(seen)
(p/'cdc_review.json').write_text(json.dumps(j,indent=2)+'\n')
print(f'PASS {len(seen)} exact panel reset/status fanout endpoints reviewed; raw findings retained')
