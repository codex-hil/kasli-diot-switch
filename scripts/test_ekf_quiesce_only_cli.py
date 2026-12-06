#!/usr/bin/env python3
"""Controller wiring with fake device tools; real temp journals/profile hashes."""
import contextlib,copy,io,json,tempfile,unittest,signal
from pathlib import Path
from unittest.mock import patch
import run_ekf_quiesce_only as m
import test_ekf_baseline_admission as baseline_fixtures
class Controller(unittest.TestCase):
 def case(self,fault=None,traffic=False):
  r=Path(__file__).resolve().parents[1]/'evidence/ekf-isolation-preflight-2026-10-22';inv=json.loads((r/'isolation-preflight-v1.json').read_text());nm=json.loads((r/'isolation-preflight-v1-nm.json').read_text());telemetry=json.loads((r.parents[0]/'afxdp-probe-hardware-2026-10-21/before-ready-window0.json').read_text());events=[]
  inv,nm=baseline_fixtures.Baseline().fixture()
  if fault=='baseline-historical':
   retained=r.parents[0]/'ekf-quiesced-50k-matrix-hardware-2026-10-22/max-50k';inv=json.loads((retained/'before-inventory.json').read_text());nm=json.loads((retained/'before-nm.json').read_text())
  if fault=='baseline-disconnected':
   u=next(iter(nm['profiles']));del nm['profiles'][u];nm['enp21s0']['stdout']=nm['enp21s0']['stdout'].replace('GENERAL.CON-UUID:'+u,'GENERAL.CON-UUID:')
  class FakeIO:
   def __init__(self,**kw):pass
   def execute(self,action,undo=False):events.append(('undo' if undo else 'apply',action['device']))
  original_exists=Path.exists
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);profiles=root/'profiles';profiles.mkdir();out=root/'trial'
   for index,(uuid,record) in enumerate(nm['profiles'].items()):
    interface=m.fields(record['stdout'])['connection.interface-name'];profile=profiles/(str(index)+'.nmconnection');profile.write_text('[connection]\nuuid='+uuid+'\ninterface-name='+interface+'\n')
   def watch(cmd,lease,timeout,**kw):
    cmd=list(map(str,cmd));result=dict(rc=0,timeout=False,interrupted=False,output='')
    if any('collect_ekf_isolation_preflight.py' in x for x in cmd):
     target=Path(cmd[cmd.index('--output')+1]);events.append(('inventory',target.name));data=copy.deepcopy(inv)
     if fault=='baseline-change' and target.name=='before-inventory.json':data['ports']['enp23s0']['sysfs']['carrier']='0'
     if fault=='baseline-query' and target.name=='before-inventory.json':result['rc']=1
     if fault=='baseline-cancel' and target.name=='initial-inventory.json':signal.getsignal(signal.SIGTERM)(signal.SIGTERM,None)
     target.write_text(json.dumps(data))
    elif cmd[0]=='nmcli':result['output']=(nm['profiles'][cmd[-1]] if 'connection' in cmd else nm[cmd[-1]])['stdout']
    elif any('wait_panel_ready.py' in x for x in cmd):
     target=Path(cmd[cmd.index('--output')+1]);target.write_text(json.dumps(dict(status='PASS_FRESH_READY_WINDOW')))
     if fault=='restored-pcs' and target.name.startswith('restored'):result['rc']=1
     if fault=='cancel' and target.name.startswith('quiesced'):signal.getsignal(signal.SIGTERM)(signal.SIGTERM,None)
    elif cmd[0]=='ip':result['output']=json.dumps([dict(addr_info=[{}] if fault=='address' else [])])
    elif any('run_afxdp_single.py' in x for x in cmd):
     events.append(('traffic','started'))
     if fault=='traffic-timeout':result['timeout']=True
     if fault=='traffic-cancel':signal.getsignal(signal.SIGTERM)(signal.SIGTERM,None)
     directory=Path(cmd[cmd.index('--directory')+1]);directory.mkdir()
     j=dict(configuration=dict(count=1000,size=60,pps=1000),status='FAIL' if fault=='traffic-test' else 'PASS_SEQUENCE_TRIAL',independent_xdp_empty=True,independent_pcs_ready=True,pktgen_absent_after=True,measurement_scope='Attached pool only')
     (directory/'summary.json').write_text(json.dumps(j));(directory/'receiver.json').write_text(json.dumps(dict(status='PASS_SEQUENCES_NOT_THROUGHPUT',sequence_validation_pass=True,stable_snapshots=dict(ack_sent=True))))
    elif any('capture_panel_counters.py' in x for x in cmd):
     j=copy.deepcopy(telemetry)
     for packet in j['packets']:packet['banks']=copy.deepcopy(j['packets'][0]['banks'])
     if fault=='traffic':j['packets'][-1]['banks'][0]['counters']['checked_eof']+=1
     Path(cmd[cmd.index('--output')+1]).write_text(json.dumps(j))
     if fault=='profile-change':profile.write_text(profile.read_text()+'autoconnect=false\n')
    else:raise AssertionError(cmd)
    return result
   def exists(path):return False if str(path)=='/proc/net/pktgen' else original_exists(path)
   argv=['run','--execute','--lock-fd','0','--directory',str(out)]
   if traffic:
    probe=root/'probe';probe.touch();argv+=['--traffic-probe',str(probe)]
   with patch('sys.argv',argv),patch.object(m,'QuiesceIO',FakeIO),patch.object(m,'watch',watch),patch.object(m,'PROFILE_DIRS',(str(profiles),)),patch.object(Path,'exists',exists),contextlib.redirect_stdout(io.StringIO()):rc=m.main()
   result=json.loads((out/'summary.json').read_text())
   if fault and fault.startswith('baseline-'):self.assertFalse((out/'journal.json').exists())
  if fault in ('baseline-disconnected','baseline-change','baseline-query','baseline-cancel','baseline-historical'):
   self.assertFalse(any(x[0] in ('apply','undo','traffic') for x in events));self.assertNotIn('restoration_verified',result)
  else:
   self.assertEqual(len([x for x in events if x[0]=='undo']),12)
   self.assertLess(events.index(('inventory','before-inventory.json')),next(i for i,x in enumerate(events) if x[0]=='apply'))
  return rc,result
 def test_baseline_rejection_without_mutations(self):
  for fault in ('baseline-disconnected','baseline-change','baseline-query','baseline-cancel','baseline-historical'):
   with self.subTest(fault=fault):
    rc,r=self.case(fault,traffic=True);self.assertEqual(rc,1);self.assertEqual(r['status'],'FAIL_PREFLIGHT_OR_CONTROLLER')
 def test_success(self):self.assertEqual(self.case()[0],0)
 def test_traffic_success_restores(self):
  rc,r=self.case(traffic=True);self.assertEqual(rc,0);self.assertTrue(r['restoration_verified']);self.assertTrue(r['test_result']['pass'])
 def test_traffic_failure_still_restores(self):
  for fault in ('traffic-test','traffic-timeout','traffic-cancel'):
   with self.subTest(fault=fault):
    rc,r=self.case(fault,traffic=True);self.assertEqual(rc,1);self.assertTrue(r['restoration_verified']);self.assertEqual(r['status'],'FAIL_TEST_RESTORED')
 def test_failures(self):
  for fault in ('address','traffic','profile-change','restored-pcs','cancel'):
   with self.subTest(fault=fault):
    rc,result=self.case(fault);self.assertEqual(rc,1);self.assertNotEqual(result['status'],'PASS_CALLBACK_TRANSACTION_RESTORED')
if __name__=='__main__':unittest.main(verbosity=2)
