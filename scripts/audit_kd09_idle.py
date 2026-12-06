"""Replay frozen no-generator diagnostic evidence; never converts failure to PASS."""
import json,hashlib,sys
from pathlib import Path
from kd09_passive_timeline import analyze
root=Path(__file__).resolve().parents[1];p=root/(sys.argv[1] if len(sys.argv)>1 else 'evidence/kd09-idle-hardware-v1-2026-10-27');o=p/'results';d=o/'idle'
for n,h in json.loads((p/'result_hashes.json').read_text()).items():assert hashlib.sha256((o/n).read_bytes()).hexdigest()==h,n
s=json.loads((o/'summary.json').read_text());assert not s['programmed'] and s['pktgen_absent'] and s['pcs_ready']
assert all(all(r[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')) for r in s['final_xdp'].values())
release=json.loads((p/'lease-release.json').read_text());assert release['remote_session_closed'] and release['local_reacquire'] and not (o/'remaining-processes.txt').read_text().strip()
r=json.loads((d/'idle-lifecycle.json').read_text());result=dict(status='FAIL_REPLAYED_IDLE_DIAGNOSTIC',runtime_status=s['status'],receipt=r,leases_released=True)
if r['status']=='PASS_IDLE_LIFECYCLE_DIAGNOSTIC_ONLY':
 assert s['status']=='PASS_KD09_IDLE_LIFECYCLE_DIAGNOSTIC' and s['diagnostic']==r
 cap=json.loads((d/'passive.json').read_text());a=analyze(cap,r['markers']);assert a==r['analysis']
 cmd=json.loads((d/'idle-native-command.json').read_text());assert len(cmd)==5 and cmd[1:]==['--execute','enp21s0','1','1000']
 lines=(d/'receiver-stdout.txt').read_text().splitlines();assert lines[:4]==[f"OWNERSHIP_CANDIDATE {r['owned']} 5",f"RX_DEADLINE_NS {r['deadline_ns']}",'READY_ZERO_COPY','RX_FINISHED_ATTACHED'] and len(lines)==5
 assert json.loads(lines[-1])==r['native'] and r['deadline_ns']<=r['markers']['detach_begin_ns']<=r['deadline_ns']+9_000_000_000
 assert json.loads((d/'idle-native-result.json').read_text())==r['native']
 result.update(status='PASS_REPLAYED_IDLE_DIAGNOSTIC',analysis=a,passive_frames=len(cap['rows']),socket_statistics=cap['socket_statistics'],scope='Single no-generator attach/idle/detach observation; doesnotattribute previous22frames orqualifyload/5sstage')
else:assert not s['status'].startswith('PASS_')
(p/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
