#!/usr/bin/env python3
"""Verify integration evidence, including preserved compile failure and reset hardening."""
import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parents[1];p=r/'evidence/rx-spacing-integration-v3-2026-10-25'
s=json.loads((p/'summary.json').read_text());assert s['status']=='PASS' and set(s['cases'])=={'cfgbank','system'}
for name,digest in s['source_sha256'].items():
 f=p/'source_snapshot'/name
 if not f.exists():f=r/name
 assert hashlib.sha256(f.read_bytes()).hexdigest()==digest,name
markers={'cfgbank':'PASS RX CSR24halves coherent/frozen,stopped-clock timeout,zero-on-invalid,busyreject,lateACK,cancel,recovery,strobe,address and globalreset. All tests completed.','system':'PASS full2switch passive on/off byte-cycle equivalence,CRC/FDB forwarding during RX0 stopped snapshot timeout,port isolation,late reply rejection,lifetime preservation/recovery. All tests completed.'}
for name,marker in markers.items():
 text=(p/(name+'.log')).read_text();assert s['cases'][name]['rc']==0 and s['cases'][name]['passed'] and marker in text and '(assertion failure)' not in text
prior={}
for version in ('v1','v2'):
 q=r/f'evidence/rx-spacing-integration-{version}-2026-10-25';old=json.loads((q/'summary.json').read_text())
 for name,digest in old['source_sha256'].items():
  f=q/'source_snapshot'/name
  if not f.exists():f=r/name
  assert hashlib.sha256(f.read_bytes()).hexdigest()==digest,(version,name)
 if version=='v1':assert old['status']=='COMPILE_FAIL' and 'actual signal must be a static name' in (q/'compile.log').read_text()
 else:assert old['status']=='PASS' and all(x['passed'] for x in old['cases'].values())
 prior[version]=old['status']
result=dict(status='PASS_OPTIONAL_RX_CSR_AND_FORWARDING_SIMULATION',hardware_access=False,toolchain=s['toolchain'],source_baseline=s['source_baseline'],source_files_verified=len(s['source_sha256']),cases=s['cases'],prior_attempts=prior,csr=dict(device=9,stride_words=32,slots64=12,default_timeout_dst_cycles=256,mailbox_reset_hold_dst_cycles=4,published_data_zero_unless_fresh=True),scope='Logical simulation only; monitor defaultsOFF, no UART/platform candidate, no integrated synthesis/route/resource/timing/CDC physical signoff; KD08 hardware unchanged')
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
