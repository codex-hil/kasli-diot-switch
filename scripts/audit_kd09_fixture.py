"""Independent configuration-only fixture replay; no exact runtime claim."""
import hashlib,json
from pathlib import Path
from kd09_fixture_policy import configuration_restored
from kd09_quiet_observer import quiet_interval
from afxdp_fanin_live import raw_window
ROOT=Path(__file__).resolve().parents[1]
def audit(p):
 o=p/'results';d=o/'transaction'
 for n,h in json.loads((p/'result_hashes.json').read_text()).items():assert hashlib.sha256((o/n).read_bytes()).hexdigest()==h,n
 s=json.loads((o/'summary.json').read_text());assert not s['programmed'] and s['pktgen_absent'] and s['pcs_ready']
 state=json.loads((d/'disconnected-result.json').read_text());j=json.loads((d/'journal.json').read_text())
 assert state['exact_runtime_restored'] is False
 assert [x['index'] for x in j['rollback']]==list(reversed([x['index'] for x in j['attempts'] if x['status']=='APPLIED']))
 b=json.loads((d/'baseline2.json').read_text());reports=[]
 for label in ('restored1','restored2'):
  a=json.loads((d/(label+'.json')).read_text());reports.append(configuration_restored(b['inventory'],b['nm'],a['inventory'],a['nm'],before_hashes=b['profiles'],after_hashes=a['profiles'],before_management=b['management'],after_management=a['management']))
 assert reports==state['restore_observations']
 r=dict(status='REPLAYED_FIXTURE_FAILURE',runtime_status=s['status'],transaction_status=state['status'],configuration_reports=reports,exact_runtime_restored=False)
 if s['status']=='PASS_KD09_FIXTURE_CONFIGURATION_DYNAMIC_REPORTED':
  assert state['status']=='PASS_FIXTURE_CONFIGURATION_TRANSACTION_DYNAMIC_REPORTED' and not state['retain_leases'] and j['restoration_verified'] is True
  assert len(j['attempts'])==len(j['rollback'])==12 and all(x['status']=='UNDONE' for x in j['rollback'])
  before=raw_window(json.loads((d/'quiet-before-kd9.json').read_text()),9);after=raw_window(json.loads((d/'quiet-after-kd9.json').read_text()),9)
  assert quiet_interval(before[0],before[-1])==json.loads((d/'quiet-admission.json').read_text())
  assert quiet_interval(before[-1],after[-1])==json.loads((d/'quiet-full-interval.json').read_text())
  cap=json.loads((d/'quiesced-passive.json').read_text());assert cap['rows']==[] and not cap['capped'] and cap['ended_ns']-cap['started_ns']>=20_000_000_000 and all(x==dict(packets=0,drops=0) for x in cap['socket_statistics'].values())
  r['status']='PASS_REPLAYED_QUIET_FIXTURE_CONFIGURATION_DYNAMIC_REPORTED'
 if (p/'lease-release.json').exists():
  release=json.loads((p/'lease-release.json').read_text());assert release['remote_session_closed'] and release['local_reacquire'];r['leases_released']=True
 return r
if __name__=='__main__':
 p=ROOT/'evidence/kd09-fixture-hardware-v1-2026-10-27';r=audit(p);(p/'audit.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
