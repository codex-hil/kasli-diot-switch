#!/usr/bin/env python3
"""Full executor flow with mocked processes/device reads; never touches hardware."""
import contextlib,copy,io,json,tempfile,time,unittest,signal
from pathlib import Path
from unittest.mock import patch
import run_afxdp_single as m
import test_ekf_static_review as policy_fixtures
class Executor(unittest.TestCase):
 def case(self,fault=None,stable=False,background=False):
  fixture=json.loads((Path(__file__).resolve().parents[1]/'evidence/afxdp-probe-hardware-2026-10-21/before-ready-window0.json').read_text())
  original_read=Path.read_text;original_exists=Path.exists;events=[]
  with tempfile.TemporaryDirectory() as temp:
   directory=Path(temp)/'trial'
   def read(path,*args,**kw):
    if str(path).startswith('/sys/class/net/'):return '00:11:22:33:44:55\n'
    return original_read(path,*args,**kw)
   def exists(path):return False if str(path)=='/proc/net/pktgen' else original_exists(path)
   def watch(cmd,fd,timeout,**kw):
    cmd=list(map(str,cmd));events.append(cmd)
    result=dict(rc=0,timeout=False,interrupted=False,output='')
    if 'ethtool' in cmd:
     missed=1 if fault=='nic-loss' and len([e for e in events if 'ethtool' in e])==2 else 0
     result['output']=f'rx_errors: 0\nrx_missed_errors: {missed}\ntx_errors: 0\n'
    elif any('capture_panel_counters.py' in x for x in cmd):
     target=Path(cmd[cmd.index('--output')+1]);j=copy.deepcopy(fixture)
     if target.stem=='after':j['packets'][-1]['banks'][1]['counters']['checked_eof']+=999 if fault=='fpga-loss' else 1000
     target.write_text(json.dumps(j))
    elif any('panel_pktgen_calibrate.py' in x for x in cmd):
     generator=dict(cleanup='owned pktgen module unloaded',status='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF',mode='single',source='enp23s0',destination='enp21s0',pairs=[['enp23s0','enp21s0']],count=1000,size_without_fcs=60,requested_pps=1000,generator_result='Result: OK: 1000000(c1+d999999) usec, 1000 (60byte,0frags)\n 1000pps errors: 0')
     if fault=='generator-count':generator['generator_result']=generator['generator_result'].replace('1000 (60byte','999 (60byte')
     Path(cmd[cmd.index('--output')+1]).write_text(json.dumps(generator))
     if fault=='generator-timeout':result.update(rc=-15,timeout=True)
     if fault=='cancel':signal.getsignal(signal.SIGINT)(signal.SIGINT,None)
    elif '--inspect' in cmd:result['output']=json.dumps(dict(prog_id=99 if fault=='foreign-xdp' else 0,drv_prog_id=0,skb_prog_id=0,hw_prog_id=0))
    elif any('wait_panel_ready.py' in x for x in cmd):result['rc']=1 if fault=='pcs' else 0
    else:raise AssertionError(cmd)
    return result
   class Receiver:
    def __init__(self,cmd,**kw):
     self.returncode=0
     rx=Path(cmd[cmd.index('--output')+1]);record=dict(status='FAIL' if fault=='receiver' else 'PASS_SEQUENCES_NOT_THROUGHPUT')
     if '--stable-snapshots' in cmd and fault!='missing-stable':
      after=copy.deepcopy(fixture);after['packets'][-1]['banks'][1]['counters']['checked_eof']+=1000
      stats=dict(rx_errors=0,rx_missed_errors=0,tx_errors=0)
      if background:
       after['packets'][-1]['banks'][0]['counters']['checked_eof']+=7
       after['packets'][-1]['banks'][1]['counters']['checked_eof']+=9
       if fault=='background-overflow':after['packets'][-1]['banks'][1]['counters']['fifo_overflow']+=1
      record.update(run=dict(finish_called=True),stable_snapshots=dict(ack_sent=True,before=dict(fpga=fixture,nic=stats),after=dict(fpga=after,nic=stats)))
     if background:
      seq=dict(sequence_status='PASS_SEQUENCES',expected=1000,unique=1000,missing=1 if fault=='background-loss' else 0,duplicates=0,reordered=0,invalid_sequence=0,wrong_source=0,malformed_frames=0,foreign=3)
      probe=dict(status='PASS_RX_PROBE',zero_copy=True,statistics_valid=True,cleanup_ok=True,malformed=0,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0,packets=1003)
      record['sequence_validation_pass']=True;record['run'].update(rc=0,timeout=False,interrupted=False,output=json.dumps(seq)+'\n'+json.dumps(probe))
     rx.write_text(json.dumps(record))
     n=dict(status='READY_FOR_BOUNDED_TRAFFIC',interface='enp21s0',queue=2,expected=1000,size=60,source_mac='00:11:22:33:44:55',monotonic_ns=time.monotonic_ns(),receive_deadline_ns=time.monotonic_ns()+10_000_000_000)
     if fault=='stale':n['monotonic_ns']=0
     Path(cmd[cmd.index('--ready-notice')+1]).write_text(json.dumps(n))
    def poll(self):return None
    def wait(self,timeout):return self.returncode
    def terminate(self):events.append(['terminated'])
   def static_capture(*args):
    values=policy_fixtures.Static().fixture();events.append(['static-snapshot',args[3]])
    inv,nm,hashes=(values[0],values[2],values[4]) if args[3]=='policy-before' else (values[1],values[3],values[5])
    if fault=='static-policy' and args[3]=='policy-after':hashes=dict(hashes,extra='changed')
    return inv,nm,hashes
   argv=['trial','--execute','--probe','/tmp/fake-probe','--directory',str(directory),'--lock-fd','0']
   if stable:argv.append('--stable-snapshots')
   if background:argv+=['--background-review','--source-fpga-bank','1']
   with patch.object(m.sys,'argv',argv),patch.object(m.os,'geteuid',return_value=0),patch.object(m.os,'readlink',return_value='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'),patch.object(m.fcntl,'flock'),patch.object(Path,'read_text',read),patch.object(Path,'exists',exists),patch.object(m,'watch',watch),patch.object(m,'capture_static',static_capture),patch.object(m.subprocess,'Popen',Receiver),contextlib.redirect_stdout(io.StringIO()):
    rc=m.main()
   result=json.loads((directory/'summary.json').read_text())
   return rc,result,events
 def test_background_success_and_failures(self):
  rc,r,events=self.case(stable=True,background=True);self.assertEqual(rc,0);self.assertEqual(r['status'],'PASS_BACKGROUND_RX_TRIAL');self.assertEqual(r['background_review']['receiver_foreign'],3)
  self.assertFalse(any('nmcli' in e for e in events))
  for fault in ('static-policy','background-loss','background-overflow','generator-count','generator-timeout','foreign-xdp','pcs','receiver','stale','cancel'):
   with self.subTest(fault=fault):
    rc,r,events=self.case(fault,stable=True,background=True);self.assertEqual(rc,1);self.assertNotEqual(r['status'],'PASS_BACKGROUND_RX_TRIAL')
    self.assertTrue(any('--inspect' in e for e in events));self.assertTrue(any(any('wait_panel_ready.py' in x for x in e) for e in events))
 def test_success(self):
  rc,r,_=self.case();self.assertEqual(rc,0);self.assertEqual(r['status'],'PASS_SEQUENCE_TRIAL')
 def test_stable_success(self):
  rc,r,_=self.case(stable=True);self.assertEqual(rc,0);self.assertIn('Attached pool',r['measurement_scope'])
 def test_missing_stable_rejects(self):
  rc,r,_=self.case('missing-stable',stable=True);self.assertEqual(rc,1);self.assertIn('Missing stable',r['error'])
 def test_faults(self):
  for fault in ('nic-loss','fpga-loss','generator-timeout','foreign-xdp','pcs','receiver','stale','cancel'):
   with self.subTest(fault=fault):
    rc,r,events=self.case(fault);self.assertEqual(rc,1);self.assertNotEqual(r['status'],'PASS_SEQUENCE_TRIAL')
    self.assertTrue(any('--inspect' in e for e in events));self.assertTrue(any(any('wait_panel_ready.py' in x for x in e) for e in events))
    if fault=='stale':self.assertFalse(any(any('panel_pktgen_calibrate.py' in x for x in e) for e in events))
if __name__=='__main__':unittest.main(verbosity=2)
