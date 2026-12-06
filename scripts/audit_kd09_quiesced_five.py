"""Independent configuration-only fixture replay; no exact runtime claim."""
import hashlib,json
from pathlib import Path
from kd09_fixture_policy import configuration_restored
from kd09_quiet_observer import quiet_interval
from afxdp_fanin_live import raw_window
from kd09_single_transcript import Transcript
from kd09_sustained_contract import plan,grade
from kd09_generator_evidence import normalize
from kd09_fanin_provider import snapshot,diagnostics_delta
from afxdp_fanin_contract import validated_rx_delta,snapshot_check
from afxdp_background_review import generator_check,review
from afxdp_trial_checks import nic_delta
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
 if (d/'single-stage/trial/single-execution.json').exists():
  assert state['status'] in ('PASS_QUIESCED_SINGLE_5S_CONFIGURATION_DYNAMIC_REPORTED','FAIL_RESTORATION') and not state['child_cleanup_unknown']
  assert len(j['attempts'])==len(j['rollback'])==12 and all(x['status']=='UNDONE' for x in j['rollback'])
  before=raw_window(json.loads((d/'quiet-before-kd9.json').read_text()),9);after=raw_window(json.loads((d/'quiet-after-kd9.json').read_text()),9)
  assert quiet_interval(before[0],before[-1])==json.loads((d/'quiet-admission.json').read_text())
  assert quiet_interval(before[-1],after[-1])==json.loads((d/'quiet-full-interval.json').read_text())
  cap=json.loads((d/'quiesced-passive.json').read_text());assert cap['rows']==[] and not cap['capped'] and cap['ended_ns']-cap['started_ns']>=20_000_000_000 and all(x==dict(packets=0,drops=0) for x in cap['socket_statistics'].values())
  stage=d/'single-stage';trial=stage/'trial';receipt=json.loads((trial/'single-execution.json').read_text());saved=json.loads((trial/'single-result.json').read_text());assert receipt['status']=='PASS' and receipt['ack_written'] and receipt['cleanup_confirmed']
  t=Transcript(plan('kd09-single-5s-20k',reviewed_1s=True),5);lines=(trial/'receiver-stdout.txt').read_text().splitlines()
  for line in lines[:4]:t.feed(line)
  t.ack(observed_owner=receipt['admission']['owned'],now_ns=receipt['ack_ns'])
  for line in lines[4:]:t.feed(line)
  seq=t.finish(receipt['native_returncode']);assert receipt['receiver']==seq
  bn=json.loads((trial/'baseline-nic-attached.json').read_text());an=json.loads((trial/'final-nic-attached.json').read_text());assert bn['owned']==an['owned']==t.owned and bn['monotonic_ns']<t.deadline<=an['monotonic_ns'];assert nic_delta(bn['stats'],an['stats'])==json.loads((trial/'nic-delta.json').read_text())
  a=raw_window(json.loads(sorted(trial.glob('baseline-attempt-*-kd9.json'))[-1].read_text()),9)[-1];z=raw_window(json.loads((trial/'final-attempt-0-kd9.json').read_text()),9)[-1]
  diag=diagnostics_delta(a,z);rx=validated_rx_delta(snapshot(a),snapshot(z));tx=snapshot_check(snapshot(a),snapshot(z))
  g=json.loads((trial/'generator-normalized.json').read_text());assert normalize(t.p,json.loads((trial/'generator.json').read_text()),command_started_ns=g['command_started_ns'],command_ended_ns=g['command_ended_ns'])==g
  clean=not any(row['counter_deltas'][k] for row in diag['tx_progress'] for k in ('link_down_edges','reset_rise_edges','inactive_cycles'))
  measured=grade(t.p,generator=g,receiver=seq,rx_delta=rx,tx_delta=tx,source_bank=2,link_reset_clean=clean)
  assert saved['result']==receipt['result']==measured and saved['diagnostics']==receipt['diagnostics']==diag
  proof=stage/'proof-enp23s0';ps=json.loads((proof/'summary.json').read_text());pr=json.loads((proof/'receiver.json').read_text());assert ps['status']=='PASS_BACKGROUND_RX_TRIAL' and review(pr,1000,2)==ps['background_review']
  generator_check(json.loads((proof/'generator.json').read_text()),'enp23s0','enp21s0',1000,60,1000);generator_check(json.loads((stage/'rss.json').read_text()),'enp23s0','enp21s0',1000,60,1000)
  assert state['test_result']['result']==measured and state['test_result']['count']==100000
  r.update(trial=measured,rx_delta=rx,tx_delta=tx,kernel_offered_ns=g['ended_ns']-g['started_ns'],trial_diagnostics=diag)
  r['status']='PASS_REPLAYED_QUIESCED_SINGLE_5S_CONFIGURATION_DYNAMIC_REPORTED' if s['status']=='PASS_KD09_QUIESCED_SINGLE_5S_CONFIGURATION_DYNAMIC_REPORTED' else 'REPLAYED_100K_TRAFFIC_PASS_WHOLE_TRIAL_FAIL_RESTORATION'
 if (o/'cleanup-review.json').exists():
  cleanup=json.loads((o/'cleanup-review.json').read_text());assert cleanup['original_frozen_verdict_unchanged'] and cleanup['all_profile_hashes_unchanged'] and cleanup['management_unchanged']
  base=json.loads((d/'baseline2.json').read_text());after=json.loads((d/'restored2.json').read_text());assert base['profiles']==after['profiles']
  for path,info in cleanup['configured_profile_hashes'].items():assert info['sha256']==base['profiles'][path]
  assert set(cleanup['active_profile_uuids'])<={v['uuid'] for v in cleanup['configured_profile_hashes'].values()}
  for values in cleanup['ports'].values():assert values['operstate']=='UP' and values['promiscuity']==0 and not values.get('xdp')
  r['additional_readonly_cleanup_review']=cleanup['status']
 if (p/'lease-release.json').exists():
  release=json.loads((p/'lease-release.json').read_text());assert release['remote_session_closed'] and release['local_reacquire'];r['leases_released']=True
 return r
if __name__=='__main__':
 p=ROOT/'evidence/kd09-quiesced-five-hardware-v1-2026-10-27';r=audit(p);(p/'audit.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
