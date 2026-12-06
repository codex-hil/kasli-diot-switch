"""Independent cyclic wholearchive replay; no exact runtime claim."""
import hashlib,json
from pathlib import Path
from kd09_fixture_policy_v2 import restored,baseline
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
 b=json.loads((d/'baseline2.json').read_text());baseline(b);reports=[]
 for label in ('restored1','restored2'):
  a=json.loads((d/(label+'.json')).read_text());reports.append(restored(b,a))
 assert reports==state['restore_observations']
 r=dict(status='REPLAYED_FIXTURE_FAILURE',runtime_status=s['status'],transaction_status=state['status'],configuration_reports=reports,exact_runtime_restored=False)
 if s['status']=='PASS_KD09_CYCLE80K_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED':
  assert state['status']=='PASS_CYCLE80K_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED' and not state['retain_leases'] and j['restoration_verified'] is True
  assert len(j['attempts'])==len(j['rollback'])==12 and all(x['status']=='UNDONE' for x in j['rollback'])
  before=raw_window(json.loads((d/'quiet-before-kd9.json').read_text()),9);after=raw_window(json.loads((d/'quiet-after-kd9.json').read_text()),9)
  assert quiet_interval(before[0],before[-1])==json.loads((d/'quiet-admission.json').read_text())
  assert quiet_interval(before[-1],after[-1])==json.loads((d/'quiet-full-interval.json').read_text())
  cap=json.loads((d/'quiesced-passive.json').read_text());assert cap['rows']==[] and not cap['capped'] and cap['ended_ns']-cap['started_ns']>=20_000_000_000 and all(x==dict(packets=0,drops=0) for x in cap['socket_statistics'].values())
  from replay_kd09_cycle_trial import replay
  from replay_kd09_cycle_proofs import replay as replay_proofs
  stage=d/'cycle-stage';trial=replay(stage/'trial');proofs=replay_proofs(stage)
  from replay_kd09_cycle_settling import replay as replay_settling
  receipt=json.loads((stage/'trial/cycle-result.json').read_text())
  settling=replay_settling(d,stage/'trial',receipt['admission']['receive_deadlines'],receipt['admission']['owners'])
  assert state['test_result']['accounting']==trial['accounting']
  assert state['test_result']['calibration_frames']==state['test_result']['proof_frames']==3000
  assert all(row['status']=='PASS_CONFIGURATION_V2_PRECONFIGURED_PROFILE_BYTES' for row in reports)
  from replay_kd09_ack_phase import replay as replay_ack
  phase=replay_ack(json.loads((stage/'trial/ack-owner-checks.json').read_text()),json.loads((stage/'trial/acks.json').read_text()),receipt['admission']['owners'],{n:v['ifindex'] for n,v in json.loads((stage/'trial/baseline.json').read_text())['nic'].items()})
  r.update(trial=trial,source_proofs=proofs,preload_settling=settling,ack_phase=phase)
  r['status']='PASS_REPLAYED_CYCLE2400000_SETTLING_ACK_PHASE_V3_CONFIGURATION_RESTORED'
 for row in s['final_xdp'].values():assert all(row[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id'))
 assert not (o/'remaining-processes.txt').read_text().strip()
 for row in json.loads((o/'postcheck.json').read_text()).values():assert row[0]['operstate']=='UP' and row[0]['promiscuity']==0 and not row[0].get('xdp')
 if r['status'].startswith('PASS_'):assert (p/'lease-release.json').exists()
 if (p/'lease-release.json').exists():
  release=json.loads((p/'lease-release.json').read_text());assert release['remote_session_closed'] and release['local_reacquire'];r['leases_released']=True
 return r
if __name__=='__main__':
 p=ROOT/'evidence/kd09-cycle-ack-fixed-hardware-v1-2026-10-27';r=audit(p);(p/'audit.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
