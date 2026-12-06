"""Audit ONE rejected-before-mutation disconnected diagnostic, not success."""
import json,hashlib
from pathlib import Path
from plan_ekf_quiesce import NICS,fields
ROOT=Path(__file__).resolve().parents[1]
def audit(p):
 o=p/'results';t=o/'transaction'
 for n,h in json.loads((p/'result_hashes.json').read_text()).items():assert hashlib.sha256((o/n).read_bytes()).hexdigest()==h,n
 s=json.loads((o/'summary.json').read_text());assert s['status']=='FAIL' and s['error']=="ValueError('No active profiles in disconnected scope')" and not s['programmed'] and s['pktgen_absent'] and s['pcs_ready']
 assert not (t/'journal.json').exists() and not (t/'quiesced-passive.json').exists()
 commands=[]
 for f in t.glob('command-*.json'):
  c=json.loads(f.read_text());a=c['argv'];commands.append(a)
  assert not any(x in a for x in ('set','modify','delete','-w','modprobe','pktgen'))
  if a[0].endswith('python3'):assert Path(a[1]).name=='collect_ekf_isolation_preflight.py'
  else:assert a[0] in ('nmcli','ip')
 rows=[]
 for label in ('baseline1','baseline2'):
  r=json.loads((t/(label+'.json')).read_text());assert r['management']['route_device']=='enp0s31f6'
  rows.append({n:{k:fields(r['nm'][n]['stdout']).get(k) for k in ('GENERAL.STATE','GENERAL.CON-UUID','GENERAL.NM-MANAGED','GENERAL.AUTOCONNECT')} for n in NICS})
 assert rows[0]==rows[1]
 assert not (o/'remaining-processes.txt').read_text().strip()
 for v in json.loads((o/'postcheck.json').read_text()).values():assert v[0]['operstate']=='UP' and v[0]['promiscuity']==0 and not v[0].get('xdp')
 release=json.loads((p/'lease-release.json').read_text());assert release['local_reacquire'] and release['remote_session_closed']
 return dict(status='REPLAYED_PRE_MUTATION_REJECTION_NOT_QUIESCE_PASS',baseline=rows[0],read_only_commands=len(commands),journal_absent=True,leases_released=True,scope='Mixeddisconnected/activatingNICs rejected; no mutation/restore/quiet qualification, no automaticretry')
if __name__=='__main__':
 p=ROOT/'evidence/kd09-disconnected-hardware-v1-2026-10-27';r=audit(p);(p/'audit.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
